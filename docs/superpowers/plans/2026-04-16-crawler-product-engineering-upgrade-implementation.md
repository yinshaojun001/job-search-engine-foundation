# Crawler Product & Engineering Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把当前 BOSS 岗位采集 demo 升级为一个可持续运行、可追溯、可比较、能支持决策的岗位情报系统。

**Architecture:** 保留当前 `browser -> collector -> raw jsonl -> parser/analyzer -> csv/report` 的最小闭环，不做微服务化。升级重点放在四条主线：批次化运行模型、数据质量与可观测性、字段标准化与历史 diff、面向用户决策的评分与报告能力。执行上按 P0/P1/P2 分阶段推进，每个阶段都要保证独立可验证，不追求一次做完。

**Tech Stack:** Python 3.11+、标准库、Playwright、unittest、JSONL/CSV、可选 SQLite（P2）

---

## Recommended File Structure Changes

**Existing core files to keep:**

- `src/browser.py` — 浏览器适配层，继续负责页面访问与 DOM 提取
- `src/collector.py` — 采集流程编排，继续负责关键词、翻页、错误隔离
- `src/parser.py` — 文本切段和规则抽取
- `src/analyzer.py` — 统计、聚类、报告渲染
- `src/storage.py` — 基础存储工具
- `src/run_collect.py` — 采集入口
- `src/run_analyze.py` — 分析入口

**New files to create:**

- `src/run_context.py` — 批次 ID、目录规划、manifest/stats 元数据
- `src/quality.py` — 字段覆盖率、错误率、过滤率、提取质量统计
- `src/normalizers.py` — 薪资/经验/学历/公司信息标准化
- `src/artifacts.py` — 失败样本正文/HTML/截图等调试产物保存
- `src/history.py` — 批次对比、岗位新增/下线/变化检测
- `src/scoring.py` — 岗位评分、优先级排序、解释文本
- `src/run_diff.py` — 历史 diff CLI 入口
- `tests/test_run_context.py`
- `tests/test_quality.py`
- `tests/test_normalizers.py`
- `tests/test_artifacts.py`
- `tests/test_history.py`
- `tests/test_scoring.py`
- `.gitignore`
- `pyproject.toml`
- `Makefile`
- `.env.example`
- `docs/architecture/crawler-system.md`

**Planned output layout after upgrade:**

- `data/raw/<date>/<batch_id>/jobs.jsonl`
- `data/raw/<date>/<batch_id>/errors.jsonl`
- `data/raw/<date>/<batch_id>/manifest.json`
- `data/raw/<date>/<batch_id>/quality.json`
- `data/raw/<date>/<batch_id>/artifacts/...`
- `data/processed/<date>/<batch_id>/jobs.csv`
- `data/processed/<date>/<batch_id>/jobs_scored.csv`
- `reports/daily/<date>/<batch_id>-summary.md`
- `reports/daily/<date>/<batch_id>-diff.md`

---

### Task 1: Introduce batch-oriented run context

**Files:**

- Create: `src/run_context.py`
- Modify: `src/config.py`
- Modify: `src/storage.py`
- Modify: `src/run_collect.py`
- Modify: `src/run_analyze.py`
- Test: `tests/test_run_context.py`
- Modify: `README.md`
- **Step 1: Write failing tests for batch directory planning**

Create `tests/test_run_context.py` with cases for:

- `build_batch_id()` returns stable timestamp-based ids
- `prepare_batch_paths(base_dir, now)` creates `raw/processed/report` paths under one batch
- `manifest_path`, `jobs_path`, `errors_path`, `quality_path` are deterministic

Run:

```bash
python3 -m unittest tests.test_run_context -v
```

Expected: FAIL because `src.run_context` does not exist.

- **Step 2: Implement `RunContext` and batch path helpers**

Create `src/run_context.py` with:

- `RunContext` dataclass
- `build_batch_id(now: datetime | None = None) -> str`
- `prepare_run_context(raw_root: Path, processed_root: Path, reports_root: Path, now: datetime | None = None) -> RunContext`
- `write_manifest(context, payload)` helper

