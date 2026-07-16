from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .schemas import ParsedJobRecord


# ── 0. AI Product Ecosystem Layer (L0-L4 from image) ───────────────────────

AI_PRODUCT_LAYER_PATTERNS: dict[str, list[str]] = {
    "L0·基础设施": [
        "GPU云", "算力", "NVIDIA", "华为昇腾", "推理集群", "AI infra",
        "MLOps", "模型推理", "vLLM", "TensorRT", "TGI", "Ray", "Triton",
        "向量数据库", "Milvus", "Weaviate", "数据标注", "数据飞轮",
    ],
    "L1·基础模型": [
        "MiniMax", "Kimi", "月之暗面", "零一万物", "阶跃星辰", "百川",
        "DeepSeek", "通义千问", "Qwen", "文心一言", "ERNIE", "讯飞星火",
        "智谱", "ChatGLM", "GLM", "豆包", "混元", "GPT", "Claude",
        "Gemini", "Llama", "Mistral", "Phi", "预训练", "RLHF", "SFT",
        "基座模型", "基础模型", "大模型训练",
    ],
    "L1·基础模型·国家队": [
        "中科院", "国家队", "华为", "百度", "阿里", "腾讯", "字节",
        "中国移动", "中国电信", "国家电网", "政务AI", "央企",
    ],
    "L2·通用平台·Agent平台": [
        "Dify", "Coze", "扣子", "百炼", "ModelScope", "FastGPT",
        "字节AI平台", "AgentForge", "智谱开放平台", "Langfuse",
        "LangSmith", "Flowise", "n8n", "workflow平台", "低代码AI",
        "Agent编排", "AI中台", "大模型平台",
    ],
    "L2·通用平台·浏览器": [
        "AI浏览器", "浏览器插件", "Chrome扩展", "Web Agent",
        "网页自动化", "Browser Use", "Playwright Agent",
    ],
    "L2·开发者工具·Coding Agent": [
        "代码生成", "Copilot", "编程助手", "IDE插件", "Cursor",
        "GitHub Copilot", "AI代码审查", "CodeReview", "代码补全",
        "AI开发工具", "DevOps AI", "CI/CD AI",
    ],
    "L3·C·通用对话": [
        "对话机器人", "AI搜索", "AI问答", "播客", "AI助手",
        "ChatBot", "问答系统", "搜索增强", "对话系统",
    ],
    "L3·C·通用助手": [
        "个人助手", "效率工具", "日程管理", "个人AI", "桌面助手",
        "全能助手", "私人助理", "智能秘书",
    ],
    "L3·C·创作工具": [
        "AIGC", "内容生成", "AI写作", "文案生成", "AI绘画",
        "视频生成", "Sora", "Stable Diffusion", "Midjourney",
        "AI配音", "AI剪辑", "创作者工具", "图文生成",
    ],
    "L3·C·语音应用": [
        "Voice Agent", "语音助手", "语音交互", "TTS", "ASR",
        "实时语音", "语音克隆", "AI电话", "外呼", "语音合成",
    ],
    "L3·C·娱乐陪伴": [
        "情感陪伴", "AI伴侣", "虚拟角色", "角色扮演", "社交AI",
        "游戏NPC", "AI游戏", "互动内容", "数字人", "虚拟偶像",
    ],
    "L3·B·营销客服": [
        "AI营销", "智能客服", "AI客服", "销售AI", "CRM AI",
        "营销自动化", "获客AI", "线索挖掘", "AI外呼", "会话分析",
    ],
    "L3·B·垂直行业": [
        "金融AI", "医疗AI", "法律AI", "教育AI", "AI教育",
        "工业AI", "制造AI", "物流AI", "HR AI", "招聘AI",
        "房产AI", "零售AI", "供应链AI", "审计AI", "合规AI",
    ],
    "L4·终端硬件": [
        "智能硬件", "AI眼镜", "AI耳机", "机器人", "具身智能",
        "边缘计算", "端侧推理", "IoT AI", "嵌入式AI", "端云协同",
    ],
}


def extract_product_layers(text: str) -> list[str]:
    found = []
    for layer, keywords in AI_PRODUCT_LAYER_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(layer)
    return found


# 具体产品/公司识别
AI_PRODUCT_BRAND_PATTERNS: dict[str, list[str]] = {
    # 基模
    "MiniMax": ["MiniMax", "minimax"],
    "Kimi/月之暗面": ["Kimi", "月之暗面", "moonshot"],
    "零一万物": ["零一万物", "Yi-", "01.ai"],
    "阶跃星辰": ["阶跃星辰", "Step-"],
    "百川智能": ["百川", "Baichuan"],
    "DeepSeek": ["DeepSeek", "deepseek"],
    "通义千问/阿里": ["通义千问", "Qwen", "阿里云", "百炼", "ModelScope"],
    "文心一言/百度": ["文心一言", "ERNIE", "百度AI", "文心"],
    "讯飞星火": ["讯飞星火", "星火", "科大讯飞"],
    "智谱AI": ["智谱", "ChatGLM", "GLM", "清言"],
    "豆包/字节": ["豆包", "字节", "ByteDance", "扣子", "Coze"],
    "混元/腾讯": ["混元", "腾讯AI", "腾讯云"],
    "GPT/OpenAI": ["OpenAI", "GPT-4", "GPT4", "ChatGPT"],
    "Claude/Anthropic": ["Claude", "Anthropic"],
    "Gemini/Google": ["Gemini", "Google AI", "Vertex AI"],
    # 平台工具
    "Dify": ["Dify"],
    "Coze/扣子": ["Coze", "扣子"],
    "LangChain": ["LangChain", "LangGraph"],
    "AutoGen/微软": ["AutoGen", "Microsoft AI", "Azure AI", "Semantic Kernel"],
    "CrewAI": ["CrewAI"],
    "MetaGPT": ["MetaGPT"],
    # 垂类产品
    "Cursor/AI编程": ["Cursor", "GitHub Copilot", "Codeium", "Tabnine"],
    "Perplexity/AI搜索": ["Perplexity", "AI搜索", "搜索引擎AI"],
    "数字人": ["数字人", "虚拟人", "虚拟偶像", "HeyGen", "D-ID"],
}


