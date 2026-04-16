import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.aggregate import build_review_summary, merge_aggregate_rows, render_skill_signal_report
from src.run_aggregate import main


class AggregateTests(unittest.TestCase):
    def test_merge_aggregate_rows_dedupes_by_job_id_and_keeps_latest_batch(self) -> None:
        existing = [
            {"job_id": "1", "job_title": "旧岗位", "batch_id": "batch-old"},
            {"job_id": "2", "job_title": "稳定岗位", "batch_id": "batch-old"},
        ]
        incoming = [
            {"job_id": "2", "job_title": "稳定岗位", "batch_id": "batch-new"},
            {"job_id": "3", "job_title": "新岗位", "batch_id": "batch-new"},
        ]

        merged = merge_aggregate_rows(existing, incoming)

        self.assertEqual([item["job_id"] for item in merged], ["1", "2", "3"])
        self.assertEqual(next(item for item in merged if item["job_id"] == "2")["batch_id"], "batch-new")

    def test_build_review_summary_counts_decisions(self) -> None:
        summary = build_review_summary(
            [
                {"decision": "y"},
                {"decision": "n"},
                {"decision": "n"},
                {"decision": "u"},
            ]
        )

        self.assertEqual(summary["total_reviews"], 4)
        self.assertEqual(summary["accept"], 1)
        self.assertEqual(summary["reject"], 2)
        self.assertEqual(summary["unsure"], 1)

    def test_render_skill_signal_report_contains_run_and_skill_sections(self) -> None:
        report = render_skill_signal_report(
            batch_id="batch-1",
            run_date="2026-04-16",
            skill_summary={
                "job_count": 10,
                "high_confidence_count": 3,
                "confidence_distribution": {"high": 3, "medium": 5, "low": 2},
                "high_confidence_top_skills": [{"term": "LangGraph", "count": 2}, {"term": "MCP", "count": 2}],
                "top_skill_pairs": [{"skills": ["LangGraph", "MCP"], "count": 2}],
            },
            review_summary={"total_reviews": 4, "accept": 2, "reject": 1, "unsure": 1},
        )

        self.assertIn("运行与质量摘要", report)
        self.assertIn("技能与样本摘要", report)
        self.assertIn("LangGraph", report)
        self.assertIn("LangGraph + MCP", report)

    def test_run_aggregate_writes_aggregate_views_and_daily_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            processed_csv = base / "jobs.csv"
            high_confidence_jsonl = base / "high_confidence.jsonl"
            skill_signals_json = base / "skill_signals.json"
            reviews_jsonl = base / "reviews.jsonl"
            aggregate_dir = base / "aggregate"
            report_output = base / "reports" / "batch-1-skill-signal.md"

            with processed_csv.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["job_id", "job_title", "company_name", "confidence_level", "skill_terms"],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "job_id": "1",
                        "job_title": "岗位1",
                        "company_name": "甲",
                        "confidence_level": "high",
                        "skill_terms": "LangGraph | MCP | Python",
                    }
                )
                writer.writerow(
                    {
                        "job_id": "2",
                        "job_title": "岗位2",
                        "company_name": "乙",
                        "confidence_level": "medium",
                        "skill_terms": "AI Agent | LLM",
                    }
                )

            high_confidence_jsonl.write_text(
                json.dumps({"job_id": "1", "job_title": "岗位1", "company_name": "甲", "confidence_level": "high"}, ensure_ascii=False)
                + "\n",
                encoding="utf-8",
            )
            skill_signals_json.write_text(
                json.dumps(
                    {
                        "job_count": 2,
                        "high_confidence_count": 1,
                        "confidence_distribution": {"high": 1, "medium": 1, "low": 0},
                        "high_confidence_top_skills": [{"term": "LangGraph", "count": 1}],
                        "top_skill_pairs": [{"skills": ["LangGraph", "MCP"], "count": 1}],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            reviews_jsonl.write_text(
                "\n".join(
                    [
                        json.dumps({"job_id": "1", "decision": "y"}, ensure_ascii=False),
                        json.dumps({"job_id": "2", "decision": "u"}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            argv = [
                "run_aggregate",
                "--processed",
                str(processed_csv),
                "--high-confidence",
                str(high_confidence_jsonl),
                "--skill-signals",
                str(skill_signals_json),
                "--reviews",
                str(reviews_jsonl),
                "--aggregate-dir",
                str(aggregate_dir),
                "--report-output",
                str(report_output),
                "--batch-id",
                "batch-1",
                "--run-date",
                "2026-04-16",
            ]
            with patch.object(sys, "argv", argv):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertTrue((aggregate_dir / "all_jobs.jsonl").exists())
            self.assertTrue((aggregate_dir / "high_confidence_jobs.jsonl").exists())
            self.assertTrue((aggregate_dir / "review_summary.json").exists())
            self.assertTrue(report_output.exists())

            review_summary = json.loads((aggregate_dir / "review_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(review_summary["total_reviews"], 2)
            self.assertEqual(review_summary["accept"], 1)
            self.assertEqual(review_summary["unsure"], 1)


if __name__ == "__main__":
    unittest.main()
