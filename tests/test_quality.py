import unittest

from src.quality import build_analyze_quality, build_collect_quality, error_rate, field_coverage, keyword_stats


class QualityTests(unittest.TestCase):
    def test_field_coverage_counts_non_empty_values(self) -> None:
        rows = [
            {"experience_text": "3-5年"},
            {"experience_text": ""},
            {"experience_text": None},
            {"experience_text": "经验不限"},
        ]
        self.assertEqual(field_coverage(rows, "experience_text"), 0.5)

    def test_error_rate_handles_zero_saved_records(self) -> None:
        self.assertEqual(error_rate(saved_count=0, error_count=3), 1.0)
        self.assertEqual(error_rate(saved_count=8, error_count=2), 0.2)

    def test_keyword_stats_counts_saved_and_errors(self) -> None:
        records = [
            {"keyword": "AI Agent"},
            {"keyword": "AI Agent"},
            {"keyword": "RAG"},
        ]
        errors = [
            {"keyword": "AI Agent", "stage": "detail"},
            {"keyword": "Prompt", "stage": "list"},
        ]
        stats = keyword_stats(records, errors)
        self.assertEqual(stats["AI Agent"]["saved"], 2)
        self.assertEqual(stats["AI Agent"]["errors"], 1)
        self.assertEqual(stats["Prompt"]["saved"], 0)
        self.assertEqual(stats["Prompt"]["errors"], 1)

    def test_build_collect_quality_summarizes_counts_and_coverage(self) -> None:
        records = [
            {
                "keyword": "AI Agent",
                "job_title": "工程师",
                "company_name": "公司A",
                "salary_text": "30-40K",
                "experience_text": "3-5年",
                "education_text": "本科",
                "description_text": "负责 Agent 系统开发",
            },
            {
                "keyword": "RAG",
                "job_title": "",
                "company_name": "公司B",
                "salary_text": "",
                "experience_text": "",
                "education_text": "",
                "description_text": "",
            },
        ]
        errors = [
            {"keyword": "AI Agent", "stage": "detail"},
            {"keyword": "Prompt", "stage": "list"},
        ]

        report = build_collect_quality(records, errors)

        self.assertEqual(report["saved_count"], 2)
        self.assertEqual(report["error_count"], 2)
        self.assertEqual(report["error_rate"], 0.5)
        self.assertEqual(report["field_coverage"]["job_title"], 0.5)
        self.assertEqual(report["field_coverage"]["company_name"], 1.0)
        self.assertEqual(report["field_coverage"]["salary_text"], 0.5)
        self.assertEqual(report["field_coverage"]["experience_text"], 0.5)
        self.assertEqual(report["field_coverage"]["education_text"], 0.5)
        self.assertEqual(report["field_coverage"]["description_text"], 0.5)
        self.assertEqual(report["error_stages"]["detail"], 1)
        self.assertEqual(report["keyword_stats"]["AI Agent"]["saved"], 1)
        self.assertEqual(report["keyword_stats"]["Prompt"]["errors"], 1)

    def test_build_analyze_quality_reports_parsed_row_metrics(self) -> None:
        rows = [
            {"job_id": "1", "skill_terms": ["Python", "RAG"], "categories": ["RAG / 知识库"]},
            {"job_id": "2", "skill_terms": [], "categories": []},
        ]
        report = build_analyze_quality(rows)
        self.assertEqual(report["parsed_count"], 2)
        self.assertEqual(report["skill_coverage"], 0.5)
        self.assertEqual(report["category_coverage"], 0.5)


if __name__ == "__main__":
    unittest.main()
