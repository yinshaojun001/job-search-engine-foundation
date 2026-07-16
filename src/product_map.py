"""产品图谱生成器 — 按公司聚合岗位，规则+LLM双引擎分析，输出可搜索的产品目录页面"""
from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .bi_analyzer import (
    AI_PRODUCT_LAYER_PATTERNS,
    AI_PRODUCT_BRAND_PATTERNS,
    AI_BUSINESS_INTENT_PATTERNS,
    FRAMEWORK_PATTERNS,
    extract_product_layers,
    extract_product_brands,
    extract_business_intents,
    extract_capabilities,
    extract_industries,
)
from .schemas import ParsedJobRecord

LAYER_COLORS = {
    "L0·基础设施":           "#6B7280",
    "L1·基础模型":           "#3B82F6",
    "L1·基础模型·国家队":    "#1D4ED8",
    "L2·通用平台·Agent平台": "#8B5CF6",
    "L2·通用平台·浏览器":    "#7C3AED",
    "L2·开发者工具·Coding Agent": "#EC4899",
    "L3·C·通用对话":         "#10B981",
    "L3·C·通用助手":         "#059669",
    "L3·C·创作工具":         "#F59E0B",
    "L3·C·语音应用":         "#EF4444",
    "L3·C·娱乐陪伴":         "#F97316",
    "L3·B·营销客服":         "#06B6D4",
    "L3·B·垂直行业":         "#0EA5E9",
    "L4·终端硬件":           "#84CC16",
}

INTENT_COLORS = [
    "#4F8EF7", "#43C59E", "#F7A24F", "#E05C5C", "#A78BFA",
    "#60C8E8", "#F97316", "#22D3EE", "#A3E635", "#FB7185",
    "#818CF8", "#34D399", "#FBBF24", "#C084FC",
]


@dataclass
class CompanyProfile:
    company_name: str
    job_count: int = 0
    job_titles: list[str] = field(default_factory=list)
    product_layers: list[str] = field(default_factory=list)
    product_brands: list[str] = field(default_factory=list)
    business_intents: list[str] = field(default_factory=list)
    capabilities: list[str] = field(default_factory=list)
    industries: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    salary_range: str = ""
    # LLM 生成
    ai_summary: str = ""
    ai_product_direction: str = ""
    ai_tech_highlights: str = ""


def _extract_frameworks(text: str) -> list[str]:
    found = []
    for fw, keywords in FRAMEWORK_PATTERNS.items():
        if any(kw.lower() in text.lower() for kw in keywords):
            found.append(fw)
    return found


def _salary_range(records: list[ParsedJobRecord]) -> str:
    salaries = [(r.salary_min_k, r.salary_max_k) for r in records if r.salary_min_k and r.salary_max_k]
    if not salaries:
        return ""
    lo = min(s[0] for s in salaries)
    hi = max(s[1] for s in salaries)
    return f"{lo}-{hi}K"


def build_company_profiles(records: list[ParsedJobRecord]) -> list[CompanyProfile]:
    """按公司聚合岗位，用规则提取标签"""
    company_map: dict[str, list[ParsedJobRecord]] = defaultdict(list)
    for rec in records:
        name = (rec.company_name or "").strip()
        if name:
            company_map[name].append(rec)

    profiles = []
    for company_name, recs in sorted(company_map.items(), key=lambda x: -len(x[1])):
        full_text = " ".join(
            " ".join(filter(None, [r.job_title, r.requirement_text, r.bonus_text]))
            for r in recs
        )
        titles = list({r.job_title for r in recs if r.job_title})[:6]

        layers = list(dict.fromkeys(extract_product_layers(full_text)))
        brands = list(dict.fromkeys(extract_product_brands(full_text)))
        intents = list(dict.fromkeys(extract_business_intents(full_text)))
        caps = list(dict.fromkeys(extract_capabilities(full_text)))
        inds = list(dict.fromkeys(extract_industries(full_text)))
        fws = list(dict.fromkeys(_extract_frameworks(full_text)))

        profiles.append(CompanyProfile(
            company_name=company_name,
            job_count=len(recs),
            job_titles=titles,
            product_layers=layers[:4],
            product_brands=brands[:5],
            business_intents=intents[:5],
            capabilities=caps[:5],
            industries=inds[:3],
            frameworks=fws[:5],
            salary_range=_salary_range(recs),
        ))
    return profiles


