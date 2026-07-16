"""AI 市场全景 BI 报表生成器 — 基于 L0-L4 产品生态分层"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime

from .bi_analyzer import AI_PRODUCT_LAYER_PATTERNS, BIAnalysis


PALETTE = [
    "#4F8EF7", "#43C59E", "#F7A24F", "#E05C5C", "#A78BFA",
    "#60C8E8", "#F97316", "#22D3EE", "#A3E635", "#FB7185",
    "#818CF8", "#34D399", "#FBBF24", "#C084FC", "#38BDF8",
    "#F472B6", "#4ADE80", "#FB923C", "#E879F9", "#34D399",
]

LAYER_COLORS: dict[str, str] = {
    "L0·基础设施":          "#6B7280",
    "L1·基础模型":          "#3B82F6",
    "L1·基础模型·国家队":   "#1D4ED8",
    "L2·通用平台·Agent平台":"#8B5CF6",
    "L2·通用平台·浏览器":   "#7C3AED",
    "L2·开发者工具·Coding Agent": "#EC4899",
    "L3·C·通用对话":        "#10B981",
    "L3·C·通用助手":        "#059669",
    "L3·C·创作工具":        "#F59E0B",
    "L3·C·语音应用":        "#EF4444",
    "L3·C·娱乐陪伴":        "#F97316",
    "L3·B·营销客服":        "#06B6D4",
    "L3·B·垂直行业":        "#0EA5E9",
    "L4·终端硬件":          "#84CC16",
}


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def _bar(cid: str, title: str, labels: list, values: list, color="#4F8EF7", horizontal=True) -> str:
    axis = '"y"' if horizontal else '"x"'
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{cid}"></canvas>
</div>
<script>
new Chart(document.getElementById('{cid}'), {{
  type: 'bar',
  data: {{ labels: {_j(labels)}, datasets: [{{ data: {_j(values)},
    backgroundColor: {_j(color if isinstance(color, list) else [color]*len(labels))},
    borderRadius: 5 }}] }},
  options: {{ indexAxis: {axis}, responsive: true,
    plugins: {{ legend: {{ display: false }} }},
    scales: {{
      x: {{ grid: {{ color: '#2a2a3f' }} }},
      y: {{ grid: {{ color: '#2a2a3f' }} }}
    }}
  }}
}});
</script>"""


def _doughnut(cid: str, title: str, labels: list, values: list, colors: list | None = None) -> str:
    clrs = colors or PALETTE[:len(labels)]
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{cid}"></canvas>
</div>
<script>
new Chart(document.getElementById('{cid}'), {{
  type: 'doughnut',
  data: {{ labels: {_j(labels)}, datasets: [{{ data: {_j(values)},
    backgroundColor: {_j(clrs)}, borderWidth: 2, borderColor: '#111827' }}] }},
  options: {{ responsive: true,
    plugins: {{ legend: {{ position: 'bottom',
      labels: {{ color: '#ccc', font: {{ size: 10 }}, boxWidth: 12 }} }} }}
  }}
}});
</script>"""


def _radar(cid: str, title: str, labels: list, values: list) -> str:
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{cid}"></canvas>
</div>
<script>
new Chart(document.getElementById('{cid}'), {{
  type: 'radar',
  data: {{ labels: {_j(labels)}, datasets: [{{
    label: '需求热度', data: {_j(values)},
    backgroundColor: 'rgba(79,142,247,0.2)',
    borderColor: '#4F8EF7', pointBackgroundColor: '#4F8EF7',
    borderWidth: 2
  }}] }},
  options: {{ responsive: true,
    scales: {{ r: {{ grid: {{ color: '#2a2a3f' }},
      ticks: {{ color: '#888', backdropColor: 'transparent' }},
      pointLabels: {{ color: '#ccc', font: {{ size: 11 }} }}
    }} }},
    plugins: {{ legend: {{ labels: {{ color: '#ccc' }} }} }}
  }}
}});
</script>"""


def _top(counter: Counter, n: int = 12) -> tuple[list, list]:
    items = counter.most_common(n)
    return [i[0] for i in items], [i[1] for i in items]


