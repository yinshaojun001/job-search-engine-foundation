from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from urllib.parse import urljoin, urlparse, urlunparse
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


def normalize_job_url(job_url: str, *, base_url: str = "https://www.zhipin.com") -> str:
    absolute = urljoin(base_url, job_url or "")
    job_id = extract_job_id(absolute)
    if job_id and job_id != absolute:
        parsed_base = urlparse(base_url)
        return urlunparse((parsed_base.scheme, parsed_base.netloc, f"/job_detail/{job_id}.html", "", "", ""))
    parsed = urlparse(absolute)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))


def make_fallback_key(job_title: str, company_name: str, salary_text: str, job_url: str) -> str:
    return "||".join(
        [
            (job_title or "").strip(),
            (company_name or "").strip(),
            (salary_text or "").strip(),
            (job_url or "").strip(),
        ]
    )


def build_content_dedupe_key(
    *,
    job_title: str,
    company_name: str,
    salary_text: str,
    description_text: str,
) -> str:
    def normalize(value: str) -> str:
        compact = re.sub(r"\s+", " ", (value or "").strip().lower())
        return compact

    description_head = normalize(description_text)[:200]
    return "||".join(
        [
            normalize(job_title),
            normalize(company_name),
            normalize(salary_text),
            description_head,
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
    
    # --- Engineering Dimensions ---
    orchestration: str = Field(default="未知", description="模型编排与调度能力，如：多模型路由、单一基座直连、自建网关等。")
    tool_integration: str = Field(default="未知", description="工具集成与生态对接，如：API集成、ERP对接、RPA结合、沙盒环境等。")
    memory_storage: str = Field(default="未知", description="记忆与存储设计，如：向量数据库、知识图谱、长短时记忆等。")
    evaluation: str = Field(default="未知", description="效果评测与监控体系，如：LLM-as-a-Judge、人工评估、链路追踪等。")

class LLMMacroInsights(BaseModel):
    market_direction: str = Field(description="当前市场发展方向的详细总结，基于给定的岗位数据。")
    product_suggestion: str = Field(description="团队 Agent 产品落地方向建议：如果团队要自己开发 Agent，应该做成什么样符合市场。")
    
    # --- Engineering Dimensions ---
    engineering_trends: str = Field(default="", description="工程化架构演进趋势：总结当前市场对生产级 Agent 的底层架构与工程化要求。")
    engineering_suggestions: str = Field(default="", description="团队工程化落地建议：在模型编排、工具集成、记忆存储和评测体系上的具体工程实践建议。")


class ExternalInsights(BaseModel):
    market_doing: str = Field(description="市场在做什么产品/能力模块。")
    talent_profile: str = Field(description="市场需要什么样的人才（工程能力画像）。")
    engineering_takeaways: str = Field(description="对团队 Agent 工程化落地的可执行建议，包含优先级。")
    top_signals: list[str] = Field(default_factory=list, description="外部信号点（热点能力/风险事件/关键趋势）。")