def enrich_with_llm(profiles: list[CompanyProfile], *, top_n: int = 80, cache_path: Path = Path("data/product_map_cache.json")) -> list[CompanyProfile]:
    """用 DeepSeek 对 top_n 家公司补充自然语言描述"""
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL_MICRO", "deepseek-chat")
    if not api_key:
        print("[product_map] 无 API key，跳过 LLM 补充")
        return profiles

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)

    # 读取缓存
    cache: dict = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    to_enrich = [p for p in profiles if p.job_count >= 2][:top_n]
    enriched = 0

    for p in to_enrich:
        if p.company_name in cache:
            d = cache[p.company_name]
            p.ai_summary = d.get("summary", "")
            p.ai_product_direction = d.get("product_direction", "")
            p.ai_tech_highlights = d.get("tech_highlights", "")
            continue

        prompt = f"""分析这家公司在 AI 领域的产品方向，用中文简洁回答，返回 JSON。

公司：{p.company_name}
岗位数：{p.job_count}
招聘岗位：{', '.join(p.job_titles[:4])}
产品层级：{', '.join(p.product_layers[:3])}
业务意图：{', '.join(p.business_intents[:4])}
技术栈：{', '.join(p.frameworks[:4] + p.capabilities[:3])}
行业：{', '.join(p.industries[:3])}

返回格式（纯 JSON，不要 markdown）：
{{"summary": "一句话说这家公司在用AI做什么（15字内）", "product_direction": "产品方向描述（30字内）", "tech_highlights": "技术亮点（20字内）"}}"""

        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.3,
            )
            raw = resp.choices[0].message.content or ""
            # 提取 JSON
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                d = json.loads(raw[start:end])
                p.ai_summary = d.get("summary", "")
                p.ai_product_direction = d.get("product_direction", "")
                p.ai_tech_highlights = d.get("tech_highlights", "")
                cache[p.company_name] = d
                enriched += 1
                if enriched % 10 == 0:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"[product_map] LLM 分析进度: {enriched}/{len(to_enrich)}")
        except Exception as e:
            print(f"[product_map] LLM 分析失败 {p.company_name}: {e}")

        time.sleep(0.3)

    # 最终保存缓存
    if enriched > 0:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[product_map] LLM 分析完成，共 {enriched} 家公司")

    return profiles


def _tag(text: str, color: str) -> str:
    return f'<span class="tag" style="background:{color}22;color:{color};border-color:{color}44">{text}</span>'


def _company_card(p: CompanyProfile, idx: int) -> str:
    # 层级标签
    layer_tags = "".join(_tag(l, LAYER_COLORS.get(l, "#4F8EF7")) for l in p.product_layers[:2])
    # 意图标签
    intent_tags = "".join(_tag(i, INTENT_COLORS[j % len(INTENT_COLORS)]) for j, i in enumerate(p.business_intents[:3]))
    # 框架标签
    fw_tags = "".join(f'<span class="fw-tag">{fw}</span>' for fw in p.frameworks[:4])
    # AI 描述
    ai_block = ""
    if p.ai_summary:
        ai_block = f"""
<div class="ai-desc">
  <span class="ai-badge">AI 分析</span>
  <strong>{p.ai_summary}</strong>
  {"<p>" + p.ai_product_direction + "</p>" if p.ai_product_direction else ""}
  {"<p class='tech'>" + p.ai_tech_highlights + "</p>" if p.ai_tech_highlights else ""}
</div>"""
    else:
        # 规则生成描述
        rule_desc = "、".join(p.business_intents[:2]) if p.business_intents else "AI 能力建设"
        ai_block = f'<div class="ai-desc rule-desc"><span class="rule-badge">规则</span> 主要方向：{rule_desc}</div>'

    # 岗位列表
    titles_html = "".join(f"<li>{t}</li>" for t in p.job_titles[:4])
    salary_html = f'<span class="salary">{p.salary_range}</span>' if p.salary_range else ""

    # 搜索用数据属性
    search_data = " ".join(filter(None, [
        p.company_name,
        " ".join(p.product_layers),
        " ".join(p.business_intents),
        " ".join(p.frameworks),
        p.ai_summary,
        p.ai_product_direction,
    ])).lower()

    return f"""
<div class="company-card" data-search="{search_data}" data-layer="{p.product_layers[0] if p.product_layers else ''}" data-count="{p.job_count}">
  <div class="card-header">
    <div>
      <div class="company-name">{p.company_name}</div>
      <div class="job-count">{p.job_count} 个在招岗位 {salary_html}</div>
    </div>
    <div class="rank">#{idx+1}</div>
  </div>
  <div class="tags-row">{layer_tags}{intent_tags}</div>
  {ai_block}
  <div class="fw-row">{fw_tags}</div>
  <ul class="job-list">{titles_html}</ul>
</div>"""


