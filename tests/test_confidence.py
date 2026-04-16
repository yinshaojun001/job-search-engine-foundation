import unittest

from src.confidence import confidence_level, confidence_reasons, score_confidence
from src.schemas import ParsedJobRecord


def make_record(
    *,
    title: str,
    requirement_text: str,
    skill_terms: list[str],
    matched_keywords: list[str] | None = None,
    salary_text: str = "30-50K",
    salary_min_k: int | None = 30,
    salary_max_k: int | None = 50,
) -> ParsedJobRecord:
    return ParsedJobRecord(
        job_id=title,
        job_title=title,
        company_name="测试公司",
        job_url=f"https://example.com/{title}",
        keyword="AI Agent",
        requirement_text=requirement_text,
        bonus_text="",
        matched_keywords=matched_keywords or [],
        skill_terms=skill_terms,
        categories=[],
        salary_text=salary_text,
        salary_min_k=salary_min_k,
        salary_max_k=salary_max_k,
        experience_text="3-5年",
        education_text="本科",
    )


class ConfidenceTests(unittest.TestCase):
    def test_title_and_engineering_signals_produce_high_confidence(self) -> None:
        record = make_record(
            title="AI Agent 工程师",
            requirement_text="熟悉 Python、RAG、MCP、LangGraph、Docker，可独立完成服务化落地。",
            skill_terms=["AI Agent", "Python", "RAG", "MCP", "LangGraph", "Docker"],
            matched_keywords=["AI Agent", "RAG", "MCP"],
        )
        score = score_confidence(record)
        self.assertEqual(confidence_level(score), "high")
        self.assertGreaterEqual(score["title_score"], 20)
        self.assertGreaterEqual(score["engineering_score"], 18)

    def test_title_looks_target_but_jd_is_weak_is_medium(self) -> None:
        record = make_record(
            title="AI Agent 产品经理",
            requirement_text="负责业务沟通、行业研究和项目推进，了解大模型趋势优先。",
            skill_terms=["AI Agent", "LLM"],
            matched_keywords=["AI Agent", "LLM"],
        )
        score = score_confidence(record)
        self.assertEqual(confidence_level(score), "medium")
        self.assertLess(score["engineering_score"], 10)

    def test_strong_jd_with_non_standard_title_is_medium_or_high(self) -> None:
        record = make_record(
            title="智能应用开发",
            requirement_text="负责 Python 服务开发，落地 RAG、MCP、LangGraph、Docker 与评测流程。",
            skill_terms=["Python", "RAG", "MCP", "LangGraph", "Docker", "评测"],
            matched_keywords=["RAG", "MCP", "LangGraph"],
        )
        score = score_confidence(record)
        self.assertIn(confidence_level(score), {"medium", "high"})
        self.assertGreaterEqual(score["jd_signal_score"], 18)

    def test_buzzword_heavy_jobs_are_low_confidence(self) -> None:
        record = make_record(
            title="AI Agent 战略顾问",
            requirement_text="负责 AI Agent 战略规划、行业洞察、业务创新和方案宣讲。",
            skill_terms=["AI Agent", "Agent", "LLM", "Workflow"],
            matched_keywords=["AI Agent", "Agent", "LLM"],
        )
        score = score_confidence(record)
        self.assertEqual(confidence_level(score), "low")
        self.assertGreater(score["penalty_score"], 0)

    def test_confidence_reasons_are_explainable(self) -> None:
        record = make_record(
            title="AI Agent 工程师",
            requirement_text="熟悉 Python、RAG、MCP、Docker，可完成服务部署。",
            skill_terms=["AI Agent", "Python", "RAG", "MCP", "Docker"],
            matched_keywords=["AI Agent", "RAG", "MCP"],
        )
        score = score_confidence(record)
        reasons = confidence_reasons(record, score)
        self.assertTrue(reasons)
        self.assertTrue(any("标题" in item or "JD" in item or "工程" in item for item in reasons))


if __name__ == "__main__":
    unittest.main()
