---
name: boss-city-report
description: 从 BOSS 直聘采集指定城市 AI Agent 岗位数据并生成 BI 报告。当用户想要"爬取/采集 BOSS 直聘某城市的 AI 岗位"、"生成某城市 AI 招聘报表/BI 报告"、"做武汉/上海/北京 AI 岗位分析"时，立刻使用此 skill。即使用户只说"帮我跑一下武汉的"，也应触发。
---

# BOSS 直聘城市 AI 岗位报告

这个项目的采集使用 **Chrome CDP 模式**（连接用户自己的真实 Chrome），是反复试错后找到的唯一稳定方案。不要尝试切换回 persistent 模式。

## 城市代码

| 城市 | city_code |
|------|-----------|
| 上海 | 101020100 |
| 北京 | 101010100 |
| 武汉 | 101200100 |
| 深圳 | 101280600 |
| 广州 | 101280100 |
| 杭州 | 101210100 |
| 成都 | 101270100 |

如需其他城市，可在 BOSS 直聘搜索页 URL 中找到 `city=` 参数。

---

## 完整流程

### 第一步：启动 Chrome（CDP 调试模式）

提示用户在终端执行：

```bash
/Applications/Google Chrome.app/Contents/MacOS/Google Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir=/tmp/chrome-boss-debug
```

**关键点**：
- `--user-data-dir=/tmp/chrome-boss-debug` 必须是独立目录，不能省略。如果用系统 Chrome 默认目录，Chrome 会把请求转给已运行的实例，导致 9222 端口根本不会开启。
- 不能使用 `--headless`，BOSS 直聘对无头浏览器有额外限制。

验证 CDP 是否可用：

```bash
curl -s http://127.0.0.1:9222/json/version | python3 -c "import sys,json; d=json.load(sys.stdin); print('OK:', d.get('Browser','?'))"
```

如果输出 `OK: Chrome/xxx`，才可以继续下一步。

### 第二步：登录 BOSS 直聘

Chrome 启动后，在浏览器里打开 https://www.zhipin.com 并登录。登录成功后进入下一步。

### 第三步：启动采集

```bash
cd /Users/a58/personal/bossJD
BOSS_BROWSER_MODE=cdp \
BOSS_CHROME_CDP_URL=http://127.0.0.1:9222 \
.venv/bin/python -m src.run_collect \
  --max-total-jobs 300 \
  --no-wait-for-login \
  --city-code <CITY_CODE>
```

把 `<CITY_CODE>` 替换为目标城市代码（见上表）。

采集日志示例：
```
[saved] AI Agent | AI产品经理 | 某某科技
已采集: 50 条
已采集: 100 条
...
```

**监控采集进度**（另开终端）：

```bash
watch -n 10 "wc -l /Users/a58/personal/bossJD/data/raw/$(date +%Y-%m-%d)/batch-*/jobs.jsonl 2>/dev/null | tail -1"
```

### 第四步：处理验证码（可能多次出现）

BOSS 直聘对某些敏感关键词（如"LLM"、"Coze"）会弹出验证码，日志里出现：

```
XXX 检测到验证码页面 (signal: 验证)
```

处理方式：
1. 切换到 Chrome 窗口
2. 手动完成验证码
3. 完成后采集会自动恢复，无需任何操作

### 第五步：生成 BI 报告

采集完成后，找到 batch 目录名（日志末尾会显示）：

```
collect finished: batch=batch-20260726-232455 saved=300 ...
```

然后运行分析（用 `--input` 指定单批数据，避免混入历史数据）：

```bash
BATCH=batch-20260726-232455   # 替换为实际 batch 名
.venv/bin/python -m src.run_analyze \
  --input data/raw/$(date +%Y-%m-%d)/${BATCH}/jobs.jsonl
```

注意：分析过程会调用外部研究脚本（最多 10 个查询 × 180 秒 = 30 分钟），进程会先输出 Markdown 报告，再生成 HTML。这是正常现象，不是卡死。

### 第六步：打开报告

```bash
open /Users/a58/personal/bossJD/reports/bi_dashboard.html \
     /Users/a58/personal/bossJD/reports/ai_market_report.html \
     /Users/a58/personal/bossJD/reports/ai_product_map.html
```

生成的报告文件：
- `bi_dashboard.html` — 核心 BI 仪表板
- `ai_market_report.html` — 市场报告
- `ai_product_map.html` — 产品图谱
- `ai_market_insight.html` — 市场洞察
- `ai_job_career_map.html` — 岗位职业地图
- `aiagent_*_learning_report.md` — 学习报告 (Markdown)
- `aiagent_*_learning_roadmap.md` — 学习路线图 (Markdown)

---

## 常见问题排查

### "正在现有的浏览器会话中打开"
`.boss_profile` 被另一个 Chrome 进程锁定，或者 Chrome 把请求转给了已运行的实例。
解决：确保使用 `--user-data-dir=/tmp/chrome-boss-debug`（独立目录），不要用项目目录下的 `.boss_profile`。

### CDP 端口 9222 不可访问
Chrome 已有实例在运行，新实例的启动请求被传递给旧实例（旧实例没有开启 9222）。
解决：先关闭所有 Chrome 窗口，再执行启动命令；或者用 `--user-data-dir=/tmp/chrome-boss-debug-2` 等新目录。

### 采集一直停在某个数字不动
检查 Chrome 是否有验证码页面等待处理：
```bash
curl -s http://127.0.0.1:9222/json 2>/dev/null | python3 -c "
import sys, json
for t in json.load(sys.stdin):
    print(t.get('type','?'), '|', t.get('title','?')[:60], '|', t.get('url','?')[:80])
"
```
如果看到"安全验证"或 `_security_check` 页面，手动在 Chrome 中完成验证即可。

### 数据内容异常（如 job_title = "北京[切换]"）
说明会话未登录，BOSS 直聘把详情页重定向到首页了。需要重新登录后再采集。

### 分析超时卡住 30 分钟
外部研究脚本 `last30days.py` 在超时（每个查询最多 180 秒），这是正常行为，等待即可。如果想跳过外部研究，可设置环境变量：
```bash
BOSS_SKIP_EXTERNAL_RESEARCH=1 .venv/bin/python -m src.run_analyze ...
```
（如果代码支持的话；否则等待是最稳妥的方式）

---

## 项目目录说明

```
/Users/a58/personal/bossJD/
├── src/                    # 采集和分析代码
│   ├── browser.py          # CDP 模式浏览器控制
│   ├── collector.py        # 岗位采集逻辑
│   ├── run_collect.py      # 采集入口
│   └── run_analyze.py      # 分析入口
├── data/
│   └── raw/YYYY-MM-DD/batch-xxx/
│       ├── jobs.jsonl      # 原始采集数据
│       ├── errors.jsonl    # 采集错误日志
│       └── quality.json    # 数据质量报告
└── reports/                # 生成的报告文件
```
