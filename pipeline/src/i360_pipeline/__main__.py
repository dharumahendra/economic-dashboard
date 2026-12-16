"""`python -m i360_pipeline run`: execute the Dagster assets once and report (used by daily.yml).

Exit code 0 when every source merged; 1 when a source was rejected or a step failed. The report
goes to stdout and, in GitHub Actions, to the job summary.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any

import dagster as dg

from i360_pipeline.assets import ASSETS, SilverOutcome
from i360_pipeline.steps import MergeSummary, NewsResult, PressResult


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m i360_pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run the pipeline once")
    run.add_argument("--lake", default="lake", help="working directory for the lake")
    run.add_argument("--local", action="store_true", help="do not pull from or push to HF")
    run.add_argument("--export", choices=["apply", "dry-run", "skip"], default="apply")
    run.add_argument("--backfill", action="store_true", help="one-time history import")
    args = parser.parse_args(argv)

    config = {
        "lake_dir": args.lake,
        "local": args.local,
        "export": args.export,
        "backfill": args.backfill,
    }
    result = dg.materialize(
        ASSETS,
        run_config={"ops": {"lake": {"config": config}}},
        resources={"io_manager": dg.mem_io_manager},
        instance=dg.DagsterInstance.ephemeral(),
        raise_on_error=False,
    )
    lines, ok = report(result)
    text = "\n".join(lines)
    print(text)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(text + "\n")
    return 0 if ok else 1


def report(result: Any) -> tuple[list[str], bool]:
    lines = ["## Pipeline run", ""]
    ok = bool(result.success)
    if not result.success:
        for event in result.all_events:
            if event.is_step_failure:
                error = event.step_failure_data.error
                error = error.cause or error  # Dagster wraps the exception of the step
                lines.append(f"- **failed** `{event.step_key}`: {error.message.strip()[:300]}")

    backfill: MergeSummary | None = _output(result, "backfill")
    if backfill is not None:
        lines += _merge_lines("Backfill", backfill)
        ok &= _clean(backfill)

    outcome: SilverOutcome | None = _output(result, "silver")
    if outcome is not None:
        lines += _merge_lines("Silver", outcome.summary)
        ok &= _clean(outcome.summary)
        lines += [f"- warning `{w.check}`: {w.detail}" for w in outcome.warnings]

    news: NewsResult | None = _output(result, "news")
    if news is not None:
        lines.append(f"- news: +{news.added} headlines")
        lines += [f"- warning `news`: {e}" for e in news.errors]

    press: PressResult | None = _output(result, "press_releases")
    if press is not None:
        lines.append(f"- press releases: +{press.added}, {press.missing} still missing")
        lines += [f"- warning `press`: {e}" for e in press.errors]

    commit = _output(result, "lake_commit")
    if commit:
        lines.append(f"- lake commit: `{commit[:12]}`")
    for line in _output(result, "neon_export") or []:
        lines.append(f"- neon {line}")
    return lines, ok


def _merge_lines(title: str, summary: MergeSummary) -> list[str]:
    lines = [
        f"- {title}: +{summary.inserted} new, ~{summary.revised} revised, "
        f"={summary.unchanged} unchanged"
    ]
    if summary.rejected:
        lines.append(f"- **rejected sources**: {', '.join(sorted(set(summary.rejected)))}")
    for source, findings in summary.findings.items():
        lines += [f"  - {source} {f.level} `{f.check}`: {f.detail}" for f in findings]
    return lines


def _clean(summary: MergeSummary) -> bool:
    """No source rejected and no error recorded (a failed fetch may leave other batches merged)."""
    errors = any(f.is_error for findings in summary.findings.values() for f in findings)
    return not summary.rejected and not errors


def _output(result: Any, name: str) -> Any:
    try:
        return result.output_for_node(name)
    except Exception:  # the step failed or was skipped
        return None


if __name__ == "__main__":
    sys.exit(main())
