"""AI 行业岗位结构分析 + 未来预测报告"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from .schemas import ParsedJobRecord

PALETTE = ["#4F8EF7","#43C59E","#F7A24F","#E05C5C","#A78BFA",
           "#60C8E8","#F97316","#22D3EE","#A3E635","#FB7185",
           "#818CF8","#34D399","#FBBF24","#C084FC","#38BDF8"]

# ── 岗位分类规则 ─────────────────────────────────────────────────────────────

JOB_CATEGORY_PATTERNS: dict[str, list[str]] = {
    "🧠 算法/模型研究": [
        "算法工程师", "算法研究", "机器学习", "深度学习", "NLP", "多模态算法",
        "大模型算法", "预训练", "RLHF", "微调", "Fine-tuning", "模型训练",
        "AIGC算法", "图像算法", "语音算法", "研究员", "scientist",
    ],
    "⚙️ AI Agent/应用开发": [
        "AI Agent", "agent开发", "智能体开发", "AI应用开发", "大模型应用开发",
        "AI应用工程师", "大模型工程师", "大模型开发", "AI开发工程师",
        "LLM工程师", "AI全栈", "RAG工程师", "Prompt工程师",
    ],
    "🏗️ AI 平台/基础设施": [
        "MLOps", "模型部署", "推理优化", "AI平台", "LLM平台",
        "向量数据库", "数据工程", "训练平台", "算力", "GPU", "vLLM",
        "模型压缩", "量化", "边缘推理",
    ],
    "📱 AI 产品经理": [
        "AI产品经理", "大模型产品经理", "AIGC产品经理", "智能体产品",
        "AI产品", "产品经理", "产品负责人", "产品总监",
    ],
    "🎨 AI 设计/内容": [
        "AI设计师", "AIGC设计", "提示词", "内容运营", "AI内容",
        "创意", "AI写作", "视觉", "UX", "交互设计",
    ],
    "📊 AI 数据/运营": [
        "数据标注", "数据运营", "AI运营", "效果优化", "数据分析师",
        "数据科学家", "评测", "质量", "标注", "数据挖掘",
    ],
    "💼 AI 解决方案/售前": [
        "解决方案", "售前", "技术顾问", "AI顾问", "方案架构师",
        "Solution", "SA", "技术支持", "实施",
    ],
    "🚀 AI 交付/FDE": [
        "FDE", "现场交付", "交付工程师", "实施工程师", "AI实施",
        "客户成功", "CS", "交付", "部署实施", "技术实施",
    ],
    "📈 AI 商业/销售": [
        "AI销售", "商务", "BD", "业务拓展", "市场", "增长",
        "KA", "大客户", "销售经理",
    ],
    "🔧 后端/全栈工程师": [
        "后端开发", "全栈开发", "全栈工程师", "后端工程师",
        "服务端", "API开发", "微服务", "Java", "Python后端", "Go开发",
    ],
}

NEW_EMERGING_PATTERNS: dict[str, str] = {
    "FDE (Field Delivery Engineer)": r"FDE|现场交付|交付工程师",
    "Prompt Engineer": r"Prompt工程师|提示词工程师|Prompt Engineer",
    "AI Trainer": r"AI Trainer|模型训练师|RLHF标注|人工反馈|数据标注.*AI|AI.*标注",
    "AI Solution Architect": r"解决方案架构师|AI架构师|LLM架构师|Agent架构师",
    "AI Evaluation Engineer": r"评测工程师|效果评估|LLM评测|模型评测|Evaluation Engineer",
    "RAG Engineer": r"RAG工程师|检索增强.*工程|知识库工程师",
    "AI Product Manager": r"AI产品经理|大模型产品经理|智能体产品经理|AIGC产品经理",
    "MLOps Engineer": r"MLOps|模型运维|AI平台工程师|训练平台",
    "AI全栈工程师": r"AI全栈|全栈.*Agent|AI.*全栈|全栈.*AI",
    "多模态工程师": r"多模态工程师|多模态.*开发|Vision.*LLM|VLM工程师",
}


def classify_jobs(records: list[ParsedJobRecord]) -> dict[str, list[ParsedJobRecord]]:
    categorized: dict[str, list[ParsedJobRecord]] = defaultdict(list)
    for rec in records:
        title = rec.job_title or ""
        matched = False
        for cat, keywords in JOB_CATEGORY_PATTERNS.items():
            if any(kw.lower() in title.lower() for kw in keywords):
                categorized[cat].append(rec)
                matched = True
                break
        if not matched:
            categorized["🔮 其他/新兴岗位"].append(rec)
    return dict(categorized)


def detect_emerging_jobs(records: list[ParsedJobRecord]) -> dict[str, int]:
    counts = {}
    all_titles = " | ".join(r.job_title or "" for r in records)
    for name, pattern in NEW_EMERGING_PATTERNS.items():
        cnt = len(re.findall(pattern, all_titles, re.IGNORECASE))
        if cnt > 0:
            counts[name] = cnt
    return dict(sorted(counts.items(), key=lambda x: -x[1]))


def _avg_salary(records: list[ParsedJobRecord]) -> str:
    vals = [(r.salary_min_k + r.salary_max_k) / 2 for r in records if r.salary_min_k and r.salary_max_k]
    if not vals:
        return "薪资未知"
    return f"{round(min(r.salary_min_k for r in records if r.salary_min_k))}~{round(max(r.salary_max_k for r in records if r.salary_max_k))}K · 均{round(sum(vals)/len(vals))}K"


def generate_job_forecast(
    categorized: dict[str, list[ParsedJobRecord]],
    emerging: dict[str, int],
    total: int,
    cache_path: Path = Path("data/job_forecast_cache.json"),
) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL_MICRO", "deepseek-chat")

    cache_key = str(total)
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("_key") == cache_key:
                print("[job_forecast] 使用缓存")
                return cached.get("forecast", "")
        except Exception:
            pass

    if not api_key:
        return ""

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)

    cat_summary = "\n".join(
        f"  - {cat}: {len(recs)}个岗位，平均薪资 {_avg_salary(recs)}"
        for cat, recs in sorted(categorized.items(), key=lambda x: -len(x[1]))
    )
    emerging_summary = "\n".join(f"  - {name}: {cnt}次出现" for name, cnt in emerging.items())

    prompt = f"""你是一位 AI 行业资深分析师，我给你一批 BOSS 直聘的 AI 相关招聘数据。

