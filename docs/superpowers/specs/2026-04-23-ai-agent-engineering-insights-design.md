# AI Agent Engineering Insights BI Upgrade Design

## 1. 目标 (Goal)
在原有市场方向分析的基础上，增加对 "Agent 工程化 (Agent Engineering)" 更底层的维度提取。通过 LLM 分析招聘 JD 中对模型编排、工具集成、记忆存储、效果评测的真实需求，为团队构建生产级 Agent 提供架构设计和技术选型上的直接启发。

## 2. 数据提取口径定义 (Data Extraction Scope)

### 2.1 新增微观打标维度 (Micro Labels - Per JD)
在现有的 `LLMMicroLabels` 中，新增以下 4 个专用于**工程化启发**的字段：
1. **模型编排与调度能力 (Model Orchestration)**:
   - *提取目标*: 企业如何组织多模型（如路由、分发、基座+垂类）、是否需要自建调度、限流降级策略。
   - *取值示例*: `多模型路由 (Multi-model Routing)`, `单一基座直连`, `自建大模型网关`, `模型微调与蒸馏组合`。
2. **工具集成与生态对接 (Tool Integration)**:
   - *提取目标*: Agent 如何与外部世界交互（API网关、ERP/CRM、内部数据库），以及鉴权安全设计。
   - *取值示例*: `RESTful API 平台集成`, `企业内部系统 (ERP/OA) 对接`, `RPA/自动化工具对接`, `沙盒执行环境 (Code Interpreter)`。
3. **记忆与存储设计 (Memory & Storage)**:
   - *提取目标*: Agent 的上下文和状态是如何持久化的（向量库、图数据库、关系型、专门的 Memory 服务）。
   - *取值示例*: `仅依赖向量检索 (Vector DB)`, `长短时记忆结合 (Short/Long-term Memory)`, `知识图谱 (Graph DB)`, `会话状态机 (State Machine)`。
4. **效果评测与监控体系 (Evaluation & Observability)**:
   - *提取目标*: 如何衡量 Agent 表现好坏（LLM-as-a-Judge, 规则校验, RLHF, 监控大盘）。
   - *取值示例*: `人工标注 (RLHF/SFT)`, `自动化评测框架 (LLM-as-a-Judge)`, `基于业务指标的 A/B 测试`, `日志监控与链路追踪 (Tracing)`。

### 2.2 宏观洞察维度 (Macro Insights - Aggregated)
在现有的宏观总结外，新增专门针对工程化的总结字段：
1. **工程化架构演进趋势 (Engineering Architecture Trends)**: 总结当前市场对生产级 Agent 的架构要求（从简单的 Prompt 到复杂的 Workflow/Multi-Agent 系统）。
2. **团队工程化落地建议 (Actionable Engineering Suggestions)**: 给开发团队的建议（例如：不要一开始就做 Multi-Agent，先打磨好 RAG 评测体系；工具鉴权是刚需等）。

## 3. 系统架构升级 (Architecture Upgrade)

### 3.1 `src/schemas.py` 变更
- 更新 `LLMMicroLabels`，增加上述 4 个字段（类型为 `str` 或 `list[str]`）。
- 更新 `LLMMacroInsights`，增加 `engineering_trends` 和 `engineering_suggestions` 字段。

### 3.2 `src/llm_extractor.py` 变更
- 更新 JSON Schema 提示词（针对 DeepSeek 等不支持 Pydantic `parse` 的模型），加入新增的字段描述。
- **重要**：因为 Schema 变了，现有的 `data/llm_cache.json` 里的旧数据会缺少这些字段。我们需要在代码中增加对缓存的兼容性处理，或者在运行前建议用户清除缓存。

### 3.3 `src/bi_analyzer.py` 变更
- 在 `BIAnalysis` 中新增 4 个 `Counter` 字段：
  - `llm_orchestration`
  - `llm_tool_integration`
  - `llm_memory_storage`
  - `llm_evaluation`
- 在 `run_bi_analysis` 中统计这 4 个新维度。

### 3.4 `src/bi_report.py` 变更
- 新增 4 个可视化图表，专门展示这 4 个工程化维度。
- 在页面顶部的“宏观洞察”区块，增加一个 **“🛠️ Agent 工程化落地指南”** 栏目，展示大模型生成的 `engineering_trends` 和 `engineering_suggestions`。

## 4. 实施流程 (Workflow)
1. 清除现有的 LLM 缓存 (`data/llm_cache.json`)，确保所有 JD 都能重新通过大模型提取新增的 4 个维度。
2. 运行 `run_analyze.py`。
3. 生成并查看更新后的 `bi_dashboard.html`。
