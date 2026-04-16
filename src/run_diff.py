from __future__ import annotations

import argparse
from pathlib import Path

from .history import diff_jobs, load_batch_jobs, render_diff_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compare two raw job batches and write a diff report.")
    parser.add_argument("--previous", required=True, help="previous raw jobs.jsonl path")
    parser.add_argument("--current", required=True, help="current raw jobs.jsonl path")
    parser.add_argument("--output", default="reports/diff.md", help="output Markdown report path")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    previous = load_batch_jobs(Path(args.previous))
    current = load_batch_jobs(Path(args.current))
    report = render_diff_report(diff_jobs(previous, current))
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"diff finished: previous={len(previous)} current={len(current)} output={output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
