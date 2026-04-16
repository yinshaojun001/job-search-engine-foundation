from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .storage import write_json


@dataclass(slots=True)
class RunContext:
    run_date: str
    batch_id: str
    raw_dir: Path
    processed_dir: Path
    report_dir: Path
    jobs_path: Path
    errors_path: Path
    manifest_path: Path
    quality_path: Path


def build_batch_id(now: datetime | None = None) -> str:
    current = now or datetime.now()
    return f"batch-{current.strftime('%Y%m%d-%H%M%S')}"


def prepare_run_context(
    raw_root: Path,
    processed_root: Path,
    reports_root: Path,
    now: datetime | None = None,
) -> RunContext:
    current = now or datetime.now()
    run_date = current.strftime("%Y-%m-%d")
    batch_id = build_batch_id(current)

    raw_dir = raw_root / run_date / batch_id
    processed_dir = processed_root / run_date / batch_id
    report_dir = reports_root / "daily" / run_date

    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    return RunContext(
        run_date=run_date,
        batch_id=batch_id,
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        report_dir=report_dir,
        jobs_path=raw_dir / "jobs.jsonl",
        errors_path=raw_dir / "errors.jsonl",
        manifest_path=raw_dir / "manifest.json",
        quality_path=raw_dir / "quality.json",
    )


def write_manifest(context: RunContext, payload: dict) -> None:
    write_json(context.manifest_path, payload)


def infer_batch_outputs(input_path: Path) -> dict[str, Path] | None:
    parts = input_path.parts
    if len(parts) < 5:
        return None
    if parts[-1] != "jobs.jsonl":
        return None
    if parts[0:2] != ("data", "raw"):
        return None

    run_date = parts[-3]
    batch_id = parts[-2]

    return {
        "csv_output": Path("data") / "processed" / run_date / batch_id / "jobs.csv",
        "report_output": Path("reports") / "daily" / run_date / f"{batch_id}-summary.md",
        "roadmap_output": Path("reports") / "daily" / run_date / f"{batch_id}-roadmap.md",
    }
