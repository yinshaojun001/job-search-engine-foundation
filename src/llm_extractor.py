import json
import os
from pathlib import Path
from openai import OpenAI

from .schemas import ExternalInsights, LLMMicroLabels, LLMMacroInsights, ParsedJobRecord

CACHE_FILE = Path("data/llm_cache.json")

def _get_client() -> OpenAI | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        return None
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    # pydantic/openai 兼容性要求：如果 base_url 为空或 None，不要显式传递该参数
    if not base_url:
        return OpenAI(api_key=api_key)
    return OpenAI(api_key=api_key, base_url=base_url)

def _load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def _save_cache(cache: dict):
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

def extract_micro_labels(record: ParsedJobRecord) -> dict | None:
    client = _get_client()
    if not client:
        return None
        
    cache = _load_cache()
    if record.job_id in cache:
        return cache[record.job_id]

    text_to_analyze = f"Title: {record.job_title}\nCompany: {record.company_name}\nRequirements:\n{record.requirement_text}\nBonus:\n{record.bonus_text}"
    
    model_micro = os.getenv("OPENAI_MODEL_MICRO", "gpt-4o-mini")
    try:
        # DeepSeek 等部分第三方模型可能不支持 beta.chat.completions.parse（Pydantic Response Format 强绑定），
        # 退而求其次使用普通 JSON 模式并让其输出 JSON，或者如果使用 deepseek，由于其不支持 Pydantic Structured Output，
        # 我们需要采用标准 json 输出并手动解析。
        
        # 判断是否使用了非 openai 模型（通过环境变量或名称）
        is_openai = "gpt-" in model_micro.lower() or "o1-" in model_micro.lower() or "o3-" in model_micro.lower()
        
        if is_openai:
            completion = client.beta.chat.completions.parse(
                model=model_micro,
                messages=[
                    {"role": "system", "content": "You are an AI recruitment market analyst. Extract the structured information from the given AI Agent job description."},
                    {"role": "user", "content": text_to_analyze}
                ],
                response_format=LLMMicroLabels,
            )
            result = completion.choices[0].message.parsed.model_dump()
        else:
            # 针对 DeepSeek 等第三方模型，使用标准 API 并在 prompt 中强调 JSON 格式
            system_prompt = (
                "You are an AI recruitment market analyst. Extract the structured information from the given AI Agent job description. "
                "You MUST return ONLY a valid JSON object matching this schema, without any markdown formatting or markdown code blocks:\n"
                "{\n"
                '  "application_scenario": "string (应用场景与行业分布，如：金融、医疗、电商客服、企业内部知识库、研发辅助等)",\n'
                '  "product_form": "string (目标受众与产品形态，如：B端企业服务、C端效率工具、底层 API 服务等)",\n'
                '  "tech_stack": ["string1", "string2"] (技术栈与工具链，如：LangChain, Dify, RAG, OpenAI, Llama 等),\n'
                '  "core_value": "string (业务痛点与核心价值，如：降本增效、自动化客服响应、提升销售转化率等)",\n'
                '  "orchestration": "string (模型编排与调度能力，如：多模型路由、单一基座直连、自建网关等)",\n'
                '  "tool_integration": "string (工具集成与生态对接，如：API集成、ERP对接、RPA结合、沙盒环境等)",\n'
                '  "memory_storage": "string (记忆与存储设计，如：向量数据库、知识图谱、长短时记忆等)",\n'
                '  "evaluation": "string (效果评测与监控体系，如：LLM-as-a-Judge、人工评估、链路追踪等)"\n'
                "}"
            )
            completion = client.chat.completions.create(
                model=model_micro,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text_to_analyze}
                ],
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content
            if not content:
                raise ValueError("Empty response from LLM")
            result = json.loads(content)

        cache[record.job_id] = result
        _save_cache(cache)
        return result
    except Exception as e:
        print(f"LLM extraction failed for job {record.job_id}: {e}")
        return None

