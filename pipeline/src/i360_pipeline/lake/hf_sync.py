"""Sync the lake with a private Hugging Face dataset (PLAN §6.2; TEORI.md DB-2, DE-2, DE-6).

A run pulls Silver at one pinned commit, writes new Bronze files and Silver partitions locally,
then pushes everything that changed as ONE commit whose parent must still be the pulled commit:

- One commit is the transaction boundary (DB-2): all of a run's files land, or none do.
- The parent check makes a second, concurrent run fail instead of overwriting the first one.
- The commit hash is the snapshot ID of the data, recorded for reproducibility (DE-6).
- Pushing an unchanged lake makes no commit, so a rerun changes nothing (DE-2).

Bronze is never pulled (it only grows) and never overwritten: a Bronze file that already exists in
the dataset is skipped. Silver files are never deleted.

Command line (reads `HF_TOKEN` and `HF_LAKE_REPO` from the environment, never prints the token):

    uv run --env-file pipeline/.env python -m i360_pipeline.lake.hf_sync check
    uv run --env-file pipeline/.env python -m i360_pipeline.lake.hf_sync pull data/lake
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from i360_pipeline.lake.bronze import META_SUFFIX
from i360_pipeline.lake.invariants import check_invariants
from i360_pipeline.lake.schema import YEARLY_SOURCES
from i360_pipeline.lake.silver import (
    SilverWriteError,
    read_silver,
    read_silver_year,
    silver_years,
    year_path,
)

BRONZE = "bronze"
SILVER = "silver"
TMP_SUFFIX = ".tmp"
REPO_TYPE = "dataset"
_CONFLICT_STATUS = {409, 412}
_PATHS_PER_REQUEST = 100


class LakeSyncError(RuntimeError):
    """The local lake cannot be pushed as it is."""


class LakeConflictError(LakeSyncError):
    """Someone committed to the dataset after this run pulled it."""


class Hub(Protocol):
    """The four dataset operations the sync needs. `HfHub` talks to Hugging Face."""

    def head(self, repo_id: str) -> str: ...

    def download(
        self, repo_id: str, revision: str, local_dir: Path, patterns: list[str]
    ) -> None: ...

    def existing(self, repo_id: str, revision: str, paths: list[str]) -> set[str]: ...

    def commit(self, repo_id: str, parent: str, files: Mapping[str, Path], message: str) -> str: ...


@dataclass(frozen=True)
class LakeSnapshot:
    repo_id: str
    revision: str  # commit the Silver files were pulled from
    silver: Mapping[str, str]  # lake-relative path -> sha256 of the pulled content


def pull(hub: Hub, repo_id: str, root: Path) -> LakeSnapshot:
    """Download Silver at the current head into `root`, which must hold no Silver yet."""
    if _files(root, SILVER):
        raise LakeSyncError(f"{root / SILVER} already has files; pull into a fresh directory")
    revision = hub.head(repo_id)
    hub.download(repo_id, revision, root, [f"{SILVER}/**"])
    return LakeSnapshot(repo_id, revision, _hashes(root, SILVER))


def push(hub: Hub, snapshot: LakeSnapshot, root: Path, *, message: str) -> str:
    """Commit every new Bronze file and changed Silver file. Returns the dataset's commit hash."""
    silver_now = _hashes(root, SILVER)
    gone = sorted(set(snapshot.silver) - set(silver_now))
    if gone:
        raise LakeSyncError(f"Silver files disappeared locally (never deleted): {gone[:5]}")
    violations = check_invariants(read_silver(root))
    for source in sorted(YEARLY_SOURCES):
        for year in silver_years(root, source):
            path = year_path(root, source, year).relative_to(root).as_posix()
            if snapshot.silver.get(path) != silver_now[path]:  # only the years that changed
                violations += check_invariants(read_silver_year(root, source, year))
    if violations:
        raise SilverWriteError(violations)

    files = {
        path: root / path
        for path, digest in silver_now.items()
        if snapshot.silver.get(path) != digest
    }
    bronze = _bronze_files(root)
    if bronze:
        stored = hub.existing(snapshot.repo_id, snapshot.revision, bronze)
        files |= {path: root / path for path in bronze if path not in stored}

    if not files:
        return snapshot.revision
    return hub.commit(snapshot.repo_id, snapshot.revision, files, message)


def _files(root: Path, layer: str) -> list[str]:
    base = root / layer
    if not base.is_dir():
        return []
    return sorted(
        p.relative_to(root).as_posix()
        for p in base.rglob("*")
        if p.is_file() and not p.name.endswith(TMP_SUFFIX)
    )


