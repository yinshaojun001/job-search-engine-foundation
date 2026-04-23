from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from pydantic import BaseModel, Field


JOB_ID_PATTERNS = [
    re.compile(r"/job_detail/([^./?]+)"),
    re.compile(r"[?&]jobId=([^&]+)"),
]


def extract_job_id(job_url: str) -> str:
    for pattern in JOB_ID_PATTERNS:
        match = pattern.search(job_url)
        if match:
            return match.group(1)
    return job_url


def make_fallback_key(job_title: str, company_name: str, salary_text: str, job_url: str) -> str:
    return "||".join(
        [
            (job_title or "").strip(),
            (company_name or "").strip(),
            (salary_text or "").strip(),
            (job_url or "").strip(),
        ]
    )


@dataclass(slots=True)
class RawJobRecord:
    job_id: str
    keyword: str
    city: str
    job_title: str
    company_name: str
    salary_text: str
    experience_text: str
    education_text: str
    job_tags: list[str] = field(default_factory=list)
    job_url: str = ""
    description_text: str = ""
    company_text: str = ""
    crawl_time: str = ""
    page_index: int = 1
    list_rank: int = 1

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "RawJobRecord":
        return cls(**payload)


@dataclass(slots=True)
class ParsedJobRecord:
    job_id: str
    job_title: str
    company_name: str
    job_url: str
    keyword: str
    requirement_text: str
    bonus_text: str
    matched_keywords: list[str] = field(default_factory=list)
    skill_terms: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    salary_text: str = ""
    experience_text: str = ""
    education_text: str = ""
    crawl_time: str = ""
    salary_min_k: int | None = None
    salary_max_k: int | None = None
    salary_months: int | None = None
    exp_min_years: int | None = None
    exp_max_years: int | None = None
    education_level: str = ""
    company_stage: str = ""
    company_size: str = ""
    llm_labels: dict | None = None  # To store the dict form of LLMMicroLabels

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "ParsedJobRecord":
        return cls(**payload)


@dataclass(slots=True)
class CrawlError:
    keyword: str
    stage: str
    error: str
    time: str
    job_url: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

class LLMMicroLabels(BaseModel):
    application_scenario: str = Field(description="应用场景与行业分布，如：金融、医疗、电商客服、企业内部知识库、研发辅助等。")
    product_form: str = Field(description="目标受众与产品形态，如：B端企业服务、C端效率工具、底层 API 服务等。")
    tech_stack: list[str] = Field(description="技术栈与工具链，如：LangChain, Dify, RAG, OpenAI, Llama 等。")
    core_value: str = Field(description="业务痛点与核心价值，如：降本增效、自动化客服响应、提升销售转化率等。")

class LLMMacroInsights(BaseModel):
    market_direction: str = Field(description="当前市场发展方向的详细总结，基于给定的岗位数据。")
    product_suggestion: str = Field(description="团队 Agent 产品落地方向建议：如果团队要自己开发 Agent，应该做成什么样符合市场。")
