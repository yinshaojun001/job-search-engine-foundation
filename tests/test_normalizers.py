import unittest

from src.normalizers import normalize_company_text, parse_education_text, parse_experience_text, parse_salary_text
from src.parser import parse_raw_job
from src.schemas import RawJobRecord


class NormalizerTests(unittest.TestCase):
    def test_parse_salary_text_with_salary_months(self) -> None:
        result = parse_salary_text("30-40K·15薪")
        self.assertEqual(result["salary_min_k"], 30)
        self.assertEqual(result["salary_max_k"], 40)
        self.assertEqual(result["salary_months"], 15)

    def test_parse_salary_text_without_salary_months(self) -> None:
        result = parse_salary_text("15-20K")
        self.assertEqual(result["salary_min_k"], 15)
        self.assertEqual(result["salary_max_k"], 20)
        self.assertIsNone(result["salary_months"])

    def test_parse_experience_text_year_range(self) -> None:
        result = parse_experience_text("3-5年")
        self.assertEqual(result["exp_min_years"], 3)
        self.assertEqual(result["exp_max_years"], 5)

    def test_parse_experience_text_unlimited(self) -> None:
        result = parse_experience_text("经验不限")
        self.assertIsNone(result["exp_min_years"])
        self.assertIsNone(result["exp_max_years"])

    def test_parse_education_text(self) -> None:
        result = parse_education_text("本科")
        self.assertEqual(result["education_level"], "本科")

    def test_normalize_company_text_keeps_missing_values_safe(self) -> None:
        result = normalize_company_text("")
        self.assertEqual(result["company_stage"], "")
        self.assertEqual(result["company_size"], "")

    def test_parse_raw_job_fills_normalized_fields_from_description_when_raw_meta_missing(self) -> None:
        record = RawJobRecord(
            job_id="1",
            keyword="AI Agent",
            city="北京",
            job_title="AI Agent 工程师",
            company_name="测试公司",
            salary_text="30-40K·15薪",
            experience_text="",
            education_text="",
            company_text="测试公司 未融资 100-499人",
            job_url="https://example.com/job/1",
            description_text="""
岗位职责：负责 Agent 系统开发。
任职要求：3年以上 Python / RAG 经验，本科及以上学历。
""".strip(),
        )

        parsed = parse_raw_job(record)

        self.assertEqual(parsed.salary_min_k, 30)
        self.assertEqual(parsed.salary_max_k, 40)
        self.assertEqual(parsed.salary_months, 15)
        self.assertEqual(parsed.exp_min_years, 3)
        self.assertIsNone(parsed.exp_max_years)
        self.assertEqual(parsed.education_level, "本科")
        self.assertEqual(parsed.company_stage, "未融资")
        self.assertEqual(parsed.company_size, "100-499人")


if __name__ == "__main__":
    unittest.main()
