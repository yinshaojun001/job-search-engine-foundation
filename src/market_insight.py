"""市场深度洞察报告 — 数据+图表+AI结论 三位一体"""
from __future__ import annotations

import json
import os
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from .bi_analyzer import BIAnalysis
from .schemas import ParsedJobRecord, RawJobRecord

# ── 图表组件 ────────────────────────────────────────────────────────────────

PALETTE = ["#4F8EF7","#43C59E","#F7A24F","#E05C5C","#A78BFA",
           "#60C8E8","#F97316","#22D3EE","#A3E635","#FB7185",
           "#818CF8","#34D399","#FBBF24","#C084FC","#38BDF8"]

def _j(o): return json.dumps(o, ensure_ascii=False)

def _hbar(cid, labels, values, colors=None):
    clrs = colors or [PALETTE[i % len(PALETTE)] for i in range(len(labels))]
    return f"""<canvas id="{cid}" height="220"></canvas>
<script>new Chart(document.getElementById('{cid}'),{{
  type:'bar',
  data:{{labels:{_j(labels)},datasets:[{{data:{_j(values)},backgroundColor:{_j(clrs)},borderRadius:4}}]}},
  options:{{indexAxis:'y',responsive:true,plugins:{{legend:{{display:false}}}},
    scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script>"""

def _doughnut(cid, labels, values):
    clrs = PALETTE[:len(labels)]
    return f"""<canvas id="{cid}" height="260"></canvas>
<script>new Chart(document.getElementById('{cid}'),{{
  type:'doughnut',
  data:{{labels:{_j(labels)},datasets:[{{data:{_j(values)},backgroundColor:{_j(clrs)},borderWidth:2,borderColor:'#0d1117'}}]}},
  options:{{responsive:true,plugins:{{legend:{{position:'bottom',labels:{{color:'#8b949e',font:{{size:10}},boxWidth:10}}}}}}}}
}});</script>"""

def _vbar(cid, labels, values, colors=None):
    clrs = colors or PALETTE[:len(labels)]
    return f"""<canvas id="{cid}" height="200"></canvas>
<script>new Chart(document.getElementById('{cid}'),{{
  type:'bar',
  data:{{labels:{_j(labels)},datasets:[{{data:{_j(values)},backgroundColor:{_j(clrs)},borderRadius:4}}]}},
  options:{{responsive:true,plugins:{{legend:{{display:false}}}},
    scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script>"""


# ── 数据提炼 ────────────────────────────────────────────────────────────────

