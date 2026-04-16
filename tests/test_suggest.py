import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.run_suggest import main
from src.suggest import build_rule_suggestions, render_review_summary, summarize_misclassifications


def make_processed_row(
    job_id: str,
    *,
    confidence_level: str,
    skill_terms: list[str],
    title_score: int = 12,
    jd_signal_score: int = 18,
    confidence_engineering_score: int = 12,
) -> dict:
    return {
        "job_id": job_id,
        "job_title": f"岗位{job_id}",
        "company_name": "测试公司",
        "confidence_level": confidence_level,
        "skill_terms": skill_terms,
        "title_score": title_score,
        "jd_signal_score": jd_signal_score,
        "confidence_engineering_score": confidence_engineering_score,
    }


class SuggestTests(unittest.TestCase):
    def test_build_rule_suggestions_covers_promote_and_penalty_cases(self) -> None:
        reviews = [
            {"job_id": "1", "batch_id": "batch-1", "decision": "y", "reason_tags": ["jd_strong_signal"]},
            {"job_id": "2", "batch_id": "batch-1", "decision": "n", "reason_tags": ["title_misleading"]},
        ]
        queue_items = [
            {"job_id": "1", "queue_reason": "uncertain", "candidate_signals": ["jd_title_conflict"]},
            {"job_id": "2", "queue_reason": "hot_new", "candidate_signals": ["buzzword_risk"]},
        ]
        processed_rows = [
            make_processed_row("1", confidence_level="medium", skill_terms=["Python", "LangGraph", "MCP"]),
            make_processed_row("2", confidence_level="high", skill_terms=["AI Agent", "LLM"], confidence_engineering_score=2),
        ]

        suggestions = build_rule_suggestions(reviews, queue_items, processed_rows)

        actions = {(item["action"], item["target"]) for item in suggestions["direct_rule_changes"]}
        self.assertIn(("boost_signal", "LangGraph"), actions)
        self.assertIn(("add_penalty", "buzzword_risk"), actions)

    def test_summarize_misclassifications_groups_reason_tags_and_candidate_signals(self) -> None:
        reviews = [
            {"job_id": "1", "batch_id": "batch-1", "decision": "y", "reason_tags": ["jd_strong_signal"]},
            {"job_id": "2", "batch_id": "batch-1", "decision": "n", "reason_tags": ["title_misleading"]},
            {"job_id": "3", "batch_id": "batch-1", "decision": "n", "reason_tags": ["title_misleading"]},
        ]
        queue_items = [
            {"job_id": "1", "queue_reason": "uncertain", "candidate_signals": ["jd_title_conflict"]},
            {"job_id": "2", "queue_reason": "hot_new", "candidate_signals": ["buzzword_risk"]},
            {"job_id": "3", "queue_reason": "uncertain", "candidate_signals": ["buzzword_risk"]},
        ]
        processed_rows = [
            make_processed_row("1", confidence_level="medium", skill_terms=["Python", "MCP"]),
            make_processed_row("2", confidence_level="high", skill_terms=["AI Agent", "LLM"]),
            make_processed_row("3", confidence_level="high", skill_terms=["AI Agent", "LLM"]),
        ]

        summary = summarize_misclassifications(reviews, queue_items, processed_rows)

        self.assertEqual(summary["review_distribution"]["accept"], 1)
        self.assertEqual(summary["review_distribution"]["reject"], 2)
        self.assertEqual(summary["reason_tags"]["title_misleading"], 2)
        self.assertEqual(summary["candidate_signals"]["buzzword_risk"], 2)

    def test_render_review_summary_contains_direct_changes_and_error_patterns(self) -> None:
        reviews = [
            {"job_id": "1", "batch_id": "batch-1", "decision": "y", "reason_tags": ["jd_strong_signal"]},
            {"job_id": "2", "batch_id": "batch-1", "decision": "n", "reason_tags": ["title_misleading"]},
        ]
        queue_items = [
            {"job_id": "1", "queue_reason": "uncertain", "candidate_signals": ["jd_title_conflict"]},
            {"job_id": "2", "queue_reason": "hot_new", "candidate_signals": ["buzzword_risk"]},
        ]
        processed_rows = [
            make_processed_row("1", confidence_level="medium", skill_terms=["Python", "LangGraph", "MCP"]),
            make_processed_row("2", confidence_level="high", skill_terms=["AI Agent", "LLM"], confidence_engineering_score=2),
        ]

        markdown = render_review_summary(reviews, queue_items, processed_rows, batch_id="batch-1")

        self.assertIn("直接规则调整建议", markdown)
        self.assertIn("误判模式总结", markdown)
        self.assertIn("LangGraph", markdown)
        self.assertIn("buzzword_risk", markdown)

    def test_run_suggest_writes_json_and_markdown_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            queue_path = base / "queue.jsonl"
            reviews_path = base / "reviews.jsonl"
            processed_csv = base / "jobs.csv"
            output_path = base / "suggestions.json"
            report_path = base / "review-summary.md"

            queue_path.write_text(
                "\n".join(
                    [
                        json.dumps({"job_id": "1", "queue_reason": "uncertain", "candidate_signals": ["jd_title_conflict"]}, ensure_ascii=False),
                        json.dumps({"job_id": "2", "queue_reason": "hot_new", "candidate_signals": ["buzzword_risk"]}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            reviews_path.write_text(
                "\n".join(
                    [
                        json.dumps({"job_id": "1", "batch_id": "batch-1", "decision": "y", "reason_tags": ["jd_strong_signal"]}, ensure_ascii=False),
                        json.dumps({"job_id": "2", "batch_id": "batch-1", "decision": "n", "reason_tags": ["title_misleading"]}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            with processed_csv.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=[
                        "job_id",
                        "job_title",
                        "company_name",
                        "confidence_level",
                        "skill_terms",
                        "title_score",
                        "jd_signal_score",
                        "confidence_engineering_score",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "job_id": "1",
                        "job_title": "岗位1",
                        "company_name": "测试公司",
                        "confidence_level": "medium",
                        "skill_terms": "Python | LangGraph | MCP",
                        "title_score": "12",
                        "jd_signal_score": "18",
                        "confidence_engineering_score": "12",
                    }
                )
                writer.writerow(
                    {
                        "job_id": "2",
                        "job_title": "岗位2",
                        "company_name": "测试公司",
                        "confidence_level": "high",
                        "skill_terms": "AI Agent | LLM",
                        "title_score": "18",
                        "jd_signal_score": "18",
                        "confidence_engineering_score": "2",
                    }
                )

            stdout = io.StringIO()
            argv = [
                "run_suggest",
                "--queue",
                str(queue_path),
                "--reviews",
                str(reviews_path),
                "--processed",
                str(processed_csv),
                "--output",
                str(output_path),
                "--report-output",
                str(report_path),
                "--batch-id",
                "batch-1",
            ]
            with patch.object(sys, "argv", argv), patch("sys.stdout", stdout):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertTrue(output_path.exists())
            self.assertTrue(report_path.exists())
            payload = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertIn("direct_rule_changes", payload)
            self.assertIn("misclassification_summary", payload)
            self.assertIn("review_distribution", payload["misclassification_summary"])


if __name__ == "__main__":
    unittest.main()
