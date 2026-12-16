"""Append-only Silver tables that are not observations (news headlines, press releases)."""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl


def read_table(path: Path, schema: pl.Schema) -> pl.DataFrame:
    if not path.exists():
        return pl.DataFrame(schema=schema)
    return pl.read_parquet(path).cast(dict(schema))


def write_table(path: Path, schema: pl.Schema, table: pl.DataFrame, what: str) -> bool:
    """Store the table if it grew. Refuses to drop or change a stored row."""
    old = read_table(path, schema)
    lost = old.join(table, on=schema.names(), how="anti", nulls_equal=True)
    if lost.height:
        raise ValueError(f"refusing to write {what}: {lost.height} stored rows would change")
    if old.height == table.height:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    table.write_parquet(tmp, statistics=True)
    os.replace(tmp, path)
    return True
