from __future__ import annotations

import argparse
from pathlib import Path

from .analyzer import parse_jobs, render_report, render_roadmap
from .bi_analyzer import run_bi_analysis
from .bi_report import render_bi_html
from .config import PROCESSED_CSV_PATH, RAW_JOBS_PATH, REPORT_PATH
from .quality import build_analyze_quality
from .run_context import infer_batch_outputs
from .schemas import RawJobRecord
from .storage import read_jsonl, write_csv, write_json
from .llm_extractor import extract_micro_labels, extract_macro_insights
from dotenv import load_dotenv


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
    parser.add_argument(
        "--bi-output",
        default="reports/bi_dashboard.html",
        help="output BI HTML dashboard path",
    )
    return parser


def main() -> int:
    load_dotenv()
    args = build_parser().parse_args()
    input_path = Path(args.input)
    inferred_outputs = infer_batch_outputs(input_path)
    csv_output = Path(args.csv_output)
    report_output = Path(args.report_output)
    roadmap_output = Path(args.roadmap_output)
    bi_output = Path(args.bi_output)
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

    print("Extracting LLM micro labels...")
    for record in parsed_records:
        labels = extract_micro_labels(record)
        if labels:
            record.llm_labels = labels

    write_csv(
        csv_output,
        rows := [
            {
                **record.to_dict(),
                "matched_keywords": " | ".join(record.matched_keywords),
                "skill_terms": " | ".join(record.skill_terms),
                "categories": " | ".join(record.categories),
                "llm_labels": str(record.llm_labels) if record.llm_labels else "",
            }
            for record in parsed_records
        ],
    )
    report_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(render_report(parsed_records), encoding="utf-8")
    roadmap_output.parent.mkdir(parents=True, exist_ok=True)
    roadmap_output.write_text(render_roadmap(parsed_records), encoding="utf-8")
    write_json(csv_output.parent / "quality.analyze.json", build_analyze_quality(rows))
    bi_output.parent.mkdir(parents=True, exist_ok=True)
    bi_analysis = run_bi_analysis(parsed_records)

    print("Extracting LLM macro insights...")
    macro_insights = extract_macro_insights(parsed_records)
    if macro_insights:
        bi_analysis.macro_market_direction = macro_insights.market_direction
        bi_analysis.macro_product_suggestion = macro_insights.product_suggestion
        bi_analysis.macro_engineering_trends = getattr(macro_insights, "engineering_trends", "")
        bi_analysis.macro_engineering_suggestions = getattr(macro_insights, "engineering_suggestions", "")

    bi_output.write_text(render_bi_html(bi_analysis), encoding="utf-8")
    print(
        f"analyze finished: parsed={len(parsed_records)} csv={csv_output} "
        f"report={report_output} roadmap={roadmap_output} bi={bi_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