def _build_stats(records: list[ParsedJobRecord], bi: BIAnalysis, raw_records: list[RawJobRecord] | None = None) -> dict:
    from itertools import combinations

    company_cnt = Counter(r.company_name for r in records if r.company_name)
    big_corps = ["字节跳动","百度","阿里","腾讯","华为","小米","美团","京东","网易","360","快手","达佳","行吟","高德","三六零"]
    big_jobs = sum(v for k,v in company_cnt.items() if any(b in k for b in big_corps))

    sal_order = ["<20K","20-30K","30-40K","40-60K","60K+"]
    sal_labels = [s for s in sal_order if bi.salary_buckets.get(s,0) > 0]
    sal_values = [bi.salary_buckets[s] for s in sal_labels]

    exp_order = ["应届/经验不限","1年以下","1-3年","3-5年","5年以上"]
    exp_labels = [s for s in exp_order if bi.exp_buckets.get(s,0) > 0]
    exp_values = [bi.exp_buckets[s] for s in exp_labels]

    # 学历分布
    edu_order = ["博士","硕士","本科","大专","学历不限"]
    edu_cnt = Counter(r.education_level for r in records if r.education_level)
    edu_labels = [e for e in edu_order if edu_cnt.get(e, 0) > 0]
    edu_values = [edu_cnt[e] for e in edu_labels]

    # 福利/股权信号
    BENEFIT_KEYS = ["股票期权","年终奖","绩效奖金","餐补","住房补贴","加班补助","补充医疗保险","免费班车","通讯补贴","保底工资","带薪年假","定期体检"]
    benefit_cnt: Counter = Counter()
    equity_cnt = 0
    if raw_records:
        for r in raw_records:
            tags = r.job_tags if isinstance(r.job_tags, list) else []
            for tag in tags:
                if tag in BENEFIT_KEYS:
                    benefit_cnt[tag] += 1
                if tag == "股票期权":
                    equity_cnt += 1

    # 关键词热度
    kw_cnt = Counter(r.keyword for r in records if r.keyword)
    kw_top = kw_cnt.most_common(15)

    # 薪资 × 经验交叉矩阵
    sal_exp_matrix: dict = {}
    exp_keys = ["1年以下","1-3年","3-5年","5年以上","经验不限/未知"]
    sal_keys = ["<20K","20-30K","30-40K","40-60K","60K+"]
    for r in records:
        if not r.salary_max_k or not r.experience_text:
            continue
        s_bucket = ("<20K" if r.salary_max_k < 20 else
                    "20-30K" if r.salary_max_k < 30 else
                    "30-40K" if r.salary_max_k < 40 else
                    "40-60K" if r.salary_max_k < 60 else "60K+")
        e_text = r.experience_text
        e_bucket = next((e for e in exp_keys if e[:3] in e_text or e_text in e), "经验不限/未知")
        sal_exp_matrix[(e_bucket, s_bucket)] = sal_exp_matrix.get((e_bucket, s_bucket), 0) + 1
    heatmap_data = [[sal_exp_matrix.get((exp, sal), 0) for sal in sal_keys] for exp in exp_keys]

    # ── 新维度 1：精细薪资分布（5K一档）──────────────────────────────
    sal_fine: Counter = Counter()
    for r in records:
        if r.salary_min_k and r.salary_max_k:
            mid = (r.salary_min_k + r.salary_max_k) / 2
            bucket = int(mid // 5) * 5
            sal_fine[bucket] += 1
    sal_fine_labels = [f"{k}-{k+5}K" for k in sorted(sal_fine.keys()) if k < 80]
    sal_fine_values = [sal_fine[k] for k in sorted(sal_fine.keys()) if k < 80]
    # 找薪资跳跃点：相邻两档差值最大处
    sal_jump_idx = 0
    if len(sal_fine_values) > 2:
        diffs = [sal_fine_values[i] - sal_fine_values[i+1] for i in range(len(sal_fine_values)-1)]
        sal_jump_idx = diffs.index(max(diffs))

    # ── 新维度 2：岗位类型 × 薪资（搜索词作代理）──────────────────────
    kw_sal: dict = {}
    for r in records:
        if r.keyword and r.salary_min_k and r.salary_max_k:
            mid = (r.salary_min_k + r.salary_max_k) / 2
            if r.keyword not in kw_sal:
                kw_sal[r.keyword] = []
            kw_sal[r.keyword].append(mid)
    kw_sal_ranked = sorted(
        [(k, round(sum(v)/len(v)), len(v)) for k, v in kw_sal.items() if len(v) >= 5],
        key=lambda x: -x[1]
    )[:15]

    # ── 新维度 3：技能共现矩阵 ──────────────────────────────────────
    CORE_SKILLS = ["Agent","LLM","RAG","Workflow","Prompt","Python","LangChain",
                   "多模态","Fine-tuning","Deployment","Tool Calling","LangGraph",
                   "Dify","向量数据库","API/Backend"]
    cooccur: Counter = Counter()
    for r in records:
        skills = list(set(s for s in r.skill_terms if s in CORE_SKILLS))
        for a, b in combinations(sorted(skills), 2):
            cooccur[(a, b)] += 1
    cooccur_top = cooccur.most_common(20)
    # 节点强度（用于图表大小）
    node_strength: Counter = Counter()
    for (a, b), cnt in cooccur_top:
        node_strength[a] += cnt
        node_strength[b] += cnt

    # ── 新维度 4：时间趋势（按爬取批次）──────────────────────────────
    # 将 crawl_time 分成早批（4月）和晚批（6月）
    early_kw: Counter = Counter()
    late_kw: Counter = Counter()
    for r in records:
        if not r.crawl_time or not r.keyword:
            continue
        month = r.crawl_time[5:7] if len(r.crawl_time) >= 7 else ""
        if month in ("04", "05"):
            early_kw[r.keyword] += 1
        elif month == "06":
            late_kw[r.keyword] += 1

    # 增速 = (晚批 - 早批) / max(早批, 1)
    all_kws = set(early_kw.keys()) | set(late_kw.keys())
    trend_data = []
    for kw in all_kws:
        e, l = early_kw.get(kw, 0), late_kw.get(kw, 0)
        if e + l >= 8:  # 过滤低频词
            growth = round((l - e) / max(e, 1) * 100)
            trend_data.append({"kw": kw, "early": e, "late": l, "growth": growth})
    trend_rising = sorted(trend_data, key=lambda x: -x["growth"])[:10]
    trend_falling = sorted(trend_data, key=lambda x: x["growth"])[:5]

    return {
        "total_jobs": bi.total_jobs,
        "total_companies": len(bi.unique_companies),
        "big_jobs": big_jobs,
        "startup_jobs": bi.total_jobs - big_jobs,
        "big_ratio": round(big_jobs / bi.total_jobs * 100) if bi.total_jobs else 0,
        "top_companies": company_cnt.most_common(15),
        "intent_top": bi.business_intents.most_common(12),
        "layer_top": bi.product_layers.most_common(10),
        "framework_top": bi.agent_frameworks.most_common(10),
        "capability_top": bi.capabilities.most_common(10),
        "industry_top": bi.industries.most_common(10),
        "model_top": bi.model_ecosystem.most_common(8),
        "brand_top": bi.product_brands.most_common(12),
        "sal_labels": sal_labels,
        "sal_values": sal_values,
        "exp_labels": exp_labels,
        "exp_values": exp_values,
        "avg_salary": _avg_salary(records),
        "edu_labels": edu_labels,
        "edu_values": edu_values,
        "equity_cnt": equity_cnt,
        "equity_ratio": round(equity_cnt / bi.total_jobs * 100) if bi.total_jobs else 0,
        "benefit_top": benefit_cnt.most_common(10),
        "kw_top": kw_top,
        "heatmap_exp": exp_keys,
        "heatmap_sal": sal_keys,
        "heatmap_data": heatmap_data,
        # 新维度
        "sal_fine_labels": sal_fine_labels,
        "sal_fine_values": sal_fine_values,
        "sal_jump_idx": sal_jump_idx,
        "kw_sal_ranked": kw_sal_ranked,
        "cooccur_top": cooccur_top,
        "node_strength": dict(node_strength.most_common(15)),
        "trend_rising": trend_rising,
        "trend_falling": trend_falling,
    }


def _avg_salary(records):
    vals = [(r.salary_min_k + r.salary_max_k) / 2 for r in records if r.salary_min_k and r.salary_max_k]
    return round(sum(vals) / len(vals)) if vals else 0


# ── LLM 分维度结论 ──────────────────────────────────────────────────────────

SECTION_PROMPTS = {
    "market_landscape": {
        "title": "① 市场格局：大厂 vs 创业公司在押注什么",
        "template": """基于 BOSS 直聘真实招聘数据分析：
- 总岗位 {total_jobs}，涉及 {total_companies} 家公司
- 大厂岗位 {big_jobs} 个（{big_ratio}%），创业公司 {startup_jobs} 个（{startup_ratio}%）
- 招聘最多前5：{top5_companies}
- 最热赛道：{top5_intents}

请深度分析：
1. 大厂和创业公司分别在押注哪些 AI 方向？背后的战略逻辑是什么？
2. 从岗位分布能看出哪些公司正在构建什么产品？有没有出乎意料的发现？
3. 目前市场处于什么竞争阶段——价格战、差异化、还是跑马圈地？
第一句就给判断，数字是论据不是结论，说人话，不要铺垫。300字以内。"""
    },
    "real_demand": {
        "title": "② 真实诉求：公司表面招 AI 工程师，背后想解决什么",
        "template": """业务意图分布（来自 {total_jobs} 个岗位的 JD 分析）：
{intent_data}

请分析：
1. 这些业务意图背后，企业真正的商业痛点是什么？
2. Agent工作流/自动化排第一，这说明 AI 落地正处于哪个阶段？
3. 哪些意图是真正大规模商业化的，哪些还在探索期？
4. 从这些诉求里，能读出什么产品机会是当前被严重低估的？
有什么意外发现就直说，有判断就亮出来，别说"值得关注"这种废话。300字以内。"""
    },
    "product_opportunity": {
        "title": "③ 产品机会：哪些方向被严重低估，哪些已经过热",
        "template": """产品生态层分布：
{layer_data}

框架热度：{framework_data}

请分析：
1. 从招聘信号看，哪些产品方向已经过热（内卷）？哪些被严重低估？
2. LangChain vs Dify vs LangGraph 的格局说明了什么？各自适合什么类型公司？
3. 如果你是创业者，现在最应该切哪个细分赛道？理由是什么？
4. 未来 6 个月，哪个产品层级的招聘会最猛？为什么？
直接给方向判断，不许模糊，不许说"各有优劣"。300字以内。"""
    },
    "talent_gap": {
        "title": "④ 人才缺口：市场最缺什么能力组合",
        "template": """能力需求热度（来自岗位 JD 提取）：
{capability_data}

薪资分布：{salary_data}
经验要求：{exp_data}
平均薪资：{avg_salary}K

请分析：
1. 从能力分布看，市场最稀缺的能力组合是什么？单点能力 vs 复合能力哪个更值钱？
2. 薪资分布说明了什么？什么样的人能拿到 40K+？
3. 经验要求的分布揭示了什么问题——是行业太新没经验可招，还是真的缺 1-3 年实战人？
4. 如果你是求职者，现在应该重点补什么能力才能在 6 个月内变得最值钱？
第一句给核心判断，具体可操作，200字以内。"""
    },
    "industry_trend": {
        "title": "⑤ 行业趋势：AI 正在经历哪个阶段",
        "template": """行业应用分布：
{industry_data}

模型生态：{model_data}

请分析：
1. 从行业分布看，AI 目前在哪些行业真正落地了？哪些还是 PPT 阶段？
2. 教育/AI助教排第一——这是真需求还是蹭热点？背后的商业逻辑是什么？
3. 国产模型 vs OpenAI/Claude vs 开源 Llama 的格局说明什么？中国 AI 生态的真实水位在哪？
4. 接下来 12 个月，哪个行业的 AI 渗透会最快？为什么是这个行业？
有商业判断直说，别只列数据。250字以内。"""
    },
    "pm_takeaway": {
        "title": "⑥ 给产品人的行动建议",
        "template": """综合全部数据（{total_jobs}个岗位，{total_companies}家公司，{total_jobs}条JD分析）：
- 最热意图：{top5_intents}
- 最缺能力：{capability_data}
- 最热框架：{framework_data}
- 平均薪资：{avg_salary}K

给产品人的行动清单：
1. AI 产品人现在最大的机会窗口在哪里？窗口还有多久？
2. 未来 12 个月，哪 3 个能力组合最具竞争壁垒？
3. 哪些方向现在看起来热，但 12 个月后会是红海？
4. 如果只能做一件事提升市场价值，是什么？
直接给清单，不要铺垫，不要说"持续学习"，不要三段排比收尾。300字以内。"""
    },
    "equity_benefit": {
        "title": "⑦ 股权福利信号：公司阶段与招聘诚意",
        "template": """福利/股权数据（来自 {total_jobs} 个岗位）：
- 提供股票期权：{equity_cnt} 家（占比 {equity_ratio}%）
- 福利TOP10：{benefit_data}

请分析：
1. 44% 公司提供期权说明什么？这批 AI 公司处于什么融资/发展阶段？
2. 从福利组合能判断哪类公司更值得加入？哪些福利是画饼，哪些是真实力？
3. 期权 vs 现金，现在该怎么选？
有立场，别中立，200字以内。"""
    },
    "keyword_signal": {
        "title": "⑧ 搜索关键词热度：行业最新技术脉搏",
        "template": """搜索关键词热度排名（岗位数）：
{kw_data}

请分析：
1. MCP、Workflow 等新词的出现说明 AI 技术栈正在如何演进？
2. RAG vs Agent vs LLM 的热度对比，行业重心在哪里？
3. 接下来 6 个月哪个方向的岗位会爆发？
直接给趋势判断，200字以内。"""
    },
    "edu_career": {
        "title": "⑨ 学历门槛 × 薪资路径：AI 行业正在打破什么",
        "template": """学历分布：{edu_data}
薪资×经验交叉（高薪岗集中在）：{sal_exp_data}

请分析：
1. 本科占比 {edu_pct}%，AI 行业的学历门槛和传统互联网比有何不同？
2. 1-3年就能拿 40K+ 说明了什么？
3. 对非名校、非科班背景的人来说，AI 行业是机会还是陷阱？
实质性判断，别说"努力就行"，200字以内。"""
    },
    "salary_structure": {
        "title": "⑩ 薪资结构精析：市场定价逻辑与跳跃点",
        "template": """精细薪资分布（5K一档，共{total_jobs}个有薪资岗位）：
{sal_fine_data}

薪资跳跃点观察：{jump_point}附近出现明显断层

岗位类型薪资天花板排名：
{kw_sal_data}

请分析，用"数据→机制→行动"结构：
1. 【数据】30-35K 是密度最高区间，{jump_point}处出现断层——市场把人才分成了哪两层？
2. 【机制】断层两侧的人有什么本质能力差异（不是经验差异）？
3. 【行动】现在在 25-35K 的人，突破到 45K+ 的最短路径是什么？
引用数据，有判断，250字以内。"""
    },
    "skill_network": {
        "title": "⑪ 技能共现网络：市场认可的能力组合",
        "template": """技能共现TOP15（两个技能同时出现在同一JD的频次）：
{cooccur_data}

节点强度（技能在共现关系中的总连接权重）：
{node_strength_data}

请分析，用"数据→机制→行动"结构：
1. 【数据】Agent+LLM 共现{agent_llm_cnt}次居首，Agent+RAG {agent_rag_cnt}次——Agent 岗的标准技术栈是什么？
2. 【机制】为什么这些技能被市场捆绑要求？单独掌握一项而没有配套，处境是什么？
3. 【行动】只会 Python+LLM 调用，下一步优先补 RAG 还是 Agent 框架？
给出学习路径优先级，250字以内。"""
    },
    "time_trend": {
        "title": "⑫ 时间趋势：4月→6月，市场在往哪走",
        "template": """时间趋势数据（4-5月 vs 6月批次对比）：

增速最快的方向（增长率%）：
{rising_data}

降温的方向：
{falling_data}

请分析，用"数据→机制→行动"结构：
1. 【数据】哪些方向在两个月内明显增长？哪些在降温？
2. 【机制】背后是技术突破、产品爆发、还是资本流向驱动的？
3. 【行动】现在应该立即学什么，还是可以等等再看？给出时间窗口。
有时效性，别说"持续关注"，250字以内。"""
    },
    "project_taxonomy": {
        "title": "⑬ AI 项目全景分类与选型指南",
        "template": """基于 {total_jobs} 个上海 AI 岗位数据，覆盖 {total_companies} 家公司的实际产品方向：

六大项目类型岗位分布：
{taxonomy_data}

各类型代表公司：
{taxonomy_companies}

最热框架分布：{framework_data}
最热能力需求：{capability_data}

从开发者和使用者双视角，分析这六大类 AI 项目（400字左右）：

对每种类型给出：适合什么场景、真正的壁垒在哪、最容易踩的坑、出现什么信号说明该选这个

最后给出跨类型选型决策树：从"你有什么资源/约束"推导最优路径。
有立场，不许说"各有优缺点"，引用数据做论据。"""
    },
}


def _build_section_prompt(key: str, stats: dict) -> str:
    tmpl = SECTION_PROMPTS[key]["template"]
    intent_data = "\n".join(f"  - {k}: {v}个岗位" for k,v in stats["intent_top"][:8])
    layer_data = "\n".join(f"  - {k}: {v}个岗位" for k,v in stats["layer_top"][:8])
    framework_data = "、".join(f"{k}({v})" for k,v in stats["framework_top"][:6])
    cap_data = "\n".join(f"  - {k}: {v}个岗位" for k,v in stats["capability_top"][:8])
    ind_data = "\n".join(f"  - {k}: {v}个岗位" for k,v in stats["industry_top"][:8])
    model_data = "、".join(f"{k}({v})" for k,v in stats["model_top"][:6])
    sal_data = "、".join(f"{l}({v}岗)" for l,v in zip(stats["sal_labels"], stats["sal_values"]))
    exp_data = "、".join(f"{l}({v}岗)" for l,v in zip(stats["exp_labels"], stats["exp_values"]))
    top5 = "、".join(f"{k}({v}岗)" for k,v in stats["top_companies"][:5])
    top5_intents = "、".join(f"{k}({v})" for k,v in stats["intent_top"][:5])
    benefit_data = "、".join(f"{k}({v})" for k,v in stats["benefit_top"][:8])
    kw_data = "\n".join(f"  - {k}: {v}个岗位" for k,v in stats["kw_top"][:12])
    edu_data = "、".join(f"{l}({v}岗)" for l,v in zip(stats["edu_labels"], stats["edu_values"]))
    edu_pct = round(stats["edu_values"][stats["edu_labels"].index("本科")] / stats["total_jobs"] * 100) if "本科" in stats["edu_labels"] else 0
    sal_exp_pairs = []
    for ei, exp in enumerate(stats["heatmap_exp"]):
        for si, sal in enumerate(stats["heatmap_sal"]):
            v = stats["heatmap_data"][ei][si]
            if v >= 10:
                sal_exp_pairs.append(f"{exp}×{sal}({v}岗)")
    sal_exp_data = "、".join(sal_exp_pairs[:8])
    # 新维度数据
    sal_fine_data = "\n".join(f"  - {l}: {v}个" for l,v in zip(stats["sal_fine_labels"], stats["sal_fine_values"]))
    jump_point = stats["sal_fine_labels"][stats["sal_jump_idx"]] if stats["sal_fine_labels"] else "35-40K"
    kw_sal_data = "\n".join(f"  - {k}: 均薪{avg}K ({cnt}岗)" for k,avg,cnt in stats["kw_sal_ranked"][:12])
    cooccur_data = "\n".join(f"  - {a}+{b}: {cnt}次" for (a,b),cnt in stats["cooccur_top"][:15])
    node_strength_data = "、".join(f"{k}({v})" for k,v in list(stats["node_strength"].items())[:10])
    agent_llm_cnt = next((cnt for (a,b),cnt in stats["cooccur_top"] if set([a,b]) == {"Agent","LLM"}), 0)
    agent_rag_cnt = next((cnt for (a,b),cnt in stats["cooccur_top"] if set([a,b]) == {"Agent","RAG"}), 0)
    rising_data = "\n".join(f"  - {d['kw']}: 早批{d['early']}→晚批{d['late']} (+{d['growth']}%)" for d in stats["trend_rising"][:8])
    falling_data = "\n".join(f"  - {d['kw']}: 早批{d['early']}→晚批{d['late']} ({d['growth']}%)" for d in stats["trend_falling"][:5])

    # project_taxonomy 数据
    TAXONOMY_KEYWORDS = {
        "Agent / 工作流自动化": ["Agent", "Workflow", "工作流", "RPA", "自动化", "Multi-Agent"],
        "RAG / 知识库问答": ["RAG", "知识库", "向量检索", "Embedding", "文档问答"],
        "AIGC / 内容生成": ["AIGC", "内容生成", "文案", "图像生成", "多模态生成", "Stable Diffusion"],
        "模型微调 / 训练": ["微调", "Fine-tuning", "预训练", "RLHF", "SFT", "训练"],
        "推理部署 / 系统工程": ["推理", "部署", "vLLM", "TensorRT", "量化", "推理加速", "inference"],
        "数据分析 / 决策辅助": ["数据分析", "BI", "决策", "报表", "数据挖掘", "NL2SQL"],
    }
    taxonomy_counts: dict = {k: 0 for k in TAXONOMY_KEYWORDS}
    taxonomy_company_map: dict = {k: set() for k in TAXONOMY_KEYWORDS}
    from collections import Counter as _Counter
    intent_dict = dict(stats["intent_top"])
    for cat, kws in TAXONOMY_KEYWORDS.items():
        for kw in kws:
            taxonomy_counts[cat] += intent_dict.get(kw, 0)
    # fallback: use intent_top directly mapped by name prefix
    intent_top_dict = dict(stats["intent_top"])
    INTENT_TO_TAXONOMY = {
        "Agent工作流/自动化": "Agent / 工作流自动化",
        "数据分析/决策辅助": "数据分析 / 决策辅助",
        "内容生成/AIGC": "AIGC / 内容生成",
        "RAG知识库": "RAG / 知识库问答",
        "模型微调/训练": "模型微调 / 训练",
        "推理部署": "推理部署 / 系统工程",
    }
    for intent_kw, tax_cat in INTENT_TO_TAXONOMY.items():
        for intent_name, cnt in stats["intent_top"]:
            if intent_kw in intent_name:
                taxonomy_counts[tax_cat] = max(taxonomy_counts[tax_cat], cnt)
    # use top companies per category from product_map cache if available
    product_map_cache_path = Path("data/product_map_cache.json")
    if product_map_cache_path.exists():
        try:
            pm = json.loads(product_map_cache_path.read_text(encoding="utf-8"))
            for company, info in pm.items():
                direction = info.get("product_direction", "") + info.get("summary", "")
                for cat, kws in TAXONOMY_KEYWORDS.items():
                    if any(kw in direction for kw in kws):
                        taxonomy_company_map[cat].add(company[:6])
        except Exception:
            pass
    taxonomy_data = "\n".join(
        f"  - {cat}: ~{cnt}个岗位" for cat, cnt in sorted(taxonomy_counts.items(), key=lambda x: -x[1])
    )
    taxonomy_companies = "\n".join(
        f"  - {cat}: {', '.join(list(companies)[:4]) or '暂无'}"
        for cat, companies in taxonomy_company_map.items()
        if companies
    )

    return tmpl.format(
        total_jobs=stats["total_jobs"],
        total_companies=stats["total_companies"],
        big_jobs=stats["big_jobs"],
        big_ratio=stats["big_ratio"],
        startup_jobs=stats["startup_jobs"],
        startup_ratio=100-stats["big_ratio"],
        top5_companies=top5,
        top5_intents=top5_intents,
        intent_data=intent_data,
        layer_data=layer_data,
        framework_data=framework_data,
        capability_data=cap_data,
        industry_data=ind_data,
        model_data=model_data,
        salary_data=sal_data,
        exp_data=exp_data,
        avg_salary=stats["avg_salary"],
        equity_cnt=stats["equity_cnt"],
        equity_ratio=stats["equity_ratio"],
        benefit_data=benefit_data,
        kw_data=kw_data,
        edu_data=edu_data,
        edu_pct=edu_pct,
        sal_exp_data=sal_exp_data,
        sal_fine_data=sal_fine_data,
        jump_point=jump_point,
        kw_sal_data=kw_sal_data,
        cooccur_data=cooccur_data,
        node_strength_data=node_strength_data,
        agent_llm_cnt=agent_llm_cnt,
        agent_rag_cnt=agent_rag_cnt,
        rising_data=rising_data,
        falling_data=falling_data,
        taxonomy_data=taxonomy_data,
        taxonomy_companies=taxonomy_companies,
    )


def generate_section_insights(stats: dict, cache_path: Path = Path("data/insight_sections_cache.json")) -> dict[str, str]:
    """为每个维度单独调用 DeepSeek 生成结论，带缓存"""
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL_MICRO", "deepseek-chat")

    cache: dict = {}
    cache_key = str(stats["total_jobs"])
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if raw.get("_key") == cache_key:
                cache = raw
                print(f"[insight] 使用缓存，{len([k for k in cache if not k.startswith('_')])} 个维度")
        except Exception:
            pass

    if not api_key:
        return {k: "" for k in SECTION_PROMPTS}

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)

    results = {}
    for key in SECTION_PROMPTS:
        if key in cache:
            results[key] = cache[key]
            continue
        prompt = _build_section_prompt(key, stats)
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": """你是一个在 AI 行业摸爬滚打了八年的产品经理，见过太多泡沫和踩坑，现在给朋友写市场分析备忘录。