The context should include:

- `run_date`
- `batch_id`
- `raw_dir`
- `processed_dir`
- `report_dir`
- `jobs_path`
- `errors_path`
- `manifest_path`
- `quality_path`
- **Step 3: Modify `src/run_collect.py` to write into a per-batch folder**

Behavior changes:

- create a fresh `RunContext` at startup
- write collector output to `context.jobs_path` and `context.errors_path`
- write a manifest containing CLI args, keywords, city, browser mode, start time
- print batch path summary at the end
- **Step 4: Modify `src/run_analyze.py` to accept batch inputs and batch outputs**

Behavior changes:

- support `--input` pointing to one batch raw file
- default outputs into same batch’s processed/report directories when input is inside `data/raw/.../<batch_id>/`
- retain explicit override support
- **Step 5: Run tests and manual smoke checks**

Run:

```bash
python3 -m unittest tests.test_run_context -v
python3 -m unittest discover -s tests -v
python3 -m src.run_collect --help
python3 -m src.run_analyze --help
```

Expected:

- all tests PASS
- CLI help shows normal output
- no regression in existing commands
- **Step 6: Update README with batch output examples**

Document:

- old single-file layout is deprecated
- new per-batch output layout
- how to analyze one specific batch

---

### Task 2: Add structured quality metrics and run summary

**Files:**

- Create: `src/quality.py`
- Modify: `src/collector.py`
- Modify: `src/run_collect.py`
- Modify: `src/run_analyze.py`
- Test: `tests/test_quality.py`
- Modify: `README.md`
- **Step 1: Write failing tests for coverage and summary metrics**

Create tests for:

- `field_coverage(records, "experience_text")`
- `error_rate(saved_count, error_count)`
- `keyword_stats(records, errors)`
- `build_quality_report(records, errors)`

Run:

```bash
python3 -m unittest tests.test_quality -v
```

Expected: FAIL because `src.quality` does not exist.

- **Step 2: Implement quality helpers in `src/quality.py`**

Functions to include:

- `field_coverage(records: list[dict], field: str) -> float`
- `counter_by(records, key)`
- `build_collect_quality(records: list[dict], errors: list[dict]) -> dict`
- `build_analyze_quality(parsed_rows: list[dict]) -> dict`

The collect quality JSON should include:

- total saved
- total errors
- error stages
- keyword hit counts
- field coverage for title/company/salary/experience/education/description
- **Step 3: Write `quality.json` during collect and analyze**

`src/run_collect.py` should emit a batch `quality.json` after the loop.
`src/run_analyze.py` should either append analysis metrics or write a second `quality.analyze.json`.

- **Step 4: Print a compact quality summary to stdout**

At end of collect print something like:

```text
batch=20260416-103000 saved=128 errors=4 desc_coverage=100% exp_coverage=62% edu_coverage=91%
```

- **Step 5: Run tests and a local quality smoke test**

Run:

```bash
python3 -m unittest tests.test_quality -v
python3 -m unittest discover -s tests -v
python3 - <<'PY'
from pathlib import Path
print(Path('data').exists())
PY
```

Expected:

- all tests PASS
- quality JSON written for sample runs

---

### Task 3: Normalize salary, experience, education, and company fields

**Files:**

- Create: `src/normalizers.py`
- Modify: `src/browser.py`
- Modify: `src/schemas.py`
- Modify: `src/parser.py`
- Modify: `src/analyzer.py`
- Modify: `src/run_analyze.py`
- Test: `tests/test_normalizers.py`
- Modify: `README.md`
- **Step 1: Write failing tests for normalization functions**

Add tests covering:

- `30-40K·15薪 -> salary_min_k=30, salary_max_k=40, salary_months=15`
- `15-20K -> salary_months=None`
- `3-5年 -> exp_min_years=3, exp_max_years=5`
- `经验不限 -> exp_min_years=None, exp_max_years=None`
- `本科 -> education_level="本科"`
- common company metadata extraction remains stable when fields are missing

