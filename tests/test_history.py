import unittest

from src.history import diff_jobs, render_diff_report
from src.schemas import RawJobRecord


def make_record(job_id: str, *, company: str, keyword: str = 'AI Agent', salary: str = '30-40K') -> RawJobRecord:
    return RawJobRecord(
        job_id=job_id,
        keyword=keyword,
        city='北京',
        job_title=f'{keyword} 工程师',
        company_name=company,
        salary_text=salary,
        experience_text='3-5年',
        education_text='本科',
        job_url=f'https://example.com/{job_id}',
        description_text='任职要求：熟悉 Python、RAG、MCP。',
    )


class HistoryTests(unittest.TestCase):
    def test_diff_jobs_detects_new_removed_and_recurring(self) -> None:
        previous = [
            make_record('1', company='甲公司', keyword='AI Agent'),
            make_record('2', company='乙公司', keyword='RAG'),
        ]
        current = [
            make_record('2', company='乙公司', keyword='RAG'),
            make_record('3', company='甲公司', keyword='AI Agent', salary='50-70K'),
        ]

        diff = diff_jobs(previous, current)

        self.assertEqual([item.job_id for item in diff['new_jobs']], ['3'])
        self.assertEqual([item.job_id for item in diff['removed_jobs']], ['1'])
        self.assertEqual([item.job_id for item in diff['recurring_jobs']], ['2'])
        self.assertEqual(diff['recurring_companies']['乙公司'], 1)
        self.assertEqual(diff['current_keyword_counts']['RAG'], 1)
        self.assertEqual(diff['current_keyword_counts']['AI Agent'], 1)

    def test_render_diff_report_answers_product_questions(self) -> None:
        previous = [
            make_record('1', company='甲公司', keyword='AI Agent', salary='30-40K'),
            make_record('2', company='乙公司', keyword='RAG', salary='20-30K'),
        ]
        current = [
            make_record('2', company='乙公司', keyword='RAG', salary='20-30K'),
            make_record('3', company='甲公司', keyword='AI Agent', salary='50-70K'),
            make_record('4', company='甲公司', keyword='Workflow', salary='35-45K'),
        ]

        report = render_diff_report(diff_jobs(previous, current))

        self.assertIn('## 今日新增了哪些岗位？', report)
        self.assertIn('## 哪些公司连续出现？', report)
        self.assertIn('## 哪些关键词本批次产出更高？', report)
        self.assertIn('## 哪些高薪岗位是新增？', report)
        self.assertIn('甲公司', report)
        self.assertIn('50-70K', report)


if __name__ == '__main__':
    unittest.main()