写作风格要求：
- 直接说结论，不要先铺垫再揭晓。第一句就是核心判断
- 有自己的立场。不是"有观点认为……也有观点认为……"，而是"我认为……，理由是……"
- 数字要用，但数字不是结论本身。数字是论据，判断是你的
- 句子长短要变化。一句话的结论，然后展开。别写成八股文
- 说人话。"跑马圈地晚期"比"市场竞争激烈"好，"画饼"比"期权激励"直接
- 允许有情绪。某个发现很意外，就说"这让我有点意外"。某个趋势很危险，就说"这是个陷阱"
- 禁止使用：此外、值得注意的是、综上所述、不难发现、显而易见、总的来说、与此同时
- 禁止用三段排比结构收尾（"不仅……还……更……"）
- 禁止模糊归因（"业界普遍认为""有专家指出"）
- 段落结尾不要用金句，用事实或具体动作收尾"""},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=900, temperature=0.85,
            )
            text = resp.choices[0].message.content or ""
            results[key] = text
            cache[key] = text
            print(f"[insight] 完成维度: {key}")
        except Exception as e:
            print(f"[insight] 失败 {key}: {e}")
            results[key] = ""
        time.sleep(0.3)

    cache["_key"] = cache_key
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


# ── HTML 渲染 ───────────────────────────────────────────────────────────────

_SECTION_COUNTER = [0]

def _md_to_html(text: str) -> str:
    import re
    t = text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    # headings
    t = re.sub(r'^###\s+(.+)$', r'<h4 class="prose-h4">\1</h4>', t, flags=re.MULTILINE)
    t = re.sub(r'^##\s+(.+)$',  r'<h3 class="prose-h3">\1</h3>', t, flags=re.MULTILINE)
    # bold / italic
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong class="prose-strong">\1</strong>', t)
    t = re.sub(r'\*(.+?)\*',     r'<em class="prose-em">\1</em>', t)
    # 【tag】 labels → accent chip
    t = re.sub(r'【(.+?)】', r'<span class="prose-tag">【\1】</span>', t)
    # numbered list
    t = re.sub(r'^(\d+)\.\s+(.+)$',
               r'<div class="prose-li prose-li-num"><span class="prose-li-marker">\1</span><span>\2</span></div>',
               t, flags=re.MULTILINE)
    # bullet list
    t = re.sub(r'^[-•]\s+(.+)$',
               r'<div class="prose-li prose-li-dot"><span class="prose-li-marker">·</span><span>\1</span></div>',
               t, flags=re.MULTILINE)
    # blank lines → paragraph separator
    t = re.sub(r'\n{2,}', '</p><p class="prose-p">', t)
    t = re.sub(r'\n', ' ', t)
    return f'<p class="prose-p">{t}</p>'


def _section(icon: str, title: str, chart_html: str, insight_text: str, data_table: str = "", wide: bool = False) -> str:
    _SECTION_COUNTER[0] += 1
    num = f"{_SECTION_COUNTER[0]:02d}"
    insight_html = _md_to_html(insight_text) if insight_text else '<p class="prose-p prose-muted">分析生成中...</p>'
    pills_html = f"<div class='data-table'>{data_table}</div>" if data_table else ""
    header = f"""<div class="section-header">
    <span class="section-num">{num}</span>
    <h2 class="section-title">{title}</h2>
  </div>"""
    insight_block = f"""<div class="insight-box">
    <div class="insight-label">AI 洞察</div>
    <div class="prose">{insight_html}</div>
  </div>"""
    if wide:
        return f"""
