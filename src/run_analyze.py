from __future__ import annotations

import argparse
from pathlib import Path

from .analyzer import parse_jobs, render_report, render_roadmap
from .confidence import annotate_record, build_skill_signal_summary
from .config import PROCESSED_CSV_PATH, RAW_JOBS_PATH, REPORT_PATH
from .quality import build_analyze_quality
from .run_context import infer_batch_outputs
from .scoring import rank_jobs
from .schemas import RawJobRecord
from .storage import read_jsonl, write_csv, write_json, write_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze collected BOSS jobs and write CSV/report.")
    parser.add_argument("--input", default=str(RAW_JOBS_PATH), help="input JSONL path")
    parser.add_argument("--csv-output", default=str(PROCESSED_CSV_PATH), help="output CSV path")
    parser.add_argument("--report-output", default=str(REPORT_PATH), help="output Markdown report path")
    parser.add_argument(
        "--roadmap-output",
        default="reports/aiagent_beijing_learning_roadmap.md",
        help="output Markdown roadmap path",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    input_path = Path(args.input)
    inferred_outputs = infer_batch_outputs(input_path)
    csv_output = Path(args.csv_output)
    report_output = Path(args.report_output)
    roadmap_output = Path(args.roadmap_output)
    default_csv_output = Path(build_parser().get_default("csv_output"))
    default_report_output = Path(build_parser().get_default("report_output"))
    default_roadmap_output = Path(build_parser().get_default("roadmap_output"))

    if inferred_outputs is not None:
        if csv_output == default_csv_output:
            csv_output = inferred_outputs["csv_output"]
        if report_output == default_report_output:
            report_output = inferred_outputs["report_output"]
        if roadmap_output == default_roadmap_output:
            roadmap_output = inferred_outputs["roadmap_output"]

    raw_records = [RawJobRecord.from_dict(item) for item in read_jsonl(input_path)]
    parsed_records = parse_jobs(raw_records)
    ranked_jobs = rank_jobs(parsed_records)
    score_map = {item["record"].job_id: item for item in ranked_jobs}
    confidence_map = {record.job_id: annotate_record(record) for record in parsed_records}
    rows = [
        {
            **record.to_dict(),
            "matched_keywords": " | ".join(record.matched_keywords),
            "skill_terms": " | ".join(record.skill_terms),
            "categories": " | ".join(record.categories),
            **score_map[record.job_id]["score"],
            "score_explanation": " | ".join(score_map[record.job_id]["explanation"]),
            "title_score": confidence_map[record.job_id]["title_score"],
            "jd_signal_score": confidence_map[record.job_id]["jd_signal_score"],
            "confidence_engineering_score": confidence_map[record.job_id]["engineering_score"],
            "penalty_score": confidence_map[record.job_id]["penalty_score"],
            "confidence_total_score": confidence_map[record.job_id]["total_score"],
            "confidence_level": confidence_map[record.job_id]["confidence_level"],
            "confidence_reasons": " | ".join(confidence_map[record.job_id]["confidence_reasons"]),
        }
        for record in parsed_records
    ]
    skill_summary = build_skill_signal_summary(parsed_records)
    high_confidence_rows = [
        confidence_map[record.job_id]
        for record in parsed_records
        if confidence_map[record.job_id]["confidence_level"] == "high"
    ]
    write_csv(csv_output, rows)
    write_csv(csv_output.parent / "jobs_scored.csv", rows)
    write_jsonl(csv_output.parent / "high_confidence.jsonl", high_confidence_rows)
    write_json(csv_output.parent / "skill_signals.json", skill_summary)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(render_report(parsed_records, skill_summary), encoding="utf-8")
    roadmap_output.parent.mkdir(parents=True, exist_ok=True)
    roadmap_output.write_text(render_roadmap(parsed_records), encoding="utf-8")
    write_json(csv_output.parent / "quality.analyze.json", build_analyze_quality(rows))
    print(
        f"analyze finished: parsed={len(parsed_records)} csv={csv_output} "
        f"scored_csv={csv_output.parent / 'jobs_scored.csv'} "
        f"high_confidence={csv_output.parent / 'high_confidence.jsonl'} "
        f"skill_signals={csv_output.parent / 'skill_signals.json'} "
        f"report={report_output} roadmap={roadmap_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
