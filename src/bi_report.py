from __future__ import annotations

import html
import json
from collections import Counter
from datetime import datetime

from .bi_analyzer import BIAnalysis


def _counter_to_chart_data(counter: Counter[str], top_n: int = 10) -> tuple[list[str], list[int]]:
    items = counter.most_common(top_n)
    labels = [i[0] for i in items]
    values = [i[1] for i in items]
    return labels, values


PALETTE = [
    "#4F8EF7", "#43C59E", "#F7A24F", "#E05C5C", "#A78BFA",
    "#60C8E8", "#F97316", "#22D3EE", "#A3E635", "#FB7185",
    "#818CF8", "#34D399", "#FBBF24", "#C084FC",
]


def _bar_chart(canvas_id: str, title: str, labels: list[str], values: list[int], color: str = "#4F8EF7", horizontal: bool = False) -> str:
    data = json.dumps({"labels": labels, "datasets": [{"data": values, "backgroundColor": color, "borderRadius": 4}]})
    chart_type = "bar"
    index_axis = '"x"' if not horizontal else '"y"'
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{canvas_id}"></canvas>
</div>
<script>
new Chart(document.getElementById('{canvas_id}'), {{
  type: '{chart_type}',
  data: {data},
  options: {{
    indexAxis: {index_axis},
    responsive: true,
    plugins: {{ legend: {{ display: false }} }},
    scales: {{
      x: {{ grid: {{ color: '#2d2d3a' }} }},
      y: {{ grid: {{ color: '#2d2d3a' }} }}
    }}
  }}
}});
</script>
"""


def _doughnut_chart(canvas_id: str, title: str, labels: list[str], values: list[int]) -> str:
    colors = json.dumps(PALETTE[:len(labels)])
    data = json.dumps({"labels": labels, "datasets": [{"data": values, "backgroundColor": json.loads(colors), "borderWidth": 2, "borderColor": "#1a1a2e"}]})
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{canvas_id}"></canvas>
</div>
<script>
new Chart(document.getElementById('{canvas_id}'), {{
  type: 'doughnut',
  data: {data},
  options: {{
    responsive: true,
    plugins: {{
      legend: {{ position: 'bottom', labels: {{ color: '#ccc', font: {{ size: 11 }} }} }}
    }}
  }}
}});
</script>
"""


def _multi_bar_chart(canvas_id: str, title: str, labels: list[str], values: list[int]) -> str:
    colors = PALETTE[:len(labels)]
    data = json.dumps({
        "labels": labels,
        "datasets": [{"data": values, "backgroundColor": colors, "borderRadius": 6}]
    })
    return f"""
<div class="chart-card">
  <h3>{title}</h3>
  <canvas id="{canvas_id}"></canvas>
</div>
<script>
new Chart(document.getElementById('{canvas_id}'), {{
  type: 'bar',
  data: {data},
  options: {{
    indexAxis: 'y',
    responsive: true,
    plugins: {{ legend: {{ display: false }} }},
    scales: {{
      x: {{ grid: {{ color: '#2d2d3a' }} }},
      y: {{ grid: {{ color: '#2d2d3a' }} }}
    }}
  }}
}});
</script>
"""


def _insight_card(icon: str, title: str, body: str) -> str:
    return f'<div class="insight-card"><div class="icon">{icon}</div><div><strong>{title}</strong><p>{body}</p></div></div>'


def _generate_insights(bi: BIAnalysis) -> str:
    insights = []

    # Top framework
    if bi.agent_frameworks:
        top_fw, top_fw_cnt = bi.agent_frameworks.most_common(1)[0]
        insights.append(_insight_card("🏆", f"最热门框架：{top_fw}", f"在 {bi.total_jobs} 个岗位中出现 {top_fw_cnt} 次，是企业真实采用率最高的 Agent 框架。"))

    # Model ecosystem
    domestic = sum(v for k, v in bi.model_ecosystem.items() if k in ("通义千问", "文心一言", "DeepSeek", "讯飞星火", "智谱ChatGLM"))
    overseas = sum(v for k, v in bi.model_ecosystem.items() if k in ("OpenAI/GPT", "Claude/Anthropic", "Gemini/Google"))
    if domestic + overseas > 0:
        ratio = round(domestic / (domestic + overseas) * 100)
        insights.append(_insight_card("🇨🇳", f"国产模型占比 {ratio}%", f"国产大模型（通义/文心/DeepSeek 等）在招聘 JD 中出现频率占国内+海外模型提及总量的 {ratio}%。"))

    # Maturity
    if bi.maturity_levels:
        top_mat, top_mat_cnt = bi.maturity_levels.most_common(1)[0]
        pct = round(top_mat_cnt / bi.total_jobs * 100)
        insights.append(_insight_card("📈", f"市场主流成熟度：{top_mat}", f"{pct}% 的岗位处于该层级，说明市场整体的 AI 落地状态。"))

    # RAG
    rag_cnt = bi.skill_terms.get("RAG", 0)
    if rag_cnt:
        pct = round(rag_cnt / bi.total_jobs * 100)
        insights.append(_insight_card("🔍", f"RAG 成为标配：{pct}% 岗位要求", f"RAG / 检索增强生成在 {rag_cnt} 个岗位中被提及，是 AI 应用工程师的基础能力门槛。"))

    # Top industry
    if bi.industries:
        top_ind, top_ind_cnt = bi.industries.most_common(1)[0]
        insights.append(_insight_card("🏭", f"最活跃行业场景：{top_ind}", f"在所有可识别的行业应用场景中，{top_ind} 需求最旺盛，共有 {top_ind_cnt} 个岗位涉及。"))

    # Salary
    if bi.salary_buckets:
        top_sal, top_sal_cnt = bi.salary_buckets.most_common(1)[0]
        insights.append(_insight_card("💰", f"最集中薪资段：{top_sal}", f"共 {top_sal_cnt} 个岗位落在此区间，是 AI/Agent 工程师的市场定价锚点。"))

    return "\n".join(insights)