<div class="section-card">
  {header}
  {pills_html}
  <div class="chart-wrap-full">{chart_html}</div>
  {insight_block}
</div>"""
    return f"""
<div class="section-card">
  {header}
  {pills_html}
  <div class="section-body">
    <div class="chart-wrap">{chart_html}</div>
    {insight_block}
  </div>
</div>"""


def _section_raw(icon: str, title: str, chart_html: str) -> str:
    _SECTION_COUNTER[0] += 1
    num = f"{_SECTION_COUNTER[0]:02d}"
    return f"""
<div class="section-card">
  <div class="section-header">
    <span class="section-num">{num}</span>
    <h2 class="section-title">{title}</h2>
  </div>
  <div class="chart-wrap-full">{chart_html}</div>
</div>"""


def render_insight_html(records: list[ParsedJobRecord], bi: BIAnalysis, raw_records: list[RawJobRecord] | None = None) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    stats = _build_stats(records, bi, raw_records)
    insights = generate_section_insights(stats)

    # ① 市场格局图：大厂 vs 创业 + Top15公司
    company_labels = [n[:8] for n,_ in stats["top_companies"][:12]]
    company_values = [v for _,v in stats["top_companies"][:12]]
    s1_chart = _hbar("cCompany", company_labels, company_values)
    s1_data = f'<div class="stat-pills"><span class="pill blue">大厂 {stats["big_jobs"]} 岗 ({stats["big_ratio"]}%)</span><span class="pill green">创业 {stats["startup_jobs"]} 岗 ({100-stats["big_ratio"]}%)</span></div>'

    # ② 业务意图图
    intent_labels = [k for k,_ in stats["intent_top"][:10]]
    intent_values = [v for _,v in stats["intent_top"][:10]]
    s2_chart = _hbar("cIntent", intent_labels, intent_values)

    # ③ 产品层 + 框架
    layer_labels = [k.split("·")[-1] for k,_ in stats["layer_top"][:8]]
    layer_values = [v for _,v in stats["layer_top"][:8]]
    fw_labels = [k for k,_ in stats["framework_top"][:8]]
    fw_values = [v for _,v in stats["framework_top"][:8]]
    s3_chart = _hbar("cLayer", layer_labels, layer_values) + "<div style='margin-top:16px'>" + _hbar("cFw", fw_labels, fw_values) + "</div>"

    # ④ 能力需求 + 薪资 + 经验（宽布局：3图并排）
    cap_labels = [k for k,_ in stats["capability_top"][:8]]
    cap_values = [v for _,v in stats["capability_top"][:8]]
    sal_colors = ["#6B7280","#4F8EF7","#43C59E","#F7A24F","#E05C5C"]
    s4_chart = (
        "<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;align-items:start'>" +
        "<div>" + _hbar("cCap", cap_labels, cap_values) + "</div>" +
        "<div>" + _vbar("cSal", stats["sal_labels"], stats["sal_values"], sal_colors) + "</div>" +
        "<div>" + _vbar("cExp", stats["exp_labels"], stats["exp_values"]) + "</div>" +
        "</div>"
    )
    s4_data = f'<div class="stat-pills"><span class="pill orange">平均薪资 {stats["avg_salary"]}K</span><span class="pill purple">1-3年经验需求最旺盛</span></div>'

    # ⑤ 行业 + 模型（宽布局：两图并排）
    ind_labels = [k for k,_ in stats["industry_top"][:8]]
    ind_values = [v for _,v in stats["industry_top"][:8]]
    model_labels = [k for k,_ in stats["model_top"]]
    model_values = [v for _,v in stats["model_top"]]
    s5_chart = (
        "<div style='display:grid;grid-template-columns:3fr 2fr;gap:24px;align-items:start'>" +
        "<div>" + _hbar("cInd", ind_labels, ind_values) + "</div>" +
        "<div>" + _doughnut("cModel", model_labels, model_values) + "</div>" +
        "</div>"
    )

    # ⑥ 品牌词热度
    brand_labels = [k for k,_ in stats["brand_top"][:10]]
    brand_values = [v for _,v in stats["brand_top"][:10]]
    s6_chart = _hbar("cBrand", brand_labels, brand_values)

    # ⑦ 股权福利信号
    benefit_labels = [k for k,_ in stats["benefit_top"][:10]]
    benefit_values = [v for _,v in stats["benefit_top"][:10]]
    equity_pct = stats["equity_ratio"]
    s7_chart = (
        f'<div style="display:flex;gap:32px;align-items:center;margin-bottom:16px">'
        f'<div style="text-align:center"><div style="font-size:3rem;font-weight:700;color:#A3E635">{equity_pct}%</div>'
        f'<div style="font-size:0.8rem;color:#7d8590;margin-top:4px">提供股票期权</div></div>'
        f'<div style="text-align:center"><div style="font-size:3rem;font-weight:700;color:#43C59E">{stats["equity_cnt"]}</div>'
        f'<div style="font-size:0.8rem;color:#7d8590;margin-top:4px">涉及岗位数</div></div>'
        f'</div>' +
        _hbar("cBenefit", benefit_labels, benefit_values)
    )

    # ⑧ 关键词热度
    kw_labels = [k for k,_ in stats["kw_top"][:12]]
    kw_values = [v for _,v in stats["kw_top"][:12]]
    s8_chart = _hbar("cKw", kw_labels, kw_values)

    # ⑨ 学历 + 薪资×经验热力图
    edu_labels = stats["edu_labels"]
    edu_values = stats["edu_values"]
    heatmap_exp = stats["heatmap_exp"]
    heatmap_sal = stats["heatmap_sal"]
    heatmap_data = stats["heatmap_data"]
    # 热力图用 Chart.js bubble chart 模拟
    bubble_datasets = []
    max_val = max(v for row in heatmap_data for v in row) or 1
    for ei, exp in enumerate(heatmap_exp):
        for si, sal in enumerate(heatmap_sal):
            v = heatmap_data[ei][si]
            if v > 0:
                bubble_datasets.append({
                    "label": f"{exp}×{sal}",
                    "data": [{"x": si, "y": ei, "r": max(4, round(v / max_val * 30))}],
                    "backgroundColor": PALETTE[(ei * len(heatmap_sal) + si) % len(PALETTE)] + "cc",
                })
    s9_chart = (
        "<div style='display:grid;grid-template-columns:1fr 2fr;gap:20px;align-items:start'>" +
        "<div>" + _doughnut("cEdu", edu_labels, edu_values) + "</div>" +
        f"""<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:10px">薪资 × 经验交叉热力图（圆越大 = 岗位越多）</p>
