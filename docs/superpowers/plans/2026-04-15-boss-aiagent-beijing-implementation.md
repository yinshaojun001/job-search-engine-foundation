# BOSS 北京 AI Agent 岗位采集系统 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个本地 Python + Playwright 工具，抓取 BOSS 北京 AI Agent 相关岗位，抽取岗位要求并生成学习方向报告。

**Architecture:** 采用三段式最小链路：浏览器采集、规则解析、结果分析。原始数据先落 JSONL 保真，处理后导出 CSV 和 Markdown 报告，保证断点续跑与可追溯。

**Tech Stack:** Python 3、Playwright、标准库（json/csv/re/dataclasses/pathlib/unittest）

---

### Task 1: 建立项目骨架

**Files:**
- Create: `README.md`
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `src/schemas.py`

- [ ] **Step 1: 写出最小文件结构**
- [ ] **Step 2: 定义配置常量与数据模型**
- [ ] **Step 3: 运行导入检查**

### Task 2: 先写解析层失败测试

**Files:**
- Create: `tests/test_parser.py`
- Create: `tests/test_analyzer.py`
- Create: `tests/test_schemas.py`

- [ ] **Step 1: 为岗位要求提取写测试**
- [ ] **Step 2: 为技能归类与报告写测试**
- [ ] **Step 3: 运行 `python3 -m unittest discover -s tests -v`，确认先失败**

### Task 3: 实现最小解析与分析逻辑

**Files:**
- Create: `src/parser.py`
- Create: `src/analyzer.py`
- Create: `src/storage.py`

- [ ] **Step 1: 实现正文切段、要求提取、技能词识别**
- [ ] **Step 2: 实现去重、CSV 导出、Markdown 报告**
- [ ] **Step 3: 再跑单测直到通过**

### Task 4: 实现最小采集链路

**Files:**
- Create: `src/browser.py`
- Create: `src/collector.py`
- Create: `src/run_collect.py`

- [ ] **Step 1: 实现 Playwright 延迟导入和人工登录流程**
- [ ] **Step 2: 实现搜索页链接提取与详情页抓取**
- [ ] **Step 3: 实现 JSONL 增量写入和错误记录**

### Task 5: 实现分析 CLI 与使用文档

**Files:**
- Create: `src/run_analyze.py`
- Modify: `README.md`

- [ ] **Step 1: 实现分析入口**
- [ ] **Step 2: 写清安装、登录、采集、分析命令**
- [ ] **Step 3: 跑最小 CLI 验证**

