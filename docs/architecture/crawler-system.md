# Crawler System Architecture

## Goal

这个项目是一个本地运行的 AI 岗位情报采集与分析工具，目标不是做通用爬虫平台，而是稳定采集 BOSS 直聘中与 AI Agent / LLM / RAG / Workflow 相关的岗位，并输出结构化字段、质量指标与学习/决策报告。

## Core Components

### `src/browser.py`

- 负责页面导航与 DOM 提取
- 当前支持两种浏览器接入方式：
  - `PlaywrightBossBrowser`
  - `CdpProxyBossBrowser`
- 在抓取失败时可提供 debug snapshot，供 artifact 链路写入调试工件

### `src/collector.py`

- 负责采集主流程编排
- 处理关键词、翻页、断点跳过、错误隔离
- 对 detail 抓取异常产出 `CrawlError`
- 当配置了 artifact 目录时，会额外写入失败工件

### `src/run_context.py`

- 负责每次运行的 batch 目录规划
- 输出路径按日期 + batch_id 分层
- 为 collect / analyze 提供统一上下文

### `src/quality.py`

- 汇总采集与分析阶段的质量指标
- 当前包含：
  - saved / error counts
  - error rate
  - 字段覆盖率
  - keyword 维度统计
  - analyze 阶段的 skill/category coverage

### `src/normalizers.py`

- 负责结构化解析：
  - 薪资区间
  - 薪资月数
  - 经验年限
  - 学历级别
  - 公司阶段 / 人数规模

### `src/parser.py`

- 从 JD 正文中切段、提取 requirement / bonus
- 识别 skill terms
- 在 analyze 阶段把原始字段与标准化字段组装成 `ParsedJobRecord`

### `src/analyzer.py`

- 去重
- 技能词统计
- 学习方向聚类
- Markdown 报告渲染

## Run Lifecycle

### Collect

1. `src.run_collect` 创建新的 `RunContext`
2. 写 `manifest.json`
3. 逐关键词 / 分页抓取岗位
4. 写入：
   - `jobs.jsonl`
   - `errors.jsonl`
   - `quality.json`
   - `artifacts/*.json|txt`（失败时）

### Analyze

1. `src.run_analyze` 读取某个 raw input
2. 如果输入属于 batch 路径，则自动推导 batch 输出目录
3. 输出：
   - `jobs.csv`
   - `quality.analyze.json`
   - `*-summary.md`
   - `*-roadmap.md`

## Output Layout

### Raw

`data/raw/<YYYY-MM-DD>/<batch-id>/`

- `jobs.jsonl`
- `errors.jsonl`
- `manifest.json`
- `quality.json`
- `artifacts/`

### Processed

`data/processed/<YYYY-MM-DD>/<batch-id>/`

- `jobs.csv`
- `quality.analyze.json`

### Reports

`reports/daily/<YYYY-MM-DD>/`

- `<batch-id>-summary.md`
- `<batch-id>-roadmap.md`

## Failure / Debug Flow

- detail 抓取异常时：
  - collector 产出 `CrawlError`
  - artifact 写出 JSON 元数据
  - 如果浏览器能提供 debug snapshot，则再写出 `.txt` 调试文本

## Repo Boundary

这个仓库只保留 crawler 相关源码、测试、文档和开发入口。

不纳入版本控制的内容：

- `data/`
- `reports/`
- `.boss_profile/`
- `.venv/`
- `labs/`
- `projects/`

## Known Limits

- 仍依赖 BOSS 页面结构，选择器漂移时需要维护
- 登录与风控仍然是现实约束
- 规则解析优先简单可控，不引入 LLM 复杂抽取

## Non-Goals

- 多站点爬虫平台
- 分布式调度系统
- 在线 SaaS 后台
- 实时流式处理架构
