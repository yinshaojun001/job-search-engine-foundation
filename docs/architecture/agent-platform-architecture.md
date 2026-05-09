# Agent Platform Architecture

## Goal

这份文档用于描述一个面向企业内部的 **Agent 平台架构**，重点不是单个 Agent 应用怎么实现，而是企业如何沉淀一套可复用、可治理、可扩展的 Agent 基础设施。

文档目标：

- 作为汇报时的架构说明底稿
- 作为后续画架构图时的模块拆解参考
- 作为 Agent 平台一期 / 二期建设范围的边界说明

一句话定义：

> Agent 平台不是“一个 Agent 应用”，而是一套支撑多个 Agent 应用开发、运行、治理和评测的企业级基础设施。

## Design Principles

### 1. 业务优先，平台服务业务

平台的目标不是追求技术炫技，而是让业务团队更快、更稳地落地 Agent 应用。

### 2. 先统一底座，再逐步抽象

优先抽象复用度最高的基础能力：

- 模型接入
- 工具接入
- 知识服务
- Workflow 编排
- 运行治理
- 质量评测

### 3. 默认面向生产环境设计

即使平台早期只服务少量场景，也应预留这些能力：

- 身份与权限
- 日志与追踪
- 发布与回滚
- 评测与版本管理

### 4. 平台能力标准化，应用能力场景化

平台层负责提供标准能力和治理能力；业务应用层负责面向具体场景封装 Agent 逻辑。

## Architecture Overview

从逻辑上，可以把 Agent 平台拆成七层：

1. **应用接入层**
2. **Agent 编排层**
3. **模型与推理层**
4. **工具接入层**
5. **知识服务层**
6. **平台治理层**
7. **基础设施层**

推荐的高层理解方式：

- 上层解决“谁在使用平台、要做什么应用”
- 中层解决“Agent 如何执行任务”
- 下层解决“模型、工具、知识如何被统一接入和治理”

## Logical Architecture

### 1. 应用接入层

这一层直接面向使用者和业务系统，主要包括：

- Agent 应用门户
- Chat UI / Copilot UI
- API Gateway
- SDK / Webhook 接入
- 第三方系统入口（如 CRM、客服系统、办公系统）

职责：

- 承接用户请求
- 把请求路由到对应 Agent 应用
- 控制身份认证、租户隔离和调用入口规范

这层回答的问题是：

> 用户或业务系统，通过什么方式使用 Agent 能力？

### 2. Agent 编排层

这是 Agent 平台最核心的一层，负责定义任务如何执行。主要模块包括：

- Workflow Engine
- Planner / Router
- State Store
- Session / Memory Manager
- Human-in-the-loop Node
- Retry / Compensation Manager
- Multi-Agent Coordinator

职责：

- 把用户请求拆成多个执行步骤
- 管理执行状态、上下文与中间结果
- 决定什么时候调模型、什么时候调工具、什么时候查知识
- 在失败时进行重试、补偿、回退或人工接管

这层回答的问题是：

> Agent 是如何把“一个目标”变成“可执行流程”的？

### 3. 模型与推理层

这一层负责统一承接模型能力，包括：

- LLM Gateway
- Model Router
- Prompt / Template Manager
- Inference Adapter
- Token / Cost Monitor
- Safety / Output Validator

职责：

- 统一接入 OpenAI、DeepSeek、Azure OpenAI、开源模型等不同来源
- 针对不同任务选择不同模型
- 管理 Prompt 模板与变量注入
- 做超时、重试、限流、降级与成本控制

这层回答的问题是：

> 平台如何稳定、低成本地使用不同模型能力？

### 4. 工具接入层

Agent 真正能执行任务，依赖的是工具系统。这一层包括：

- Tool Registry
- Function Schema Registry
- API Adapter
- Internal Service Connector
- Sandbox / Code Executor
- Audit & Permission Control

常见工具类型：

