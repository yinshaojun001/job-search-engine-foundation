from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from .browser import CdpProxyBossBrowser, PlaywrightBossBrowser, PlaywrightCdpBrowser
from .collector import BossCollector
from .config import (
    SHANGHAI_CITY_CODE,
    DATA_PROCESSED_DIR,
    DATA_RAW_DIR,
    DEFAULT_BASE_URL,
    DEFAULT_KEYWORDS,
    DEFAULT_MAX_JOBS_PER_KEYWORD,
    DEFAULT_MAX_PAGES,
    DEFAULT_USER_DATA_DIR,
    DEFAULT_WAIT_SECONDS,
    REPORTS_DIR,
)
from .job_filters import is_target_job
from .quality import build_collect_quality
from .run_context import prepare_run_context, write_manifest
from .schemas import CrawlError, extract_job_id
from .storage import append_jsonl, read_jsonl, write_json
from dotenv import load_dotenv

SEEN_IDS_INDEX = DATA_RAW_DIR / "seen_ids.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect BOSS AI Agent jobs for Shanghai.")
    parser.add_argument("--keyword", action="append", dest="keywords", help="keyword to search; repeatable")
    parser.add_argument("--pages", type=int, default=DEFAULT_MAX_PAGES, help="max pages per keyword")
    parser.add_argument(
        "--max-jobs-per-keyword",
        type=int,
        default=DEFAULT_MAX_JOBS_PER_KEYWORD,
        help="max jobs to save for each keyword",
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="BOSS base URL")
    parser.add_argument("--city-code", default=SHANGHAI_CITY_CODE, help="BOSS city code, Shanghai default")
    parser.add_argument(
        "--browser-mode",
        choices=["persistent", "cdp"],
        default="persistent",
        help="persistent=独立 Playwright 浏览器；cdp=复用当前已开启 remote debugging 的 Chrome 固定采集页",
    )
    parser.add_argument("--user-data-dir", default=str(DEFAULT_USER_DATA_DIR), help="persistent browser profile dir")
    parser.add_argument("--cdp-proxy-url", default="http://127.0.0.1:3456", help="local CDP proxy URL for --browser-mode cdp")
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--wait-seconds", type=float, default=DEFAULT_WAIT_SECONDS, help="wait after navigation")
    parser.add_argument("--wait-for-login", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-total-jobs", type=int, default=None, help="stop after saving this many filtered jobs")
    parser.add_argument("--technical-only", action=argparse.BooleanOptionalAction, default=False)
    return parser


def _collect_seen_job_ids(raw_root: Path) -> set[str]:
    """Load seen IDs from index file, rebuilding from JSONL if index is stale."""
    import json as _json

    index_path = SEEN_IDS_INDEX
    jsonl_files = sorted(raw_root.rglob("jobs.jsonl"))
    latest_mtime = max((f.stat().st_mtime for f in jsonl_files), default=0)

    if index_path.exists() and index_path.stat().st_mtime >= latest_mtime:
        with open(index_path) as f:
            return set(_json.load(f))

    job_ids: set[str] = set()
    for path in jsonl_files:
        for item in read_jsonl(path):
            job_url = item.get("job_url")
            if job_url:
                job_ids.add(extract_job_id(job_url))

    index_path.parent.mkdir(parents=True, exist_ok=True)
    with open(index_path, "w") as f:
        _json.dump(sorted(job_ids), f)
    return job_ids


def main() -> int:
    load_dotenv()
    args = build_parser().parse_args()
    keywords = args.keywords or DEFAULT_KEYWORDS
    run_started_at = datetime.now()
    context = prepare_run_context(DATA_RAW_DIR, DATA_PROCESSED_DIR, REPORTS_DIR, now=run_started_at)
    write_manifest(
        context,
        {
            "batch_id": context.batch_id,
            "run_date": context.run_date,
            "started_at": run_started_at.isoformat(timespec="seconds"),
            "keywords": keywords,
            "pages": args.pages,
            "max_jobs_per_keyword": args.max_jobs_per_keyword,
            "max_total_jobs": args.max_total_jobs,
            "base_url": args.base_url,
            "city_code": args.city_code,
            "browser_mode": args.browser_mode,
            "headless": args.headless,
            "wait_seconds": args.wait_seconds,
            "wait_for_login": args.wait_for_login,
            "technical_only": args.technical_only,
        },
    )
    seen = _collect_seen_job_ids(DATA_RAW_DIR)

    import os

    browser_mode = os.getenv("BOSS_BROWSER_MODE", args.browser_mode)

    if browser_mode == "cdp":
        cdp_url = os.getenv("BOSS_CHROME_CDP_URL", "http://127.0.0.1:9222")
        browser = PlaywrightCdpBrowser(
            base_url=args.base_url,
            cdp_url=cdp_url,
            wait_seconds=args.wait_seconds,
        )
    else:
        browser = PlaywrightBossBrowser(
            base_url=args.base_url,
            user_data_dir=DEFAULT_USER_DATA_DIR.__class__(args.user_data_dir),
            headless=args.headless,
            wait_seconds=args.wait_seconds,
        )
    collector = BossCollector(browser, city_code=args.city_code, artifact_dir=context.raw_dir / "artifacts")
    job_filter = is_target_job if args.technical_only else None

    total_records = 0
    total_errors = 0
    saved_rows: list[dict] = []
    error_rows: list[dict] = []
    for item in collector.iter_jobs(
        keywords=keywords,
        max_pages=args.pages,
        max_jobs_per_keyword=args.max_jobs_per_keyword,
        max_total_jobs=args.max_total_jobs,
        seen_job_ids=seen,
        wait_for_login=args.wait_for_login,
        job_filter=job_filter,
    ):
        if isinstance(item, CrawlError):
            payload = item.to_dict()
            append_jsonl(context.errors_path, payload)
            error_rows.append(payload)
            total_errors += 1
            print(f"[error] {item.stage} {item.keyword} {item.job_url or ''} {item.error}")
            continue
        payload = item.to_dict()
        append_jsonl(context.jobs_path, payload)
        saved_rows.append(payload)
        total_records += 1
        print(f"[saved] {item.keyword} | {item.job_title} | {item.company_name}")

    quality_payload = build_collect_quality(saved_rows, error_rows)
    write_json(context.quality_path, quality_payload)

    if saved_rows:
        import json as _json
        for row in saved_rows:
            job_url = row.get("job_url")
            if job_url:
                seen.add(extract_job_id(job_url))
        SEEN_IDS_INDEX.parent.mkdir(parents=True, exist_ok=True)
        with open(SEEN_IDS_INDEX, "w") as f:
            _json.dump(sorted(seen), f)

    coverage = quality_payload["field_coverage"]
    print(
        f"collect finished: batch={context.batch_id} saved={total_records} "
        f"errors={total_errors} desc_coverage={coverage['description_text']:.0%} "
        f"exp_coverage={coverage['experience_text']:.0%} edu_coverage={coverage['education_text']:.0%} "
        f"raw={context.jobs_path} errlog={context.errors_path} quality={context.quality_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
