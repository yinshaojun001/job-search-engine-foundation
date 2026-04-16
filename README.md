# bossJD

一个本地可重复运行的 BOSS 北京 AI Agent 岗位采集与学习分析工具。

## 功能

- 按关键词搜索北京岗位；
- 进入职位详情页抓取岗位正文；
- 抽取岗位要求、加分项、技能词；
- 生成原始 JSONL、结构化 CSV、学习方向 Markdown 报告；
- 支持读取已有数据，跳过已抓岗位。

## 环境

- Python 3.11+
- 本地可用浏览器
- 首次需要手动登录 BOSS 直聘

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

也可以直接用 Makefile：

```bash
make test
make analyze INPUT=data/raw/jobs.jsonl
make collect KEYWORD="AI Agent" PAGES=1
python3 -m src.run_diff --previous path/to/prev/jobs.jsonl --current path/to/current/jobs.jsonl --output reports/diff.md
```

## 采集

默认会先打开首页，你确认登录完成后在终端按回车继续。

```bash
python3 -m src.run_collect --keyword "AI Agent" --pages 2
```

也可以直接跑默认关键词：

```bash
python3 -m src.run_collect
```

输出：

- `data/raw/<YYYY-MM-DD>/<batch-id>/jobs.jsonl`
- `data/raw/<YYYY-MM-DD>/<batch-id>/errors.jsonl`
- `data/raw/<YYYY-MM-DD>/<batch-id>/manifest.json`
- `data/raw/<YYYY-MM-DD>/<batch-id>/quality.json`
- `data/raw/<YYYY-MM-DD>/<batch-id>/artifacts/*.json`（详情抓取失败时的调试工件）

## 分析

```bash
python3 -m src.run_analyze
```

输出：

- legacy 输入 `data/raw/jobs.jsonl` 时：
  - `data/processed/jobs.csv`
  - `data/processed/high_confidence.jsonl`
  - `data/processed/skill_signals.json`
  - `reports/aiagent_beijing_learning_report.md`
- batch 输入 `data/raw/<YYYY-MM-DD>/<batch-id>/jobs.jsonl` 时默认输出到：
- `data/processed/<YYYY-MM-DD>/<batch-id>/jobs.csv`
  - `data/processed/<YYYY-MM-DD>/<batch-id>/jobs_scored.csv`
  - `data/processed/<YYYY-MM-DD>/<batch-id>/high_confidence.jsonl`
  - `data/processed/<YYYY-MM-DD>/<batch-id>/skill_signals.json`
  - `data/processed/<YYYY-MM-DD>/<batch-id>/quality.analyze.json`
  - `reports/daily/<YYYY-MM-DD>/<batch-id>-summary.md`
  - `reports/daily/<YYYY-MM-DD>/<batch-id>-roadmap.md`

分析阶段会额外输出结构化字段，逐步补齐：

- `salary_min_k`
- `salary_max_k`
- `salary_months`
- `exp_min_years`
- `exp_max_years`
- `education_level`
- `company_stage`
- `company_size`

分析结果里现在还会补充高置信目标池相关字段：

- `title_score`
- `jd_signal_score`
- `confidence_engineering_score`
- `penalty_score`
- `confidence_total_score`
- `confidence_level`
- `confidence_reasons`

其中：

- `high_confidence.jsonl` 只保留 `confidence_level=high` 的样本；
- `skill_signals.json` 用于沉淀每天的技能信号摘要，便于后续做技能组合分析；
- Markdown 报告会新增高置信目标池规模、置信度分布、以及高置信技能信号摘要。

## 可调参数

```bash
python3 -m src.run_collect --help
python3 -m src.run_analyze --help
```

## 已知限制

- 第一版依赖页面结构，BOSS 页面变动后可能需要调整选择器；
- 第一版不做接口抓包，不做验证码绕过；
- 第一版岗位要求提取使用规则法，不使用 LLM。
