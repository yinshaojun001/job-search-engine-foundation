from __future__ import annotations

import argparse
from pathlib import Path

from .review_store import read_daily_queue, read_reviews
from .storage import read_csv, write_json
from .suggest import build_rule_suggestions, render_review_summary, summarize_misclassifications


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate advisory rule suggestions from daily review results.")
    parser.add_argument("--queue", required=True, help="queue JSONL path")
    parser.add_argument("--reviews", required=True, help="reviews JSONL path")
    parser.add_argument("--processed", required=True, help="processed jobs CSV path")
    parser.add_argument("--output", required=True, help="suggestions JSON output path")
    parser.add_argument("--report-output", required=True, help="review summary Markdown output path")
    parser.add_argument("--batch-id", required=True, help="batch id for the review summary")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    queue_items = read_daily_queue(Path(args.queue))
    reviews = read_reviews(Path(args.reviews))
    processed_rows = read_csv(Path(args.processed))

    suggestions = build_rule_suggestions(reviews, queue_items, processed_rows)
    misclassification_summary = summarize_misclassifications(reviews, queue_items, processed_rows)
    payload = {
        **suggestions,
        "misclassification_summary": misclassification_summary,
    }
    write_json(Path(args.output), payload)

    report = render_review_summary(reviews, queue_items, processed_rows, batch_id=args.batch_id)
    report_output = Path(args.report_output)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(report, encoding="utf-8")

    print(
        "suggest finished: "
        f"reviews={len(reviews)} direct_rule_changes={len(payload['direct_rule_changes'])} "
        f"output={args.output} report={args.report_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
