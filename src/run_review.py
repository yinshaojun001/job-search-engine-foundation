from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from .review_queue import build_review_queue
from .review_store import append_review, read_daily_queue, write_daily_queue
from .storage import read_csv


VALID_DECISIONS = {"y", "n", "u"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Review daily job queue items in the terminal.")
    parser.add_argument("--queue", required=True, help="queue JSONL path, e.g. data/review/<date>/queue.jsonl")
    parser.add_argument(
        "--reviews",
        help="review JSONL output path, default is next to queue.jsonl as reviews.jsonl",
    )
    parser.add_argument("--processed", help="optional processed jobs CSV path for building queue.jsonl before review")
    parser.add_argument("--batch-id", help="batch id used when building queue from processed CSV")
    parser.add_argument("--limit", type=int, default=20, help="max unreviewed queue items to process")
    return parser


def review_queue_file(
    *,
    queue_path: Path,
    reviews_path: Path,
    input_fn=None,
    output_fn=None,
    limit: int = 20,
) -> int:
    input_fn = input_fn or input
    output_fn = output_fn or print
    queue_items = read_daily_queue(queue_path)
    processed = 0

    for item in queue_items:
        if processed >= limit:
            break
        if item.get("reviewed"):
            continue

        _render_item(item, output_fn)
        decision = _prompt_decision(input_fn)
        review_payload = {
            "review_time": datetime.now().isoformat(timespec="seconds"),
            "batch_id": item.get("batch_id", ""),
            "job_id": item.get("job_id", ""),
            "decision": decision,
            "reason_tags": [],
            "note": "",
            "queue_reason": item.get("queue_reason", ""),
            "candidate_signals": item.get("candidate_signals", []),
            "review_source": "cli",
        }
        append_review(reviews_path, review_payload)

        item["shown_to_user"] = True
        item["reviewed"] = True
        item["review_decision"] = decision
        processed += 1

    write_daily_queue(queue_path, queue_items)
    output_fn(f"review finished: processed={processed} queue={queue_path} reviews={reviews_path}")
    return processed


def main() -> int:
    args = build_parser().parse_args()
    queue_path = Path(args.queue)
    reviews_path = Path(args.reviews) if args.reviews else queue_path.with_name("reviews.jsonl")
    if args.processed and not queue_path.exists():
        if not args.batch_id:
            raise SystemExit("--batch-id is required when --processed is used to build a queue")
        processed_rows = read_csv(Path(args.processed))
        queue_items = build_review_queue(processed_rows, batch_id=args.batch_id)
        write_daily_queue(queue_path, queue_items)
    review_queue_file(queue_path=queue_path, reviews_path=reviews_path, limit=args.limit)
    return 0


def _render_item(item: dict, output_fn) -> None:
    output_fn("")
    output_fn(f"[{item.get('queue_reason', 'queue')}] {item.get('job_title', '')} / {item.get('company_name', '')}")
    output_fn(f"薪资: {item.get('salary_text', '')}")
    skills = item.get("skill_terms", [])
    output_fn(f"技能: {', '.join(skills)}")
    output_fn(f"候选信号: {', '.join(item.get('candidate_signals', []))}")
    output_fn(f"摘要: {item.get('requirement_text', '')}")


def _prompt_decision(input_fn) -> str:
    while True:
        answer = input_fn("决策 [y=要 / n=不要 / u=不确定]: ").strip().lower()
        if answer in VALID_DECISIONS:
            return answer


if __name__ == "__main__":
    raise SystemExit(main())