<canvas id="cHeatmap" height="200"></canvas>
<script>new Chart(document.getElementById('cHeatmap'),{{
  type:'bubble',
  data:{{datasets:{_j(bubble_datasets)}}},
  options:{{responsive:true,plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:function(c){{return c.dataset.label+': '+Math.round(c.raw.r/30*{max_val})+'岗';}}}}}}}},
    scales:{{
      x:{{min:-0.5,max:{len(heatmap_sal)-0.5},ticks:{{callback:function(v){{return {_j(heatmap_sal)}[v]||''}}}},grid:{{color:'#21262d'}}}},
      y:{{min:-0.5,max:{len(heatmap_exp)-0.5},ticks:{{callback:function(v){{return {_j(heatmap_exp)}[v]||''}}}},grid:{{color:'#21262d'}}}}
    }}
  }}
}});</script></div>""" +
        "</div>"
    )

    # ⑩ 精细薪资结构 — 5K档柱状 + 岗位类型薪资排名
    sal_fine_labels = stats["sal_fine_labels"]
    sal_fine_values = stats["sal_fine_values"]
    sal_jump_idx = stats["sal_jump_idx"]
    kw_sal_ranked = stats["kw_sal_ranked"]
    kw_sal_labels = [x[0] for x in kw_sal_ranked]
    kw_sal_values = [x[1] for x in kw_sal_ranked]
    kw_sal_cnts   = [x[2] for x in kw_sal_ranked]
    # 跳跃点标注色
    sal_fine_colors = [PALETTE[3] if i == sal_jump_idx else PALETTE[0] for i in range(len(sal_fine_labels))]
    s10_chart = (
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start'>"
        + f"""<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:8px">精细薪资分布（5K一档·红色=断层点）</p>
