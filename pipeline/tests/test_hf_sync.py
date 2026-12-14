"""Lake sync with the Hugging Face dataset, against an in-memory hub (DB-2, DE-2)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from fnmatch import fnmatch
from pathlib import Path

import httpx2
import pytest
from huggingface_hub.errors import HfHubHTTPError

from i360_pipeline.lake import SilverWriteError, merge, read_silver, write_bronze, write_silver
from i360_pipeline.lake.hf_sync import (
    HfHub,
    LakeConflictError,
    LakeSyncError,
    pull,
    push,
    write_access,
)
from lake_factories import T0, incoming, row, silver, version

REPO = "someone/machine-indonesia"
PAYLOAD = b'{"indonesia": {"2024": 2.3}}'


class FakeHub:
    """A dataset repo kept in memory: a list of commits, each a full {path: bytes} tree."""

    def __init__(self, files: Mapping[str, bytes] | None = None) -> None:
        self.trees = [{".gitattributes": b"*.parquet filter=lfs\n", **(files or {})}]
        self.messages: list[str] = []

    @staticmethod
    def sha(index: int) -> str:
        return f"{index:040x}"

    @property
    def tree(self) -> dict[str, bytes]:
        return self.trees[-1]

    def head(self, repo_id: str) -> str:
        assert repo_id == REPO
        return self.sha(len(self.trees) - 1)

    def download(self, repo_id: str, revision: str, local_dir: Path, patterns: list[str]) -> None:
        for path, data in self.trees[int(revision, 16)].items():
            if any(fnmatch(path, pattern) for pattern in patterns):
                (local_dir / path).parent.mkdir(parents=True, exist_ok=True)
                (local_dir / path).write_bytes(data)

    def existing(self, repo_id: str, revision: str, paths: list[str]) -> set[str]:
        return set(paths) & set(self.trees[int(revision, 16)])

    def commit(self, repo_id: str, parent: str, files: Mapping[str, Path], message: str) -> str:
        if parent != self.head(repo_id):
            raise LakeConflictError("parent moved")
        self.trees.append({**self.tree, **{p: f.read_bytes() for p, f in files.items()}})
        self.messages.append(message)
        return self.head(repo_id)


def run_pipeline(hub: FakeHub, root: Path, value: float, *, run_id: str = "2026-01-01") -> str:
    """One daily run: pull, store the raw response, merge it, write Silver, push."""
    snapshot = pull(hub, REPO, root)
    raw = write_bronze(root, "worldbank", PAYLOAD, fetched_at=T0, run_id=run_id, ext="json")
    result = merge(
        read_silver(root),
        incoming(row(value, raw_ref=raw.ref)),
        known_at=raw.fetched_at,
        run_id=run_id,
    )
    write_silver(root, result.table)
    return push(hub, snapshot, root, message=f"run {run_id}")


def test_one_run_lands_as_one_commit(tmp_path):
    hub = FakeHub()
    head = run_pipeline(hub, tmp_path / "run1", 2.3)

    assert head == hub.head(REPO) == FakeHub.sha(1)
    assert hub.messages == ["run 2026-01-01"]
    new = sorted(set(hub.tree) - {".gitattributes"})
    assert [p.split("/")[0] for p in new] == ["bronze", "bronze", "silver"]
    assert new[1] == new[0] + ".meta.json"


def test_rerun_with_the_same_data_makes_no_commit(tmp_path):
    hub = FakeHub()
    first = run_pipeline(hub, tmp_path / "run1", 2.3)
    again = run_pipeline(hub, tmp_path / "run2", 2.3)

    assert again == first
    assert len(hub.trees) == 2  # the initial commit and the first run, nothing more


def test_revision_from_a_later_run_is_a_new_commit(tmp_path):
    hub = FakeHub()
    run_pipeline(hub, tmp_path / "run1", 2.3)
    snapshot = pull(hub, REPO, tmp_path / "run2")
    later = T0 + timedelta(days=1)
    raw = write_bronze(
        tmp_path / "run2", "worldbank", b"{}", fetched_at=later, run_id="d2", ext="json"
    )
    result = merge(
        read_silver(tmp_path / "run2"),
        incoming(row(2.4, raw_ref=raw.ref)),
        known_at=later,
        run_id="d2",
    )
    write_silver(tmp_path / "run2", result.table)
    head = push(hub, snapshot, tmp_path / "run2", message="run d2")

    assert head == FakeHub.sha(2)
    pulled = read_silver(tmp_path / "run2")
    assert pulled["value"].to_list() == [2.3, 2.4]


def test_pull_takes_silver_only_at_the_head_commit(tmp_path):
    hub = FakeHub({"bronze/x/a.json": b"raw", "silver/observations/source=x/data.parquet": b"p"})
    snapshot = pull(hub, REPO, tmp_path)

    assert snapshot.revision == hub.head(REPO)
    assert list(snapshot.silver) == ["silver/observations/source=x/data.parquet"]
    assert not (tmp_path / "bronze").exists()


def test_pull_refuses_a_directory_that_already_has_silver(tmp_path):
    (tmp_path / "silver").mkdir()
    (tmp_path / "silver" / "stale.parquet").write_bytes(b"old")
    with pytest.raises(LakeSyncError, match="fresh directory"):
        pull(FakeHub(), REPO, tmp_path)


def test_concurrent_run_fails_instead_of_overwriting(tmp_path):
    hub = FakeHub()
    a = pull(hub, REPO, tmp_path / "a")
    b = pull(hub, REPO, tmp_path / "b")
    write_silver(tmp_path / "a", silver(version(1.0, T0)))
    write_silver(tmp_path / "b", silver(version(9.0, T0)))

    push(hub, a, tmp_path / "a", message="a")
    with pytest.raises(LakeConflictError):
        push(hub, b, tmp_path / "b", message="b")
    assert hub.messages == ["a"]


def test_stored_bronze_is_never_overwritten(tmp_path):
    ref = "bronze/worldbank/2026/01/01/r1-00000000.json"
    hub = FakeHub({ref: b"first", ref + ".meta.json": b"{}"})
    snapshot = pull(hub, REPO, tmp_path)
    for path, data in ((ref, b"second"), (ref + ".meta.json", b"{}")):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(data)

    assert push(hub, snapshot, tmp_path, message="m") == snapshot.revision
    assert hub.tree[ref] == b"first"


def test_bronze_file_without_its_metadata_is_refused(tmp_path):
    hub = FakeHub()
    snapshot = pull(hub, REPO, tmp_path)
    lonely = tmp_path / "bronze" / "worldbank" / "r1-00000000.json"
    lonely.parent.mkdir(parents=True)
    lonely.write_bytes(b"{}")
    with pytest.raises(LakeSyncError, match="without its pair"):
        push(hub, snapshot, tmp_path, message="m")


def test_silver_file_removed_locally_is_refused(tmp_path):
    hub = FakeHub()
    run_pipeline(hub, tmp_path / "run1", 2.3)
    snapshot = pull(hub, REPO, tmp_path / "run2")
    for path in snapshot.silver:
        (tmp_path / "run2" / path).unlink()
    with pytest.raises(LakeSyncError, match="disappeared"):
        push(hub, snapshot, tmp_path / "run2", message="m")


def test_silver_that_breaks_the_invariants_is_not_pushed(tmp_path):
    hub = FakeHub()
    snapshot = pull(hub, REPO, tmp_path)
    broken = silver(version(1.0, T0), version(2.0, T0 + timedelta(days=1)))  # two open versions
    target = tmp_path / "silver" / "observations" / "source=worldbank" / "data.parquet"
    target.parent.mkdir(parents=True)
    broken.write_parquet(target)  # bypasses write_silver's own check
    with pytest.raises(SilverWriteError):
        push(hub, snapshot, tmp_path, message="m")
    assert len(hub.trees) == 1


def test_unfinished_temporary_files_are_not_pushed(tmp_path):
    hub = FakeHub()
    snapshot = pull(hub, REPO, tmp_path)
    tmp = tmp_path / "silver" / "observations" / "source=x" / "data.parquet.tmp"
    tmp.parent.mkdir(parents=True)
    tmp.write_bytes(b"half")
    assert push(hub, snapshot, tmp_path, message="m") == snapshot.revision


# --- Hugging Face adapter ------------------------------------------------------------------------


class RejectingApi:
    def __init__(self, status: int) -> None:
        self.status = status

    def create_commit(self, *args, **kwargs):
        response = httpx2.Response(self.status, request=httpx2.Request("POST", "https://hub.test"))
        raise HfHubHTTPError("rejected", response=response)


@pytest.mark.parametrize("status", [409, 412])
def test_moved_parent_becomes_a_conflict(tmp_path, status):
    hub = HfHub(token="hf_dummy")
    hub._api = RejectingApi(status)
    (tmp_path / "f").write_bytes(b"x")
    with pytest.raises(LakeConflictError, match="rerun"):
        hub.commit(REPO, "0" * 40, {"silver/f": tmp_path / "f"}, "m")


def test_other_hub_errors_are_not_hidden(tmp_path):
    hub = HfHub(token="hf_dummy")
    hub._api = RejectingApi(500)
    (tmp_path / "f").write_bytes(b"x")
    with pytest.raises(HfHubHTTPError):
        hub.commit(REPO, "0" * 40, {"silver/f": tmp_path / "f"}, "m")


def grant(kind: str, name: str, *permissions: str) -> dict:
    return {"entity": {"type": kind, "name": name}, "permissions": list(permissions)}


def token(role: str, *scoped: dict) -> dict:
    return {"auth": {"accessToken": {"role": role, "fineGrained": {"scoped": list(scoped)}}}}


@pytest.mark.parametrize(
    ("whoami", "expected"),
    [
        (token("write"), True),
        (token("read"), False),
        (token("fineGrained", grant("dataset", REPO, "repo.content.read", "repo.write")), True),
        (token("fineGrained", grant("dataset", REPO.upper(), "repo.write")), True),
        (token("fineGrained", grant("dataset", REPO, "repo.content.read")), False),
        (token("fineGrained", grant("dataset", "someone/other", "repo.write")), False),
        (token("fineGrained", grant("model", REPO, "repo.write")), False),
        (token("fineGrained", grant("user", "someone", "repo.write")), True),
        (token("fineGrained", grant("user", "stranger", "repo.write")), False),
        ({"name": "someone"}, None),
    ],
)
def test_write_access_reads_the_token_grants(whoami, expected):
    assert write_access(whoami, REPO) is expected
