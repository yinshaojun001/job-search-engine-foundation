from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .schemas import ParsedJobRecord


# ── 1. Role layer classification ────────────────────────────────────────────

ROLE_LAYERS: dict[str, list[str]] = {
    "应用开发层": ["AI应用工程师", "Agent开发", "AI全栈", "智能体", "AI Agent工程师"],
    "平台/基础设施层": ["MLOps", "推理优化", "向量数据库", "RAG工程", "LLM平台"],
    "算法/模型层": ["大模型算法", "微调", "RLHF", "预训练", "Fine-tuning"],
    "产品/解决方案层": ["AI产品经理", "解决方案架构师", "AI售前", "AI产品"],
}


def classify_role_layer(job_title: str) -> str:
    for layer, keywords in ROLE_LAYERS.items():
        for kw in keywords:
            if kw in job_title:
                return layer
    return "应用开发层"  # default


# ── 2. Model ecosystem ──────────────────────────────────────────────────────

MODEL_PATTERNS: dict[str, list[str]] = {
    "OpenAI/GPT": ["OpenAI", "GPT-4", "GPT4", "gpt-3", "gpt3"],
    "Claude/Anthropic": ["Claude", "Anthropic"],
    "Gemini/Google": ["Gemini", "Google AI"],
    "通义千问": ["通义千问", "Qwen", "阿里云模型"],
    "文心一言": ["文心一言", "ERNIE", "百度AI"],
    "DeepSeek": ["DeepSeek"],
    "Llama/开源": ["Llama", "Llama2", "Llama3"],
    "Mistral": ["Mistral"],
    "讯飞星火": ["讯飞星火", "星火"],
    "智谱ChatGLM": ["ChatGLM", "智谱", "GLM"],
}


def extract_models(text: str) -> list[str]:
    found = []
    for model, keywords in MODEL_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(model)
    return found


# ── 3. Agent frameworks ─────────────────────────────────────────────────────

FRAMEWORK_PATTERNS: dict[str, list[str]] = {
    "LangChain": ["LangChain"],
    "LangGraph": ["LangGraph"],
    "AutoGen": ["AutoGen"],
    "CrewAI": ["CrewAI"],
    "Dify": ["Dify"],
    "Coze": ["Coze"],
    "LlamaIndex": ["LlamaIndex", "Llama-Index"],
    "Semantic Kernel": ["Semantic Kernel"],
    "MetaGPT": ["MetaGPT"],
    "Flowise": ["Flowise"],
    "n8n": ["n8n"],
    "Haystack": ["Haystack"],
}


def extract_frameworks(text: str) -> list[str]:
    found = []
    for fw, keywords in FRAMEWORK_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(fw)
    return found


# ── 4. RAG / vector stack ───────────────────────────────────────────────────

RAG_PATTERNS: dict[str, list[str]] = {
    "Milvus": ["Milvus"],
    "Pinecone": ["Pinecone"],
    "Weaviate": ["Weaviate"],
    "FAISS": ["FAISS"],
    "Chroma": ["Chroma"],
    "Elasticsearch": ["Elasticsearch", "ES"],
    "pgvector": ["pgvector", "PostgreSQL"],
    "Qdrant": ["Qdrant"],
    "Embedding": ["Embedding", "词向量", "向量化"],
    "Reranker": ["Reranker", "重排", "re-rank"],
}


def extract_rag_stack(text: str) -> list[str]:
    found = []
    for tool, keywords in RAG_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(tool)
    return found


# ── 5. Industry / use-case ──────────────────────────────────────────────────

