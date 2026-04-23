# LangChain Agent Learning Track Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `labs/langchain-agent-learning/` 从概念文档细化为可执行的学习路线、周计划、首个最小实验说明和任务清单，让后续学习与实验可按步骤推进。

**Architecture:** 采用“文档先行”的方式推进学习线：先固定路线图和阶段边界，再固定每周里程碑，再定义首个最小实验，最后落任务清单。这样可以保证学习目标明确、阶段边界清晰、实验范围可控。第一阶段不碰代码实现，只沉淀学习框架和执行文档。

**Tech Stack:** Markdown、现有仓库文档结构、Python 项目背景知识

---

### Task 1: 补充学习路线图文档

**Files:**
- Create: `labs/langchain-agent-learning/study-roadmap.md`

- [ ] **Step 1: 写出 5 个学习阶段**

阶段应覆盖：

- 模型基础与结构化输出
- Tool Calling
- 简单 RAG
- 最小 Agent
- 迁移到真实项目

- [ ] **Step 2: 为每个阶段写目标、问题、最小成果**

要求：

- 每个阶段都要说明“为什么学”
- 每个阶段都要说明“学完能产出什么”

- [ ] **Step 3: 自查路线图是否避免概念混淆**

检查项：

- 是否把 Workflow 和 Agent 区分开
- 是否把 RAG 和 Agent 区分开
- 是否把学习线和主项目线区分开

- [ ] **Step 4: Commit**

```bash
git add labs/langchain-agent-learning/study-roadmap.md
git commit -m "docs: add agent learning roadmap"
```

### Task 2: 补充周计划与里程碑文档

**Files:**
- Create: `labs/langchain-agent-learning/weekly-milestones.md`

- [ ] **Step 1: 设计 4 周节奏**

每周需包含：

- 本周目标
- 本周任务
- 本周产出
- 完成标准

- [ ] **Step 2: 对齐学习阶段**

要求：

- Week 1 对齐结构化输出
- Week 2 对齐工具边界
- Week 3 对齐最小 Workflow / RAG
- Week 4 对齐最小 Agent 与迁移

- [ ] **Step 3: 自查计划是否可执行**

检查项：

- 是否每周都有可交付成果
- 是否避免“学一堆概念但没有结果”

- [ ] **Step 4: Commit**

```bash
git add labs/langchain-agent-learning/weekly-milestones.md
git commit -m "docs: add weekly milestones for agent learning"
```

### Task 3: 定义首个最小实验说明

**Files:**
- Create: `labs/langchain-agent-learning/first-experiment-spec.md`

- [ ] **Step 1: 固定实验目标**

实验目标必须是：

- 输入一段自我介绍
- 输出用户画像
- 检索 Top 3 岗位
- 输出差距建议

- [ ] **Step 2: 固定实验边界**

明确：

- 小样本数据规模
- 暂不包含的内容
- 模块拆分

- [ ] **Step 3: 固定推荐推进顺序**

顺序必须写明：

1. 先 Workflow
2. 再工具化
3. 最后最小 Agent

- [ ] **Step 4: Commit**

```bash
git add labs/langchain-agent-learning/first-experiment-spec.md
git commit -m "docs: define first agent learning experiment"
```

### Task 4: 补充学习任务清单

**Files:**
- Create: `labs/langchain-agent-learning/task-checklist.md`

- [ ] **Step 1: 写起步准备清单**

至少包括：

- 阅读现有文档
- 明确当前学习边界

- [ ] **Step 2: 写结构化输出、小样本岗位、工具边界、Workflow、Agent、迁移六类任务**

要求：

- 每类任务都使用 checkbox
- 每个任务都应是可执行动作

- [ ] **Step 3: 自查任务清单是否能指导后续落地**

检查项：

- 是否足够具体
- 是否覆盖从学习到迁移的完整链路

- [ ] **Step 4: Commit**

```bash
git add labs/langchain-agent-learning/task-checklist.md
git commit -m "docs: add task checklist for agent learning track"
```

### Task 5: 记录学习线实施计划

**Files:**
- Create: `docs/superpowers/plans/2026-04-16-langchain-agent-learning-implementation.md`

- [ ] **Step 1: 按 superpowers 计划格式写文档头**

要求：

- 包含 Goal
- 包含 Architecture
- 包含 Tech Stack

- [ ] **Step 2: 将学习路线图、周计划、首个实验、任务清单拆成明确任务**

要求：

- 每个任务说明文件路径
- 每个任务有 checkbox 步骤

- [ ] **Step 3: 自查计划是否让零上下文工程师也能理解**

检查项：

- 文件路径是否明确
- 目标是否明确
- 顺序是否明确

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-04-16-langchain-agent-learning-implementation.md
git commit -m "docs: add implementation plan for agent learning track"
```

