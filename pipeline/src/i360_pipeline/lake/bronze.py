"""Bronze layer: raw source responses stored exactly as received (PLAN §6.2; TEORI.md DE-1, DE-6).

Bronze is immutable. A file is written once; writing the same bytes again is a no-op, writing
different bytes to the same path is an error.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from i360_pipeline.lake.schema import SAFE_SEGMENT, require_utc

_EXTENSION = re.compile(r"^[a-z0-9]+$")


class BronzeConflictError(FileExistsError):
    """A Bronze file already exists with different content."""


def bronze_ref(source: str, *, fetched_at: datetime, run_id: str, ext: str) -> str:
    """Lake-relative path `bronze/{source}/{yyyy}/{mm}/{dd}/{run_id}.{ext}` (UTC date)."""
    require_utc(fetched_at, "fetched_at")
    for name, value in (("source", source), ("run_id", run_id)):
        if not SAFE_SEGMENT.fullmatch(value):
            raise ValueError(f"unsafe {name} for a path segment: {value!r}")
    if not _EXTENSION.fullmatch(ext):
        raise ValueError(f"unsafe file extension: {ext!r}")
    day = fetched_at.astimezone(UTC)
    path = PurePosixPath("bronze", source, f"{day:%Y}", f"{day:%m}", f"{day:%d}", f"{run_id}.{ext}")
    return path.as_posix()


def write_bronze(
    root: Path, source: str, payload: bytes, *, fetched_at: datetime, run_id: str, ext: str
) -> str:
    """Store one raw response and return its `raw_ref` (the lake-relative path)."""
    ref = bronze_ref(source, fetched_at=fetched_at, run_id=run_id, ext=ext)
    path = root / ref
    if path.exists():
        if path.read_bytes() == payload:
            return ref
        raise BronzeConflictError(f"{ref} already exists with different content")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)
    return ref


def read_bronze(root: Path, raw_ref: str) -> bytes:
    """Read a stored response by its `raw_ref` (lineage from Silver back to the source, NFR-09)."""
    ref = PurePosixPath(raw_ref)
    if ref.is_absolute() or ".." in ref.parts or not ref.parts or ref.parts[0] != "bronze":
        raise ValueError(f"not a Bronze reference: {raw_ref!r}")
    return (root / ref).read_bytes()