def extract_macro_insights(records: list[ParsedJobRecord]) -> LLMMacroInsights | None:
    client = _get_client()
    if not client:
        return None

    # Summarize records to avoid token limits
    summaries = []
    for r in records:
        if r.llm_labels:
            summaries.append(f"- {r.job_title}: Scenario: {r.llm_labels.get('application_scenario')}, Form: {r.llm_labels.get('product_form')}, Pain: {r.llm_labels.get('core_value')}, Orch: {r.llm_labels.get('orchestration')}, Tools: {r.llm_labels.get('tool_integration')}, Mem: {r.llm_labels.get('memory_storage')}, Eval: {r.llm_labels.get('evaluation')}")
    
    if not summaries:
        return None

    prompt = "Analyze the following AI Agent job demands:\n" + "\n".join(summaries[:50]) # limit to 50 for context size
    
    model_macro = os.getenv("OPENAI_MODEL_MACRO", "gpt-4o")
    try:
        is_openai = "gpt-" in model_macro.lower() or "o1-" in model_macro.lower() or "o3-" in model_macro.lower()
        
        if is_openai:
            completion = client.beta.chat.completions.parse(
                model=model_macro,
                messages=[
                    {"role": "system", "content": "You are a senior AI product strategist. Based on the provided job data, summarize the market direction and provide actionable product suggestions for a team building an AI Agent."},
                    {"role": "user", "content": prompt}
                ],
                response_format=LLMMacroInsights,
            )
            return completion.choices[0].message.parsed
        else:
            # 针对 DeepSeek 等第三方模型，使用普通 JSON 输出并手动反序列化为 LLMMacroInsights
            system_prompt = (
                "You are a senior AI product strategist. Based on the provided job data, summarize the market direction and provide actionable product suggestions for a team building an AI Agent. "
                "You MUST return ONLY a valid JSON object matching this schema, without any markdown formatting or markdown code blocks:\n"
                "{\n"
                '  "market_direction": "string (当前市场发展方向的详细总结，基于给定的岗位数据)",\n'
                '  "product_suggestion": "string (团队 Agent 产品落地方向建议：如果团队要自己开发 Agent，应该做成什么样符合市场)",\n'
                '  "engineering_trends": "string (工程化架构演进趋势：总结当前市场对生产级 Agent 的底层架构与工程化要求)",\n'
                '  "engineering_suggestions": "string (团队工程化落地建议：在模型编排、工具集成、记忆存储和评测体系上的具体工程实践建议)"\n'
                "}"
            )
            completion = client.chat.completions.create(
                model=model_macro,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content
            if not content:
                raise ValueError("Empty response from LLM")
            data = json.loads(content)
            return LLMMacroInsights(**data)
            
    except Exception as e:
        print(f"LLM macro extraction failed: {e}")
        return None


def extract_external_insights(raw_texts: list[str], queries: list[str]) -> ExternalInsights | None:
    client = _get_client()
    if not client:
        return None

    merged = "\n\n".join([t for t in raw_texts if t]).strip()
    if not merged:
        return None

    merged = merged[:40000]
    model_macro = os.getenv("OPENAI_MODEL_MACRO", "gpt-4o")
    is_openai = "gpt-" in model_macro.lower() or "o1-" in model_macro.lower() or "o3-" in model_macro.lower()
    try:
        if is_openai:
            completion = client.beta.chat.completions.parse(
                model=model_macro,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a senior AI agent engineering analyst. "
                            "Given community and open-source research text, produce actionable structured insights."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Queries:\n{queries}\n\nRaw research:\n{merged}",
                    },
                ],
                response_format=ExternalInsights,
            )
            return completion.choices[0].message.parsed

        system_prompt = (
            "You are a senior AI agent engineering analyst. "
            "Given community and open-source research text, produce actionable structured insights for agent engineering. "
            "You MUST return ONLY a valid JSON object matching this schema, without any markdown formatting or markdown code blocks:\n"
            "{\n"
            '  "market_doing": "string",\n'
            '  "talent_profile": "string",\n'
            '  "engineering_takeaways": "string",\n'
            '  "top_signals": ["string1", "string2"]\n'
            "}\n"
        )
        completion = client.chat.completions.create(
            model=model_macro,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Queries:\n{queries}\n\nRaw research:\n{merged}"},
            ],
            response_format={"type": "json_object"},
        )
        content = completion.choices[0].message.content
        if not content:
            raise ValueError("Empty response from LLM")
        data = json.loads(content)
        return ExternalInsights(**data)
    except Exception as e:
        print(f"LLM external insights failed: {e}")
        return None
