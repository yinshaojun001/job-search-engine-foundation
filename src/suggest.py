from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime


PROMOTE_SIGNAL_PRIORITY = {
    "LangGraph": 100,
    "MCP": 95,
    "RAG": 90,
    "Docker": 80,
    "FastAPI": 75,
    "Python": 70,
    "Redis": 65,
    "PostgreSQL": 60,
}


def build_rule_suggestions(reviews: list[dict], queue_items: list[dict], processed_rows: list[dict]) -> dict:
    queue_by_job_id = {item.get("job_id"): item for item in queue_items}
    processed_by_job_id = {item.get("job_id"): item for item in processed_rows}

    promote_counter: Counter[str] = Counter()
    promote_examples: defaultdict[str, list[str]] = defaultdict(list)
    penalty_counter: Counter[str] = Counter()
    penalty_examples: defaultdict[str, list[str]] = defaultdict(list)

    for review in reviews:
        job_id = review.get("job_id")
        processed = processed_by_job_id.get(job_id, {})
        queue_item = queue_by_job_id.get(job_id, {})
        decision = review.get("decision")
        confidence_level = processed.get("confidence_level", "")

        if decision == "y" and confidence_level != "high":
            for target in _promote_targets(processed):
                promote_counter[target] += 1
                promote_examples[target].append(job_id)
                break

        if decision == "n" and confidence_level == "high":
            target = _penalty_target(queue_item, processed)
            penalty_counter[target] += 1
            penalty_examples[target].append(job_id)

    direct_rule_changes: list[dict] = []
    for target, count in promote_counter.most_common():
        direct_rule_changes.append(
            {
                "action": "boost_signal",
                "target": target,
                "evidence_count": count,
                "job_ids": sorted(set(promote_examples[target])),
                "reason": "accepted_but_not_high_confidence",
            }
        )
    for target, count in penalty_counter.most_common():
        direct_rule_changes.append(
            {
                "action": "add_penalty",
                "target": target,
                "evidence_count": count,
                "job_ids": sorted(set(penalty_examples[target])),
                "reason": "rejected_but_high_confidence",
            }
        )

    return {"direct_rule_changes": direct_rule_changes}


def summarize_misclassifications(reviews: list[dict], queue_items: list[dict], processed_rows: list[dict]) -> dict:
    queue_by_job_id = {item.get("job_id"): item for item in queue_items}
    processed_by_job_id = {item.get("job_id"): item for item in processed_rows}

    review_distribution = {"accept": 0, "reject": 0, "unsure": 0, "total": len(reviews)}
    reason_tags: Counter[str] = Counter()
    candidate_signals: Counter[str] = Counter()
    queue_reasons: Counter[str] = Counter()
    confidence_levels: Counter[str] = Counter()

    for review in reviews:
        decision = review.get("decision")
        if decision == "y":
            review_distribution["accept"] += 1
        elif decision == "n":
            review_distribution["reject"] += 1
        elif decision == "u":
            review_distribution["unsure"] += 1

        reason_tags.update(_list_field(review.get("reason_tags")))
        queue_item = queue_by_job_id.get(review.get("job_id"), {})
        candidate_signals.update(_list_field(queue_item.get("candidate_signals")))
        if queue_item.get("queue_reason"):
            queue_reasons.update([queue_item["queue_reason"]])

        processed = processed_by_job_id.get(review.get("job_id"), {})
        if processed.get("confidence_level"):
            confidence_levels.update([processed["confidence_level"]])

    return {
        "review_distribution": review_distribution,
        "reason_tags": dict(reason_tags.most_common()),
        "candidate_signals": dict(candidate_signals.most_common()),
        "queue_reasons": dict(queue_reasons.most_common()),
        "confidence_levels": dict(confidence_levels.most_common()),
    }


def render_review_summary(
    reviews: list[dict],
    queue_items: list[dict],
    processed_rows: list[dict],
    *,
    batch_id: str,
) -> str:
    suggestions = build_rule_suggestions(reviews, queue_items, processed_rows)
    summary = summarize_misclassifications(reviews, queue_items, processed_rows)

    lines = [
        "# 每日 Review 总结",
        "",
        f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
        f"- batch_id：{batch_id}",
        f"- review 总数：{summary['review_distribution']['total']}",
        "",
        "## Review 分布",
        "",
        f"- accept: {summary['review_distribution']['accept']}",
        f"- reject: {summary['review_distribution']['reject']}",
        f"- unsure: {summary['review_distribution']['unsure']}",
        "",
        "## 直接规则调整建议",
        "",
    ]

    if suggestions["direct_rule_changes"]:
        for item in suggestions["direct_rule_changes"]:
            lines.append(
                f"- {item['action']} -> {item['target']} "
                f"(evidence={item['evidence_count']}, reason={item['reason']})"
            )
    else:
        lines.append("- 暂无直接规则调整建议。")

    lines.extend(["", "## 误判模式总结", ""])
    for title, payload in [
        ("reason_tags", summary["reason_tags"]),
        ("candidate_signals", summary["candidate_signals"]),
        ("queue_reasons", summary["queue_reasons"]),
        ("confidence_levels", summary["confidence_levels"]),
    ]:
        lines.append(f"### {title}")
        if payload:
            for key, value in payload.items():
                lines.append(f"- {key}: {value}")
        else:
            lines.append("- 暂无样本")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _promote_targets(processed: dict) -> list[str]:
    skills = _list_field(processed.get("skill_terms"))
    if not skills:
        return ["missing_signal"]
    return sorted(
        skills,
        key=lambda item: (-PROMOTE_SIGNAL_PRIORITY.get(item, 0), item),
    )


def _penalty_target(queue_item: dict, processed: dict) -> str:
    candidate_signals = _list_field(queue_item.get("candidate_signals"))
    if candidate_signals:
        return sorted(candidate_signals)[0]
    skills = _list_field(processed.get("skill_terms"))
    if skills:
        return sorted(skills)[0]
    return "high_confidence_noise"


def _list_field(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    if isinstance(value, str):
        return [item.strip() for item in value.split("|") if item.strip()]
    return [str(value)]
