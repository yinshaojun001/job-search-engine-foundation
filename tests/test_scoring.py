import unittest

from src.scoring import explain_score, rank_jobs, score_job
from src.schemas import ParsedJobRecord


def make_record(
    *,
    title: str = 'AI Agent 工程师',
    company: str = '测试公司',
    salary_text: str = '30-40K',
    salary_min_k: int | None = 30,
    salary_max_k: int | None = 40,
    skill_terms: list[str] | None = None,
    matched_keywords: list[str] | None = None,
    requirement_text: str = '熟悉 Python、RAG、MCP。',
) -> ParsedJobRecord:
    return ParsedJobRecord(
        job_id=title,
        job_title=title,
        company_name=company,
        job_url=f'https://example.com/{title}',
        keyword='AI Agent',
        requirement_text=requirement_text,
        bonus_text='',
        matched_keywords=matched_keywords or ['AI Agent'],
        skill_terms=skill_terms or ['Python', 'RAG', 'MCP'],
        categories=['Agent / Workflow 编排', '工程落地能力'],
        salary_text=salary_text,
        salary_min_k=salary_min_k,
        salary_max_k=salary_max_k,
        experience_text='3-5年',
        education_text='本科',
    )


class ScoringTests(unittest.TestCase):
    def test_high_salary_increases_total_score(self) -> None:
        low = score_job(make_record(title='低薪岗位', salary_text='15-20K', salary_min_k=15, salary_max_k=20))
        high = score_job(make_record(title='高薪岗位', salary_text='40-60K', salary_min_k=40, salary_max_k=60))
        self.assertGreater(high['salary_score'], low['salary_score'])
        self.assertGreater(high['total_score'], low['total_score'])

    def test_engineering_signals_raise_engineering_score(self) -> None:
        weak = score_job(
            make_record(
                title='概念岗位',
                skill_terms=['AI Agent'],
                matched_keywords=['AI Agent'],
                requirement_text='负责 AI Agent 能力建设。',
            )
        )
        strong = score_job(
            make_record(
                title='工程岗位',
                skill_terms=['Python', 'RAG', 'MCP', 'LangGraph', 'Docker'],
                matched_keywords=['AI Agent', 'RAG', 'MCP'],
                requirement_text='熟悉 Python、RAG、MCP、LangGraph、Docker。',
            )
        )
        self.assertGreater(strong['engineering_score'], weak['engineering_score'])
        self.assertGreater(strong['total_score'], weak['total_score'])

    def test_buzzword_heavy_jobs_are_penalized(self) -> None:
        buzzword = score_job(
            make_record(
                title='Buzzword 岗位',
                salary_text='40-50K',
                salary_min_k=40,
                salary_max_k=50,
                skill_terms=['AI Agent', 'Agent', 'LLM', 'Workflow'],
                matched_keywords=['AI Agent', 'LLM', 'Workflow'],
                requirement_text='负责 Agent 战略、AI 能力建设和业务创新。',
            )
        )
        grounded = score_job(
            make_record(
                title='扎实工程岗位',
                salary_text='40-50K',
                salary_min_k=40,
                salary_max_k=50,
                skill_terms=['Python', 'RAG', 'MCP', 'Docker'],
                matched_keywords=['AI Agent', 'RAG', 'MCP'],
                requirement_text='熟悉 Python、RAG、MCP、Docker 并可独立落地服务。',
            )
        )
        self.assertLess(buzzword['total_score'], grounded['total_score'])
        self.assertGreater(buzzword['buzzword_penalty'], 0)

    def test_explain_score_returns_human_readable_reasons(self) -> None:
        record = make_record(
            title='高薪工程岗位',
            salary_text='45-60K',
            salary_min_k=45,
            salary_max_k=60,
            skill_terms=['Python', 'RAG', 'MCP', 'LangGraph', 'Docker'],
            matched_keywords=['AI Agent', 'RAG', 'MCP'],
            requirement_text='熟悉 Python、RAG、MCP、LangGraph、Docker。',
        )
        explanation = explain_score(record, score_job(record))
        self.assertTrue(any('高薪' in item for item in explanation))
        self.assertTrue(any('工程' in item or '技术栈' in item for item in explanation))

    def test_rank_jobs_orders_records_by_total_score(self) -> None:
        ranked = rank_jobs(
            [
                make_record(title='普通岗位', salary_text='20-25K', salary_min_k=20, salary_max_k=25),
                make_record(title='优先岗位', salary_text='45-60K', salary_min_k=45, salary_max_k=60, skill_terms=['Python', 'RAG', 'MCP', 'Docker']),
            ]
        )
        self.assertEqual(ranked[0]['record'].job_title, '优先岗位')
        self.assertGreaterEqual(ranked[0]['score']['total_score'], ranked[1]['score']['total_score'])


if __name__ == '__main__':
    unittest.main()