def render_bi_html(bi: BIAnalysis) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    external_insights_json = json.dumps(
        {
            "market_doing": bi.external_market_doing,
            "talent_profile": bi.external_talent_profile,
            "engineering_takeaways": bi.external_engineering_takeaways,
            "top_signals": bi.external_top_signals,
            "queries": bi.external_queries,
            "research_status": bi.external_research_status,
        },
        ensure_ascii=False,
    )

    # skill terms top15
    skill_labels, skill_values = _counter_to_chart_data(bi.skill_terms, 15)
    # frameworks top10
    fw_labels, fw_values = _counter_to_chart_data(bi.agent_frameworks, 10)
    # models
    model_labels, model_values = _counter_to_chart_data(bi.model_ecosystem, 10)
    # rag
    rag_labels, rag_values = _counter_to_chart_data(bi.rag_stack, 10)
    # capabilities top10
    cap_labels, cap_values = _counter_to_chart_data(bi.capabilities, 10)
    # industries
    ind_labels, ind_values = _counter_to_chart_data(bi.industries, 10)
    # maturity
    mat_labels, mat_values = _counter_to_chart_data(bi.maturity_levels, 10)
    # role layers
    role_labels, role_values = _counter_to_chart_data(bi.role_layer, 10)
    # salary
    sal_order = ["<20K", "20-30K", "30-40K", "40-60K", "60K+", "薪资未知"]
    sal_labels = [s for s in sal_order if bi.salary_buckets.get(s, 0) > 0]
    sal_values = [bi.salary_buckets[s] for s in sal_labels]
    # exp
    exp_order = ["应届/经验不限", "1年以下", "1-3年", "3-5年", "5年以上", "经验不限/未知"]
    exp_labels = [s for s in exp_order if bi.exp_buckets.get(s, 0) > 0]
    exp_values = [bi.exp_buckets[s] for s in exp_labels]

    # industry job samples
    ind_samples = ""
    for ind, jobs in list(bi.industry_jobs.items())[:6]:
        items_html = "".join(f"<li>{j}</li>" for j in jobs)
        ind_samples += f"<div class='ind-block'><h4>{ind}</h4><ul>{items_html}</ul></div>"

    # LLM Dimensions
    scene_labels, scene_values = _counter_to_chart_data(bi.llm_application_scenarios, 10)
    form_labels, form_values = _counter_to_chart_data(bi.llm_product_forms, 10)
    val_labels, val_values = _counter_to_chart_data(bi.llm_core_values, 10)
    
    # Engineering Dimensions
    orch_labels, orch_values = _counter_to_chart_data(bi.llm_orchestration, 10)
    tool_labels, tool_values = _counter_to_chart_data(bi.llm_tool_integration, 10)
    mem_labels, mem_values = _counter_to_chart_data(bi.llm_memory_storage, 10)
    eval_labels, eval_values = _counter_to_chart_data(bi.llm_evaluation, 10)

    insights_html = _generate_insights(bi)

    charts_html = "".join([
        _doughnut_chart("chartLLMScene", "🌟 LLM 提取：应用场景", scene_labels, scene_values),
        _multi_bar_chart("chartLLMForm", "📱 LLM 提取：产品形态", form_labels, form_values),
        _multi_bar_chart("chartLLMValue", "🎯 LLM 提取：核心价值痛点", val_labels, val_values),
        _multi_bar_chart("chartLLMOrch", "🛠️ 工程化：模型编排与调度", orch_labels, orch_values),
        _multi_bar_chart("chartLLMTool", "🔌 工程化：工具集成与生态", tool_labels, tool_values),
        _multi_bar_chart("chartLLMMem", "💾 工程化：记忆与存储设计", mem_labels, mem_values),
        _multi_bar_chart("chartLLMEval", "⚖️ 工程化：效果评测与监控", eval_labels, eval_values),
        _multi_bar_chart("chartSkills", "🔧 高频技能词 Top15", skill_labels, skill_values),
        _multi_bar_chart("chartFrameworks", "⚙️ Agent 框架生态（企业真实采用）", fw_labels, fw_values),
        _doughnut_chart("chartModels", "🤖 大模型生态分布", model_labels, model_values),
        _multi_bar_chart("chartRAG", "📦 RAG / 向量数据库技术栈", rag_labels, rag_values),
        _multi_bar_chart("chartCaps", "🧠 能力模型需求 Top10", cap_labels, cap_values),
        _doughnut_chart("chartIndustry", "🏭 行业应用场景分布", ind_labels, ind_values),
        _doughnut_chart("chartMaturity", "📈 岗位需求成熟度", mat_labels, mat_values),
        _doughnut_chart("chartRole", "👔 岗位层级分布", role_labels, role_values),
        _bar_chart("chartSalary", "💰 薪资区间分布", sal_labels, sal_values, "#43C59E"),
        _bar_chart("chartExp", "📅 经验要求分布", exp_labels, exp_values, "#A78BFA"),
    ])

    macro_html = ""
    if bi.macro_market_direction or bi.macro_product_suggestion or bi.macro_engineering_trends:
        macro_html = f"""
        <h2 class="section-title">🚀 团队 Agent 落地方向建议 (LLM 深度洞察)</h2>
        <div style="background: #1e1e2f; border-radius: 12px; padding: 24px; margin-bottom: 28px; line-height: 1.6; color: #ddd;">
            <h3 style="color: #4F8EF7; margin-bottom: 12px; font-size: 1.1rem;">📈 当前市场发展方向</h3>
            <p style="margin-bottom: 20px; white-space: pre-wrap;">{bi.macro_market_direction}</p>
            <h3 style="color: #43C59E; margin-bottom: 12px; font-size: 1.1rem;">🎯 团队产品建议 (我们应该做成什么样)</h3>
            <p style="margin-bottom: 20px; white-space: pre-wrap;">{bi.macro_product_suggestion}</p>
            <h3 style="color: #F7A24F; margin-bottom: 12px; font-size: 1.1rem;">🛠️ 工程化架构演进趋势</h3>
            <p style="margin-bottom: 20px; white-space: pre-wrap;">{bi.macro_engineering_trends}</p>
            <h3 style="color: #E05C5C; margin-bottom: 12px; font-size: 1.1rem;">💡 团队工程化落地建议</h3>
            <p style="white-space: pre-wrap;">{bi.macro_engineering_suggestions}</p>
        </div>
        """

    external_html = ""
    if (
        bi.external_research_status
        or bi.external_queries
        or bi.external_market_doing
        or bi.external_talent_profile
        or bi.external_engineering_takeaways
        or bi.external_top_signals
    ):
        queries_html = ""
        if bi.external_queries:
            items = "".join(f"<li>{html.escape(q)}</li>" for q in bi.external_queries)
            queries_html = f"<ul style=\"padding-left: 18px; color: #999; font-size: 0.82rem; line-height: 1.7;\">{items}</ul>"

        signals_html = ""
        if bi.external_top_signals:
            items = "".join(f"<li>{html.escape(s)}</li>" for s in bi.external_top_signals[:12])
            signals_html = f"<ul style=\"padding-left: 18px; color: #999; font-size: 0.82rem; line-height: 1.7;\">{items}</ul>"

        external_html = f"""
        <h2 class="section-title">🌐 外部风向（社区 / 开源 / 产品）</h2>
        <div style="background: #1e1e2f; border-radius: 12px; padding: 24px; margin-bottom: 28px; line-height: 1.6; color: #ddd;">
            <p style="color: #888; font-size: 0.82rem; margin-bottom: 12px;">status: {html.escape(bi.external_research_status or "n/a")}</p>
            <h3 style="color: #60C8E8; margin-bottom: 10px; font-size: 1.0rem;">🔎 本次自动研究 queries</h3>
            {queries_html}
            <h3 style="color: #4F8EF7; margin: 14px 0 10px; font-size: 1.0rem;">📌 市场在做什么</h3>
            <p style="white-space: pre-wrap; color: #ddd;">{html.escape(bi.external_market_doing or "")}</p>
            <h3 style="color: #43C59E; margin: 14px 0 10px; font-size: 1.0rem;">🧑‍💻 市场需要什么样的人才</h3>
            <p style="white-space: pre-wrap; color: #ddd;">{html.escape(bi.external_talent_profile or "")}</p>
            <h3 style="color: #F7A24F; margin: 14px 0 10px; font-size: 1.0rem;">🛠️ 对我们 Agent 工程化的启发</h3>
            <p style="white-space: pre-wrap; color: #ddd;">{html.escape(bi.external_engineering_takeaways or "")}</p>
            <h3 style="color: #A78BFA; margin: 14px 0 10px; font-size: 1.0rem;">📎 Top 外部信号</h3>
            {signals_html}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI / Agent 招聘市场 BI 报表</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #0f0f1a; color: #ddd; font-family: -apple-system, 'PingFang SC', sans-serif; padding: 20px; }}
  h1 {{ font-size: 1.6rem; color: #fff; margin-bottom: 4px; }}
  .subtitle {{ color: #888; font-size: 0.9rem; margin-bottom: 24px; }}
  .kpi-row {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 28px; }}
  .kpi {{ background: #1e1e2f; border-radius: 10px; padding: 16px 24px; flex: 1; min-width: 140px; }}
  .kpi .val {{ font-size: 2rem; font-weight: 700; color: #4F8EF7; }}
  .kpi .lbl {{ font-size: 0.78rem; color: #888; margin-top: 4px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(480px, 1fr)); gap: 20px; margin-bottom: 28px; }}
  .chart-card {{ background: #1e1e2f; border-radius: 12px; padding: 20px; }}
  .chart-card h3 {{ font-size: 0.95rem; color: #bbb; margin-bottom: 14px; }}
  canvas {{ max-height: 320px; }}
  .insights-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px; margin-bottom: 28px; }}
  .insight-card {{ background: #1e1e2f; border-radius: 10px; padding: 16px; display: flex; gap: 14px; align-items: flex-start; }}
  .insight-card .icon {{ font-size: 1.6rem; }}
  .insight-card strong {{ color: #fff; font-size: 0.9rem; }}
  .insight-card p {{ color: #999; font-size: 0.82rem; margin-top: 4px; line-height: 1.5; }}
  .section-title {{ font-size: 1.1rem; color: #fff; margin-bottom: 14px; padding-bottom: 6px; border-bottom: 1px solid #2a2a3f; }}
  .kv-table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
  .kv-table th {{ color: #888; font-weight: normal; padding: 4px 8px; text-align: left; }}
  .kv-table td {{ padding: 5px 8px; border-top: 1px solid #2a2a3f; }}
  .kv-table td.num {{ color: #4F8EF7; font-weight: 600; width: 48px; }}
  .bar-inline {{ height: 8px; background: #4F8EF7; border-radius: 4px; opacity: 0.7; }}
  .ind-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }}
  .ind-block {{ background: #1e1e2f; border-radius: 10px; padding: 14px; }}
  .ind-block h4 {{ font-size: 0.85rem; color: #4F8EF7; margin-bottom: 8px; }}
  .ind-block ul {{ padding-left: 16px; color: #999; font-size: 0.78rem; line-height: 1.7; }}
</style>
</head>
<body>
<script id="external-insights" type="application/json">{external_insights_json}</script>
<h1>🤖 AI / Agent 工程师 招聘市场 BI 报表</h1>
<p class="subtitle">数据来源：BOSS 直聘 北京 · 生成时间：{now} · 技术栈 → 能力模型 → 行业应用 → 市场趋势</p>

<div class="kpi-row">
  <div class="kpi"><div class="val">{bi.total_jobs}</div><div class="lbl">分析岗位总数</div></div>
  <div class="kpi"><div class="val">{len(bi.agent_frameworks)}</div><div class="lbl">识别 Agent 框架数</div></div>
  <div class="kpi"><div class="val">{len(bi.model_ecosystem)}</div><div class="lbl">识别大模型生态数</div></div>
  <div class="kpi"><div class="val">{len(bi.industries)}</div><div class="lbl">识别行业场景数</div></div>
  <div class="kpi"><div class="val">{bi.skill_terms.get("RAG", 0)}</div><div class="lbl">要求 RAG 的岗位数</div></div>
  <div class="kpi"><div class="val">{bi.skill_terms.get("Python", 0)}</div><div class="lbl">要求 Python 的岗位数</div></div>
</div>

{external_html}
{macro_html}
<h2 class="section-title">💡 市场洞察摘要</h2>
<div class="insights-grid">
{insights_html}
</div>

<h2 class="section-title">📊 多维度分析图表</h2>
<div class="grid">
{charts_html}
</div>

<h2 class="section-title">🏭 行业场景代表岗位</h2>
<div class="ind-grid">
{ind_samples}
</div>
</body>
</html>
"""
