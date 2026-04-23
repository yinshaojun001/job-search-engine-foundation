# Daily Skill Signal Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个以 CLI 为核心的日更招聘技能信号底座，支持每日批次采集、宽采集与高置信目标池筛选、终端交互式人工校正、规则建议生成，以及长期汇总视图。

**Architecture:** 保留现有 `collect -> analyze` Python CLI 架构，不引入 Flask/Django。新增 `review`、`suggest`、`aggregate` 三条主链路，并把数据分成 raw / processed / review / aggregate / reports 五层。高置信目标池由可解释规则生成，人工反馈先记录，再生成规则建议，由用户确认后再变更规则。

**Tech Stack:** Python 3.11+、标准库、Playwright、unittest、JSONL/CSV、Markdown 报告

---

## File Structure

**Existing files to keep and extend:**
- `src/run_collect.py` — 每日采集入口
- `src/run_analyze.py` — 标准化与分析入口
- `src/collector.py` — 采集主流程
- `src/parser.py` — JD 规则解析
- `src/analyzer.py` — 分析与日报渲染
- `src/quality.py` — 质量统计
- `src/run_context.py` — 批次上下文与路径推导
- `src/storage.py` — JSON/JSONL/CSV 存取
- `README.md` — 使用说明

**New files to create:**
- `src/confidence.py` — 高置信目标池规则、信号分、置信等级
- `src/review_queue.py` — 待审队列生成逻辑
- `src/review_store.py` — review 队列 / review 结果读写
- `src/run_review.py` — 终端交互式 review CLI
- `src/suggest.py` — 规则建议、误判总结、每日技能/样本摘要
- `src/run_suggest.py` — suggest CLI
- `src/aggregate.py` — 长期汇总视图更新
- `src/run_aggregate.py` — aggregate CLI
- `tests/test_confidence.py`
- `tests/test_review_queue.py`
- `tests/test_review_store.py`
- `tests/test_run_review.py`
- `tests/test_suggest.py`
- `tests/test_aggregate.py`

**New output artifacts:**
- `data/processed/<date>/<batch-id>/high_confidence.jsonl`
- `data/processed/<date>/<batch-id>/skill_signals.json`
- `data/review/<date>/queue.jsonl`
- `data/review/<date>/reviews.jsonl`
- `data/review/<date>/suggestions.json`
- `data/aggregate/all_jobs.jsonl`
- `data/aggregate/high_confidence_jobs.jsonl`
- `data/aggregate/review_summary.json`
- `reports/daily/<date>/<batch-id>-skill-signal.md`
- `reports/daily/<date>/<batch-id>-review-summary.md`

---

### Task 1: Add high-confidence pool scoring and output

**Files:**
- Create: `src/confidence.py`
- Modify: `src/run_analyze.py`
- Modify: `src/analyzer.py`
- Modify: `src/schemas.py`
- Test: `tests/test_confidence.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing tests for confidence scoring and confidence levels**

Add `tests/test_confidence.py` covering:
- 标题强信号 + JD 工程强信号 -> `high`
- 标题像但 JD 弱 -> `medium`
- JD 很强但标题不标准 -> `medium` or `high` depending on threshold
- 概念词多、工程信号弱 -> `low`
- `confidence_reasons` 包含可解释原因

Run:
```bash
python3 -m unittest tests.test_confidence -v
```
Expected: FAIL because `src.confidence` does not exist.

- [ ] **Step 2: Implement `src/confidence.py` with interpretable scoring**

Create:
- `score_confidence(record: ParsedJobRecord) -> dict`
- `confidence_level(score: dict) -> str`
- `confidence_reasons(record, score) -> list[str]`

Output fields should include:
- `title_score`
- `jd_signal_score`
- `engineering_score`
- `penalty_score`
- `confidence_level`
- `confidence_reasons`

- [ ] **Step 3: Extend analyze pipeline to emit high-confidence pool**

Modify `src/run_analyze.py` to write:
- `high_confidence.jsonl`
- `skill_signals.json`

Each processed row should include confidence-related fields.

- [ ] **Step 4: Add confidence summary to Markdown report**

Modify `src/analyzer.py` report output to include:
- 高置信目标池数量
- `high / medium / low` 分布
- 高置信样本中的强技能信号摘要

- [ ] **Step 5: Run tests and smoke verify with existing dataset**

Run:
```bash
python3 -m unittest tests.test_confidence -v
python3 -m unittest discover -s tests -v
python3 -m src.run_analyze --input data/raw/jobs.jsonl
```
Expected:
- all tests PASS
- `high_confidence.jsonl` and `skill_signals.json` written
- report contains confidence summary

- [ ] **Step 6: Commit**

```bash
git add tests/test_confidence.py src/confidence.py src/run_analyze.py src/analyzer.py src/schemas.py README.md
git commit -m "feat: add high-confidence job pool"
```

---

### Task 2: Build daily review queue generation

**Files:**
- Create: `src/review_queue.py`
- Create: `src/review_store.py`
- Modify: `src/confidence.py`
- Modify: `src/storage.py`
- Test: `tests/test_review_queue.py`
- Test: `tests/test_review_store.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing tests for review queue selection**