## 当前岗位分类分布（共{total}个岗位）
{cat_summary}

## 新兴/特色岗位识别
{emerging_summary}

请从以下角度给出深度分析（每点 150-200 字，要有判断力，敢下结论）：

**一、当前 AI 行业岗位结构的本质特征**
从这个分布能看出 AI 行业现在处于什么发展阶段？工程岗 vs 产品岗 vs 算法岗的比例说明了什么？

**二、FDE 等新兴岗位的出现意味着什么**
FDE（Field Delivery Engineer）这类现场交付岗位的出现，说明 AI 行业正在经历什么结构性变化？类比 ERP 时代的实施顾问，AI 行业会走同样的路吗？

**三、未来 12-24 个月岗位结构预测**
哪些岗位会爆发？哪些会消失或被 AI 替代？哪些是全新出现的？给出你的判断和理由。

**四、对个人职业规划的启示**
如果你是一个刚入行或者转型 AI 的人，现在应该押注哪个方向？什么能力组合最有竞争壁垒？"""

    try:
        print("[job_forecast] 调用 DeepSeek 生成岗位预测...")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是AI行业资深分析师，用直接有力的语言分析，避免废话，敢于下结论。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500, temperature=0.7,
        )
        result = resp.choices[0].message.content or ""
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({"_key": cache_key, "forecast": result}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[job_forecast] 完成，{len(result)} 字")
        return result
    except Exception as e:
        print(f"[job_forecast] 失败: {e}")
        return ""


def _j(o): return json.dumps(o, ensure_ascii=False)


def render_job_structure_html(records: list[ParsedJobRecord]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    categorized = classify_jobs(records)
    emerging = detect_emerging_jobs(records)
    forecast = generate_job_forecast(categorized, emerging, len(records))

    # 岗位分类数据
    cat_labels = [c.split(" ", 1)[1] if " " in c else c for c in categorized]
    cat_icons  = [c.split(" ")[0] for c in categorized]
    cat_values = [len(recs) for recs in categorized.values()]
    cat_colors = PALETTE[:len(cat_labels)]

    # 新兴岗位
    em_labels = list(emerging.keys())
    em_values = list(emerging.values())

    # 薪资对比
    sal_by_cat = {
        cat: round(sum((r.salary_min_k+r.salary_max_k)/2 for r in recs if r.salary_min_k and r.salary_max_k) /
                   max(1, sum(1 for r in recs if r.salary_min_k and r.salary_max_k)))
        for cat, recs in categorized.items()
    }
    sal_by_cat = {k: v for k, v in sal_by_cat.items() if v > 0}
    sal_sorted = sorted(sal_by_cat.items(), key=lambda x: -x[1])
    sal_labels = [k.split(" ", 1)[1][:8] if " " in k else k[:8] for k, _ in sal_sorted]
    sal_values = [v for _, v in sal_sorted]

    # 岗位详情卡片
    cat_cards = ""
    for cat, recs in sorted(categorized.items(), key=lambda x: -len(x[1])):
        icon = cat.split(" ")[0]
        name = cat.split(" ", 1)[1] if " " in cat else cat
        pct = round(len(recs) / len(records) * 100)
        avg_sal = sal_by_cat.get(cat, 0)
        sal_text = f"均薪 {avg_sal}K" if avg_sal else "薪资未知"
        sample_titles = list({r.job_title for r in recs if r.job_title})[:5]
        titles_html = "".join(f"<li>{t}</li>" for t in sample_titles)
        color = PALETTE[list(categorized.keys()).index(cat) % len(PALETTE)]
        cat_cards += f"""
