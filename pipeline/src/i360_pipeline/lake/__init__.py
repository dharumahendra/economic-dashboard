"""Bitemporal lake: Bronze (raw, immutable) and Silver (versioned observations)."""

from i360_pipeline.lake.asof import as_of, latest
from i360_pipeline.lake.bronze import (
    BronzeConflictError,
    BronzeFile,
    bronze_ref,
    read_bronze,
    read_bronze_meta,
    write_bronze,
)
from i360_pipeline.lake.invariants import Violation, check_append_only, check_invariants
from i360_pipeline.lake.scd2 import MergeError, MergeResult, merge
from i360_pipeline.lake.schema import INCOMING_SCHEMA, SILVER_SCHEMA, empty_silver
from i360_pipeline.lake.silver import (
    SilverWriteError,
    read_silver,
    read_silver_year,
    scan_silver_years,
    silver_years,
    write_silver,
    write_silver_year,
)

__all__ = [
    "INCOMING_SCHEMA",
    "SILVER_SCHEMA",
    "BronzeConflictError",
    "BronzeFile",
    "MergeError",
    "MergeResult",
    "SilverWriteError",
    "Violation",
    "as_of",
    "bronze_ref",
    "check_append_only",
    "check_invariants",
    "empty_silver",
    "latest",
    "merge",
    "read_bronze",
    "read_bronze_meta",
    "read_silver",
    "read_silver_year",
    "scan_silver_years",
    "silver_years",
    "write_bronze",
    "write_silver",
    "write_silver_year",
]
