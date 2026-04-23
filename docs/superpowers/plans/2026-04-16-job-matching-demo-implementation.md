# Job Matching Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `projects/job-matching-demo/` 从方向文档细化成一个可执行的 V1 Demo 方案，明确模块边界、数据结构、V1 范围和构建任务，为后续实现岗位匹配功能做准备。

**Architecture:** 先以文档固定业务边界，再逐步进入实现：先定义模块边界，避免把规则、检索、LLM 解释和 Agent 混在一起；再定义数据结构，保证模块接口稳定；再约束 V1 范围，避免过度设计；最后用任务清单把实现顺序排清楚。第一版依然以“结构化匹配 + LLM 解释”为主，不以 Agent 为基础。

**Tech Stack:** Markdown、当前 Python 项目背景、现有 CSV / JSONL 数据结构

---

### Task 1: 固定模块边界

**Files:**
- Create: `projects/job-matching-demo/module-boundaries.md`

- [ ] **Step 1: 写出用户画像、岗位检索、匹配打分、差距分析、交互层、Agent 交互层 6 个模块**

- [ ] **Step 2: 为每个模块写职责、输入、输出和说明**

- [ ] **Step 3: 自查模块边界是否清楚**

检查项：

- 是否明确哪些模块用规则为主
- 是否明确哪些模块适合用 LLM
- 是否明确 Agent 是后续增强层

- [ ] **Step 4: Commit**

```bash
git add projects/job-matching-demo/module-boundaries.md
git commit -m "docs: define module boundaries for job matching demo"
```

### Task 2: 固定数据模型

**Files:**
- Create: `projects/job-matching-demo/data-model.md`

- [ ] **Step 1: 写用户画像结构**

要求：

- 包含 skills
- 包含 years_experience
- 包含 target_roles
- 包含 projects
- 包含 strengths

- [ ] **Step 2: 写岗位候选结构和匹配结果结构**

- [ ] **Step 3: 写最终输出结构**

- [ ] **Step 4: 自查是否能支撑 V1 Demo**

- [ ] **Step 5: Commit**

```bash
git add projects/job-matching-demo/data-model.md
git commit -m "docs: define data model for job matching demo"
```

### Task 3: 固定 V1 范围

**Files:**
- Create: `projects/job-matching-demo/v1-scope.md`

- [ ] **Step 1: 写清 V1 要解决的问题**

- [ ] **Step 2: 写清 V1 必须具备的能力**

- [ ] **Step 3: 写清 V1 明确不做的内容**

- [ ] **Step 4: 写清成功标准**

- [ ] **Step 5: Commit**

```bash
git add projects/job-matching-demo/v1-scope.md
git commit -m "docs: define v1 scope for job matching demo"
```

### Task 4: 写构建任务清单

**Files:**
- Create: `projects/job-matching-demo/build-checklist.md`

- [ ] **Step 1: 写起步准备与输入输出结构任务**

- [ ] **Step 2: 写画像提取、岗位检索、匹配打分、差距分析任务**

- [ ] **Step 3: 写 Demo 串联与后续增强预留任务**

- [ ] **Step 4: 自查清单是否可直接指导实现**

- [ ] **Step 5: Commit**

```bash
git add projects/job-matching-demo/build-checklist.md
git commit -m "docs: add build checklist for job matching demo"
```

### Task 5: 记录 Demo 线实施计划

**Files:**
- Create: `docs/superpowers/plans/2026-04-16-job-matching-demo-implementation.md`

- [ ] **Step 1: 按 superpowers 计划格式写文档头**

- [ ] **Step 2: 将模块边界、数据模型、V1 范围、构建清单拆成明确任务**

- [ ] **Step 3: 自查计划是否让零上下文工程师也能执行**

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-04-16-job-matching-demo-implementation.md
git commit -m "docs: add implementation plan for job matching demo"
```

