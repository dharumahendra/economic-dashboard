"""Bronze layer: raw source responses stored exactly as received (PLAN §6.2; TEORI.md DE-1, DE-6).

Each response is stored at `bronze/{source}/{yyyy}/{mm}/{dd}/{run_id}-{sha256[:8]}.{ext}`.
Within one run and day, the same content gets the same name (stored once) and different content
gets a different name, so rerunning the pipeline on the same day never collides. A fetch on
another day is a new file even if the content is unchanged. Bronze is immutable.

Next to each file, `<file>.meta.json` records the exact UTC time the content was first fetched.
That time becomes `known_from` in Silver, so Silver can be rebuilt from Bronze exactly.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from i360_pipeline.lake.schema import SAFE_SEGMENT, require_utc

HASH_CHARS = 8
META_SUFFIX = ".meta.json"
_EXTENSION = re.compile(r"^[a-z0-9]+$")


class BronzeConflictError(FileExistsError):
    """A Bronze file already exists with different content (a hash prefix collision)."""


@dataclass(frozen=True)
class BronzeFile:
    ref: str  # lake-relative path, stored in Silver as `raw_ref`
    fetched_at: datetime  # first time this exact content was fetched (UTC)
    sha256: str


def bronze_ref(source: str, payload: bytes, *, fetched_at: datetime, run_id: str, ext: str) -> str:
    """Lake-relative path for a response, using the UTC date of `fetched_at`."""
    require_utc(fetched_at, "fetched_at")
    for name, value in (("source", source), ("run_id", run_id)):
        if not SAFE_SEGMENT.fullmatch(value):
            raise ValueError(f"unsafe {name} for a path segment: {value!r}")
    if not _EXTENSION.fullmatch(ext):
        raise ValueError(f"unsafe file extension: {ext!r}")
    day = fetched_at.astimezone(UTC)
    name = f"{run_id}-{hashlib.sha256(payload).hexdigest()[:HASH_CHARS]}.{ext}"
    return PurePosixPath("bronze", source, f"{day:%Y}", f"{day:%m}", f"{day:%d}", name).as_posix()


def write_bronze(
    root: Path, source: str, payload: bytes, *, fetched_at: datetime, run_id: str, ext: str
) -> BronzeFile:
    """Store one raw response. Storing the same content again returns the first record unchanged."""
    ref = bronze_ref(source, payload, fetched_at=fetched_at, run_id=run_id, ext=ext)
    path = root / ref
    meta_path = path.with_name(path.name + META_SUFFIX)

    if path.exists():
        if path.read_bytes() != payload:
            raise BronzeConflictError(f"{ref} already exists with different content")
        if meta_path.exists():
            return read_bronze_meta(root, ref)
        # The payload was saved but the metadata was not (interrupted run): record it now.
    else:
        _atomic_write(path, payload)

    record = BronzeFile(ref, fetched_at.astimezone(UTC), hashlib.sha256(payload).hexdigest())
    meta = {
        "fetched_at": record.fetched_at.isoformat(),
        "sha256": record.sha256,
        "size": len(payload),
    }
    _atomic_write(meta_path, json.dumps(meta, indent=2).encode("utf-8"))
    return record


def read_bronze(root: Path, raw_ref: str) -> bytes:
    """Read a stored response by its `raw_ref` (lineage from Silver back to the source, NFR-09)."""
    return _resolve(root, raw_ref).read_bytes()


def read_bronze_meta(root: Path, raw_ref: str) -> BronzeFile:
    path = _resolve(root, raw_ref)
    meta = json.loads(path.with_name(path.name + META_SUFFIX).read_text(encoding="utf-8"))
    return BronzeFile(raw_ref, datetime.fromisoformat(meta["fetched_at"]), meta["sha256"])


def _resolve(root: Path, raw_ref: str) -> Path:
    ref = PurePosixPath(raw_ref)
    if ref.is_absolute() or ".." in ref.parts or not ref.parts or ref.parts[0] != "bronze":
        raise ValueError(f"not a Bronze reference: {raw_ref!r}")
    return root / ref


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