Add tests for:
- 每天默认 20 条
- 混合模式：12 条不确定样本 + 8 条高热新增样本
- 不确定样本优先来自标题/JD 冲突和边界分数岗位
- 高热样本优先来自新增且薪资/技能热度高的岗位
- 队列项记录 `queue_reason` 和 `priority_score`

Run:
```bash
python3 -m unittest tests.test_review_queue -v
python3 -m unittest tests.test_review_store -v
```
Expected: FAIL because review queue/store modules do not exist.

- [ ] **Step 2: Implement queue generation and file persistence**

Create:
- `build_review_queue(...) -> list[dict]`
- `write_daily_queue(path, items)`
- `read_daily_queue(path)`
- `append_review(path, payload)`

Queue entries should include:
- `job_id`
- `batch_id`
- `queue_reason`
- `priority_score`
- `candidate_signals`
- `shown_to_user`
- `reviewed`

- [ ] **Step 3: Define uncertainty and hot-job heuristics**

Implement lightweight heuristics:
- uncertainty: title strong but jd weak / jd strong but title weak / confidence near threshold
- hot: newly seen jobs with salary + skill heat signals

Keep heuristics in one place so later rule suggestions can refer back to them.

- [ ] **Step 4: Run tests and inspect one generated queue**

Run:
```bash
python3 -m unittest tests.test_review_queue -v
python3 -m unittest tests.test_review_store -v
python3 -m unittest discover -s tests -v
```
Expected:
- all tests PASS
- queue structure stable and readable

- [ ] **Step 5: Commit**

```bash
git add tests/test_review_queue.py tests/test_review_store.py src/review_queue.py src/review_store.py src/storage.py README.md
git commit -m "feat: add daily review queue generation"
```

---

### Task 3: Add interactive terminal review workflow

**Files:**
- Create: `src/run_review.py`
- Modify: `src/review_queue.py`
- Modify: `src/review_store.py`
- Test: `tests/test_run_review.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing tests for interactive review decisions**

Add tests for:
- `y` -> accept
- `n` -> reject
- `u` -> unsure
- queue item marked reviewed after decision
- review JSONL written with `decision`, `reason_tags`, `batch_id`, `job_id`

Run:
```bash
python3 -m unittest tests.test_run_review -v
```
Expected: FAIL because `src.run_review` does not exist.

- [ ] **Step 2: Implement `src/run_review.py` CLI**

CLI behavior:
- load queue for a given day/batch
- default process first 20 unreviewed items
- display title / company / salary / skills / queue reason / requirement summary
- accept `y`, `n`, `u`
- optional lightweight tag prompt may be skippable in MVP

- [ ] **Step 3: Persist review results and update queue state**

After each decision:
- append to `reviews.jsonl`
- mark queue entry as reviewed
- optionally mark `shown_to_user=true`

- [ ] **Step 4: Keep interaction lightweight**

Do not introduce curses/TUI complexity.
Keep plain stdin/stdout prompts so daily use stays simple and testable.

- [ ] **Step 5: Run tests and a manual happy-path smoke check**

Run:
```bash
python3 -m unittest tests.test_run_review -v
python3 -m unittest discover -s tests -v
python3 -m src.run_review --help
```
Expected:
- all tests PASS
- help output clearly documents daily review flow

- [ ] **Step 6: Commit**

```bash
git add tests/test_run_review.py src/run_review.py src/review_queue.py src/review_store.py README.md
git commit -m "feat: add interactive daily review workflow"
```

---

### Task 4: Generate rule suggestions and daily review summary

**Files:**
- Create: `src/suggest.py`
- Create: `src/run_suggest.py`
- Modify: `src/review_store.py`
- Modify: `src/confidence.py`
- Test: `tests/test_suggest.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing tests for rule suggestions and misclassification summaries**

Add tests covering:
- accepted-but-not-high-confidence -> suggestion to add signals / lift weight
- rejected-but-high-confidence -> suggestion to lower noisy signals / add penalty
- grouped misclassification reasons appear in output
- suggestions include both direct rule changes and error pattern summaries

Run:
```bash
python3 -m unittest tests.test_suggest -v
```
Expected: FAIL because `src.suggest` does not exist.

- [ ] **Step 2: Implement suggestion generation**

Create functions such as:
- `build_rule_suggestions(reviews, queue_items, processed_rows) -> dict`
- `summarize_misclassifications(...) -> dict`
- `render_review_summary(...) -> str`

Suggested output should contain:
- candidate rules to add
- candidate rules to downweight
- boundary patterns worth watching
- review distribution summary

- [ ] **Step 3: Implement `src.run_suggest.py` CLI**

CLI should:
- load latest day/batch review data
- write `data/review/<date>/suggestions.json`
- write `reports/daily/<date>/<batch-id>-review-summary.md`
- print concise terminal summary

- [ ] **Step 4: Keep rule changes advisory only**

Do not auto-edit rule files.
The output must clearly separate:
- recommendation
- supporting evidence
- not-yet-applied status

