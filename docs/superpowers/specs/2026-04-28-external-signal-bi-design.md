# 外部风向信号融入 BI（Boss JD + 社区/开源/产品）设计文档

## 1. 目标
在现有 `python3 -m src.run_analyze` 的 Boss JD 分析基础上，自动引入“外部风向信号”（社区讨论、开源生态、产品趋势），让 `reports/bi_dashboard.html` 可以直接回答：
- 市场在做什么东西（产品/能力模块/工程化形态）
- 市场需要什么样的人才（工程能力画像，而不是岗位 title）
- 对团队 Agent 工程化落地有什么启发（可执行的工程建议）

## 2. 关键约束与原则
- **不影响主流程**：外部风向抓取失败/超时必须降级，不阻塞 JD 分析、BI 生成。
- **权限友好**：所有外部研究输出落在项目目录（如 `data/research/...`），避免 macOS 对 `~/Documents` 的权限限制。
- **可缓存**：同一天 + 同一组 query 的外部风向结果应复用缓存，避免重复抓取与重复消耗 Token。
- **模型兼容**：LLM 使用现有 `.env` 配置（支持 DeepSeek 等 OpenAI 兼容接口）；输出采用 JSON 约束并由代码解析。

## 3. 总体架构

### 3.1 新增模块
- `src/external_research.py`
  - `build_external_queries(bi_analysis) -> list[str]`
  - `run_last30days_queries(queries, output_dir, timeout_s) -> list[ResearchRun]`
  - `load_or_run_external_research(...) -> ExternalResearchBundle`

### 3.2 现有模块改动
- `src/run_analyze.py`
  - 在 `run_bi_analysis(parsed_records)` 和 `render_bi_html(bi_analysis)` 之间，新增外部风向阶段：
    1) 由本次 JD 统计抽取 query
    2) 调用 last30days 脚本抓取
    3) 调用 LLM 总结为结构化洞察
    4) 写入 `bi_analysis` 供 BI 渲染

- `src/llm_extractor.py`
  - 新增 `extract_external_insights(research_bundle, bi_analysis) -> ExternalInsights | None`
  - 输出必须是 JSON（DeepSeek 走 json_object 模式），并返回 dataclass 或 dict

- `src/bi_analyzer.py`
  - `BIAnalysis` 新增字段（字符串 + 列表/计数器）：用于 BI 顶部展示与榜单展示

- `src/bi_report.py`
  - 新增“外部风向”展示区块（置顶）
  - 新增 2~3 个榜单/图表（优先做榜单，图表可选）：
    - Top 工程痛点 / Top 能力模块 / Top 框架组件

## 4. Query 生成策略（方案 1：自动从 JD 抽取）

### 4.1 输入
来自 `BIAnalysis` 的统计结果（优先级从高到低）：
- Agent 框架：`agent_frameworks`
- RAG/向量栈：`rag_stack`
- 行业/场景：`industries`
- 高频技能词：`skill_terms`（谨慎：会包含大量泛词）

### 4.2 生成规则
- 取 TopN（默认每类 2 条），拼接成 6~10 条 query
- query 模板示例：
  - `AI agent orchestration {framework}`
  - `AI agent evaluation observability`
  - `AI agent memory {rag_tool}`
  - `AI agent tool integration {industry}`

### 4.3 去噪规则
- 排除过泛词（如 Python、Java、SQL）
- 排除重复或近重复（大小写归一 + 去空格）

## 5. 外部研究抓取（last30days 集成）

### 5.1 依赖检测
代码不强依赖 last30days。按以下顺序寻找脚本路径：
1. 环境变量 `LAST30DAYS_SCRIPT` 指向的可执行脚本
2. 常见安装位置（仅检查存在性，不做假设）：`~/.agents/skills/last30days/scripts/last30days.py`
3. 找不到则跳过外部风向阶段，BI 显示“未启用/未检测到 last30days”

### 5.2 调用方式
使用 `subprocess.run([...], capture_output=True, text=True, timeout=...)` 调用：
- `python3 <last30days.py> "<query>" --emit=compact --no-native-web --save-dir=<project_dir>`
- 每个 query 独立超时（如 180s），失败记录 error 但不中断整体

### 5.3 输出与缓存
输出目录建议：
- `data/research/last30days/<run_date>/`
缓存 key：
- `run_date + fingerprint(queries)`
缓存内容：
- 每个 query 的 stdout/stderr 截断保存
- 汇总后的 LLM 洞察 JSON 保存

## 6. 外部洞察 LLM 输出口径（结构化）

### 6.1 ExternalInsights 字段（最小可用）
- `market_doing: str`：市场在做什么产品/能力
- `talent_profile: str`：市场需要什么样的人才（工程能力画像）
- `engineering_takeaways: str`：对团队工程化落地的可执行建议（含优先级）
- `top_signals: list[str]`：Top 信号点（例如：热点能力、热点工具、风险事件）
- `query_used: list[str]`：本次运行使用的 query（可追溯）

### 6.2 输出方式
DeepSeek 等第三方模型：使用 `json_object` 模式，强制返回 JSON 字符串并 `json.loads` 解析。

## 7. BI 展示（关键交付）

### 7.1 新增置顶区块：外部风向
标题：`🌐 外部风向（社区 / 开源 / 产品）`
内容：
- 市场在做什么（market_doing）
- 需要什么人才（talent_profile）
- 工程化建议（engineering_takeaways）

### 7.2 新增榜单/图表（至少 2 个）
- Top 工程痛点（从 top_signals 归一化或由 LLM 额外输出）
- Top 能力模块/架构关键词（如 sandbox、hooks、observability、evaluation、memory）
- Top 框架/组件（如 LangGraph、Dify、vector db 等）

## 8. 失败降级策略
- last30days 不存在：跳过外部风向阶段，BI 仅展示 JD 洞察与工程化维度。
- 某个 query 超时：记录该 query 的 error，继续其他 query；LLM 总结时剔除该 query。
- LLM 总结失败：只展示 query 列表 + 抓取状态，不展示总结文本。

