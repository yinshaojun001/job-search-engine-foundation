# AI Agent Market Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate an LLM extraction pipeline to process JD texts for semantic micro-labels and macro market insights, and display them in the BI dashboard.

**Architecture:** Add `src/llm_extractor.py` for OpenAI-based data extraction with Pydantic structured output. Update `run_analyze.py` to invoke this extractor and pass results to `bi_analyzer.py` and `bi_report.py`. The BI report will include new charts and a dedicated section for LLM macro insights.

**Tech Stack:** Python 3.10+, `openai`, `pydantic`, HTML/Chart.js

---

### Task 1: Add dependencies and configuration

**Files:**
- Modify: `requirements.txt`
- Modify: `.env.example`

- [ ] **Step 1: Add `openai` and `pydantic` to requirements**

```text
playwright>=1.53,<2.0
openai>=1.0.0
pydantic>=2.0.0
```

- [ ] **Step 2: Add OpenAI env vars to `.env.example`**

```text
# Optional runtime knobs for local execution. Current code still prefers CLI flags,
# but these variables document the intended configuration surface.

BOSS_BASE_URL=https://www.zhipin.com
BOSS_CITY_CODE=101010100
BOSS_WAIT_SECONDS=1.0
BOSS_BROWSER_MODE=persistent
BOSS_HEADLESS=false
BOSS_USER_DATA_DIR=.boss_profile

# LLM Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
```

- [ ] **Step 3: Commit**

```bash
git add requirements.txt .env.example
git commit -m "chore: add openai and pydantic dependencies"
```

---

### Task 2: Define LLM schemas in `src/schemas.py`

**Files:**
- Modify: `src/schemas.py`

- [ ] **Step 1: Add LLM models to `schemas.py`**

Add these imports at the top:
```python
from pydantic import BaseModel, Field
```

Add these classes at the bottom of the file:
```python
class LLMMicroLabels(BaseModel):
    application_scenario: str = Field(description="应用场景与行业分布，如：金融、医疗、电商客服、企业内部知识库、研发辅助等。")
    product_form: str = Field(description="目标受众与产品形态，如：B端企业服务、C端效率工具、底层 API 服务等。")
    tech_stack: list[str] = Field(description="技术栈与工具链，如：LangChain, Dify, RAG, OpenAI, Llama 等。")
    core_value: str = Field(description="业务痛点与核心价值，如：降本增效、自动化客服响应、提升销售转化率等。")

class LLMMacroInsights(BaseModel):
    market_direction: str = Field(description="当前市场发展方向的详细总结，基于给定的岗位数据。")
    product_suggestion: str = Field(description="团队 Agent 产品落地方向建议：如果团队要自己开发 Agent，应该做成什么样符合市场。")
```

- [ ] **Step 2: Update `ParsedJobRecord` to hold micro labels**

Modify the `ParsedJobRecord` class to include `llm_labels`:

```python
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
```

- [ ] **Step 3: Commit**

```bash
git add src/schemas.py
git commit -m "feat: add LLM schemas to ParsedJobRecord"
```

---

### Task 3: Implement `src/llm_extractor.py`

**Files:**
- Create: `src/llm_extractor.py`

- [ ] **Step 1: Write the implementation**

```python
import json
import os
from pathlib import Path
from openai import OpenAI
from pydantic import BaseModel

from .schemas import LLMMicroLabels, LLMMacroInsights, ParsedJobRecord

CACHE_FILE = Path("data/llm_cache.json")

def _get_client() -> OpenAI | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        return None
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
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
    
    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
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
    
    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o",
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
```

- [ ] **Step 2: Commit**

```bash
git add src/llm_extractor.py
git commit -m "feat: implement LLM semantic extractor"
```

---

### Task 4: Update `src/bi_analyzer.py`

**Files:**
- Modify: `src/bi_analyzer.py`

- [ ] **Step 1: Update `BIAnalysis` model**

Add macro insights and new counters to `BIAnalysis`. Find `@dataclass class BIAnalysis:` and update it:

```python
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
    
    # --- New LLM Macro Insights ---
    macro_market_direction: str = ""
    macro_product_suggestion: str = ""
```

- [ ] **Step 2: Update `run_bi_analysis` function**

In `run_bi_analysis`, add the extraction of the new LLM labels. Inside the loop `for rec in records:`:

