import tempfile
import unittest
from pathlib import Path

from src.review_store import append_review, read_daily_queue, read_reviews, write_daily_queue


class ReviewStoreTests(unittest.TestCase):
    def test_write_and_read_daily_queue_roundtrip(self) -> None:
        items = [
            {
                "batch_id": "batch-1",
                "job_id": "1",
                "queue_reason": "uncertain",
                "priority_score": 12.5,
                "candidate_signals": ["boundary_score"],
                "shown_to_user": False,
                "reviewed": False,
            }
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "queue.jsonl"
            write_daily_queue(path, items)
            loaded = read_daily_queue(path)

        self.assertEqual(loaded, items)

    def test_append_review_persists_review_log(self) -> None:
        review = {
            "batch_id": "batch-1",
            "job_id": "1",
            "decision": "y",
            "reason_tags": ["jd_strong_signal"],
            "note": "工程信号明确",
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "reviews.jsonl"
            append_review(path, review)
            loaded = read_reviews(path)

        self.assertEqual(loaded, [review])


if __name__ == "__main__":
    unittest.main()
