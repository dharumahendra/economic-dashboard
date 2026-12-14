"""Bitemporal lake: Bronze (raw, immutable) and Silver (versioned observations)."""

from i360_pipeline.lake.asof import as_of, latest
from i360_pipeline.lake.bronze import BronzeConflictError, bronze_ref, read_bronze, write_bronze
from i360_pipeline.lake.invariants import Violation, check_append_only, check_invariants
from i360_pipeline.lake.scd2 import MergeError, MergeResult, merge
from i360_pipeline.lake.schema import INCOMING_SCHEMA, SILVER_SCHEMA, empty_silver
from i360_pipeline.lake.silver import SilverWriteError, read_silver, write_silver

__all__ = [
    "INCOMING_SCHEMA",
    "SILVER_SCHEMA",
    "BronzeConflictError",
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
    "read_silver",
    "write_bronze",
    "write_silver",
]