- 内部业务 API
- 搜索服务
- 数据库查询
- 文件系统操作
- RPA / 自动化任务
- 浏览器 / 爬虫能力
- 代码执行环境

职责：

- 统一管理 Agent 可调用的工具
- 定义输入输出 Schema
- 控制权限、审计、超时和调用幂等

这层回答的问题是：

> Agent 到底能调用哪些系统能力，以及这些调用如何被标准化治理？

### 5. 知识服务层

知识服务层负责支撑 RAG 和企业知识增强，包括：

- Document Ingestion Pipeline
- Chunking / Parsing Service
- Embedding Service
- Index Service
- Retriever / Reranker
- Knowledge Permission Control
- Citation / Traceback Service

职责：

- 把文档、FAQ、数据库、内部知识源转成可检索知识
- 为 Agent 提供标准化检索接口
- 支持知识更新、租户隔离和引用回溯

这层回答的问题是：

> Agent 如何稳定地获取企业内部知识，而不是只依赖大模型通识能力？

### 6. 平台治理层

如果说前几层解决“怎么跑起来”，这一层解决的是“怎么跑得稳、跑得可控”。主要模块包括：

- Identity & Access Control
- Tenant Management
- Observability Platform
- Tracing / Logging
- Evaluation Platform
- Prompt / Workflow / Tool Versioning
- Release / Gray Deployment / Rollback
- Feedback Loop & Annotation

职责：

- 统一身份、权限、租户与安全边界
- 对 Agent 调用链路做日志、指标和 Tracing
- 管理发布、版本和回滚
- 做效果评测、Case 回放和反馈闭环

这层回答的问题是：

> Agent 平台如何真正具备企业级可治理性？

### 7. 基础设施层

这是最底层承载层，包括：

- Container / Kubernetes
- GPU / CPU Resource Pool
- Message Queue
- Cache
- Relational DB
- Object Storage
- Vector Database
- Secret Manager

职责：

- 提供弹性计算和运行环境
- 支撑模型服务、知识服务和编排引擎的持久化与扩展
- 提供安全存储和高可用基础设施

这层回答的问题是：

> 平台依赖哪些基础设施来保证可用性、性能和扩展性？

## Draw-Ready Architecture View

如果要画一张适合汇报的总览图，建议按下面方式组织：

### 图一：总览分层图

从上到下绘制：

1. **业务入口 / 用户入口**
2. **Agent 应用层**
3. **Agent 编排层**
4. **模型 / 工具 / 知识三大能力层**
5. **平台治理层**
6. **基础设施层**

建议图上突出三条主线：

- 请求执行主线
- 治理监控主线
- 数据 / 知识沉淀主线

### 图二：一次 Agent 请求的执行链路图

建议展示以下流程：

1. 用户发起请求
2. API Gateway 路由到目标 Agent
3. Workflow Engine 解析任务
4. Planner 判断调用：
   - 模型
   - 工具
   - 知识检索
5. 中间结果写入 State Store
6. 如需人工介入，则进入审批节点
7. 最终结果返回用户
8. 日志、Tracing、评测数据进入治理层

### 图三：平台能力地图图

适合管理层汇报，按能力域拆：

- 模型接入能力
- 工具接入能力
- 知识服务能力
- 编排能力
- 运行治理能力
- 评测能力

这张图更适合讲“平台价值”和“建设边界”。

## Core Runtime Flow

一个典型 Agent 请求的运行链路如下：

1. 用户或业务系统通过 UI / API 发起请求
2. API Gateway 识别租户、身份和目标应用
3. Agent 编排层读取对应 Workflow 定义
4. Planner 决定执行路径
5. 若需要知识增强，则调用知识服务层完成检索与重排
6. 若需要外部执行，则调用工具接入层
7. 若需要推理，则通过模型网关调用合适模型
8. 中间状态写入 State Store / Session Store
9. 若遇到不确定场景，进入人工审核节点
10. 最终结果返回用户
11. 全链路日志、指标、Tracing、样本进入治理层
12. 评测平台和反馈闭环用于后续优化