def _hashes(root: Path, layer: str) -> dict[str, str]:
    return {path: _sha256(root / path) for path in _files(root, layer)}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bronze_files(root: Path) -> list[str]:
    """Bronze files to consider, refusing a payload without its metadata or the reverse."""
    paths = _files(root, BRONZE)
    present = set(paths)
    for path in paths:
        partner = (
            path.removesuffix(META_SUFFIX) if path.endswith(META_SUFFIX) else path + META_SUFFIX
        )
        if partner not in present:
            raise LakeSyncError(f"Bronze file without its pair, refusing to push: {path}")
    return paths


class HfHub:
    """`Hub` backed by the Hugging Face API. The token comes from `HF_TOKEN` unless given."""

    def __init__(self, token: str | None = None) -> None:
        from huggingface_hub import HfApi

        self._api = HfApi(token=token)

    def head(self, repo_id: str) -> str:
        sha = self._api.repo_info(repo_id, repo_type=REPO_TYPE).sha
        if not sha:
            raise LakeSyncError(f"{repo_id} has no commit to pull from")
        return sha

    def download(self, repo_id: str, revision: str, local_dir: Path, patterns: list[str]) -> None:
        self._api.snapshot_download(
            repo_id,
            repo_type=REPO_TYPE,
            revision=revision,
            local_dir=local_dir,
            allow_patterns=patterns,
        )

    def existing(self, repo_id: str, revision: str, paths: list[str]) -> set[str]:
        found: set[str] = set()
        for i in range(0, len(paths), _PATHS_PER_REQUEST):
            batch = paths[i : i + _PATHS_PER_REQUEST]
            entries = self._api.get_paths_info(
                repo_id, batch, repo_type=REPO_TYPE, revision=revision
            )
            found |= {entry.path for entry in entries}
        return found

    def commit(self, repo_id: str, parent: str, files: Mapping[str, Path], message: str) -> str:
        from huggingface_hub import CommitOperationAdd
        from huggingface_hub.errors import HfHubHTTPError

        operations = [
            CommitOperationAdd(path_in_repo=path, path_or_fileobj=str(local))
            for path, local in sorted(files.items())
        ]
        try:
            info = self._api.create_commit(
                repo_id,
                operations,
                commit_message=message,
                repo_type=REPO_TYPE,
                parent_commit=parent,
            )
        except HfHubHTTPError as error:
            response = getattr(error, "response", None)
            if getattr(response, "status_code", None) in _CONFLICT_STATUS:
                raise LakeConflictError(
                    f"{repo_id} changed after commit {parent[:12]} was pulled; rerun the pipeline"
                ) from None
            raise
        return info.oid

    def whoami(self) -> dict[str, Any]:
        return self._api.whoami()


def write_access(whoami: Mapping[str, Any], repo_id: str) -> bool | None:
    """Whether the token behind `whoami` may write to the dataset; None when it cannot be told."""
    token = (whoami.get("auth") or {}).get("accessToken") or {}
    role = token.get("role")
    if role == "write":
        return True
    if role == "read":
        return False
    if role != "fineGrained":
        return None
    owner = repo_id.split("/", 1)[0].lower()
    for grant in (token.get("fineGrained") or {}).get("scoped") or []:
        entity = grant.get("entity") or {}
        kind, name = entity.get("type"), str(entity.get("name", "")).lower()
        covers = (kind == REPO_TYPE and name == repo_id.lower()) or (
            kind in {"user", "org"} and name == owner
        )
        if covers and "repo.write" in (grant.get("permissions") or []):
            return True
    return False


def _repo_from_env(value: str | None) -> str:
    repo_id = value or os.environ.get("HF_LAKE_REPO", "")
    if repo_id.count("/") != 1:
        sys.exit("Set HF_LAKE_REPO (for example: username/machine-indonesia) or pass --repo.")
    return repo_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m i360_pipeline.lake.hf_sync")
    parser.add_argument("--repo", help="dataset id, defaults to $HF_LAKE_REPO")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check that the token can read and write the dataset")
    pull_cmd = commands.add_parser("pull", help="download Silver into an empty directory")
    pull_cmd.add_argument("root", type=Path)
    args = parser.parse_args(argv)

    repo_id = _repo_from_env(args.repo)
    hub = HfHub()
    if args.command == "check":
        identity = hub.whoami()
        user = identity.get("name", "?")
        head = hub.head(repo_id)
        can_write = write_access(identity, repo_id)
        verdict = {True: "yes", False: "NO", None: "unknown"}[can_write]
        print(
            f"user: {user}\ndataset: {repo_id}\nhead commit: {head[:12]}\nwrite access: {verdict}"
        )
        return 0 if can_write is not False else 1
    snapshot = pull(hub, repo_id, args.root)
    print(f"pulled {len(snapshot.silver)} Silver files at {snapshot.revision[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