def _kpi(val, lbl: str, color="#4F8EF7") -> str:
    return f'<div class="kpi"><div class="val" style="color:{color}">{val}</div><div class="lbl">{lbl}</div></div>'


def _layer_tree(bi: BIAnalysis) -> str:
    """按 L0→L4 生成产品生态树状卡片"""
    layer_order = list(AI_PRODUCT_LAYER_PATTERNS.keys())
    html = '<div class="layer-grid">'
    for layer in layer_order:
        cnt = bi.product_layers.get(layer, 0)
        if cnt == 0:
            continue
        color = LAYER_COLORS.get(layer, "#4F8EF7")
        jobs = bi.layer_jobs.get(layer, [])
        jobs_html = "".join(f"<li>{j}</li>" for j in jobs[:3])
        pct = round(cnt / bi.total_jobs * 100) if bi.total_jobs else 0
        html += f"""
<div class="layer-card" style="border-left: 4px solid {color}">
  <div class="layer-header">
    <span class="layer-name" style="color:{color}">{layer}</span>
    <span class="layer-cnt">{cnt} 岗位 · {pct}%</span>
  </div>
  <div class="layer-bar-wrap">
    <div class="layer-bar" style="width:{pct}%; background:{color}"></div>
  </div>
  <ul class="layer-jobs">{jobs_html}</ul>
</div>"""
    html += "</div>"
    return html


def _brand_bubbles(bi: BIAnalysis) -> str:
    items = bi.product_brands.most_common(20)
    if not items:
        return "<p style='color:#666'>暂无品牌数据</p>"
    max_cnt = items[0][1] if items else 1
    html = '<div class="bubble-wrap">'
    for i, (brand, cnt) in enumerate(items):
        size = 14 + int(cnt / max_cnt * 24)
        color = PALETTE[i % len(PALETTE)]
        html += f'<span class="bubble" style="font-size:{size}px;color:{color};border-color:{color}">{brand}<sup>{cnt}</sup></span>'
    html += "</div>"
    return html


def _business_intent_section(bi: BIAnalysis) -> str:
    """公司用 AI 在做什么——业务意图排行 + 代表岗位"""
    items = bi.business_intents.most_common(15)
    if not items:
        return ""
    max_cnt = items[0][1]
    rows = ""
    for i, (intent, cnt) in enumerate(items):
        pct = round(cnt / bi.total_jobs * 100) if bi.total_jobs else 0
        bar_w = round(cnt / max_cnt * 100)
        color = PALETTE[i % len(PALETTE)]
        samples = bi.intent_samples.get(intent, [])
        sample_html = " · ".join(f'<span style="color:#7d8590">{s}</span>' for s in samples[:2])
        rows += f"""
<div class="intent-row">
  <div class="intent-label" style="color:{color}">{intent}</div>
  <div class="intent-bar-wrap">
    <div class="intent-bar" style="width:{bar_w}%;background:{color}"></div>
  </div>
  <div class="intent-meta">{cnt} 岗位 · {pct}% &nbsp;{sample_html}</div>
</div>"""
    return f'<div class="intent-list">{rows}</div>'


