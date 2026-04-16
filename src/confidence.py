from __future__ import annotations

from collections import Counter
from itertools import combinations

from .scoring import BUZZWORD_ONLY_TERMS, ENGINEERING_TERMS, MARKET_TERMS
from .schemas import ParsedJobRecord


TITLE_SIGNAL_TERMS = (
    "AI Agent",
    "智能体",
    "大模型应用",
    "RAG",
    "MCP",
    "LangGraph",
    "Workflow",
    "LLM",
    "Agent",
)

ENGINEERING_TITLE_TERMS = ("工程师", "开发", "研发", "后端", "架构", "应用")
NON_TARGET_TITLE_PENALTIES = {
    "产品": 4,
    "运营": 10,
    "销售": 14,
    "顾问": 14,
    "商务": 12,
    "市场": 12,
    "客服": 14,
}


def score_confidence(record: ParsedJobRecord) -> dict[str, int]:
    title_score = _title_score(record)
    jd_signal_score = _jd_signal_score(record)
    engineering_score = _engineering_score(record)
    penalty_score = _penalty_score(record, engineering_score)
    total_score = max(title_score + jd_signal_score + engineering_score - penalty_score, 0)
    return {
        "title_score": title_score,
        "jd_signal_score": jd_signal_score,
        "engineering_score": engineering_score,
        "penalty_score": penalty_score,
        "total_score": total_score,
    }


def confidence_level(score: dict[str, int]) -> str:
    if score["total_score"] >= 42 and score["jd_signal_score"] >= 18 and score["engineering_score"] >= 18:
        return "high"
    if score["total_score"] >= 20:
        return "medium"
    if score["title_score"] >= 12 and score["jd_signal_score"] >= 18 and score["penalty_score"] <= 22:
        return "medium"
    return "low"


def confidence_reasons(record: ParsedJobRecord, score: dict[str, int]) -> list[str]:
    reasons: list[str] = []
    if score["title_score"] >= 18:
        reasons.append("标题包含明确目标岗位信号。")
    if score["jd_signal_score"] >= 18:
        reasons.append("JD 中出现较强的技能与任务信号。")
    if score["engineering_score"] >= 18:
        reasons.append("工程落地能力要求明确。")
    if score["penalty_score"] > 0:
        reasons.append("存在概念词偏多或岗位角色偏离的风险。")
    if not reasons:
        reasons.append("当前样本接近边界，需要结合更多人工校正判断。")
    return reasons


def annotate_record(record: ParsedJobRecord) -> dict:
    score = score_confidence(record)
    return {
        **record.to_dict(),
        **score,
        "confidence_level": confidence_level(score),
        "confidence_reasons": confidence_reasons(record, score),
    }


def build_skill_signal_summary(records: list[ParsedJobRecord]) -> dict:
    annotated = [annotate_record(record) for record in records]
    high_confidence = [item for item in annotated if item["confidence_level"] == "high"]

    all_skill_counts: Counter[str] = Counter()
    high_skill_counts: Counter[str] = Counter()
    pair_counts: Counter[tuple[str, str]] = Counter()
    for item in annotated:
        skills = item["skill_terms"]
        all_skill_counts.update(skills)
        if item["confidence_level"] != "high":
            continue
        unique_skills = sorted(set(skills))
        high_skill_counts.update(unique_skills)
        pair_counts.update(combinations(unique_skills, 2))

    distribution = Counter(item["confidence_level"] for item in annotated)
    return {
        "job_count": len(records),
        "high_confidence_count": len(high_confidence),
        "confidence_distribution": {
            "high": distribution.get("high", 0),
            "medium": distribution.get("medium", 0),
            "low": distribution.get("low", 0),
        },
        "top_skill_terms": [
            {"term": term, "count": count}
            for term, count in all_skill_counts.most_common(15)
        ],
        "high_confidence_top_skills": [
            {"term": term, "count": count}
            for term, count in high_skill_counts.most_common(15)
        ],
        "top_skill_pairs": [
            {"skills": [left, right], "count": count}
            for (left, right), count in pair_counts.most_common(10)
        ],
    }


def _title_score(record: ParsedJobRecord) -> int:
    title = record.job_title or ""
    score = 0
    for term in TITLE_SIGNAL_TERMS:
        if term.lower() in title.lower():
            score += 12
            break
    if any(term in title for term in ENGINEERING_TITLE_TERMS):
        score += 10
    return min(score, 28)


def _jd_signal_score(record: ParsedJobRecord) -> int:
    skill_terms = set(record.skill_terms)
    market_hits = len(skill_terms & MARKET_TERMS)
    keyword_hits = len(set(record.matched_keywords))
    return min(market_hits * 6 + keyword_hits * 3, 30)


def _engineering_score(record: ParsedJobRecord) -> int:
    skill_terms = set(record.skill_terms)
    return min(len(skill_terms & ENGINEERING_TERMS) * 6, 30)


def _penalty_score(record: ParsedJobRecord, engineering_score: int) -> int:
    title = record.job_title or ""
    skill_terms = set(record.skill_terms)
    penalty = 0

    for term, term_penalty in NON_TARGET_TITLE_PENALTIES.items():
        if term in title:
            penalty += term_penalty

    if skill_terms and skill_terms <= BUZZWORD_ONLY_TERMS and engineering_score == 0:
        penalty += 12

    text = "\n".join(filter(None, [record.requirement_text, record.bonus_text])).strip()
    if len(text) < 30 and engineering_score < 12:
        penalty += 6

    return penalty
