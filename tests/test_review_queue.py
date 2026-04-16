import unittest

from src.review_queue import build_review_queue


def make_record(
    job_id: str,
    *,
    title: str,
    confidence_level: str,
    title_score: int,
    jd_signal_score: int,
    confidence_engineering_score: int,
    confidence_total_score: int,
    salary_max_k: int,
    is_new: bool,
    skill_terms: list[str],
) -> dict:
    return {
        "job_id": job_id,
        "job_title": title,
        "company_name": f"公司{job_id}",
        "salary_text": f"20-{salary_max_k}K",
        "salary_max_k": salary_max_k,
        "confidence_level": confidence_level,
        "title_score": title_score,
        "jd_signal_score": jd_signal_score,
        "confidence_engineering_score": confidence_engineering_score,
        "confidence_total_score": confidence_total_score,
        "skill_terms": skill_terms,
        "matched_keywords": ["AI Agent"],
        "requirement_text": "任职要求：熟悉 Python、RAG、MCP。",
        "is_new": is_new,
    }


class ReviewQueueTests(unittest.TestCase):
    def test_build_review_queue_returns_default_mixed_daily_size(self) -> None:
        records = []
        for index in range(12):
            records.append(
                make_record(
                    f"u{index}",
                    title="AI Agent 产品经理",
                    confidence_level="medium",
                    title_score=16,
                    jd_signal_score=18,
                    confidence_engineering_score=4,
                    confidence_total_score=22,
                    salary_max_k=30,
                    is_new=False,
                    skill_terms=["AI Agent", "LLM"],
                )
            )
        for index in range(8):
            records.append(
                make_record(
                    f"h{index}",
                    title="AI Agent 工程师",
                    confidence_level="high",
                    title_score=22,
                    jd_signal_score=24,
                    confidence_engineering_score=24,
                    confidence_total_score=54,
                    salary_max_k=50,
                    is_new=True,
                    skill_terms=["AI Agent", "Python", "RAG", "MCP", "LangGraph", "Docker"],
                )
            )

        queue = build_review_queue(records, batch_id="batch-1")

        self.assertEqual(len(queue), 20)
        self.assertEqual(sum(1 for item in queue if item["queue_reason"] == "uncertain"), 12)
        self.assertEqual(sum(1 for item in queue if item["queue_reason"] == "hot_new"), 8)

    def test_uncertain_items_prioritize_conflicting_signals_and_boundary_scores(self) -> None:
        records = [
            make_record(
                "title-jd-conflict",
                title="AI Agent 产品经理",
                confidence_level="medium",
                title_score=18,
                jd_signal_score=18,
                confidence_engineering_score=2,
                confidence_total_score=21,
                salary_max_k=28,
                is_new=False,
                skill_terms=["AI Agent", "LLM"],
            ),
            make_record(
                "jd-title-conflict",
                title="智能应用开发",
                confidence_level="medium",
                title_score=6,
                jd_signal_score=24,
                confidence_engineering_score=18,
                confidence_total_score=25,
                salary_max_k=32,
                is_new=False,
                skill_terms=["Python", "RAG", "MCP", "Docker"],
            ),
            make_record(
                "boundary",
                title="AI 应用工程师",
                confidence_level="medium",
                title_score=12,
                jd_signal_score=16,
                confidence_engineering_score=12,
                confidence_total_score=19,
                salary_max_k=26,
                is_new=False,
                skill_terms=["Python", "Agent"],
            ),
        ]

        queue = build_review_queue(records, batch_id="batch-1", queue_size=3, uncertain_quota=3, hot_quota=0)
        job_ids = [item["job_id"] for item in queue]

        self.assertEqual(job_ids, ["boundary", "title-jd-conflict", "jd-title-conflict"])
        self.assertTrue(all(item["queue_reason"] == "uncertain" for item in queue))

    def test_hot_new_items_prioritize_new_jobs_with_salary_and_skill_heat(self) -> None:
        records = [
            make_record(
                "old-high-salary",
                title="AI Agent 工程师",
                confidence_level="high",
                title_score=22,
                jd_signal_score=22,
                confidence_engineering_score=24,
                confidence_total_score=50,
                salary_max_k=55,
                is_new=False,
                skill_terms=["AI Agent", "Python", "RAG", "MCP", "Docker"],
            ),
            make_record(
                "new-hot",
                title="AI Agent 工程师",
                confidence_level="high",
                title_score=22,
                jd_signal_score=24,
                confidence_engineering_score=24,
                confidence_total_score=56,
                salary_max_k=50,
                is_new=True,
                skill_terms=["AI Agent", "Python", "RAG", "MCP", "LangGraph", "Docker"],
            ),
            make_record(
                "new-warm",
                title="AI Agent 工程师",
                confidence_level="high",
                title_score=22,
                jd_signal_score=20,
                confidence_engineering_score=18,
                confidence_total_score=46,
                salary_max_k=35,
                is_new=True,
                skill_terms=["AI Agent", "Python", "RAG"],
            ),
        ]

        queue = build_review_queue(records, batch_id="batch-1", queue_size=2, uncertain_quota=0, hot_quota=2)

        self.assertEqual([item["job_id"] for item in queue], ["new-hot", "new-warm"])
        self.assertTrue(all(item["queue_reason"] == "hot_new" for item in queue))

    def test_queue_items_include_reason_priority_and_candidate_signals(self) -> None:
        record = make_record(
            "q1",
            title="AI Agent 工程师",
            confidence_level="high",
            title_score=22,
            jd_signal_score=24,
            confidence_engineering_score=24,
            confidence_total_score=56,
            salary_max_k=50,
            is_new=True,
            skill_terms=["AI Agent", "Python", "RAG", "MCP", "LangGraph", "Docker"],
        )

        queue = build_review_queue([record], batch_id="batch-1", queue_size=1, uncertain_quota=0, hot_quota=1)

        item = queue[0]
        self.assertEqual(item["batch_id"], "batch-1")
        self.assertEqual(item["job_id"], "q1")
        self.assertEqual(item["queue_reason"], "hot_new")
        self.assertIsInstance(item["priority_score"], (int, float))
        self.assertTrue(item["candidate_signals"])
        self.assertFalse(item["shown_to_user"])
        self.assertFalse(item["reviewed"])


if __name__ == "__main__":
    unittest.main()