def extract_product_brands(text: str) -> list[str]:
    found = []
    for brand, keywords in AI_PRODUCT_BRAND_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(brand)
    return found


# ── 1. Role layer classification ────────────────────────────────────────────

# ── 8. 公司用 AI 在做什么（业务意图分类）─────────────────────────────────────

AI_BUSINESS_INTENT_PATTERNS: dict[str, list[str]] = {
    "智能客服/售后": [
        "智能客服", "AI客服", "客服机器人", "售后", "用户咨询", "问题解答",
        "工单", "客诉", "坐席", "外呼", "呼叫中心",
    ],
    "营销获客/销售": [
        "营销", "获客", "销售转化", "线索", "广告投放", "个性化推荐",
        "用户增长", "拉新", "留存", "转化率", "ROI",
    ],
    "内容生成/AIGC": [
        "内容生成", "文案生成", "AI写作", "图文生成", "视频生成",
        "AIGC", "营销素材", "短视频", "创意内容", "批量生成",
    ],
    "企业知识库/问答": [
        "企业知识库", "知识管理", "内部文档", "知识问答", "知识图谱",
        "企业Copilot", "内部助手", "FAQ", "文档问答", "知识检索",
    ],
    "代码辅助/研发提效": [
        "代码生成", "编程助手", "研发效能", "代码审查", "自动化测试",
        "DevOps", "CI/CD", "开发提效", "代码补全", "IDE",
    ],
    "数据分析/决策辅助": [
        "数据分析", "智能报表", "BI", "数据洞察", "辅助决策",
        "数据挖掘", "预测分析", "风控", "量化", "投研",
    ],
    "搜索/信息检索": [
        "AI搜索", "语义搜索", "智能搜索", "搜索引擎", "信息检索",
        "向量搜索", "混合检索", "搜索优化",
    ],
    "流程自动化/RPA": [
        "流程自动化", "RPA", "办公自动化", "自动化处理", "智能审核",
        "文档处理", "合同审查", "OA", "审批流", "自动填报",
    ],
    "教育/培训/陪练": [
        "AI教育", "个性化学习", "智能辅导", "AI陪练", "培训",
        "口语练习", "题库", "自适应学习", "教学助手",
    ],
    "医疗/健康": [
        "医疗AI", "辅助诊断", "健康管理", "药物研发", "医学影像",
        "病历", "问诊", "健康咨询", "医学知识",
    ],
    "数字人/虚拟角色": [
        "数字人", "虚拟主播", "虚拟偶像", "AI主播", "情感陪伴",
        "角色扮演", "虚拟人", "AI伴侣", "NPC",
    ],
    "多模态/语音交互": [
        "语音识别", "语音合成", "TTS", "ASR", "多模态", "图像理解",
        "语音交互", "实时语音", "Voice Agent", "视觉理解",
    ],
    "Agent工作流/自动化": [
        "Agent工作流", "自主Agent", "任务规划", "工具调用", "多Agent",
        "自动化工作流", "任务分解", "智能体协作", "workflow",
    ],
}


def extract_business_intents(text: str) -> list[str]:
    found = []
    for intent, keywords in AI_BUSINESS_INTENT_PATTERNS.items():
        if any(kw in text for kw in keywords):
            found.append(intent)
    return found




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
    # AI product ecosystem L0-L4
    product_layers: Counter[str] = field(default_factory=Counter)
    product_brands: Counter[str] = field(default_factory=Counter)
    # jobs per product layer
    layer_jobs: dict[str, list[str]] = field(default_factory=dict)
    # 公司用 AI 在做什么（业务意图）
    business_intents: Counter[str] = field(default_factory=Counter)
    intent_samples: dict[str, list[str]] = field(default_factory=dict)
    # 覆盖公司数
    unique_companies: set[str] = field(default_factory=set)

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
        if rec.company_name:
            result.unique_companies.add(rec.company_name.strip())

        # product ecosystem L0-L4
        for layer in extract_product_layers(full_text):
            result.product_layers[layer] += 1
            result.layer_jobs.setdefault(layer, [])
            if len(result.layer_jobs[layer]) < 4:
                result.layer_jobs[layer].append(f"{rec.job_title} @ {rec.company_name}")

        for brand in extract_product_brands(full_text):
            result.product_brands[brand] += 1

        # 业务意图：公司用 AI 在做什么
        for intent in extract_business_intents(full_text):
            result.business_intents[intent] += 1
            result.intent_samples.setdefault(intent, [])
            if len(result.intent_samples[intent]) < 3:
                result.intent_samples[intent].append(f"{rec.job_title} @ {rec.company_name}")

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