Run:

```bash
python3 -m unittest tests.test_normalizers -v
```

Expected: FAIL because `src.normalizers` does not exist.

- **Step 2: Implement `src/normalizers.py`**

Functions to create:

- `parse_salary_text(text: str) -> dict`
- `parse_experience_text(text: str) -> dict`
- `parse_education_text(text: str) -> dict`
- `normalize_company_text(text: str) -> dict`
- **Step 3: Extend schemas with normalized fields**

Update `ParsedJobRecord` to include:

- `salary_min_k: int | None = None`
- `salary_max_k: int | None = None`
- `salary_months: int | None = None`
- `exp_min_years: int | None = None`
- `exp_max_years: int | None = None`
- `education_level: str = ""`
- `company_stage: str = ""`
- `company_size: str = ""`

Do not remove original text fields; keep both raw and normalized values.

- **Step 4: Populate normalized fields during analysis**

Modify `parse_raw_job()` or analysis pipeline so each parsed record keeps:

- original source text
- normalized numeric / enum fields
- **Step 5: Improve extraction fallback in `src/browser.py`**

Specifically:

- preserve header text separately from description body
- try more targeted selectors before falling back to whole body
- if experience/education is not extracted, include `header_excerpt` in debug outputs so failures are diagnosable
- **Step 6: Verify against current raw dataset**

Run:

```bash
python3 -m unittest tests.test_normalizers -v
python3 -m unittest discover -s tests -v
python3 -m src.run_analyze --input data/raw/jobs.jsonl
```

Expected:

- all tests PASS
- processed CSV gains normalized columns
- experience and education coverage is measurably above the current 0%

---

### Task 4: Persist failure artifacts for debugging parser and selector drift

**Files:**

- Create: `src/artifacts.py`
- Modify: `src/browser.py`
- Modify: `src/collector.py`
- Modify: `src/run_collect.py`
- Test: `tests/test_artifacts.py`
- Modify: `README.md`
- **Step 1: Write failing tests for artifact path generation and text dumps**

Cases to test:

- a detail failure creates deterministic artifact file names by keyword/page/job id/time
- text body dumps are written under the current batch artifact directory
- optional HTML dumps do not crash when source is absent

Run:

```bash
python3 -m unittest tests.test_artifacts -v
```

Expected: FAIL because `src.artifacts` does not exist.

- **Step 2: Implement `src/artifacts.py`**

Functions to include:

- `artifact_basename(keyword, job_id, stage, now) -> str`
- `write_text_artifact(path: Path, text: str) -> None`
- `write_json_artifact(path: Path, payload: dict) -> None`
- **Step 3: Extend browser detail extraction to optionally return debug payload**

Add a non-invasive path so callers can capture:

- `body_text`
- `page_title`
- `header_excerpt`
- selector match info when available

Avoid breaking current `JobDetailPayload` call sites; prefer adding optional debug fields or a parallel helper.

- **Step 4: Save artifacts on detail timeout or empty critical fields**

In `src/collector.py`, when detail extraction raises or returns empty title/description:

- write a text artifact with the available body/header excerpt
- write a JSON artifact with keyword, page, list_rank, url, stage, error
- include artifact path in error output when possible
- **Step 5: Run tests and inspect one artifact manually**

Run:

```bash
python3 -m unittest tests.test_artifacts -v
python3 -m unittest discover -s tests -v
find data -type f | grep artifacts | head
```

Expected:

- all tests PASS
- at least one artifact file is easy to open and inspect

---

### Task 5: Add historical diff reporting for new, removed, and recurring jobs

**Files:**

- Create: `src/history.py`
- Create: `src/run_diff.py`
- Modify: `src/schemas.py`
- Modify: `src/storage.py`
- Test: `tests/test_history.py`
- Modify: `README.md`
- **Step 1: Write failing tests for diff logic**

Create fixture-like records and assert:

