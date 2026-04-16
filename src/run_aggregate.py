from __future__ import annotations

import argparse
from pathlib import Path

from .aggregate import load_skill_summary, render_skill_signal_report, update_aggregate_outputs
from .review_store import read_reviews
from .storage import read_csv, read_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Update aggregate job views and render the daily skill signal report.")
    parser.add_argument("--processed", required=True, help="processed jobs CSV path")
    parser.add_argument("--high-confidence", required=True, help="high confidence JSONL path")
    parser.add_argument("--skill-signals", required=True, help="skill_signals.json path")
    parser.add_argument("--reviews", required=True, help="reviews.jsonl path")
    parser.add_argument("--aggregate-dir", required=True, help="aggregate output directory")
    parser.add_argument("--report-output", required=True, help="daily skill signal markdown output path")
    parser.add_argument("--batch-id", required=True, help="batch id")
    parser.add_argument("--run-date", required=True, help="run date in YYYY-MM-DD format")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    processed_rows = _attach_batch_context(read_csv(Path(args.processed)), args.batch_id, args.run_date)
    high_confidence_rows = _attach_batch_context(read_jsonl(Path(args.high_confidence)), args.batch_id, args.run_date)
    reviews = read_reviews(Path(args.reviews))

    outputs = update_aggregate_outputs(
        aggregate_dir=Path(args.aggregate_dir),
        processed_rows=processed_rows,
        high_confidence_rows=high_confidence_rows,
        reviews=reviews,
    )

    skill_summary = load_skill_summary(Path(args.skill_signals))
    report = render_skill_signal_report(
        batch_id=args.batch_id,
        run_date=args.run_date,
        skill_summary=skill_summary,
        review_summary={
            "total_reviews": len(reviews),
            "accept": sum(1 for item in reviews if item.get("decision") == "y"),
            "reject": sum(1 for item in reviews if item.get("decision") == "n"),
            "unsure": sum(1 for item in reviews if item.get("decision") == "u"),
        },
    )
    report_output = Path(args.report_output)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(report, encoding="utf-8")

    print(
        "aggregate finished: "
        f"all_jobs={outputs['all_jobs_path']} "
        f"high_confidence={outputs['high_confidence_path']} "
        f"review_summary={outputs['review_summary_path']} "
        f"report={report_output}"
    )
    return 0


def _attach_batch_context(rows: list[dict], batch_id: str, run_date: str) -> list[dict]:
    enriched: list[dict] = []
    for row in rows:
        enriched.append(
            {
                **row,
                "batch_id": row.get("batch_id") or batch_id,
                "run_date": row.get("run_date") or run_date,
            }
        )
    return enriched


if __name__ == "__main__":
    raise SystemExit(main())