<div class="cat-card" style="border-left:4px solid {color}">
  <div class="cat-header">
    <span class="cat-icon">{icon}</span>
    <div>
      <div class="cat-name">{name}</div>
      <div class="cat-meta">{len(recs)} 个岗位 · {pct}% · {sal_text}</div>
    </div>
    <div class="cat-pct" style="color:{color}">{pct}%</div>
  </div>
  <ul class="cat-titles">{titles_html}</ul>
</div>"""

    # 新兴岗位卡片
    em_cards = ""
    em_desc = {
        "FDE (Field Delivery Engineer)": "AI 产品现场交付与实施，类比 ERP 时代的实施顾问，随 AI 企业化深入而爆发",
        "Prompt Engineer": "专职提示词工程师，负责设计和优化 LLM 交互逻辑",
        "AI Trainer": "通过 RLHF/人工反馈训练模型，是大模型质量的人工护卫",
        "AI Solution Architect": "AI 解决方案架构师，为企业客户设计 AI 落地方案",
        "AI Evaluation Engineer": "专职评测 LLM 效果，构建评测体系和基准",
        "RAG Engineer": "专注检索增强生成的工程化，是知识库类产品的核心角色",
        "AI Product Manager": "懂技术的 AI 产品经理，同时理解业务和模型能力边界",
        "MLOps Engineer": "AI 模型的 DevOps，负责训练/部署/监控全链路",
        "AI全栈工程师": "从前端到 Agent 到后端一手包办，初创公司首选",
        "多模态工程师": "图文音视频多模态理解与生成，新兴且稀缺",
    }
    for i, (name, cnt) in enumerate(emerging.items()):
        desc = em_desc.get(name, "新兴岗位，市场需求持续增长")
        color = PALETTE[i % len(PALETTE)]
        trend = "🔥 爆发中" if cnt >= 5 else "📈 增长中" if cnt >= 2 else "🌱 萌芽"
        em_cards += f"""
