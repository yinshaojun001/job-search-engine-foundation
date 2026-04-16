from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .storage import read_jsonl, write_json, write_jsonl


def merge_aggregate_rows(existing_rows: list[dict], incoming_rows: list[dict]) -> list[dict]:
    merged = {item.get("job_id"): item for item in existing_rows if item.get("job_id")}
    for item in incoming_rows:
        job_id = item.get("job_id")
        if not job_id:
            continue
        merged[job_id] = item
    return [merged[job_id] for job_id in sorted(merged)]


def build_review_summary(reviews: list[dict]) -> dict:
    accept = sum(1 for item in reviews if item.get("decision") == "y")
    reject = sum(1 for item in reviews if item.get("decision") == "n")
    unsure = sum(1 for item in reviews if item.get("decision") == "u")
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_reviews": len(reviews),
        "accept": accept,
        "reject": reject,
        "unsure": unsure,
    }


def render_skill_signal_report(*, batch_id: str, run_date: str, skill_summary: dict, review_summary: dict) -> str:
    lines = [
        "# 每日技能信号报告",
        "",
        f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
        f"- run_date：{run_date}",
        f"- batch_id：{batch_id}",
        "",
        "## 运行与质量摘要",
        "",
        f"- 样本总数：{skill_summary.get('job_count', 0)}",
        f"- 高置信样本数：{skill_summary.get('high_confidence_count', 0)}",
        "- 置信度分布："
        f" high={skill_summary.get('confidence_distribution', {}).get('high', 0)} /"
        f" medium={skill_summary.get('confidence_distribution', {}).get('medium', 0)} /"
        f" low={skill_summary.get('confidence_distribution', {}).get('low', 0)}",
        f"- review 总数：{review_summary.get('total_reviews', 0)}",
        f"- review accept/reject/unsure："
        f" {review_summary.get('accept', 0)}/{review_summary.get('reject', 0)}/{review_summary.get('unsure', 0)}",
        "",
        "## 技能与样本摘要",
        "",
        "### 高置信技能 Top 10",
        "",
    ]

    top_skills = skill_summary.get("high_confidence_top_skills", [])
    if top_skills:
        for item in top_skills[:10]:
            lines.append(f"- {item['term']}: {item['count']}")
    else:
        lines.append("- 暂无高置信技能样本")

    lines.extend(["", "### 技能组合 Top 10", ""])
    top_pairs = skill_summary.get("top_skill_pairs", [])
    if top_pairs:
        for item in top_pairs[:10]:
            skills = item.get("skills", [])
            lines.append(f"- {' + '.join(skills)}: {item['count']}")
    else:
        lines.append("- 暂无稳定技能组合")

    return "\n".join(lines).rstrip() + "\n"


def update_aggregate_outputs(
    *,
    aggregate_dir: Path,
    processed_rows: list[dict],
    high_confidence_rows: list[dict],
    reviews: list[dict],
) -> dict[str, Path]:
    aggregate_dir.mkdir(parents=True, exist_ok=True)
    all_jobs_path = aggregate_dir / "all_jobs.jsonl"
    high_confidence_path = aggregate_dir / "high_confidence_jobs.jsonl"
    review_summary_path = aggregate_dir / "review_summary.json"

    merged_all_jobs = merge_aggregate_rows(read_jsonl(all_jobs_path), processed_rows)
    merged_high_confidence = merge_aggregate_rows(read_jsonl(high_confidence_path), high_confidence_rows)

    write_jsonl(all_jobs_path, merged_all_jobs)
    write_jsonl(high_confidence_path, merged_high_confidence)
    write_json(review_summary_path, build_review_summary(reviews))

    return {
        "all_jobs_path": all_jobs_path,
        "high_confidence_path": high_confidence_path,
        "review_summary_path": review_summary_path,
    }


def load_skill_summary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
