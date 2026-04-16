import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.run_analyze import main


class RunAnalyzeTests(unittest.TestCase):
    def test_main_writes_high_confidence_and_skill_signal_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            input_path = base / "jobs.jsonl"
            csv_output = base / "processed" / "jobs.csv"
            report_output = base / "reports" / "summary.md"
            roadmap_output = base / "reports" / "roadmap.md"
            input_path.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "job_id": "1",
                                "keyword": "AI Agent",
                                "city": "北京",
                                "job_title": "AI Agent 工程师",
                                "company_name": "甲",
                                "salary_text": "35-50K",
                                "experience_text": "3-5年",
                                "education_text": "本科",
                                "job_url": "https://example.com/1",
                                "description_text": "任职要求：熟悉 Python、RAG、MCP、LangGraph、Docker，可独立完成服务部署。",
                            },
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            {
                                "job_id": "2",
                                "keyword": "AI Agent",
                                "city": "北京",
                                "job_title": "AI Agent 战略顾问",
                                "company_name": "乙",
                                "salary_text": "20-30K",
                                "experience_text": "3-5年",
                                "education_text": "本科",
                                "job_url": "https://example.com/2",
                                "description_text": "任职要求：负责 AI Agent 战略规划与方案宣讲。",
                            },
                            ensure_ascii=False,
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            argv = [
                "run_analyze",
                "--input",
                str(input_path),
                "--csv-output",
                str(csv_output),
                "--report-output",
                str(report_output),
                "--roadmap-output",
                str(roadmap_output),
            ]
            with patch.object(sys, "argv", argv):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            self.assertTrue(csv_output.exists())
            self.assertTrue((csv_output.parent / "high_confidence.jsonl").exists())
            self.assertTrue((csv_output.parent / "skill_signals.json").exists())

            high_confidence_rows = (csv_output.parent / "high_confidence.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(high_confidence_rows), 1)

            skill_signals = json.loads((csv_output.parent / "skill_signals.json").read_text(encoding="utf-8"))
            self.assertEqual(skill_signals["high_confidence_count"], 1)
            self.assertIn("confidence_distribution", skill_signals)


if __name__ == "__main__":
    unittest.main()
