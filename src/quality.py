from __future__ import annotations

from collections import Counter


def field_coverage(records: list[dict], field: str) -> float:
    if not records:
        return 0.0
    covered = sum(1 for record in records if record.get(field))
    return round(covered / len(records), 4)


def error_rate(*, saved_count: int, error_count: int) -> float:
    total = saved_count + error_count
    if total == 0:
        return 0.0
    return round(error_count / total, 4)


def keyword_stats(records: list[dict], errors: list[dict]) -> dict[str, dict[str, int]]:
    combined_keywords = {record.get("keyword", "") for record in records} | {error.get("keyword", "") for error in errors}
    stats = {keyword: {"saved": 0, "errors": 0} for keyword in combined_keywords if keyword}
    for record in records:
        keyword = record.get("keyword")
        if keyword:
            stats.setdefault(keyword, {"saved": 0, "errors": 0})
            stats[keyword]["saved"] += 1
    for error in errors:
        keyword = error.get("keyword")
        if keyword:
            stats.setdefault(keyword, {"saved": 0, "errors": 0})
            stats[keyword]["errors"] += 1
    return dict(sorted(stats.items()))


def build_collect_quality(records: list[dict], errors: list[dict]) -> dict:
    saved_count = len(records)
    error_count = len(errors)
    return {
        "saved_count": saved_count,
        "error_count": error_count,
        "error_rate": error_rate(saved_count=saved_count, error_count=error_count),
        "field_coverage": {
            "job_title": field_coverage(records, "job_title"),
            "company_name": field_coverage(records, "company_name"),
            "salary_text": field_coverage(records, "salary_text"),
            "experience_text": field_coverage(records, "experience_text"),
            "education_text": field_coverage(records, "education_text"),
            "description_text": field_coverage(records, "description_text"),
        },
        "error_stages": dict(Counter(error.get("stage", "") for error in errors if error.get("stage"))),
        "keyword_stats": keyword_stats(records, errors),
    }


def build_analyze_quality(parsed_rows: list[dict]) -> dict:
    return {
        "parsed_count": len(parsed_rows),
        "skill_coverage": field_coverage(parsed_rows, "skill_terms"),
        "category_coverage": field_coverage(parsed_rows, "categories"),
    }