这个链路说明：

> Agent 平台的本质不是“一次模型调用”，而是一条围绕模型、知识、工具和治理展开的任务执行链路。

## Recommended Module Boundaries

为了避免平台边界混乱，建议按下面方式划分责任：

### 平台团队负责

- 模型网关
- Tool Registry
- 知识服务
- Workflow Engine
- 运行治理
- 评测平台
- 权限与租户体系

### 业务团队负责

- 具体业务 Agent 应用
- 业务 Prompt / 规则
- 业务工具配置
- 业务知识源接入
- 业务指标定义

这样可以避免平台团队替业务写所有应用，也避免业务团队各自重复造轮子。

## Dify Placement in This Architecture

如果需要解释 Dify 在架构中的位置，可以这样理解：

- Dify 更适合作为 **应用开发与工作流快速搭建层** 的工具
- 它可以承接：
  - Prompt 管理
  - 简单工作流编排
  - 基础知识库接入
  - 应用级别发布

但 Dify 通常不应被直接等同于企业完整 Agent 平台，因为完整平台还需要更强的：

- 多租户治理
- 统一权限体系
- 复杂工具注册中心
- 评测平台
- 运行治理
- 多团队复用抽象

所以在架构图中，Dify 更适合放在：

- **Agent 应用层 / 编排层的一个实现组件**

而不是覆盖整个平台所有能力。

## MVP Suggestion

如果只画一期 MVP 架构，建议保留最关键的模块：

### 必选

- API Gateway
- Workflow Engine
- Model Gateway
- Tool Registry
- Knowledge Service
- Logging / Tracing
- Basic Evaluation

### 可二期补充

- Multi-Agent Coordinator
- Gray Release
- Full Feedback Platform
- Annotation Center
- Self-service App Portal
- Advanced Cost Governance

MVP 的目标不是“把平台做全”，而是验证：

- 平台能力是否能支撑 2~3 个真实业务场景复用
- 是否能明显降低重复开发成本
- 是否能提升上线稳定性和可观测性

## Mermaid Sketch

下面给一版可以直接参考的 Mermaid 草图，后续你可以再根据汇报风格美化。

```mermaid
flowchart TD
    U[用户 / 业务系统] --> G[API Gateway / Agent Portal]
    G --> A[Agent App Layer]
    A --> W[Workflow Engine / Planner]

    W --> M[Model Gateway]
    W --> T[Tool Registry / Connectors]
    W --> K[Knowledge Service]
    W --> S[State Store / Session Memory]
    W --> H[Human-in-the-loop]

    M --> M1[OpenAI / DeepSeek / Open Source Models]
    T --> T1[Internal APIs / DB / Search / RPA / Code Executor]
    K --> K1[Ingestion / Embedding / Retrieval / Rerank]

    W --> O[Observability / Tracing / Logging]
    W --> E[Evaluation / Replay / Feedback]
    G --> I[Identity / Tenant / Permission]

    M --> Infra[Infrastructure: K8s / DB / Cache / MQ / Vector DB / Storage]
    T --> Infra
    K --> Infra
    O --> Infra
    E --> Infra
```

## Non-Goals

为了控制平台边界，建议明确以下非目标：

- 不以“替代所有业务系统”为目标
- 不一开始追求全公司统一大而全平台
- 不把平台做成单一模型厂商绑定的系统
- 不把所有业务逻辑都沉到平台层

## Summary

适合汇报时的一句话总结：

> Agent 平台架构的核心，不是围绕某个模型或某个应用展开，而是围绕“模型、工具、知识、编排、治理”五类能力构建企业级可复用基础设施；其目标是让多个业务团队都能更快、更稳、更可控地落地 Agent 应用。
