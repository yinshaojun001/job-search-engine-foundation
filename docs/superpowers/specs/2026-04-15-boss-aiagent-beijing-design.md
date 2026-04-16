# BOSS 北京 AI Agent 岗位采集与学习分析设计

## 目标

做一个本地可重复运行的最小系统，用于：

1. 采集 BOSS 直聘北京地区 AI Agent / LLM / RAG 相关岗位；
2. 抽取岗位要求、加分项与技能词；
3. 生成结构化数据与学习方向报告。

## 第一版边界

- 使用本地浏览器和人工登录；
- 以关键词逐轮搜索北京岗位；
- 进入职位详情页抓取正文和核心字段；
- 原始结果落盘到 JSONL；
- 处理结果导出到 CSV；
- 生成 Markdown 学习报告。

## 模块拆分

- `src/browser.py`：浏览器驱动与页面提取
- `src/collector.py`：关键词、翻页、断点续跑、错误处理
- `src/parser.py`：岗位要求与技能词提取
- `src/analyzer.py`：去重、词频统计、学习方向归纳、报告生成
- `src/run_collect.py`：采集入口
- `src/run_analyze.py`：分析入口

## 数据流

`关键词配置 -> 搜索页 -> 职位详情页 -> jobs.jsonl -> 解析与归类 -> jobs.csv -> learning_report.md`

## 可验证完成标准

- 能启动浏览器并进入人工登录流程；
- 能以关键词构造北京搜索页并开始抓取；
- 能将职位详情写入 `data/raw/jobs.jsonl`；
- 能从原始 JSONL 生成 `data/processed/jobs.csv`；
- 能生成 `reports/aiagent_beijing_learning_report.md`；
- 解析层和分析层具备自动化测试。