def _insight_cards(bi: BIAnalysis) -> str:
    cards = []

    def card(icon, title, body):
        return f'<div class="insight-card"><div class="ic-icon">{icon}</div><div><strong>{title}</strong><p>{body}</p></div></div>'

    if bi.product_layers:
        top_layer, top_cnt = bi.product_layers.most_common(1)[0]
        pct = round(top_cnt / bi.total_jobs * 100)
        cards.append(card("🏗️", f"最热赛道：{top_layer}", f"占全部岗位 {pct}%（{top_cnt} 个），是当前招聘需求最集中的产品层。"))

    if bi.product_brands:
        top_brand, brand_cnt = bi.product_brands.most_common(1)[0]
        cards.append(card("🔥", f"最高频产品/公司：{top_brand}", f"在 JD 中被提及 {brand_cnt} 次，是市场认知度最高的 AI 品牌。"))

    if bi.agent_frameworks:
        top_fw, fw_cnt = bi.agent_frameworks.most_common(1)[0]
        cards.append(card("⚙️", f"最热 Agent 框架：{top_fw}", f"出现 {fw_cnt} 次，是企业首选的 Agent 编排工具。"))

    domestic = sum(v for k, v in bi.model_ecosystem.items() if k in ("通义千问", "文心一言", "DeepSeek", "讯飞星火", "智谱ChatGLM"))
    overseas = sum(v for k, v in bi.model_ecosystem.items() if k in ("OpenAI/GPT", "Claude/Anthropic", "Gemini/Google"))
    if domestic + overseas > 0:
        ratio = round(domestic / (domestic + overseas) * 100)
        cards.append(card("🇨🇳", f"国产模型占比 {ratio}%", "国产大模型提及频率持续走高，监管合规+成本优势推动本土替代加速。"))

    if bi.capabilities:
        top_cap, cap_cnt = bi.capabilities.most_common(1)[0]
        pct = round(cap_cnt / bi.total_jobs * 100)
        cards.append(card("🧠", f"最必备能力：{top_cap}", f"{pct}% 的岗位要求此能力，已成 AI 工程师门槛技能。"))

    rag_cnt = bi.skill_terms.get("RAG", 0) + bi.capabilities.get("RAG Engineering", 0)
    if rag_cnt:
        pct = round(rag_cnt / bi.total_jobs * 100)
        cards.append(card("🔍", f"RAG 渗透率 {pct}%", f"共 {rag_cnt} 个岗位提及 RAG / 检索增强，已成标配基础能力。"))

    if bi.industries:
        top_ind, ind_cnt = bi.industries.most_common(1)[0]
        cards.append(card("🏭", f"最活跃垂直场景：{top_ind}", f"{ind_cnt} 个岗位涉及，是 AI 落地需求最旺盛的行业方向。"))

    if bi.salary_buckets:
        top_sal, sal_cnt = bi.salary_buckets.most_common(1)[0]
        cards.append(card("💰", f"主流薪资区间：{top_sal}", f"共 {sal_cnt} 个岗位落在此区间，是 AI 工程师的市场定价中枢。"))

    return "\n".join(cards)


def render_market_html(bi: BIAnalysis) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # chart data
    layer_labels, layer_values = _top(bi.product_layers, 14)
    layer_colors = [LAYER_COLORS.get(l, "#4F8EF7") for l in layer_labels]

    brand_labels, brand_values = _top(bi.product_brands, 16)
    fw_labels, fw_values = _top(bi.agent_frameworks, 10)
    model_labels, model_values = _top(bi.model_ecosystem, 10)
    cap_labels, cap_values = _top(bi.capabilities, 10)
    ind_labels, ind_values = _top(bi.industries, 10)
    skill_labels, skill_values = _top(bi.skill_terms, 15)
    sal_order = ["<20K", "20-30K", "30-40K", "40-60K", "60K+", "薪资未知"]
    sal_labels = [s for s in sal_order if bi.salary_buckets.get(s, 0) > 0]
    sal_values = [bi.salary_buckets[s] for s in sal_labels]
    exp_order = ["应届/经验不限", "1年以下", "1-3年", "3-5年", "5年以上", "经验不限/未知"]
    exp_labels = [s for s in exp_order if bi.exp_buckets.get(s, 0) > 0]
    exp_values = [bi.exp_buckets[s] for s in exp_labels]

    layer_tree_html = _layer_tree(bi)
    brand_bubbles_html = _brand_bubbles(bi)
    business_intent_html = _business_intent_section(bi)
    insights_html = _insight_cards(bi)

    charts_html = "\n".join([
        _bar("cLayer", "🗺️ AI 产品生态分层岗位分布（L0→L4）", layer_labels, layer_values, layer_colors),
        _doughnut("cBrand", "🏷️ 涉及产品/公司品牌 Top16", brand_labels, brand_values),
        _bar("cFramework", "⚙️ Agent 框架生态（企业真实采用）", fw_labels, fw_values, "#8B5CF6"),
        _doughnut("cModel", "🤖 大模型生态分布", model_labels, model_values),
        _radar("cCap", "🧠 AI 工程能力需求雷达", cap_labels[:8], cap_values[:8]),
        _doughnut("cInd", "🏭 垂直行业应用场景", ind_labels, ind_values),
        _bar("cSkill", "🔧 高频技能词 Top15", skill_labels, skill_values, "#43C59E"),
        _bar("cSalary", "💰 薪资区间分布", sal_labels, sal_values, "#F7A24F", horizontal=False),
        _bar("cExp", "📅 经验要求分布", exp_labels, exp_values, "#A78BFA", horizontal=False),
    ])

    macro_html = ""
    if bi.macro_market_direction or bi.macro_product_suggestion:
        macro_html = f"""
<section>
  <h2 class="sec-title">🚀 AI 市场深度洞察（LLM 分析）</h2>
  <div class="insight-block">
    <h3>📈 当前市场方向</h3>
    <p>{bi.macro_market_direction}</p>
    <h3>🎯 产品落地建议</h3>
    <p>{bi.macro_product_suggestion}</p>
    <h3>🛠️ 工程化演进趋势</h3>
    <p>{bi.macro_engineering_trends}</p>
    <h3>💡 工程化落地建议</h3>
    <p>{bi.macro_engineering_suggestions}</p>
  </div>
</section>"""

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 市场全景 BI 报表 · BOSS 直聘数据</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: #0d1117; color: #e6edf3; font-family: -apple-system,'PingFang SC','Helvetica Neue',sans-serif; padding: 24px 32px; }}
a {{ color: inherit; text-decoration: none; }}