<canvas id="cSalFine" height="260"></canvas>
<script>new Chart(document.getElementById('cSalFine'),{{
  type:'bar',
  data:{{labels:{_j(sal_fine_labels)},datasets:[{{data:{_j(sal_fine_values)},backgroundColor:{_j(sal_fine_colors)},borderRadius:3}}]}},
  options:{{responsive:true,plugins:{{legend:{{display:false}}}},scales:{{x:{{ticks:{{maxRotation:45}},grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script></div>"""
        + f"""<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:8px">各岗位方向均薪排名 (K)</p>
<canvas id="cKwSal" height="260"></canvas>
<script>new Chart(document.getElementById('cKwSal'),{{
  type:'bar',
  data:{{labels:{_j(kw_sal_labels)},datasets:[{{data:{_j(kw_sal_values)},backgroundColor:{_j(PALETTE[:len(kw_sal_labels)])},borderRadius:3}}]}},
  options:{{indexAxis:'y',responsive:true,plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:function(c){{return c.raw+'K ('+{_j(kw_sal_cnts)}[c.dataIndex]+'岗)';}}}}}}}},
    scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script></div>"""
        + "</div>"
    )

    # ⑪ 技能共现网络 — 共现强度横条 + 节点强度气泡
    cooccur_top = stats["cooccur_top"]
    cooccur_labels = [f"{a}+{b}" for (a,b),_ in cooccur_top[:12]]
    cooccur_values = [cnt for _,cnt in cooccur_top[:12]]
    node_items = list(stats["node_strength"].items())[:10]
    node_labels = [k for k,_ in node_items]
    node_values = [v for _,v in node_items]
    s11_chart = (
        "<div style='display:grid;grid-template-columns:3fr 2fr;gap:20px;align-items:start'>"
        + "<div>" + _hbar("cCooccur", cooccur_labels, cooccur_values) + "</div>"
        + "<div>" + _vbar("cNodeStr", node_labels, node_values) + "</div>"
        + "</div>"
    )

    # ⑫ 时间趋势 — 增速排名横条 + 早/晚批对比
    trend_rising = stats["trend_rising"]
    trend_falling = stats["trend_falling"]
    tr_labels = [d["kw"] for d in trend_rising[:8]]
    tr_growth  = [d["growth"] for d in trend_rising[:8]]
    tr_early   = [d["early"] for d in trend_rising[:8]]
    tr_late    = [d["late"]  for d in trend_rising[:8]]
    tf_labels  = [d["kw"] for d in trend_falling[:5]]
    tf_growth  = [d["growth"] for d in trend_falling[:5]]
    s12_chart = (
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start'>"
        + f"""<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:8px">增速最快方向（增长率%）</p>
<canvas id="cTrendRise" height="240"></canvas>
<script>new Chart(document.getElementById('cTrendRise'),{{
  type:'bar',
  data:{{labels:{_j(tr_labels)},datasets:[
    {{label:'4-5月',data:{_j(tr_early)},backgroundColor:'#4F8EF755',borderRadius:3}},
    {{label:'6月',data:{_j(tr_late)},backgroundColor:'#43C59E',borderRadius:3}}
  ]}},
  options:{{responsive:true,plugins:{{legend:{{labels:{{color:'#8b949e'}}}}}},
    scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script></div>"""
        + f"""<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:8px">降温方向（增长率%）</p>
<canvas id="cTrendFall" height="240"></canvas>
<script>new Chart(document.getElementById('cTrendFall'),{{
  type:'bar',
  data:{{labels:{_j(tf_labels)},datasets:[{{data:{_j(tf_growth)},backgroundColor:'#E05C5C',borderRadius:3}}]}},
  options:{{responsive:true,plugins:{{legend:{{display:false}}}},
    scales:{{x:{{grid:{{color:'#21262d'}}}},y:{{grid:{{color:'#21262d'}}}}}}}}
}});</script></div>"""
        + "</div>"
    )

    # ⑬ AI 项目分类图：气泡图（X=技术门槛，Y=变现速度，R=岗位数）
    TAXONOMY_META = {
        "Agent / 工作流自动化":  {"x": 2, "y": 4, "color": "#4F8EF7"},
        "RAG / 知识库问答":      {"x": 2, "y": 3, "color": "#43C59E"},
        "AIGC / 内容生成":       {"x": 1, "y": 2, "color": "#F7A24F"},
        "模型微调 / 训练":       {"x": 5, "y": 2, "color": "#E05C5C"},
        "推理部署 / 系统工程":   {"x": 5, "y": 3, "color": "#A78BFA"},
        "数据分析 / 决策辅助":   {"x": 2, "y": 4, "color": "#60C8E8"},
    }
    TAXONOMY_KEYWORDS_RENDER = {
        "Agent / 工作流自动化": ["Agent工作流/自动化"],
        "RAG / 知识库问答":     ["RAG知识库"],
        "AIGC / 内容生成":      ["内容生成/AIGC"],
        "模型微调 / 训练":      ["模型微调/训练"],
        "推理部署 / 系统工程":  ["推理部署"],
        "数据分析 / 决策辅助":  ["数据分析/决策辅助"],
    }
    intent_top_dict_render = dict(stats["intent_top"])
    taxonomy_bubble_datasets = []
    for cat, meta in TAXONOMY_META.items():
        cnt = 0
        for intent_kw in TAXONOMY_KEYWORDS_RENDER[cat]:
            for k, v in stats["intent_top"]:
                if intent_kw.split("/")[0] in k:
                    cnt = max(cnt, v)
        cnt = max(cnt, 5)
        taxonomy_bubble_datasets.append({
            "label": cat,
            "data": [{"x": meta["x"], "y": meta["y"], "r": max(8, min(50, cnt // 2))}],
            "backgroundColor": meta["color"] + "99",
            "borderColor": meta["color"],
            "borderWidth": 2,
        })
    s13_chart = f"""
<div style="display:grid;grid-template-columns:2fr 1fr;gap:24px;align-items:start">
<div>
<p style="font-size:0.78rem;color:#7d8590;margin-bottom:10px">X轴=技术门槛（低→高）&nbsp;&nbsp;Y轴=变现速度（慢→快）&nbsp;&nbsp;气泡大小=岗位需求量</p>
<canvas id="cTaxonomy" height="300"></canvas>
<script>new Chart(document.getElementById('cTaxonomy'),{{
  type:'bubble',
  data:{{datasets:{_j(taxonomy_bubble_datasets)}}},
  options:{{
    responsive:true,
    plugins:{{
      legend:{{position:'bottom',labels:{{color:'#8b949e',font:{{size:11}},boxWidth:12}}}},
      tooltip:{{callbacks:{{label:function(c){{return c.dataset.label;}}}}}}
    }},
    scales:{{
      x:{{min:0,max:6,title:{{display:true,text:'技术门槛',color:'#7d8590'}},
         ticks:{{callback:function(v){{return ['','极低','低','中','高','极高',''][v]||''}},color:'#7d8590'}},
         grid:{{color:'#21262d'}}}},
      y:{{min:0,max:6,title:{{display:true,text:'变现速度',color:'#7d8590'}},
         ticks:{{callback:function(v){{return ['','极慢','慢','中','快','极快',''][v]||''}},color:'#7d8590'}},
         grid:{{color:'#21262d'}}}}
    }}
  }}
}});</script>
</div>
<div style="display:flex;flex-direction:column;gap:10px;padding-top:28px">
{"".join(f'<div style="display:flex;align-items:center;gap:8px"><div style="width:12px;height:12px;border-radius:50%;background:{meta["color"]};flex-shrink:0"></div><div style="font-size:0.8rem;color:#c9d1d9">{cat}</div></div>' for cat, meta in TAXONOMY_META.items())}
</div>
</div>"""

    # ⑭ 行业地图：按产品层级分类（L0-L4 + 细分赛道）
    from collections import defaultdict as _dd
    _TRACKS = [
        ("L0·基础设施",          ["GPU","算力","云计算","基础设施","训练平台","推理平台","数据中心"],   "#64748b"),
        ("L1·基础模型",          ["基础模型","预训练","大模型研发","模型训练","RLHF","SFT"],           "#a78bfa"),
        ("L1·基础模型·国家队",   ["国家队","政府","央企","国企","科研院","研究院"],                    "#818cf8"),
        ("L2·通用平台·Agent平台",["Agent平台","工作流平台","低代码","Dify","Coze","智能体平台"],       "#22d3ee"),
        ("L2·开发者工具·Coding", ["代码辅助","Coding","代码生成","研发效能","开发工具","代码补全"],     "#34d399"),
        ("L3·C·创作工具",        ["AIGC","内容生成","创作工具","图像生成","视频生成","文案生成"],        "#fb923c"),
        ("L3·C·通用对话",        ["通用对话","AI助手","聊天机器人","问答助手","智能客服"],              "#f87171"),
        ("L3·B·垂直行业",        ["教育","医疗","法律","金融投研","工业","政务","能源","制造"],         "#fbbf24"),
        ("L3·B·营销客服",        ["营销获客","客服自动化","销售助手","CRM","营销内容"],                "#60c8e8"),
        ("L4·终端硬件",          ["硬件","终端","机器人","IoT","嵌入式","边缘计算"],                   "#e879f9"),
    ]
    _pm_cache_path = Path("data/product_map_cache.json")
    _pm_data: dict = {}
    if _pm_cache_path.exists():
        try:
            _pm_data = json.loads(_pm_cache_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    _company_jobs_cnt: Counter = Counter(r.company_name for r in records if r.company_name)

    _track_buckets: dict = {t[0]: [] for t in _TRACKS}
    _used: set = set()
    for track_name, kws, _ in _TRACKS:
        for company, info in _pm_data.items():
            if company in _used:
                continue
            text = info.get("product_direction","") + " " + info.get("summary","") + " " + info.get("tech_highlights","")
            if any(kw in text for kw in kws):
                _track_buckets[track_name].append({
                    "name": company,
                    "summary": info.get("summary","")[:18],
                    "jobs": _company_jobs_cnt.get(company, 0),
                })
                _used.add(company)
    # 剩余未分类的归入 L2·通用平台·Agent平台
    for company, info in _pm_data.items():
        if company not in _used:
            _track_buckets["L2·通用平台·Agent平台"].append({
                "name": company,
                "summary": info.get("summary","")[:18],
                "jobs": _company_jobs_cnt.get(company, 0),
            })
    # 每个赛道按岗位数排序取前6
    for t in _TRACKS:
        _track_buckets[t[0]].sort(key=lambda x: -x["jobs"])
        _track_buckets[t[0]] = _track_buckets[t[0]][:6]

    def _company_card(c: dict, color: str) -> str:
        short = c["name"][:8]
        return f"""<div class="co-card">
  <div class="co-dot" style="background:{color}"></div>
  <div class="co-name">{short}</div>
  <div class="co-summary">{c["summary"]}</div>
  <div class="co-jobs" style="color:{color}">{c["jobs"]}岗</div>
</div>"""

    track_tabs_html = ""
    track_panels_html = ""
    for i, (track_name, _, color) in enumerate(_TRACKS):
        active_cls = " active" if i == 0 else ""
        track_tabs_html += f'<button class="track-tab{active_cls}" onclick="switchTrack({i})" style="--tc:{color}">{track_name}</button>\n'
        cos = _track_buckets[track_name]
        cards = "".join(_company_card(c, color) for c in cos) if cos else '<div style="color:#64748b;font-size:.85rem">暂无数据</div>'
        display = "flex" if i == 0 else "none"
        track_panels_html += f'<div class="track-panel" id="track-panel-{i}" style="display:{display}">{cards}</div>\n'

    s14_chart = f"""
<div class="track-tabs">{track_tabs_html}</div>
<div class="track-panels">{track_panels_html}</div>
<style>
.track-tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px}}
.track-tab{{
  padding:6px 14px;border-radius:20px;font-size:.78rem;font-weight:600;cursor:pointer;
  font-family:'JetBrains Mono',monospace;letter-spacing:.03em;
  background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);
  color:#94a3b8;transition:all .2s ease;
}}
.track-tab.active,.track-tab:hover{{
  background:color-mix(in srgb,var(--tc) 15%,transparent);
  border-color:color-mix(in srgb,var(--tc) 40%,transparent);
  color:var(--tc);
}}
.track-panels{{min-height:200px}}
.track-panel{{display:flex;flex-wrap:wrap;gap:12px}}
.co-card{{
  background:rgba(255,255,255,.03);border:1px solid #1e2633;
  border-radius:12px;padding:14px 16px;min-width:150px;flex:1;max-width:220px;
  transition:border-color .2s,transform .2s;cursor:default;
}}
.co-card:hover{{border-color:#263040;transform:translateY(-2px)}}
.co-dot{{width:8px;height:8px;border-radius:50%;margin-bottom:8px}}
.co-name{{font-size:.88rem;font-weight:600;color:#e2e8f0;margin-bottom:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.co-summary{{font-size:.75rem;color:#64748b;line-height:1.5;margin-bottom:8px;min-height:32px}}
.co-jobs{{font-size:.72rem;font-family:'JetBrains Mono',monospace;font-weight:700}}
</style>
<script>
function switchTrack(idx){{
  document.querySelectorAll('.track-tab').forEach((t,i)=>t.classList.toggle('active',i===idx));
  document.querySelectorAll('.track-panel').forEach((p,i)=>p.style.display=i===idx?'flex':'none');
}}
</script>"""

    sections_html = (
        _section("🏢", SECTION_PROMPTS["market_landscape"]["title"], s1_chart, insights.get("market_landscape",""), s1_data) +
        _section("🎯", SECTION_PROMPTS["real_demand"]["title"], s2_chart, insights.get("real_demand","")) +
        _section("🚀", SECTION_PROMPTS["product_opportunity"]["title"], s3_chart, insights.get("product_opportunity","")) +
        _section("🧠", SECTION_PROMPTS["talent_gap"]["title"], s4_chart, insights.get("talent_gap",""), s4_data, wide=True) +
        _section("📈", SECTION_PROMPTS["industry_trend"]["title"], s5_chart, insights.get("industry_trend",""), wide=True) +
        _section("💼", SECTION_PROMPTS["pm_takeaway"]["title"], s6_chart, insights.get("pm_takeaway","")) +
        _section("💰", SECTION_PROMPTS["equity_benefit"]["title"], s7_chart, insights.get("equity_benefit","")) +
        _section("🔍", SECTION_PROMPTS["keyword_signal"]["title"], s8_chart, insights.get("keyword_signal","")) +
        _section("🎓", SECTION_PROMPTS["edu_career"]["title"], s9_chart, insights.get("edu_career",""), wide=True) +
        _section("💵", SECTION_PROMPTS["salary_structure"]["title"], s10_chart, insights.get("salary_structure",""), wide=True) +
        _section("🕸️", SECTION_PROMPTS["skill_network"]["title"], s11_chart, insights.get("skill_network",""), wide=True) +
        _section("📅", SECTION_PROMPTS["time_trend"]["title"], s12_chart, insights.get("time_trend",""), wide=True) +
        _section("🗺️", SECTION_PROMPTS["project_taxonomy"]["title"], s13_chart, insights.get("project_taxonomy",""), wide=True) +
        _section_raw("🏭", "⑭ 行业地图：各产品层级代表公司", s14_chart)
    )

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 招聘市场深度洞察报告</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root{{
  --bg:#080c12;--surface:#0f1419;--surface2:#161d27;--border:#1e2633;--border2:#263040;
  --cyan:#22d3ee;--purple:#a78bfa;--green:#34d399;--orange:#fb923c;--red:#f87171;--gold:#fbbf24;
  --text:#e2e8f0;--text2:#94a3b8;--text3:#64748b;
}}
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
html{{scroll-behavior:smooth}}
body{{
  background:var(--bg);
  color:var(--text);
  font-family:'Space Grotesk','PingFang SC',sans-serif;
  max-width:1140px;margin:0 auto;padding:0 24px 60px;
  background-image:
    radial-gradient(ellipse 80% 40% at 50% -10%,rgba(34,211,238,.07) 0%,transparent 60%),
    linear-gradient(rgba(30,38,51,.4) 1px,transparent 1px),
    linear-gradient(90deg,rgba(30,38,51,.4) 1px,transparent 1px);
  background-size:100% 100%,40px 40px,40px 40px;
}}
/* ── HERO ── */
.hero{{
  padding:56px 0 40px;
  position:relative;
}}
.hero-badge{{
  display:inline-flex;align-items:center;gap:6px;
  background:rgba(34,211,238,.1);border:1px solid rgba(34,211,238,.25);
  color:var(--cyan);font-family:'JetBrains Mono',monospace;font-size:.72rem;font-weight:600;
  padding:4px 12px;border-radius:20px;letter-spacing:.06em;margin-bottom:20px;
}}
.hero-badge::before{{content:'';width:6px;height:6px;border-radius:50%;background:var(--cyan);animation:pulse 2s infinite}}
@keyframes pulse{{0%,100%{{opacity:1;transform:scale(1)}}50%{{opacity:.4;transform:scale(.8)}}}}
.hero h1{{
  font-size:clamp(1.8rem,4vw,2.6rem);font-weight:700;line-height:1.2;
  background:linear-gradient(135deg,#e2e8f0 0%,var(--cyan) 50%,var(--purple) 100%);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;
  margin-bottom:12px;
}}
.hero-meta{{
  color:var(--text3);font-size:.82rem;font-family:'JetBrains Mono',monospace;
  display:flex;gap:20px;flex-wrap:wrap;
}}
.hero-meta span{{display:flex;align-items:center;gap:5px}}
.hero-meta span::before{{content:'›';color:var(--cyan)}}
/* ── KPI ROW ── */
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;margin-bottom:40px}}
.kpi{{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:14px;padding:20px 18px;
  position:relative;overflow:hidden;
  transition:transform .2s ease,border-color .2s ease,box-shadow .2s ease;
  cursor:default;
}}
.kpi::before{{
  content:'';position:absolute;inset:0;border-radius:14px;
  background:linear-gradient(135deg,rgba(255,255,255,.03) 0%,transparent 60%);
  pointer-events:none;
}}
.kpi:hover{{transform:translateY(-3px);border-color:var(--border2);box-shadow:0 8px 32px rgba(0,0,0,.4)}}
.kpi .val{{font-size:1.9rem;font-weight:700;font-family:'JetBrains Mono',monospace;line-height:1}}
.kpi .lbl{{font-size:.68rem;color:var(--text3);margin-top:6px;font-weight:500;letter-spacing:.03em}}
/* ── SECTION CARDS ── */
.section-card{{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:16px;padding:32px;margin-bottom:20px;
  transition:border-color .25s ease,box-shadow .25s ease;
  animation:fadeUp .5s ease both;
}}
.section-card:hover{{border-color:var(--border2);box-shadow:0 4px 24px rgba(0,0,0,.35)}}
@keyframes fadeUp{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:translateY(0)}}}}
.section-header{{
  display:flex;align-items:center;gap:14px;
  margin-bottom:24px;padding-bottom:18px;
  border-bottom:1px solid var(--border);
}}
.section-num{{
  font-family:'JetBrains Mono',monospace;font-size:.68rem;font-weight:700;
  color:var(--cyan);background:rgba(34,211,238,.08);border:1px solid rgba(34,211,238,.2);
  padding:2px 8px;border-radius:6px;letter-spacing:.06em;white-space:nowrap;
}}
.section-title{{font-size:1rem;font-weight:600;color:var(--text);flex:1;line-height:1.4}}
.section-body{{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:start}}
.chart-wrap canvas{{max-height:260px}}
.chart-wrap-full{{width:100%}}
.chart-wrap-full canvas{{max-height:300px}}
/* ── INSIGHT BOX ── */
.insight-box{{
  background:rgba(15,20,25,.6);
  border:1px solid var(--border);
  border-radius:12px;padding:24px 26px;
  position:relative;overflow:hidden;
  margin-top:20px;
}}
.section-body .insight-box{{margin-top:0}}
.insight-box::before{{
  content:'';position:absolute;left:0;top:0;bottom:0;width:3px;
  background:linear-gradient(180deg,var(--cyan) 0%,var(--purple) 100%);
  border-radius:3px 0 0 3px;
}}
.insight-label{{
  font-size:.65rem;font-family:'JetBrains Mono',monospace;font-weight:700;
  color:var(--cyan);margin-bottom:16px;letter-spacing:.1em;text-transform:uppercase;
  display:flex;align-items:center;gap:8px;
}}
.insight-label::after{{content:'';flex:1;height:1px;background:linear-gradient(90deg,rgba(34,211,238,.25),transparent)}}
/* ── PROSE TYPOGRAPHY ── */
.prose{{color:#b0bec8;font-size:.875rem;line-height:1.9}}
.prose-p{{margin:0 0 12px;color:#b0bec8;font-size:.875rem;line-height:1.9}}
.prose-p:last-child{{margin-bottom:0}}
.prose-muted{{color:var(--text3)}}
.prose-h3{{
  font-size:.95rem;font-weight:700;color:var(--text);
  margin:20px 0 8px;padding-bottom:6px;
  border-bottom:1px solid var(--border);
}}
.prose-h3:first-child{{margin-top:0}}
.prose-h4{{
  font-size:.88rem;font-weight:600;
  color:var(--cyan);opacity:.9;
  margin:16px 0 6px;
}}
.prose-h4:first-child{{margin-top:0}}
.prose-strong{{color:#e2e8f0;font-weight:600}}
.prose-em{{color:#94a3b8;font-style:italic}}
.prose-tag{{
  display:inline-block;
  font-family:'JetBrains Mono',monospace;font-size:.75rem;font-weight:700;
  color:var(--cyan);background:rgba(34,211,238,.08);
  border:1px solid rgba(34,211,238,.2);
  padding:1px 7px;border-radius:5px;margin:0 2px;
  vertical-align:baseline;
}}
.prose-li{{
  display:flex;gap:10px;
  margin:6px 0;align-items:baseline;
}}
.prose-li-marker{{
  font-family:'JetBrains Mono',monospace;font-weight:700;
  flex-shrink:0;
}}
.prose-li-num .prose-li-marker{{
  color:var(--cyan);font-size:.8rem;min-width:22px;
}}
.prose-li-dot .prose-li-marker{{
  color:var(--green);font-size:1rem;min-width:14px;
}}
/* ── PILLS ── */
.data-table{{grid-column:1/-1}}
.stat-pills{{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}}
.pill{{
  font-size:.75rem;padding:5px 13px;border-radius:20px;font-weight:600;
  font-family:'JetBrains Mono',monospace;letter-spacing:.02em;
  transition:transform .15s ease;cursor:default;
}}
.pill:hover{{transform:scale(1.05)}}
.pill.blue{{background:rgba(34,211,238,.1);color:var(--cyan);border:1px solid rgba(34,211,238,.25)}}
.pill.green{{background:rgba(52,211,153,.1);color:var(--green);border:1px solid rgba(52,211,153,.25)}}
.pill.orange{{background:rgba(251,146,60,.1);color:var(--orange);border:1px solid rgba(251,146,60,.25)}}
.pill.purple{{background:rgba(167,139,250,.1);color:var(--purple);border:1px solid rgba(167,139,250,.25)}}
/* ── FOOTER ── */
.footer{{
  text-align:center;color:var(--text3);
  font-size:.72rem;font-family:'JetBrains Mono',monospace;
  margin-top:60px;padding-top:24px;
  border-top:1px solid var(--border);
}}
/* ── RESPONSIVE ── */
@media(max-width:700px){{
  .section-body{{grid-template-columns:1fr}}
  .kpi-row{{grid-template-columns:repeat(2,1fr)}}
  body{{padding:0 16px 40px}}
  .hero{{padding:40px 0 28px}}
}}
</style>
</head>
<body>
<div class="hero">
  <div class="hero-badge">📡 BOSS直聘 · DeepSeek AI · 实时数据</div>
  <h1>AI 招聘市场深度洞察报告</h1>
  <div class="hero-meta">
    <span>数据来源：BOSS 直聘</span>
    <span>分析时间：{now}</span>
    <span>{stats["total_jobs"]} 个岗位</span>
    <span>{stats["total_companies"]} 家公司</span>
    <span>DeepSeek 多维分析</span>
  </div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="val" style="color:#22d3ee">{stats["total_jobs"]}</div><div class="lbl">分析岗位总数</div></div>
  <div class="kpi"><div class="val" style="color:#34d399">{stats["total_companies"]}</div><div class="lbl">涉及公司数</div></div>
  <div class="kpi"><div class="val" style="color:#fb923c">{stats["avg_salary"]}K</div><div class="lbl">平均薪资</div></div>
  <div class="kpi"><div class="val" style="color:#a78bfa">{100-stats["big_ratio"]}%</div><div class="lbl">创业公司占比</div></div>
  <div class="kpi"><div class="val" style="color:#f87171;font-size:1.3rem">{stats["capability_top"][0][0].split()[0] if stats["capability_top"] else "-"}</div><div class="lbl">最热能力需求</div></div>
  <div class="kpi"><div class="val" style="color:#fbbf24;font-size:1.3rem">{stats["framework_top"][0][0] if stats["framework_top"] else "-"}</div><div class="lbl">最热 Agent 框架</div></div>
</div>

{sections_html}

<div class="footer">本报告基于 BOSS 直聘公开招聘数据，由 DeepSeek AI 分析生成，仅供个人市场研究参考 · {now}</div>
</body>
</html>"""