INDUSTRY_PATTERNS: dict[str, list[str]] = {
    "企业服务/知识库": ["企业知识库", "知识管理", "企业服务", "Copilot", "企业助手", "内部知识"],
    "电商/客服": ["客服", "电商", "售后", "智能客服", "用户服务"],
    "教育/AI助教": ["教育", "AI助教", "学习", "培训", "教学"],
    "金融/投研": ["金融", "投研", "风控", "量化", "银行", "保险", "证券"],
    "游戏/NPC": ["游戏", "NPC", "角色扮演", "娱乐"],
    "医疗/健康": ["医疗", "健康", "医院", "诊断", "药物"],
    "代码/开发工具": ["代码生成", "开发工具", "IDE", "编程助手", "DevOps"],
    "内容/创意": ["内容生成", "营销", "创意", "文本生成", "AIGC"],
    "搜索/问答": ["搜索", "问答", "检索", "知识问答"],
    "办公自动化": ["办公自动化", "RPA", "流程自动化", "OA"],
}


def extract_industries(text: str) -> list[str]:
    found = []
    for ind, keywords in INDUSTRY_PATTERNS.items():
        if any(kw in text for kw in keywords):
            found.append(ind)
    return found


# ── 6. Capability model ─────────────────────────────────────────────────────

CAPABILITY_PATTERNS: dict[str, list[str]] = {
    "Prompt Engineering": ["Prompt", "提示词", "few-shot", "chain-of-thought", "CoT"],
    "Tool Calling": ["Tool Calling", "Function Calling", "工具调用", "函数调用"],
    "Memory Design": ["记忆", "Memory", "上下文管理", "会话管理"],
    "Multi-Agent": ["多智能体", "Multi-Agent", "多Agent", "协作", "multi-agent"],
    "RAG Engineering": ["RAG", "检索增强", "知识库", "向量检索"],
    "Fine-tuning": ["微调", "Fine-tuning", "SFT", "RLHF", "LoRA"],
    "Evaluation": ["评测", "Evaluation", "效果评估", "基准测试", "benchmark"],
    "API/Backend": ["FastAPI", "API设计", "后端开发", "微服务", "Spring"],
    "Deployment": ["Docker", "Kubernetes", "K8s", "vLLM", "部署", "推理服务"],
    "全栈能力": ["全栈", "React", "Next.js", "前端", "Streamlit", "Gradio"],
}


def extract_capabilities(text: str) -> list[str]:
    found = []
    for cap, keywords in CAPABILITY_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(cap)
    return found


# ── 7. Maturity level ───────────────────────────────────────────────────────

def classify_maturity(record: ParsedJobRecord) -> str:
    text = (record.requirement_text or "") + " " + (record.bonus_text or "")
    infra_signals = ["vLLM", "TensorRT", "Kubernetes", "K8s", "推理优化", "模型压缩", "量化"]
    platform_signals = ["AI平台", "中台", "平台化", "基础设施", "MLOps", "数据飞轮"]
    engineering_signals = ["Docker", "部署", "性能优化", "微服务", "生产环境", "高并发"]
    app_signals = ["RAG", "Agent", "Workflow", "LangChain", "Dify", "工具调用"]

    if any(kw in text for kw in platform_signals):
        return "L4: 平台化"
    if any(kw in text for kw in infra_signals):
        return "L3: 工程化"
    if any(kw in text for kw in engineering_signals):
        return "L3: 工程化"
    if any(kw in text for kw in app_signals):
        return "L2: 应用开发"
    return "L1: 概念验证"


# ── Main BI analysis ────────────────────────────────────────────────────────

