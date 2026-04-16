from __future__ import annotations

from .schemas import ParsedJobRecord


ENGINEERING_TERMS = {"Python", "RAG", "MCP", "LangGraph", "Docker", "FastAPI", "Redis", "PostgreSQL"}
MARKET_TERMS = {"AI Agent", "Agent", "LLM", "Workflow", "RAG", "MCP", "LangGraph", "Dify", "Coze"}
BUZZWORD_ONLY_TERMS = {"AI Agent", "Agent", "LLM", "Workflow"}


def score_job(record: ParsedJobRecord) -> dict[str, int]:
    salary_score = _salary_score(record)
    engineering_score = _engineering_score(record)
    market_signal_score = _market_signal_score(record)
    match_score = min(len(record.matched_keywords) * 6, 20)

    buzzword_penalty = 0
    skill_terms = set(record.skill_terms)
    if skill_terms and skill_terms <= BUZZWORD_ONLY_TERMS and not (skill_terms & ENGINEERING_TERMS):
        buzzword_penalty = 15

    total_score = max(match_score + salary_score + engineering_score + market_signal_score - buzzword_penalty, 0)
    return {
        "match_score": match_score,
        "salary_score": salary_score,
        "engineering_score": engineering_score,
        "market_signal_score": market_signal_score,
        "buzzword_penalty": buzzword_penalty,
        "total_score": total_score,
    }


def explain_score(record: ParsedJobRecord, score: dict[str, int]) -> list[str]:
    reasons: list[str] = []
    if score["salary_score"] >= 20:
        reasons.append(f"高薪区间明显：{record.salary_text}")
    if score["engineering_score"] >= 20:
        reasons.append(f"工程技术栈扎实：{', '.join(term for term in record.skill_terms if term in ENGINEERING_TERMS)}")
    if score["market_signal_score"] >= 12:
        reasons.append(f"市场热点命中较多：{', '.join(term for term in record.skill_terms if term in MARKET_TERMS)}")
    if score["buzzword_penalty"] > 0:
        reasons.append("关键词较热，但工程落地信号偏弱，需谨慎判断是否偏概念堆砌。")
    if not reasons:
        reasons.append("岗位信号较均衡，但没有特别突出的高薪或工程优势。")
    return reasons


def rank_jobs(records: list[ParsedJobRecord]) -> list[dict]:
    ranked = []
    for record in records:
        score = score_job(record)
        ranked.append({"record": record, "score": score, "explanation": explain_score(record, score)})
    return sorted(ranked, key=lambda item: (-item["score"]["total_score"], item["record"].job_title))


def _salary_score(record: ParsedJobRecord) -> int:
    if record.salary_max_k is None:
        return 0
    if record.salary_max_k >= 60:
        return 30
    if record.salary_max_k >= 45:
        return 24
    if record.salary_max_k >= 35:
        return 18
    if record.salary_max_k >= 25:
        return 12
    return 6


def _engineering_score(record: ParsedJobRecord) -> int:
    count = len(set(record.skill_terms) & ENGINEERING_TERMS)
    return min(count * 7, 35)


def _market_signal_score(record: ParsedJobRecord) -> int:
    count = len(set(record.skill_terms) & MARKET_TERMS)
    return min(count * 4, 20)