<div class="em-card">
  <div class="em-header">
    <span class="em-name" style="color:{color}">{name}</span>
    <span class="em-trend">{trend}</span>
    <span class="em-cnt" style="color:{color}">{cnt}次</span>
  </div>
  <p class="em-desc">{desc}</p>
</div>"""

    # 处理 forecast 文本 → HTML
    def fmt_forecast(text: str) -> str:
        if not text:
            return "<p style='color:#7d8590'>预测生成中...</p>"
        lines = text.split("\n")
        result = []
        for line in lines:
            line = line.strip()
            if not line:
                result.append("<br>")
            elif line.startswith("**") and line.endswith("**"):
                result.append(f'<h3 class="fc-h3">{line.strip("*")}</h3>')
            elif re.match(r'^\*\*[一二三四五六].+\*\*', line):
                content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
                result.append(f'<h3 class="fc-h3">{content}</h3>')
            else:
                content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
                result.append(f'<p>{content}</p>')
        return "\n".join(result)

    forecast_html = fmt_forecast(forecast)

    # Chart.js 图表
    charts = f"""
<div class="charts-grid">
  <div class="chart-box">
    <h3>岗位类型分布</h3>
    <canvas id="cCat" height="280"></canvas>
    <script>new Chart(document.getElementById('cCat'),{{
      type:'doughnut',
      data:{{labels:{_j(cat_labels)},datasets:[{{data:{_j(cat_values)},backgroundColor:{_j(cat_colors)},borderWidth:2,borderColor:'#0d1117'}}]}},
      options:{{responsive:true,plugins:{{legend:{{position:'bottom',labels:{{color:'#8b949e',font:{{size:10}},boxWidth:10}}}}}}}}
    }});</script>
  </div>
  <div class="chart-box">
    <h3>各类型平均薪资对比 (K)</h3>
    <canvas id="cSal" height="280"></canvas>
    <script>new Chart(document.getElementById('cSal'),{{
      type:'bar',
      data:{{labels:{_j(sal_labels)},datasets:[{{data:{_j(sal_values)},backgroundColor:{_j(PALETTE[:len(sal_labels)])},borderRadius:4}}]}},
      options:{{indexAxis:'y',responsive:true,plugins:{{legend:{{display:false}}}},scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
    }});</script>
  </div>
  <div class="chart-box" style="grid-column:1/-1">
    <h3>新兴岗位出现频次</h3>
    <canvas id="cEm" height="160"></canvas>
    <script>new Chart(document.getElementById('cEm'),{{
      type:'bar',
      data:{{labels:{_j(em_labels)},datasets:[{{data:{_j(em_values)},backgroundColor:{_j(PALETTE[:len(em_labels)])},borderRadius:4}}]}},
      options:{{responsive:true,plugins:{{legend:{{display:false}}}},scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
    }});</script>
  </div>
</div>"""

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 行业岗位结构分析 · 未来预测</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0d1117;color:#e6edf3;font-family:-apple-system,'PingFang SC',sans-serif;padding:32px;max-width:1100px;margin:0 auto}}
h1{{font-size:1.8rem;font-weight:700;margin-bottom:6px}}
.meta{{color:#7d8590;font-size:0.82rem;margin-bottom:28px}}
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:12px;margin-bottom:32px}}
.kpi{{background:#161b22;border:1px solid #21262d;border-radius:10px;padding:14px 18px}}
.kpi .val{{font-size:1.9rem;font-weight:700}}
.kpi .lbl{{font-size:0.7rem;color:#7d8590;margin-top:3px}}
.sec{{background:#161b22;border:1px solid #21262d;border-radius:14px;padding:24px;margin-bottom:24px}}
.sec h2{{font-size:1rem;font-weight:600;color:#e6edf3;margin-bottom:18px;padding-bottom:12px;border-bottom:1px solid #21262d}}
.charts-grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:24px}}
.chart-box{{background:#161b22;border:1px solid #21262d;border-radius:12px;padding:20px}}
.chart-box h3{{font-size:0.85rem;color:#8b949e;margin-bottom:14px}}
.cat-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.cat-card{{background:#0d1117;border-radius:10px;padding:14px 16px}}
.cat-header{{display:flex;align-items:center;gap:10px;margin-bottom:10px}}
.cat-icon{{font-size:1.4rem;flex-shrink:0}}
.cat-name{{font-size:0.88rem;font-weight:600;color:#e6edf3}}
.cat-meta{{font-size:0.72rem;color:#7d8590;margin-top:2px}}
.cat-pct{{font-size:1.4rem;font-weight:700;margin-left:auto;flex-shrink:0}}
.cat-titles{{padding-left:14px;color:#7d8590;font-size:0.72rem;line-height:1.8;list-style:disc}}
.em-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}}
.em-card{{background:#0d1117;border-radius:10px;padding:14px 16px;border:1px solid #21262d}}
.em-header{{display:flex;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap}}
.em-name{{font-size:0.88rem;font-weight:600}}
.em-trend{{font-size:0.72rem;background:#21262d;padding:2px 8px;border-radius:4px;color:#8b949e}}
.em-cnt{{font-size:0.85rem;font-weight:700;margin-left:auto}}
.em-desc{{font-size:0.78rem;color:#7d8590;line-height:1.6}}
.forecast-body{{line-height:1.9;font-size:0.88rem;color:#c9d1d9}}
.fc-h3{{color:#4F8EF7;font-size:0.95rem;margin:20px 0 10px;font-weight:600}}
.forecast-body p{{margin-bottom:10px}}
.forecast-body strong{{color:#e6edf3}}
.footer{{text-align:center;color:#484f58;font-size:0.72rem;margin-top:48px;padding-top:20px;border-top:1px solid #21262d}}
@media(max-width:700px){{.charts-grid{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<h1>🗂️ AI 行业岗位结构分析 · 未来预测</h1>
<div class="meta">数据来源：BOSS 直聘 · {now} · 共 {len(records)} 个岗位 · {len(categorized)} 个岗位类型 · DeepSeek 趋势预测</div>

<div class="kpi-row">
  <div class="kpi"><div class="val" style="color:#4F8EF7">{len(records)}</div><div class="lbl">分析岗位总数</div></div>
  <div class="kpi"><div class="val" style="color:#43C59E">{len(categorized)}</div><div class="lbl">岗位类型数</div></div>
  <div class="kpi"><div class="val" style="color:#F7A24F">{len(emerging)}</div><div class="lbl">新兴岗位数</div></div>
  <div class="kpi"><div class="val" style="color:#A78BFA">{max(cat_values)}</div><div class="lbl">最大类型岗位数</div></div>
  <div class="kpi"><div class="val" style="color:#E05C5C">{max(sal_values) if sal_values else 0}K</div><div class="lbl">最高均薪岗位</div></div>
</div>

{charts}

<div class="sec">
  <h2>📋 岗位类型详细分布</h2>
  <div class="cat-grid">{cat_cards}</div>
</div>

<div class="sec">
  <h2>🌱 新兴 / 特色岗位识别</h2>
  <div class="em-grid">{em_cards}</div>
</div>

<div class="sec">
  <h2>🔮 AI 岗位结构预测（DeepSeek 分析）</h2>
  <div class="forecast-body">{forecast_html}</div>
</div>

<div class="footer">本报告基于 BOSS 直聘公开招聘数据，由 DeepSeek AI 分析生成，仅供个人职业研究参考 · {now}</div>
</body>
</html>"""
