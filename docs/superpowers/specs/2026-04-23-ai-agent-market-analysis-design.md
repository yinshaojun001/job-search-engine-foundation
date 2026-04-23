# AI Agent Market Analysis & BI Report Upgrade Design

## 1. 目标 (Goal)
重构并升级当前 crawler 系统的分析维度。在原有基础字段和关键词提取的基础上，引入 LLM 对 JD 文本进行深度的语义提取（微观打标）和宏观总结（市场洞察），并将分析结果全部整合到现有的 BI 报表中，帮助团队明确“当前 AI Agent 的市场发展方向”以及“我们如果自己做 Agent，应该做成什么样”。

## 2. 数据提取口径定义 (Data Extraction Scope)

### 2.1 微观打标维度 (Micro Labels - Per JD)
针对每条抓取到的 JD 文本，通过 LLM 结构化提取以下 4 个维度：
1. **应用场景与行业分布 (Application Scenario & Industry)**：如 金融、医疗、电商客服、企业内部知识库、研发辅助等。
2. **目标受众与产品形态 (Target Audience & Product Form)**：如 B端企业服务 (SaaS/私有化)、C端效率工具 (Chatbot/Copilot)、底层 API 服务等。
3. **技术栈与工具链 (Tech Stack & Toolchain)**：如 LangChain, Dify, RAG, OpenAI API, 向量数据库, 各种开源模型 (Llama, Qwen)。
4. **业务痛点与核心价值 (Business Pain Points & Core Value)**：如 降本增效、自动化客服响应、提升销售转化率、解决知识孤岛等。

### 2.2 宏观洞察维度 (Macro Insights - Aggregated)
根据上述微观打标的数据，按行业/产品形态聚类后，通过 LLM 生成 2 个宏观洞察：
1. **当前市场发展方向 (Current Market Direction)**：总结当前企业对 AI Agent 岗位的核心诉求和技术落地趋势。
2. **团队 Agent 产品落地方向建议 (Actionable Product Suggestion)**：回答“如果团队要自己开发 Agent，符合市场需求的产品应该长什么样、切入什么场景、解决什么痛点”。

## 3. 系统架构升级 (Architecture Upgrade)

### 3.1 核心组件变更
1. **新增 `src/llm_extractor.py`**：
   - 负责调用 LLM API (如 OpenAI 兼容接口) 进行数据提取。
   - 定义 Pydantic 模型（如 `LLMMicroLabels`, `LLMMacroInsights`）以确保 LLM 输出的结构化。
   - 引入本地缓存机制（如基于 job_id 的 JSON 缓存），避免重复请求消耗 Token 和时间。

2. **升级 `src/run_analyze.py` 与 `src/bi_analyzer.py`**：
   - 在分析流程中，集成 LLM 提取步骤。
   - 将原有的关键词正则统计（Role Layer, Frameworks 等）逐步替换或与 LLM 提取的微观打标数据合并。
   - 在生成 BI 数据结构前，先通过 LLM 针对聚类后的数据生成宏观洞察报告。

3. **升级 `src/bi_report.py` (BI 看板渲染)**：
   - 在 BI HTML 报表的顶部或专属模块，新增 **"市场洞察与团队落地建议 (Market Insights & Product Suggestions)"** 纯文本/Markdown 渲染区块。
   - 新增对应的可视化图表：
     - 产品形态分布图 (Pie Chart)
     - 业务痛点词云/柱状图 (Bar Chart)
     - 行业应用场景分布 (Bar Chart)
   - 替换原有的基于硬编码的图表数据源。

### 3.2 依赖管理
- 在 `requirements.txt` 中新增 `openai` 和 `pydantic`。
- 在 `.env.example` 中新增 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL`。

## 4. 流程梳理 (Workflow)
1. `python -m src.run_collect` 保持不变，收集 JD 数据。
2. `python -m src.run_analyze` 启动分析：
   - 加载原始 JSONL 数据。
   - 对每条数据调用 `llm_extractor.extract_micro_labels(job_text)`（带缓存）。
   - 将打标结果汇总，按行业聚合，调用 `llm_extractor.extract_macro_insights(aggregated_data)`。
   - 组装为 `BIAnalysis` 数据结构。
   - 渲染输出 `reports/bi_dashboard.html`，其中包含所有图表和团队落地建议。

## 5. 错误处理与容灾 (Error Handling)
- LLM 调用可能会遇到限流 (Rate Limit) 或超时，必须引入重试机制（如 tenacity 或简单的循环重试）。
- 若 LLM 无法解析某条 JD，则该条记录的扩展字段置为 "Unknown"，不阻断整体流程。
- 采用本地 JSON 文件持久化微观提取结果，支持断点续跑。