- [ ] **Step 5: Run tests and a local suggest smoke test**

Run:
```bash
python3 -m unittest tests.test_suggest -v
python3 -m unittest discover -s tests -v
python3 -m src.run_suggest --help
```
Expected:
- all tests PASS
- suggestions JSON and Markdown summary are generated

- [ ] **Step 6: Commit**

```bash
git add tests/test_suggest.py src/suggest.py src/run_suggest.py src/review_store.py src/confidence.py README.md
git commit -m "feat: add daily rule suggestions"
```

---

### Task 5: Add aggregate views and daily skill-signal report

**Files:**
- Create: `src/aggregate.py`
- Create: `src/run_aggregate.py`
- Modify: `src/suggest.py`
- Modify: `src/analyzer.py`
- Test: `tests/test_aggregate.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing tests for aggregate outputs**

Add tests for:
- append latest processed rows into `all_jobs.jsonl`
- append high-confidence rows into `high_confidence_jobs.jsonl`
- summarize review distribution into `review_summary.json`
- avoid duplicate accumulation when rerun for same batch

Run:
```bash
python3 -m unittest tests.test_aggregate -v
```
Expected: FAIL because `src.aggregate` does not exist.

- [ ] **Step 2: Implement aggregate update functions**

Create:
- `update_all_jobs_view(...)`
- `update_high_confidence_view(...)`
- `update_review_summary(...)`

Use batch ids to keep updates idempotent.

- [ ] **Step 3: Implement `src.run_aggregate.py` CLI**

CLI should:
- read latest batch outputs
- update aggregate files under `data/aggregate/`
- print concise summary

- [ ] **Step 4: Add daily skill-signal Markdown report**

Extend analysis/suggest flow to write:
- `reports/daily/<date>/<batch-id>-skill-signal.md`

This report should focus on:
- strongest high-confidence skill signals today
- candidate skill combinations today
- signals worth tracking tomorrow

Not on job ranking.

- [ ] **Step 5: Run tests and end-to-end daily flow smoke test**

Run:
```bash
python3 -m unittest tests.test_aggregate -v
python3 -m unittest discover -s tests -v
python3 -m src.run_aggregate --help
```
Expected:
- all tests PASS
- aggregate files update deterministically

- [ ] **Step 6: Commit**

```bash
git add tests/test_aggregate.py src/aggregate.py src/run_aggregate.py src/suggest.py src/analyzer.py README.md
git commit -m "feat: add aggregate views and skill signal report"
```

---

### Task 6: Tighten daily summary output around operations + skill signals

**Files:**
- Modify: `src/run_collect.py`
- Modify: `src/run_analyze.py`
- Modify: `src/run_suggest.py`
- Modify: `README.md`

- [ ] **Step 1: Add two-part summary contract to tests where needed**

Ensure terminal output for daily commands supports:
- run/quality summary
- skill/sample summary

If tests are needed, add focused coverage in existing modules.

- [ ] **Step 2: Standardize terminal summaries**

Collect / analyze / suggest together should make it easy to answer:
- 今天跑得稳不稳？
- 今天新增了哪些值得看的样本？
- 今天哪些技能信号更强？
- 今天规则该关注什么？

- [ ] **Step 3: Update README with daily usage flow**

Document the recommended daily workflow:
```bash
python3 -m src.run_collect ...
python3 -m src.run_analyze ...
python3 -m src.run_review ...
python3 -m src.run_suggest ...
python3 -m src.run_aggregate ...
```

- [ ] **Step 4: Run full daily flow verification**

Run fresh verification commands with representative local inputs:
```bash
make test
python3 -m src.run_analyze --input data/raw/jobs.jsonl
python3 -m src.run_diff --previous data/raw/jobs.jsonl --current data/raw/jobs.jsonl --output /tmp/daily_diff.md
```
Expected:
- tests PASS
- commands succeed
- new review/suggest/aggregate commands show clear help text

- [ ] **Step 5: Commit**

```bash
git add src/run_collect.py src/run_analyze.py src/run_suggest.py README.md
git commit -m "docs: clarify daily workflow summaries"
```

---

## Recommended Execution Order

1. Task 1 — high-confidence target pool
2. Task 2 — daily review queue generation
3. Task 3 — interactive review CLI
4. Task 4 — rule suggestions and misclassification summaries
5. Task 5 — aggregate views and skill-signal report
6. Task 6 — final summary polish and daily workflow docs

## MVP Exit Criteria

The implementation is ready for daily use when all of the following are true:
- daily collect/analyze still work on the current dataset
- analyze emits `high_confidence.jsonl`
- review can present 20 mixed queue items and persist decisions
- suggest emits both rule suggestions and misclassification summaries
- aggregate views update without duplicating the same batch
- terminal + Markdown daily summaries both exist
- the main narrative centers on skill signals, not job ranking

## Deferred Work (do not pull into this phase)

- Web UI (Flask/Django)
- SQLite primary storage
- automatic rule mutation
- multi-site ingestion
- personalized skill-gap matching
- scheduled unattended execution

