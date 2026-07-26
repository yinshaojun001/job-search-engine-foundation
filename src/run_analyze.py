from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import re

from .analyzer import parse_jobs, render_report, render_roadmap
from .bi_analyzer import run_bi_analysis
from .bi_report import render_bi_html
from .market_report import render_market_html
from .product_map import build_company_profiles, enrich_with_llm, render_product_map_html
from .market_insight import generate_section_insights, render_insight_html
from .job_structure import render_job_structure_html
from .config import DATA_RAW_DIR, PROCESSED_CSV_PATH, RAW_JOBS_PATH, REPORT_PATH
from .external_research import load_or_run_external_research
from .quality import build_analyze_quality
from .run_context import infer_batch_outputs
from .schemas import RawJobRecord, build_content_dedupe_key
from .storage import read_jsonl, write_csv, write_json
from .llm_extractor import extract_external_insights, extract_micro_labels, extract_macro_insights
from dotenv import load_dotenv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze collected BOSS jobs and write CSV/report.")
    parser.add_argument("--input", default=str(RAW_JOBS_PATH), help="input JSONL path")
    parser.add_argument("--csv-output", default=str(PROCESSED_CSV_PATH), help="output CSV path")
    parser.add_argument("--report-output", default=str(REPORT_PATH), help="output Markdown report path")
    parser.add_argument(
        "--roadmap-output",
        default="reports/aiagent_shanghai_learning_roadmap.md",
        help="output Markdown roadmap path",
    )
    parser.add_argument(
        "--bi-output",
        default="reports/bi_dashboard.html",
        help="output BI HTML dashboard path",
    )
    parser.add_argument(
        "--market-output",
        default="reports/ai_market_report.html",
        help="output AI market landscape HTML report path",
    )
    return parser


def _discover_raw_job_sources(raw_root: Path) -> list[Path]:
    paths: list[Path] = []
    for path in sorted(raw_root.rglob("jobs.jsonl")):
        if path.parent.name.startswith("batch-"):
            paths.append(path)
    legacy_path = raw_root / "jobs.jsonl"
    if legacy_path.exists():
        paths.append(legacy_path)
    return paths


def _dedupe_raw_payloads(payloads: list[dict]) -> list[dict]:
    seen_job_ids: set[str] = set()
    seen_content_keys: set[str] = set()
    deduped: list[dict] = []
    for item in payloads:
        job_id = (item.get("job_id") or "").strip()
        if job_id:
            if job_id in seen_job_ids:
                continue
            seen_job_ids.add(job_id)
        content_key = build_content_dedupe_key(
            job_title=item.get("job_title", ""),
            company_name=item.get("company_name", ""),
            salary_text=item.get("salary_text", ""),
            description_text=item.get("description_text", ""),
        )
        if content_key.strip("|"):
            if content_key in seen_content_keys:
                continue
            seen_content_keys.add(content_key)
        deduped.append(item)
    return deduped


def _load_raw_records(input_path: Path) -> list[RawJobRecord]:
    if input_path == RAW_JOBS_PATH:
        sources = _discover_raw_job_sources(DATA_RAW_DIR)
        payloads: list[dict] = []
        for path in sources:
            payloads.extend(read_jsonl(path))
        deduped_payloads = _dedupe_raw_payloads(payloads)
        print(f"merge analyze: sources={len(sources)} raw={len(payloads)} deduped={len(deduped_payloads)}")
        return [RawJobRecord.from_dict(item) for item in deduped_payloads]
    return [RawJobRecord.from_dict(item) for item in read_jsonl(input_path)]


def _infer_run_date(input_path: Path) -> str:
    pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    for part in input_path.parts:
        if pattern.match(part):
            return part
    return datetime.now().strftime("%Y-%m-%d")


def main() -> int:
    load_dotenv()
    args = build_parser().parse_args()
    input_path = Path(args.input)
    inferred_outputs = infer_batch_outputs(input_path)
    csv_output = Path(args.csv_output)
    report_output = Path(args.report_output)
    roadmap_output = Path(args.roadmap_output)
    bi_output = Path(args.bi_output)
    market_output = Path(args.market_output)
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

    raw_records = _load_raw_records(input_path)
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

    run_date = _infer_run_date(input_path)
    external_enabled = (os.getenv("BOSS_EXTERNAL_RESEARCH", "1") or "1") != "0"
    if external_enabled:
        queries, runs, output_dir = load_or_run_external_research(
            bi_analysis,
            run_date=run_date,
            base_dir=Path("data/research/last30days"),
            timeout_s=int(os.getenv("BOSS_EXTERNAL_RESEARCH_TIMEOUT_S", "180")),
        )
        bi_analysis.external_queries = queries
        if output_dir is None:
            bi_analysis.external_research_status = "missing_last30days"
        else:
            ok_cnt = sum(1 for r in runs if r.ok)
            fail_cnt = sum(1 for r in runs if not r.ok)
            bi_analysis.external_research_status = f"ok={ok_cnt} fail={fail_cnt} dir={output_dir}"

            external = extract_external_insights(
                raw_texts=[r.stdout for r in runs if r.ok],
                queries=queries,
            )
            if external:
                bi_analysis.external_market_doing = external.market_doing
                bi_analysis.external_talent_profile = external.talent_profile
                bi_analysis.external_engineering_takeaways = external.engineering_takeaways
                bi_analysis.external_top_signals = external.top_signals

    bi_output.write_text(render_bi_html(bi_analysis), encoding="utf-8")
    market_output.parent.mkdir(parents=True, exist_ok=True)
    market_output.write_text(render_market_html(bi_analysis), encoding="utf-8")

    # 产品图谱
    product_map_output = bi_output.parent / "ai_product_map.html"
    print("Building company profiles...")
    profiles = build_company_profiles(parsed_records)
    print(f"Enriching {min(80, len(profiles))} companies with LLM...")
    profiles = enrich_with_llm(profiles, top_n=80)
    product_map_output.write_text(render_product_map_html(profiles), encoding="utf-8")

    # 市场深度洞察
    insight_output = bi_output.parent / "ai_market_insight.html"
    print("Generating market insight with DeepSeek...")
    insight_output.write_text(render_insight_html(parsed_records, bi_analysis, raw_records), encoding="utf-8")

    # 岗位结构分析
    job_structure_output = bi_output.parent / "ai_job_career_map.html"
    print("Generating job structure report...")
    job_structure_output.write_text(render_job_structure_html(parsed_records), encoding="utf-8")

    print(
        f"analyze finished: parsed={len(parsed_records)} csv={csv_output} "
        f"report={report_output} roadmap={roadmap_output} bi={bi_output} "
        f"market={market_output} product_map={product_map_output} insight={insight_output} "
        f"job_structure={job_structure_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
