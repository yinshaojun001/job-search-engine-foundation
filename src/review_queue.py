from __future__ import annotations

from typing import Iterable


HOT_SKILLS = {"AI Agent", "Agent", "LLM", "Workflow", "RAG", "MCP", "LangGraph", "Python", "Docker", "FastAPI"}


def build_review_queue(
    records: list[dict],
    *,
    batch_id: str,
    queue_size: int = 20,
    uncertain_quota: int = 12,
    hot_quota: int = 8,
) -> list[dict]:
    uncertain_candidates = sorted(
        [item for item in (_build_uncertain_candidate(record, batch_id) for record in records) if item is not None],
        key=lambda item: (-item["priority_score"], item["job_id"]),
    )

    selected: list[dict] = []
    selected_ids: set[str] = set()

    for item in uncertain_candidates:
        if len([entry for entry in selected if entry["queue_reason"] == "uncertain"]) >= uncertain_quota:
            break
        selected.append(item)
        selected_ids.add(item["job_id"])

    hot_candidates = sorted(
        [
            item
            for item in (
                _build_hot_candidate(record, batch_id) for record in records if record.get("job_id") not in selected_ids
            )
            if item is not None
        ],
        key=lambda item: (-item["priority_score"], item["job_id"]),
    )

    for item in hot_candidates:
        if len([entry for entry in selected if entry["queue_reason"] == "hot_new"]) >= hot_quota:
            break
        selected.append(item)
        selected_ids.add(item["job_id"])

    if len(selected) < queue_size:
        fallback_candidates = sorted(
            [
                _build_fallback_candidate(record, batch_id)
                for record in records
                if record.get("job_id") not in selected_ids
            ],
            key=lambda item: (-item["priority_score"], item["job_id"]),
        )
        for item in fallback_candidates:
            if len(selected) >= queue_size:
                break
            selected.append(item)
            selected_ids.add(item["job_id"])

    return selected[:queue_size]


def _build_uncertain_candidate(record: dict, batch_id: str) -> dict | None:
    title_score = _as_int(record.get("title_score"))
    jd_signal_score = _as_int(record.get("jd_signal_score"))
    engineering_score = _engineering_score(record)
    confidence_total = _confidence_total_score(record)

    candidate_signals: list[str] = []
    priority_score: float | None = None

    if _is_boundary_score(confidence_total):
        priority_score = 300 - _boundary_distance(confidence_total) * 10
        candidate_signals.append("boundary_score")
    elif title_score >= 12 and engineering_score < 10:
        priority_score = 200 - engineering_score * 5 + min(jd_signal_score, 20)
        candidate_signals.extend(["title_strong_jd_weak", "title_jd_conflict"])
    elif title_score < 12 and jd_signal_score >= 18 and engineering_score >= 12:
        priority_score = 100 + jd_signal_score + engineering_score
        candidate_signals.extend(["jd_strong_title_weak", "jd_title_conflict"])

    if priority_score is None:
        return None

    return _queue_item(
        record,
        batch_id=batch_id,
        queue_reason="uncertain",
        priority_score=priority_score,
        candidate_signals=candidate_signals,
    )


def _build_hot_candidate(record: dict, batch_id: str) -> dict | None:
    is_new = bool(record.get("is_new"))
    salary_max_k = _as_int(record.get("salary_max_k"))
    skills = _skill_terms(record)
    hot_skill_count = len(set(skills) & HOT_SKILLS)
    combo_strength = max(len(set(skills)) - 1, 0)

    if not is_new:
        return None

    priority_score = 40 + salary_max_k + hot_skill_count * 8 + combo_strength * 3
    candidate_signals = ["new_job"]
    if salary_max_k >= 40:
        candidate_signals.append("high_salary")
    if hot_skill_count >= 3:
        candidate_signals.append("skill_heat")
    if combo_strength >= 4:
        candidate_signals.append("strong_skill_combo")

    return _queue_item(
        record,
        batch_id=batch_id,
        queue_reason="hot_new",
        priority_score=priority_score,
        candidate_signals=candidate_signals,
    )


def _build_fallback_candidate(record: dict, batch_id: str) -> dict:
    score = _confidence_total_score(record) + _as_int(record.get("salary_max_k"))
    candidate_signals = ["fallback_pool"]
    if record.get("confidence_level") == "high":
        candidate_signals.append("high_confidence")
    return _queue_item(
        record,
        batch_id=batch_id,
        queue_reason="uncertain",
        priority_score=score,
        candidate_signals=candidate_signals,
    )


def _queue_item(
    record: dict,
    *,
    batch_id: str,
    queue_reason: str,
    priority_score: float,
    candidate_signals: Iterable[str],
) -> dict:
    return {
        "batch_id": batch_id,
        "job_id": record.get("job_id", ""),
        "job_title": record.get("job_title", ""),
        "company_name": record.get("company_name", ""),
        "salary_text": record.get("salary_text", ""),
        "skill_terms": _skill_terms(record),
        "matched_keywords": _list_field(record.get("matched_keywords")),
        "requirement_text": record.get("requirement_text", ""),
        "queue_reason": queue_reason,
        "priority_score": priority_score,
        "candidate_signals": list(dict.fromkeys(candidate_signals)),
        "shown_to_user": False,
        "reviewed": False,
    }


def _list_field(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    if isinstance(value, str):
        return [item.strip() for item in value.split("|") if item.strip()]
    return [str(value)]


def _skill_terms(record: dict) -> list[str]:
    return _list_field(record.get("skill_terms"))


def _engineering_score(record: dict) -> int:
    return _as_int(record.get("confidence_engineering_score", record.get("engineering_score")))


def _confidence_total_score(record: dict) -> int:
    return _as_int(record.get("confidence_total_score", record.get("total_score")))


def _boundary_distance(total_score: int) -> int:
    return min(abs(total_score - 20), abs(total_score - 42))


def _is_boundary_score(total_score: int) -> bool:
    return _boundary_distance(total_score) <= 2


def _as_int(value: object) -> int:
    if value in (None, ""):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    return int(str(value))