- new jobs are detected when job_id appears only in current batch
- removed jobs are detected when job_id appears only in previous batch
- recurring jobs are detected when job_id appears in both
- score of keyword churn by batch is correct

Run:

```bash
python3 -m unittest tests.test_history -v
```

Expected: FAIL because `src.history` does not exist.

- **Step 2: Implement history comparison helpers**

Functions to include:

- `load_batch_jobs(path: Path) -> list[RawJobRecord]`
- `diff_jobs(previous: list[RawJobRecord], current: list[RawJobRecord]) -> dict`
- `render_diff_report(diff: dict) -> str`
- **Step 3: Add `src/run_diff.py` CLI**

CLI should support:

- `--previous <path>`
- `--current <path>`
- `--output <path>`

Default output:

- `reports/daily/<date>/<batch_id>-diff.md`
- **Step 4: Include product-facing questions in diff report**

The report should answer:

- 今天新增了哪些岗位？
- 哪些公司连续出现？
- 哪些关键词本批次产出更高？
- 哪些高薪岗位是新增？
- **Step 5: Run tests and generate a sample diff report**

Run:

```bash
python3 -m unittest tests.test_history -v
python3 -m unittest discover -s tests -v
python3 -m src.run_diff --help
```

Expected:

- all tests PASS
- diff CLI is available

---

### Task 6: Add job scoring and decision-oriented ranking

**Files:**

- Create: `src/scoring.py`
- Modify: `src/analyzer.py`
- Modify: `src/run_analyze.py`
- Test: `tests/test_scoring.py`
- Modify: `reports/aiagent_beijing_learning_report.md` generation path via analyzer
- Modify: `README.md`
- **Step 1: Write failing tests for scoring heuristics**

Cover at least:

- higher salary increases score
- presence of `Python`, `RAG`, `MCP`, `LangGraph`, `Docker` contributes to engineering score
- pure buzzword jobs without engineering signals are penalized
- recurring market signals can add confidence later without changing current API design

Run:

```bash
python3 -m unittest tests.test_scoring -v
```

Expected: FAIL because `src.scoring` does not exist.

- **Step 2: Implement scoring model in `src/scoring.py`**

Expose:

- `score_job(record: ParsedJobRecord) -> dict`
- `explain_score(record: ParsedJobRecord, score: dict) -> list[str]`

Use 4 dimensions first:

- `match_score`
- `salary_score`
- `engineering_score`
- `market_signal_score`

Keep the heuristic model simple and inspectable; do not introduce ML or LLM scoring in this phase.

- **Step 3: Add scoring output to CSV and report**

`src/run_analyze.py` should write:

- `jobs_scored.csv`
- extra columns in standard CSV if desired

`src/analyzer.py` report should gain sections:

- `最值得优先关注的岗位 Top N`
- `高薪且工程要求明确的岗位`
- `高频但可能偏概念堆砌的岗位`
- **Step 4: Keep scoring explainable**

Every top-ranked job in the report must include reasons such as:

- high salary band
- strong engineering stack mentions
- direct Agent / RAG / Workflow responsibility
- **Step 5: Run tests and inspect top-ranked jobs manually**

Run:

```bash
python3 -m unittest tests.test_scoring -v
python3 -m unittest discover -s tests -v
python3 -m src.run_analyze --input data/raw/jobs.jsonl
```

Expected:

- all tests PASS
- report now supports action, not only summary

---

### Task 7: Add project hygiene for repeatable development

**Files:**

- Create: `.gitignore`
- Create: `pyproject.toml`
- Create: `Makefile`
- Create: `.env.example`
- Create: `docs/architecture/crawler-system.md`
- Modify: `requirements.txt`
- Modify: `README.md`
- **Step 1: Add `.gitignore` for Python, browser profiles, data artifacts, and local caches**

Include at least:

- `.venv/`
- `__pycache__/`
- `.boss_profile/`
- `.DS_Store`
- generated batch data if not meant for version control
- **Step 2: Add `pyproject.toml` for tool configuration**

Start small:

