from datetime import datetime
from pathlib import Path
import json
import tempfile
import unittest

from src.artifacts import artifact_basename, write_json_artifact, write_text_artifact
from src.collector import BossCollector
from src.schemas import CrawlError


class ArtifactBrowser:
    def open(self) -> None:
        return None

    def close(self) -> None:
        return None

    def prompt_manual_login(self) -> None:
        return None

    def fetch_job_urls(self, *, keyword: str, city_code: str, page_index: int) -> list[str]:
        return ["https://www.zhipin.com/job_detail/fail1.html"]

    def fetch_job_detail(self, job_url: str):
        raise RuntimeError("detail failed")

    def get_debug_snapshot(self) -> dict:
        return {
            "page_title": "测试页面",
            "body_text": "职位详情加载失败前的页面正文",
            "header_excerpt": "职位详情加载失败前的页头摘要",
        }


class ArtifactTests(unittest.TestCase):
    def test_artifact_basename_is_deterministic(self) -> None:
        name = artifact_basename(
            keyword="AI Agent",
            job_id="abc123",
            stage="detail",
            now=datetime(2026, 4, 16, 12, 34, 56),
        )
        self.assertEqual(name, "20260416-123456-detail-AI-Agent-abc123")

    def test_write_text_and_json_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            text_path = base / "sample.txt"
            json_path = base / "sample.json"
            write_text_artifact(text_path, "hello")
            write_json_artifact(json_path, {"ok": True})

            self.assertEqual(text_path.read_text(encoding="utf-8"), "hello")
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["ok"], True)

    def test_collector_writes_error_artifact_on_detail_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            artifact_dir = Path(tmp_dir)
            collector = BossCollector(ArtifactBrowser(), city_code="101010100", artifact_dir=artifact_dir)

            items = list(
                collector.iter_jobs(
                    keywords=["AI Agent"],
                    max_pages=1,
                    max_jobs_per_keyword=10,
                    wait_for_login=False,
                )
            )

            self.assertTrue(any(isinstance(item, CrawlError) for item in items))
            json_files = list(artifact_dir.glob("*.json"))
            text_files = list(artifact_dir.glob("*.txt"))
            self.assertTrue(json_files)
            self.assertTrue(text_files)
            payload = json.loads(json_files[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["stage"], "detail")
            self.assertIn("fail1", payload["job_url"])
            self.assertIn("detail failed", payload["error"])
            self.assertEqual(payload["debug_snapshot"]["page_title"], "测试页面")
            self.assertIn("页头摘要", text_files[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
