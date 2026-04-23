import json
import os
from pathlib import Path
from openai import OpenAI

from .schemas import LLMMicroLabels, LLMMacroInsights, ParsedJobRecord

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
        completion = client.beta.chat.completions.parse(
            model=model_micro,
            messages=[
                {"role": "system", "content": "You are an AI recruitment market analyst. Extract the structured information from the given AI Agent job description."},
                {"role": "user", "content": text_to_analyze}
            ],
            response_format=LLMMicroLabels,
        )
        result = completion.choices[0].message.parsed.model_dump()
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
            summaries.append(f"- {r.job_title} ({r.company_name}): Scenario: {r.llm_labels.get('application_scenario')}, Form: {r.llm_labels.get('product_form')}, Pain Points: {r.llm_labels.get('core_value')}")
    
    if not summaries:
        return None

    prompt = "Analyze the following AI Agent job demands:\n" + "\n".join(summaries[:50]) # limit to 50 for context size
    
    model_macro = os.getenv("OPENAI_MODEL_MACRO", "gpt-4o")
    try:
        completion = client.beta.chat.completions.parse(
            model=model_macro,
            messages=[
                {"role": "system", "content": "You are a senior AI product strategist. Based on the provided job data, summarize the market direction and provide actionable product suggestions for a team building an AI Agent."},
                {"role": "user", "content": prompt}
            ],
            response_format=LLMMacroInsights,
        )
        return completion.choices[0].message.parsed
    except Exception as e:
        print(f"LLM macro extraction failed: {e}")
        return None