- project metadata
- `unittest` remains test runner for now
- `ruff` config optional but recommended
- no dependency migration required in this step
- **Step 3: Add `Makefile` shortcuts**

Targets:

- `make test`
- `make analyze INPUT=...`
- `make collect KEYWORD="AI Agent" PAGES=2`
- `make diff PREVIOUS=... CURRENT=...`
- **Step 4: Add `.env.example` and document runtime knobs**

Example keys:

- `BOSS_BASE_URL`
- `BOSS_CITY_CODE`
- `BOSS_WAIT_SECONDS`
- `BOSS_BROWSER_MODE`
- `BOSS_HEADLESS`

Do not force `.env` adoption in code yet if that would spread scope; documenting expected config surface is enough for this phase.

- **Step 5: Write `docs/architecture/crawler-system.md`**

Document:

- component boundaries
- run lifecycle
- output directories
- failure/debug flow
- known limits and anti-goals
- **Step 6: Run smoke checks for developer ergonomics**

Run:

```bash
make test
python3 -m unittest discover -s tests -v
```

Expected:

- tests still PASS
- new contributors can infer project usage without reading source first

---

### Task 8: P2 follow-up — optional SQLite storage and query layer

**Files:**

- Create: `src/repository.py`
- Create: `src/run_export_db.py`
- Test: `tests/test_repository.py`
- Modify: `README.md`
- **Step 1: Do not start this task until Tasks 1-7 are stable**

This task is explicitly lower priority. If P0/P1 still produce unstable fields or low-quality outputs, skip P2.

- **Step 2: Write failing tests for SQLite export and queries**

Need only basic coverage:

- create schema
- insert parsed rows
- query top jobs by score
- query jobs by company / keyword / date
- **Step 3: Implement a minimal repository layer**

Tables:

- `batches`
- `raw_jobs`
- `parsed_jobs`
- **Step 4: Add export CLI**

Support:

- export one batch to sqlite
- rerun idempotently
- do not mutate raw artifacts
- **Step 5: Run tests and verify one example query**

Run:

```bash
python3 -m unittest tests.test_repository -v
```

Expected:

- local query workflow becomes possible without changing the ingestion architecture

---

## Execution Priority

### P0 — Upgrade from demo to reliable internal tool (finish first)

1. Task 1: batch-oriented run context
2. Task 2: structured quality metrics
3. Task 3: field normalization
4. Task 4: failure artifacts
5. Task 7: project hygiene

**Exit criteria for P0:**

- every run has a unique batch directory
- every batch has manifest + quality summary
- normalized salary/experience/education fields exist
- failures leave behind inspectable artifacts
- project has enough docs/config to onboard another engineer

### P1 — Upgrade from data dump to job intelligence product

1. Task 5: historical diff reporting
2. Task 6: job scoring and ranking

**Exit criteria for P1:**

- system can answer “what changed since last run?”
- report can answer “what should I read/apply first?”
- output supports action, not only market summary

### P2 — Upgrade from scripts to local analyst workstation

1. Task 8: SQLite export/query layer

**Exit criteria for P2:**

- local exploration no longer depends on opening CSV manually
- historical analysis can be done through repeatable queries

---

## Product Acceptance Criteria

By the end of P1, the upgraded crawler should answer these user questions directly:

- 今天新增了哪些值得关注的岗位？
- 哪些岗位是高薪且工程落地要求明确的？
- 哪些公司持续在招 Agent / RAG / Workflow 相关岗位？
- 最近市场更偏 Agent 编排、RAG，还是推理部署？
- 我应该优先看哪 20 个岗位，而不是只看全量 CSV？

## Non-Goals

Do not include these in the first upgrade cycle:

- 多站点采集
- 分布式调度
- LLM 驱动的复杂抽取
- Web 管理后台
- 微服务化重构
- 实时消息队列架构

## Recommended Execution Order (2-week version)

**Week 1**

- Task 1
- Task 2
- Task 3
- Task 4
- Task 7

**Week 2**

- Task 5
- Task 6
- selective polish on README/report templates