@dataclass
class BIAnalysis:
    total_jobs: int = 0
    # dimension counters
    role_layer: Counter[str] = field(default_factory=Counter)
    model_ecosystem: Counter[str] = field(default_factory=Counter)
    agent_frameworks: Counter[str] = field(default_factory=Counter)
    rag_stack: Counter[str] = field(default_factory=Counter)
    industries: Counter[str] = field(default_factory=Counter)
    capabilities: Counter[str] = field(default_factory=Counter)
    maturity_levels: Counter[str] = field(default_factory=Counter)
    # existing counters reused
    skill_terms: Counter[str] = field(default_factory=Counter)
    # salary stats
    salary_buckets: Counter[str] = field(default_factory=Counter)
    # exp stats
    exp_buckets: Counter[str] = field(default_factory=Counter)
    # top jobs per industry
    industry_jobs: dict[str, list[str]] = field(default_factory=dict)

    # --- New LLM Dimensions ---
    llm_application_scenarios: Counter[str] = field(default_factory=Counter)
    llm_product_forms: Counter[str] = field(default_factory=Counter)
    llm_core_values: Counter[str] = field(default_factory=Counter)
    
    # --- Engineering Dimensions ---
    llm_orchestration: Counter[str] = field(default_factory=Counter)
    llm_tool_integration: Counter[str] = field(default_factory=Counter)
    llm_memory_storage: Counter[str] = field(default_factory=Counter)
    llm_evaluation: Counter[str] = field(default_factory=Counter)
    
    # --- New LLM Macro Insights ---
    macro_market_direction: str = ""
    macro_product_suggestion: str = ""
    macro_engineering_trends: str = ""
    macro_engineering_suggestions: str = ""

    external_market_doing: str = ""
    external_talent_profile: str = ""
    external_engineering_takeaways: str = ""
    external_top_signals: list[str] = field(default_factory=list)
    external_queries: list[str] = field(default_factory=list)
    external_research_status: str = ""


def _salary_bucket(record: ParsedJobRecord) -> str:
    lo = record.salary_min_k
    hi = record.salary_max_k
    if lo is None or hi is None:
        return "薪资未知"
    mid = (lo + hi) / 2
    if mid < 20:
        return "<20K"
    if mid < 30:
        return "20-30K"
    if mid < 40:
        return "30-40K"
    if mid < 60:
        return "40-60K"
    return "60K+"


def _exp_bucket(record: ParsedJobRecord) -> str:
    lo = record.exp_min_years
    if lo is None:
        return "经验不限/未知"
    if lo == 0:
        return "应届/经验不限"
    if lo <= 1:
        return "1年以下"
    if lo <= 3:
        return "1-3年"
    if lo <= 5:
        return "3-5年"
    return "5年以上"


def run_bi_analysis(records: list[ParsedJobRecord]) -> BIAnalysis:
    result = BIAnalysis(total_jobs=len(records))
    for rec in records:
        full_text = " ".join(filter(None, [rec.job_title, rec.requirement_text, rec.bonus_text]))

        result.role_layer[classify_role_layer(rec.job_title)] += 1

        for m in extract_models(full_text):
            result.model_ecosystem[m] += 1

        for fw in extract_frameworks(full_text):
            result.agent_frameworks[fw] += 1

        for rag in extract_rag_stack(full_text):
            result.rag_stack[rag] += 1

        industries = extract_industries(full_text)
        for ind in industries:
            result.industries[ind] += 1
            result.industry_jobs.setdefault(ind, [])
            if len(result.industry_jobs[ind]) < 3:
                result.industry_jobs[ind].append(f"{rec.job_title} / {rec.company_name}")

        for cap in extract_capabilities(full_text):
            result.capabilities[cap] += 1

        result.maturity_levels[classify_maturity(rec)] += 1
        result.skill_terms.update(rec.skill_terms)
        result.salary_buckets[_salary_bucket(rec)] += 1
        result.exp_buckets[_exp_bucket(rec)] += 1

        # new LLM logic
        if rec.llm_labels:
            scene = rec.llm_labels.get("application_scenario")
            if scene: result.llm_application_scenarios[scene] += 1
            
            form = rec.llm_labels.get("product_form")
            if form: result.llm_product_forms[form] += 1
            
            val = rec.llm_labels.get("core_value")
            if val: result.llm_core_values[val] += 1
            
            orch = rec.llm_labels.get("orchestration")
            if orch: result.llm_orchestration[orch] += 1
            
            tool = rec.llm_labels.get("tool_integration")
            if tool: result.llm_tool_integration[tool] += 1
            
            mem = rec.llm_labels.get("memory_storage")
            if mem: result.llm_memory_storage[mem] += 1
            
            evl = rec.llm_labels.get("evaluation")
            if evl: result.llm_evaluation[evl] += 1
            
            for ts in rec.llm_labels.get("tech_stack", []):
                result.skill_terms[ts] += 1 # Merge LLM tech stack into existing skill terms

    return result