def render_product_map_html(profiles: list[CompanyProfile]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_companies = len(profiles)
    total_jobs = sum(p.job_count for p in profiles)
    ai_analyzed = sum(1 for p in profiles if p.ai_summary)

    cards_html = "\n".join(_company_card(p, i) for i, p in enumerate(profiles))

    # 层级筛选按钮
    all_layers = list(dict.fromkeys(
        layer for p in profiles for layer in p.product_layers[:1]
    ))
    filter_btns = '<button class="filter-btn active" data-filter="">全部</button>'
    for layer in all_layers[:10]:
        color = LAYER_COLORS.get(layer, "#4F8EF7")
        filter_btns += f'<button class="filter-btn" data-filter="{layer}" style="--btn-color:{color}">{layer}</button>'

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 产品图谱 · 公司产品方向全览</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0d1117;color:#e6edf3;font-family:-apple-system,'PingFang SC',sans-serif;padding:24px 32px}}
.header{{margin-bottom:28px}}
.header h1{{font-size:1.7rem;font-weight:700}}
.header .meta{{color:#7d8590;font-size:0.82rem;margin-top:6px}}
.kpi-row{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:24px}}
.kpi{{background:#161b22;border:1px solid #21262d;border-radius:10px;padding:14px 20px;flex:1;min-width:120px}}
.kpi .val{{font-size:1.9rem;font-weight:700;color:#4F8EF7}}
.kpi .lbl{{font-size:0.72rem;color:#7d8590;margin-top:3px}}
.controls{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px;align-items:center}}
.search-box{{flex:1;min-width:240px;background:#161b22;border:1px solid #21262d;border-radius:8px;padding:8px 14px;color:#e6edf3;font-size:0.88rem;outline:none}}
.search-box:focus{{border-color:#4F8EF7}}
.filter-wrap{{display:flex;gap:8px;flex-wrap:wrap}}
.filter-btn{{background:#161b22;border:1px solid #21262d;border-radius:6px;padding:5px 12px;color:#7d8590;font-size:0.78rem;cursor:pointer;transition:.15s}}
.filter-btn:hover,.filter-btn.active{{background:color-mix(in srgb,var(--btn-color,#4F8EF7) 15%,#161b22);border-color:var(--btn-color,#4F8EF7);color:var(--btn-color,#4F8EF7)}}
.filter-btn.active{{font-weight:600}}
.sort-wrap{{display:flex;gap:6px}}
.sort-btn{{background:#161b22;border:1px solid #21262d;border-radius:6px;padding:5px 10px;color:#7d8590;font-size:0.75rem;cursor:pointer}}
.sort-btn.active{{border-color:#4F8EF7;color:#4F8EF7}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}}
.company-card{{background:#161b22;border:1px solid #21262d;border-radius:12px;padding:18px;transition:.15s;position:relative}}
.company-card:hover{{border-color:#30363d;transform:translateY(-1px)}}
.company-card.hidden{{display:none}}
.card-header{{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px}}
.company-name{{font-size:0.95rem;font-weight:600;color:#e6edf3;margin-bottom:3px}}
.job-count{{font-size:0.75rem;color:#7d8590}}
.salary{{color:#43C59E;margin-left:6px;font-weight:500}}
.rank{{font-size:1.4rem;font-weight:700;color:#21262d}}
.tags-row{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}}
.tag{{font-size:0.72rem;padding:2px 8px;border-radius:4px;border:1px solid;font-weight:500}}
.ai-desc{{background:#0d1117;border-radius:8px;padding:10px 12px;margin-bottom:10px;border-left:3px solid #4F8EF7}}
.rule-desc{{border-left-color:#484f58}}
.ai-badge{{font-size:0.65rem;background:#4F8EF720;color:#4F8EF7;border:1px solid #4F8EF740;border-radius:3px;padding:1px 5px;margin-right:6px;font-weight:600}}
.rule-badge{{font-size:0.65rem;background:#48505820;color:#7d8590;border:1px solid #48505840;border-radius:3px;padding:1px 5px;margin-right:6px}}
.ai-desc strong{{font-size:0.85rem;color:#e6edf3}}
.ai-desc p{{font-size:0.78rem;color:#8b949e;margin-top:4px;line-height:1.5}}
.ai-desc .tech{{color:#4F8EF7;font-size:0.73rem}}
.fw-row{{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:8px}}
.fw-tag{{font-size:0.7rem;background:#21262d;color:#8b949e;border-radius:4px;padding:2px 7px}}
.job-list{{padding-left:14px;color:#7d8590;font-size:0.74rem;line-height:1.8;list-style:disc}}
.results-count{{color:#7d8590;font-size:0.8rem;margin-bottom:14px}}
.footer{{text-align:center;color:#484f58;font-size:0.75rem;margin-top:48px;padding-top:24px;border-top:1px solid #21262d}}
</style>
</head>
<body>
<div class="header">
  <h1>🗺️ AI 产品图谱</h1>
  <div class="meta">数据来源：BOSS 直聘 · 生成时间：{now} · 共 {total_companies} 家公司 · {total_jobs} 个岗位 · {ai_analyzed} 家 AI 深度分析</div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="val" style="color:#4F8EF7">{total_companies}</div><div class="lbl">涉及公司总数</div></div>
  <div class="kpi"><div class="val" style="color:#43C59E">{total_jobs}</div><div class="lbl">在招岗位总数</div></div>
  <div class="kpi"><div class="val" style="color:#F7A24F">{ai_analyzed}</div><div class="lbl">AI 深度分析公司</div></div>
  <div class="kpi"><div class="val" style="color:#A78BFA">{sum(1 for p in profiles if p.job_count >= 3)}</div><div class="lbl">大规模招聘（3+岗）</div></div>
</div>

<div class="controls">
  <input class="search-box" type="text" placeholder="🔍 搜索公司名、产品方向、技术栈..." id="searchInput">
  <div class="sort-wrap">
    <button class="sort-btn active" data-sort="count">按岗位数</button>
    <button class="sort-btn" data-sort="alpha">按名称</button>
  </div>
</div>

<div class="filter-wrap" style="margin-bottom:16px">
  {filter_btns}
</div>

<div class="results-count" id="resultsCount">{total_companies} 家公司</div>

<div class="grid" id="cardGrid">
{cards_html}
</div>

<div class="footer">本图谱仅用于个人市场研究分析 · 数据来源：BOSS 直聘公开招聘信息 · {now}</div>

<script>
const cards = [...document.querySelectorAll('.company-card')];
let currentFilter = '';
let currentSort = 'count';
let currentSearch = '';

function update() {{
  const q = currentSearch.toLowerCase();
  let visible = cards.filter(c => {{
    const matchSearch = !q || c.dataset.search.includes(q);
    const matchFilter = !currentFilter || c.dataset.layer === currentFilter;
    return matchSearch && matchFilter;
  }});
  if (currentSort === 'count') visible.sort((a,b) => +b.dataset.count - +a.dataset.count);
  else visible.sort((a,b) => a.querySelector('.company-name').textContent.localeCompare(b.querySelector('.company-name').textContent, 'zh'));
  cards.forEach(c => c.classList.add('hidden'));
  const grid = document.getElementById('cardGrid');
  visible.forEach(c => {{ c.classList.remove('hidden'); grid.appendChild(c); }});
  document.getElementById('resultsCount').textContent = visible.length + ' 家公司';
}}

document.getElementById('searchInput').addEventListener('input', e => {{ currentSearch = e.target.value; update(); }});
document.querySelectorAll('.filter-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    update();
  }});
}});
document.querySelectorAll('.sort-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.sort-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentSort = btn.dataset.sort;
    update();
  }});
}});
</script>
</body>
</html>"""