/* header */
.report-header {{ margin-bottom: 32px; }}
.report-header h1 {{ font-size: 1.8rem; font-weight: 700; color: #fff; }}
.report-header .meta {{ font-size: 0.82rem; color: #7d8590; margin-top: 6px; }}

/* kpi row */
.kpi-row {{ display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 32px; }}
.kpi {{ background: #161b22; border: 1px solid #21262d; border-radius: 10px; padding: 16px 22px; flex: 1; min-width: 130px; }}
.kpi .val {{ font-size: 2.1rem; font-weight: 700; }}
.kpi .lbl {{ font-size: 0.75rem; color: #7d8590; margin-top: 4px; }}

/* section */
section {{ margin-bottom: 40px; }}
.sec-title {{ font-size: 1.05rem; font-weight: 600; color: #e6edf3; border-bottom: 1px solid #21262d; padding-bottom: 8px; margin-bottom: 18px; }}

/* insight cards */
.insights-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; }}
.insight-card {{ background: #161b22; border: 1px solid #21262d; border-radius: 10px; padding: 16px; display: flex; gap: 12px; }}
.ic-icon {{ font-size: 1.6rem; flex-shrink: 0; }}
.insight-card strong {{ color: #e6edf3; font-size: 0.88rem; display: block; margin-bottom: 4px; }}
.insight-card p {{ color: #7d8590; font-size: 0.78rem; line-height: 1.55; }}

/* chart grid */
.chart-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(460px, 1fr)); gap: 20px; }}
.chart-card {{ background: #161b22; border: 1px solid #21262d; border-radius: 12px; padding: 20px; }}
.chart-card h3 {{ font-size: 0.88rem; color: #8b949e; margin-bottom: 14px; }}
canvas {{ max-height: 300px; }}

/* product layer tree */
.layer-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }}
.layer-card {{ background: #161b22; border: 1px solid #21262d; border-radius: 10px; padding: 14px 16px; }}
.layer-header {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; }}
.layer-name {{ font-size: 0.85rem; font-weight: 600; }}
.layer-cnt {{ font-size: 0.75rem; color: #7d8590; }}
.layer-bar-wrap {{ height: 5px; background: #21262d; border-radius: 3px; margin-bottom: 10px; }}
.layer-bar {{ height: 5px; border-radius: 3px; }}
.layer-jobs {{ padding-left: 14px; color: #7d8590; font-size: 0.73rem; line-height: 1.8; list-style: disc; }}

/* brand bubbles */
.bubble-wrap {{ display: flex; flex-wrap: wrap; gap: 10px; padding: 6px 0; }}
.bubble {{ border: 1px solid; border-radius: 20px; padding: 5px 14px; font-weight: 600; cursor: default; transition: opacity .2s; }}
.bubble:hover {{ opacity: .8; }}
.bubble sup {{ font-size: 0.65em; opacity: .7; margin-left: 3px; }}

/* macro insight */
.insight-block {{ background: #161b22; border: 1px solid #21262d; border-radius: 12px; padding: 24px; line-height: 1.7; }}
.insight-block h3 {{ color: #4F8EF7; font-size: 0.92rem; margin: 16px 0 8px; }}
.insight-block h3:first-child {{ margin-top: 0; }}
.insight-block p {{ color: #8b949e; font-size: 0.85rem; white-space: pre-wrap; }}

/* footer */
.footer {{ text-align: center; color: #484f58; font-size: 0.75rem; margin-top: 48px; padding-top: 24px; border-top: 1px solid #21262d; }}

/* business intent */
.intent-list {{ display: flex; flex-direction: column; gap: 12px; }}
.intent-row {{ display: grid; grid-template-columns: 180px 1fr 340px; align-items: center; gap: 14px; }}
.intent-label {{ font-size: 0.85rem; font-weight: 600; }}
.intent-bar-wrap {{ height: 8px; background: #21262d; border-radius: 4px; }}
.intent-bar {{ height: 8px; border-radius: 4px; }}
.intent-meta {{ font-size: 0.75rem; color: #7d8590; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
</style>
</head>
<body>

<div class="report-header">
  <h1>🤖 AI 市场全景 BI 报表</h1>
  <div class="meta">数据来源：BOSS 直聘 · 生成时间：{now} · 覆盖 AI 产品经理 / AI Agent 开发 / 大模型工程 三大方向</div>
</div>

<!-- KPI -->
<div class="kpi-row">
  {_kpi(bi.total_jobs, "分析岗位总数", "#4F8EF7")}
  {_kpi(len(bi.unique_companies), "覆盖公司数", "#43C59E")}
  {_kpi(len(bi.product_layers), "识别产品生态层", "#F7A24F")}
  {_kpi(len(bi.product_brands), "识别产品/品牌词", "#A78BFA")}
  {_kpi(len(bi.agent_frameworks), "识别 Agent 框架", "#A78BFA")}
  {_kpi(len(bi.industries), "识别垂直行业场景", "#60C8E8")}
  {_kpi(bi.skill_terms.get("RAG", 0) + bi.capabilities.get("RAG Engineering", 0), "要求 RAG 的岗位", "#E05C5C")}
</div>

<!-- Insights -->
<section>
  <h2 class="sec-title">💡 市场核心洞察</h2>
  <div class="insights-grid">
{insights_html}
  </div>
</section>

<!-- Product Layer Tree -->
<section>
  <h2 class="sec-title">🗺️ AI 产品生态全景（L0→L4 分层）</h2>
  {layer_tree_html}
</section>

<!-- Brand Bubbles -->
<section>
  <h2 class="sec-title">🏷️ 高频产品 / 公司品牌词云</h2>
  <div style="background:#161b22;border:1px solid #21262d;border-radius:12px;padding:20px;">
    {brand_bubbles_html}
  </div>
</section>

<!-- Business Intent -->
<section>
  <h2 class="sec-title">🎯 公司用 AI 在做什么（业务意图分布）</h2>
  <div style="background:#161b22;border:1px solid #21262d;border-radius:12px;padding:20px 24px;">
    {business_intent_html}
  </div>
</section>

{macro_html}

<!-- Charts -->
<section>
  <h2 class="sec-title">📊 多维度数据图表</h2>
  <div class="chart-grid">
{charts_html}
  </div>
</section>

<div class="footer">
  本报告仅用于个人市场研究分析 · 数据来源：BOSS 直聘公开招聘信息 · {now}
</div>

</body>
</html>"""
