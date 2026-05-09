# 外部风向信号融入 BI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python3 -m src.run_analyze` 自动合并 Boss 历史 JD 分析结果，并自动抓取/总结外部风向信号，最终在 `bi_dashboard.html` 置顶呈现“市场在做什么/需要什么人才/工程化启发”。

**Architecture:** 在 `run_analyze` 中新增外部研究阶段：基于 `BIAnalysis` 抽取 query → 调用 last30days 脚本抓取（缓存到项目目录）→ LLM 结构化总结 → 写入 `BIAnalysis` → `bi_report` 渲染到 BI。

**Tech Stack:** Python, subprocess, 现有 OpenAI 兼容 LLM 客户端（DeepSeek 可用）, HTML/Chart.js

---

### Task 1: 增加外部洞察的数据结构

**Files:**
- Modify: `src/bi_analyzer.py`
- Modify: `src/bi_report.py`

- [ ] **Step 1: 扩展 `BIAnalysis` 字段**

在 `src/bi_analyzer.py` 的 `BIAnalysis` dataclass 中新增字段：

```python
    external_market_doing: str = ""
    external_talent_profile: str = ""
    external_engineering_takeaways: str = ""
    external_top_signals: list[str] = field(default_factory=list)
    external_queries: list[str] = field(default_factory=list)
    external_research_status: str = ""
```

- [ ] **Step 2: 先不改统计逻辑，只保证 BIAnalysis 能持久化/渲染**

确保 `render_bi_html(bi_analysis)` 可读取这些字段（下一 Task 实现）。

- [ ] **Step 3: 运行单测**

Run:
```bash
python3 -m unittest -q
```
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add src/bi_analyzer.py
git commit -m "feat: add external insights fields to BIAnalysis"
```

---

### Task 2: 实现外部研究模块（query 生成 + last30days 调用 + 缓存）

**Files:**
- Create: `src/external_research.py`
- Test: `tests/test_external_research.py`

- [ ] **Step 1: 新增 `src/external_research.py`**

```python
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha1
from pathlib import Path
import os
import subprocess
from typing import Iterable

from .bi_analyzer import BIAnalysis


@dataclass(frozen=True)
class ResearchRun:
    query: str
    ok: bool
    stdout: str
    stderr: str


def _normalize_query(text: str) -> str:
    return " ".join(text.strip().split())


def _pick_top(counter_like: dict[str, int] | Iterable[tuple[str, int]], limit: int) -> list[str]:
    items = list(counter_like.items()) if isinstance(counter_like, dict) else list(counter_like)
    items.sort(key=lambda x: x[1], reverse=True)
    return [k for k, _ in items[:limit] if k]


def build_external_queries(bi: BIAnalysis, limit_per_group: int = 2) -> list[str]:
    frameworks = _pick_top(bi.agent_frameworks, limit_per_group)
    rag = _pick_top(bi.rag_stack, limit_per_group)
    industries = _pick_top(bi.industries, limit_per_group)

    queries: list[str] = []
    for fw in frameworks:
        queries.append(_normalize_query(f"AI agent orchestration {fw}"))
    for tool in rag:
        queries.append(_normalize_query(f"AI agent memory {tool}"))
    for ind in industries:
        queries.append(_normalize_query(f"AI agent tool integration {ind}"))

    queries.append("AI agent evaluation observability")
    deduped: list[str] = []
    seen: set[str] = set()
    for q in queries:
        key = q.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(q)
    return deduped[:10]


def _default_last30days_script_candidates() -> list[Path]:
    home = Path.home()
    return [
        Path(os.getenv("LAST30DAYS_SCRIPT", "")) if os.getenv("LAST30DAYS_SCRIPT") else Path(),
        home / ".agents" / "skills" / "last30days" / "scripts" / "last30days.py",
    ]


def find_last30days_script() -> Path | None:
    for candidate in _default_last30days_script_candidates():
        if candidate and candidate.exists():
            return candidate
    return None


def _fingerprint(queries: list[str]) -> str:
    data = "\n".join(queries).encode("utf-8")
    return sha1(data).hexdigest()[:12]


