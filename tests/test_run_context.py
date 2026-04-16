from datetime import datetime
from pathlib import Path
import tempfile
import unittest

from src.run_context import build_batch_id, infer_batch_outputs, prepare_run_context


class RunContextTests(unittest.TestCase):
    def test_build_batch_id_uses_timestamp_format(self) -> None:
        now = datetime(2026, 4, 16, 12, 34, 56)
        self.assertEqual(build_batch_id(now), "batch-20260416-123456")

    def test_prepare_run_context_creates_deterministic_batch_paths(self) -> None:
        now = datetime(2026, 4, 16, 12, 34, 56)
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            context = prepare_run_context(
                raw_root=base / "data" / "raw",
                processed_root=base / "data" / "processed",
                reports_root=base / "reports",
                now=now,
            )

        self.assertEqual(context.run_date, "2026-04-16")
        self.assertEqual(context.batch_id, "batch-20260416-123456")
        self.assertEqual(context.raw_dir, Path(tmp_dir) / "data" / "raw" / "2026-04-16" / "batch-20260416-123456")
        self.assertEqual(context.processed_dir, Path(tmp_dir) / "data" / "processed" / "2026-04-16" / "batch-20260416-123456")
        self.assertEqual(context.report_dir, Path(tmp_dir) / "reports" / "daily" / "2026-04-16")
        self.assertEqual(context.jobs_path, context.raw_dir / "jobs.jsonl")
        self.assertEqual(context.errors_path, context.raw_dir / "errors.jsonl")
        self.assertEqual(context.manifest_path, context.raw_dir / "manifest.json")
        self.assertEqual(context.quality_path, context.raw_dir / "quality.json")

    def test_prepare_run_context_creates_directories(self) -> None:
        now = datetime(2026, 4, 16, 12, 34, 56)
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            context = prepare_run_context(
                raw_root=base / "data" / "raw",
                processed_root=base / "data" / "processed",
                reports_root=base / "reports",
                now=now,
            )
            self.assertTrue(context.raw_dir.exists())
            self.assertTrue(context.processed_dir.exists())
            self.assertTrue(context.report_dir.exists())

    def test_infer_batch_outputs_from_batch_input_path(self) -> None:
        input_path = Path("data/raw/2026-04-16/batch-20260416-123456/jobs.jsonl")
        outputs = infer_batch_outputs(input_path)

        self.assertEqual(outputs["csv_output"], Path("data/processed/2026-04-16/batch-20260416-123456/jobs.csv"))
        self.assertEqual(outputs["report_output"], Path("reports/daily/2026-04-16/batch-20260416-123456-summary.md"))
        self.assertEqual(outputs["roadmap_output"], Path("reports/daily/2026-04-16/batch-20260416-123456-roadmap.md"))

    def test_infer_batch_outputs_returns_none_for_legacy_path(self) -> None:
        self.assertIsNone(infer_batch_outputs(Path("data/raw/jobs.jsonl")))


if __name__ == "__main__":
    unittest.main()
