import io
import csv
from pathlib import Path
import tempfile
import unittest
import sys
from unittest.mock import patch

from src.review_store import read_daily_queue, read_reviews, write_daily_queue
from src.run_review import main, review_queue_file


def make_queue_item(job_id: str) -> dict:
    return {
        "batch_id": "batch-1",
        "job_id": job_id,
        "job_title": f"岗位{job_id}",
        "company_name": "测试公司",
        "salary_text": "30-50K",
        "skill_terms": ["Python", "RAG", "MCP"],
        "matched_keywords": ["AI Agent"],
        "requirement_text": "任职要求：熟悉 Python、RAG、MCP。",
        "queue_reason": "uncertain",
        "priority_score": 12.5,
        "candidate_signals": ["boundary_score"],
        "shown_to_user": False,
        "reviewed": False,
    }


class RunReviewTests(unittest.TestCase):
    def test_accept_reject_unsure_decisions_are_persisted_and_queue_is_updated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            queue_path = Path(tmp_dir) / "queue.jsonl"
            reviews_path = Path(tmp_dir) / "reviews.jsonl"
            write_daily_queue(queue_path, [make_queue_item("1"), make_queue_item("2"), make_queue_item("3")])

            answers = iter(["y", "n", "u"])
            stdout = io.StringIO()

            processed = review_queue_file(
                queue_path=queue_path,
                reviews_path=reviews_path,
                input_fn=lambda _: next(answers),
                output_fn=lambda text: print(text, file=stdout),
            )

            self.assertEqual(processed, 3)
            reviews = read_reviews(reviews_path)
            self.assertEqual([item["decision"] for item in reviews], ["y", "n", "u"])
            self.assertEqual([item["job_id"] for item in reviews], ["1", "2", "3"])
            self.assertTrue(all(item["batch_id"] == "batch-1" for item in reviews))
            self.assertTrue(all("reason_tags" in item for item in reviews))

            queue = read_daily_queue(queue_path)
            self.assertTrue(all(item["reviewed"] for item in queue))
            self.assertTrue(all(item["shown_to_user"] for item in queue))

    def test_only_unreviewed_items_are_processed_up_to_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            queue_path = Path(tmp_dir) / "queue.jsonl"
            reviews_path = Path(tmp_dir) / "reviews.jsonl"
            items = [make_queue_item("1"), make_queue_item("2"), make_queue_item("3")]
            items[0]["reviewed"] = True
            write_daily_queue(queue_path, items)

            answers = iter(["y"])
            processed = review_queue_file(
                queue_path=queue_path,
                reviews_path=reviews_path,
                input_fn=lambda _: next(answers),
                output_fn=lambda _: None,
                limit=1,
            )

            self.assertEqual(processed, 1)
            reviews = read_reviews(reviews_path)
            self.assertEqual(len(reviews), 1)
            self.assertEqual(reviews[0]["job_id"], "2")

    def test_main_can_build_queue_from_processed_csv_before_reviewing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            processed_path = base / "jobs.csv"
            queue_path = base / "queue.jsonl"
            reviews_path = base / "reviews.jsonl"
            with processed_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=[
                        "job_id",
                        "job_title",
                        "company_name",
                        "salary_text",
                        "salary_max_k",
                        "confidence_level",
                        "title_score",
                        "jd_signal_score",
                        "confidence_engineering_score",
                        "confidence_total_score",
                        "skill_terms",
                        "matched_keywords",
                        "requirement_text",
                        "is_new",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "job_id": "1",
                        "job_title": "AI Agent 工程师",
                        "company_name": "测试公司",
                        "salary_text": "30-50K",
                        "salary_max_k": "50",
                        "confidence_level": "high",
                        "title_score": "22",
                        "jd_signal_score": "24",
                        "confidence_engineering_score": "24",
                        "confidence_total_score": "56",
                        "skill_terms": "AI Agent | Python | RAG | MCP | LangGraph | Docker",
                        "matched_keywords": "AI Agent | RAG | MCP",
                        "requirement_text": "任职要求：熟悉 Python、RAG、MCP。",
                        "is_new": "True",
                    }
                )

            answers = iter(["y"])
            argv = [
                "run_review",
                "--queue",
                str(queue_path),
                "--reviews",
                str(reviews_path),
                "--processed",
                str(processed_path),
                "--batch-id",
                "batch-1",
                "--limit",
                "1",
            ]
            with patch.object(sys, "argv", argv), patch("builtins.input", lambda _: next(answers)):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertTrue(queue_path.exists())
            self.assertTrue(reviews_path.exists())
            self.assertEqual(len(read_reviews(reviews_path)), 1)


if __name__ == "__main__":
    unittest.main()