def run_last30days_query(script: Path, query: str, save_dir: Path, timeout_s: int) -> ResearchRun:
    proc = subprocess.run(
        ["python3", str(script), query, "--emit=compact", "--no-native-web", f"--save-dir={save_dir}"],
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    ok = proc.returncode == 0
    return ResearchRun(query=query, ok=ok, stdout=proc.stdout[-20000:], stderr=proc.stderr[-20000:])


def load_or_run_external_research(
    bi: BIAnalysis,
    run_date: str,
    base_dir: Path,
    timeout_s: int = 180,
) -> tuple[list[str], list[ResearchRun], Path | None]:
    queries = build_external_queries(bi)
    fp = _fingerprint(queries)
    output_dir = base_dir / run_date / fp
    output_dir.mkdir(parents=True, exist_ok=True)

    script = find_last30days_script()
    if not script:
        return queries, [], None

    runs: list[ResearchRun] = []
    for q in queries:
        runs.append(run_last30days_query(script, q, output_dir, timeout_s))
    return queries, runs, output_dir
```

- [ ] **Step 2: 新增单测 `tests/test_external_research.py`**

```python
import unittest

from src.bi_analyzer import BIAnalysis
from src.external_research import build_external_queries


class ExternalResearchTests(unittest.TestCase):
    def test_build_external_queries_is_deterministic(self) -> None:
        bi = BIAnalysis()
        bi.agent_frameworks["LangGraph"] += 10
        bi.rag_stack["Milvus"] += 7
        bi.industries["企业服务/知识库"] += 5

        q1 = build_external_queries(bi)
        q2 = build_external_queries(bi)
        self.assertEqual(q1, q2)
        self.assertTrue(any("LangGraph" in q for q in q1))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: 运行单测**

Run:
```bash
python3 -m unittest -q
```
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add src/external_research.py tests/test_external_research.py
git commit -m "feat: add external research runner and query builder"
```

---

### Task 3: LLM 总结外部风向（结构化输出）

**Files:**
- Modify: `src/llm_extractor.py`
- Modify: `src/schemas.py`

- [ ] **Step 1: 在 `schemas.py` 中新增 ExternalInsights Pydantic 模型**

在 `src/schemas.py` 中新增：

```python
class ExternalInsights(BaseModel):
    market_doing: str = Field(description="市场在做什么产品/能力模块。")
    talent_profile: str = Field(description="市场需要什么样的人才（工程能力画像）。")
    engineering_takeaways: str = Field(description="对团队 Agent 工程化落地的可执行建议，包含优先级。")
    top_signals: list[str] = Field(default_factory=list, description="外部信号点（热点能力/风险事件/关键趋势）。")
```

- [ ] **Step 2: 在 `llm_extractor.py` 新增 `extract_external_insights`**

新增函数（沿用 DeepSeek 的 json_object 路径，不依赖 beta parse）：将 `ResearchRun.stdout` 拼接为输入，让模型输出 `ExternalInsights` 对应的 JSON。

- [ ] **Step 3: 运行单测**

Run:
```bash
python3 -m unittest -q
```
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add src/schemas.py src/llm_extractor.py
git commit -m "feat: add LLM extractor for external market insights"
```

---

### Task 4: 在 run_analyze 中自动拉取外部风向并写入 BI

**Files:**
- Modify: `src/run_analyze.py`

- [ ] **Step 1: 引入 external research 与 run_date**

在 `run_analyze` 中，拿到 `run_date`：\n- 若 `infer_batch_outputs(input_path)` 存在，则从路径解析日期\n- 否则用 `datetime.now().date().isoformat()`\n\n然后调用：\n- `load_or_run_external_research(bi_analysis, run_date, base_dir=Path(\"data/research/last30days\"))`\n- 对成功的 runs 调用 `extract_external_insights` 并写入 `bi_analysis.external_*` 字段\n\n同时把 `external_research_status` 写成可读字符串（例如：\"ok=5 fail=2 missing_script=false\"）。\n\n- [ ] **Step 2: 运行单测**

Run:
```bash
python3 -m unittest -q
```
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add src/run_analyze.py
git commit -m "feat: auto fetch external signals in run_analyze"
```

---

### Task 5: BI 报表置顶渲染外部风向

**Files:**
- Modify: `src/bi_report.py`

- [ ] **Step 1: 在 BI 顶部插入外部风向区块**

在现有的宏观洞察区块之前插入新的 HTML section，展示：\n- 外部研究状态\n- 使用的 query\n- market_doing / talent_profile / engineering_takeaways\n- top_signals（用 ul 列表）\n\n- [ ] **Step 2: 增加 2 个榜单展示（不强制加新图表）**

将 `top_signals` 取前 10 条渲染为 “Top 外部信号” 表格。\n\n- [ ] **Step 3: 运行单测**

Run:
```bash
python3 -m unittest -q
```
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add src/bi_report.py
git commit -m "feat: render external signals section in BI dashboard"
```