```python
        # existing logic ...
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
            
            for ts in rec.llm_labels.get("tech_stack", []):
                result.skill_terms[ts] += 1 # Merge LLM tech stack into existing skill terms
```

- [ ] **Step 3: Commit**

```bash
git add src/bi_analyzer.py
git commit -m "feat: add LLM dimensions to BIAnalysis"
```

---

### Task 5: Update `src/run_analyze.py`

**Files:**
- Modify: `src/run_analyze.py`

- [ ] **Step 1: Integrate `llm_extractor`**

Add import at the top:
```python
from .llm_extractor import extract_micro_labels, extract_macro_insights
from dotenv import load_dotenv
```

Before parsing jobs, load `.env` (add at the top of `main()`):
```python
    load_dotenv()
    args = build_parser().parse_args()
```

After `parsed_records = parse_jobs(raw_records)`:
```python
    print("Extracting LLM micro labels...")
    for record in parsed_records:
        labels = extract_micro_labels(record)
        if labels:
            record.llm_labels = labels
```

After `bi_analysis = run_bi_analysis(parsed_records)`:
```python
    print("Extracting LLM macro insights...")
    macro_insights = extract_macro_insights(parsed_records)
    if macro_insights:
        bi_analysis.macro_market_direction = macro_insights.market_direction
        bi_analysis.macro_product_suggestion = macro_insights.product_suggestion
```

- [ ] **Step 2: Update CSV writing to include LLM labels**

Update the `write_csv` block:
```python
    write_csv(
        csv_output,
        rows := [
            {
                **record.to_dict(),
                "matched_keywords": " | ".join(record.matched_keywords),
                "skill_terms": " | ".join(record.skill_terms),
                "categories": " | ".join(record.categories),
                "llm_labels": str(record.llm_labels) if record.llm_labels else "",
            }
            for record in parsed_records
        ],
    )
```

- [ ] **Step 3: Commit**

```bash
git add src/run_analyze.py
git commit -m "feat: integrate LLM extraction in run_analyze"
```

---

### Task 6: Update `src/bi_report.py`

**Files:**
- Modify: `src/bi_report.py`

- [ ] **Step 1: Add HTML rendering for LLM Macro Insights**

Inside `render_bi_html`, add chart rendering for the new dimensions:

```python
    # LLM Dimensions
    scene_labels, scene_values = _counter_to_chart_data(bi.llm_application_scenarios, 10)
    form_labels, form_values = _counter_to_chart_data(bi.llm_product_forms, 10)
    val_labels, val_values = _counter_to_chart_data(bi.llm_core_values, 10)

    # Append to charts_html
    charts_html += _doughnut_chart("chartLLMScene", "🌟 LLM 提取：应用场景", scene_labels, scene_values)
    charts_html += _multi_bar_chart("chartLLMForm", "📱 LLM 提取：产品形态", form_labels, form_values)
    charts_html += _multi_bar_chart("chartLLMValue", "🎯 LLM 提取：核心价值痛点", val_labels, val_values)
```

Add a new section for Macro Insights before `<h2 class="section-title">💡 市场洞察摘要</h2>`:

```python
    macro_html = ""
    if bi.macro_market_direction or bi.macro_product_suggestion:
        macro_html = f"""
        <h2 class="section-title">🚀 团队 Agent 落地方向建议 (LLM 深度洞察)</h2>
        <div style="background: #1e1e2f; border-radius: 12px; padding: 24px; margin-bottom: 28px; line-height: 1.6; color: #ddd;">
            <h3 style="color: #4F8EF7; margin-bottom: 12px; font-size: 1.1rem;">📈 当前市场发展方向</h3>
            <p style="margin-bottom: 20px; white-space: pre-wrap;">{bi.macro_market_direction}</p>
            <h3 style="color: #43C59E; margin-bottom: 12px; font-size: 1.1rem;">🎯 团队产品建议 (我们应该做成什么样)</h3>
            <p style="white-space: pre-wrap;">{bi.macro_product_suggestion}</p>
        </div>
        """
```

Include `macro_html` in the final template string, right before `<h2 class="section-title">💡 市场洞察摘要</h2>`:

```python
{macro_html}
<h2 class="section-title">💡 市场洞察摘要</h2>
```

- [ ] **Step 2: Commit**

```bash
git add src/bi_report.py
git commit -m "feat: render LLM insights and charts in BI dashboard"
```
