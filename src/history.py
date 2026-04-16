from __future__ import annotations

from collections import Counter
from pathlib import Path

from .normalizers import parse_salary_text
from .schemas import RawJobRecord
from .storage import read_jsonl


def load_batch_jobs(path: Path) -> list[RawJobRecord]:
    return [RawJobRecord.from_dict(item) for item in read_jsonl(path)]


def diff_jobs(previous: list[RawJobRecord], current: list[RawJobRecord]) -> dict:
    previous_by_id = {item.job_id: item for item in previous}
    current_by_id = {item.job_id: item for item in current}

    new_job_ids = sorted(current_by_id.keys() - previous_by_id.keys())
    removed_job_ids = sorted(previous_by_id.keys() - current_by_id.keys())
    recurring_job_ids = sorted(current_by_id.keys() & previous_by_id.keys())

    new_jobs = [current_by_id[job_id] for job_id in new_job_ids]
    removed_jobs = [previous_by_id[job_id] for job_id in removed_job_ids]
    recurring_jobs = [current_by_id[job_id] for job_id in recurring_job_ids]

    return {
        "previous_count": len(previous),
        "current_count": len(current),
        "new_jobs": new_jobs,
        "removed_jobs": removed_jobs,
        "recurring_jobs": recurring_jobs,
        "recurring_companies": dict(Counter(item.company_name for item in recurring_jobs if item.company_name)),
        "current_keyword_counts": dict(Counter(item.keyword for item in current if item.keyword)),
        "previous_keyword_counts": dict(Counter(item.keyword for item in previous if item.keyword)),
    }


def render_diff_report(diff: dict) -> str:
    lines = [
        "# 岗位批次变化报告",
        "",
        f"- 上一批岗位数：{diff['previous_count']}",
        f"- 当前批岗位数：{diff['current_count']}",
        f"- 新增岗位数：{len(diff['new_jobs'])}",
        f"- 下线岗位数：{len(diff['removed_jobs'])}",
        f"- 连续出现岗位数：{len(diff['recurring_jobs'])}",
        "",
        "## 今日新增了哪些岗位？",
        "",
    ]

    if diff["new_jobs"]:
        for item in diff["new_jobs"]:
            lines.append(f"- {item.job_title} / {item.company_name} / {item.salary_text} / {item.keyword}")
    else:
        lines.append("- 无新增岗位")

    lines.extend(["", "## 哪些公司连续出现？", ""])
    if diff["recurring_companies"]:
        for company, count in sorted(diff["recurring_companies"].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- {company}: {count}")
    else:
        lines.append("- 无连续出现的公司")

    lines.extend(["", "## 哪些关键词本批次产出更高？", ""])
    previous_counts = diff["previous_keyword_counts"]
    current_counts = diff["current_keyword_counts"]
    keyword_deltas = []
    for keyword in sorted(set(previous_counts) | set(current_counts)):
        delta = current_counts.get(keyword, 0) - previous_counts.get(keyword, 0)
        if delta > 0:
            keyword_deltas.append((keyword, current_counts.get(keyword, 0), delta))
    if keyword_deltas:
        for keyword, count, delta in sorted(keyword_deltas, key=lambda item: (-item[2], -item[1], item[0])):
            lines.append(f"- {keyword}: 当前 {count}，较上一批 +{delta}")
    else:
        lines.append("- 没有关键词出现明显增长")

    lines.extend(["", "## 哪些高薪岗位是新增？", ""])
    high_salary_jobs = []
    for item in diff["new_jobs"]:
        salary = parse_salary_text(item.salary_text)
        if salary["salary_max_k"] is not None and salary["salary_max_k"] >= 40:
            high_salary_jobs.append(item)
    if high_salary_jobs:
        for item in high_salary_jobs:
            lines.append(f"- {item.job_title} / {item.company_name} / {item.salary_text}")
    else:
        lines.append("- 无高薪新增岗位")

    lines.extend(["", "## 本批下线了哪些岗位？", ""])
    if diff["removed_jobs"]:
        for item in diff["removed_jobs"]:
            lines.append(f"- {item.job_title} / {item.company_name} / {item.salary_text} / {item.keyword}")
    else:
        lines.append("- 无下线岗位")

    return "\n".join(lines).rstrip() + "\n"
