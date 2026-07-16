import sys
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from gap.config import settings
from gap.models.cached_jd import CachedJobDescription

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.browser import PlaywrightCdpBrowser
from src.collector import BossCollector
from src.parser import parse_raw_job
from src.schemas import CrawlError


def get_matching_jds(
    *,
    keywords: list[str],
    city: str,
    city_code: str,
    db: Session,
) -> list[CachedJobDescription]:
    now = datetime.utcnow()
    all_jds: list[CachedJobDescription] = []

    for keyword in keywords:
        cached = (
            db.query(CachedJobDescription)
            .filter(
                CachedJobDescription.keyword == keyword,
                CachedJobDescription.city == city,
                CachedJobDescription.expires_at > now,
            )
            .all()
        )

        if len(cached) >= 5:
            all_jds.extend(cached)
            continue

        fresh_jds = _crawl_keyword(keyword=keyword, city=city, city_code=city_code, db=db)
        all_jds.extend(fresh_jds)

    return all_jds


def _crawl_keyword(
    *,
    keyword: str,
    city: str,
    city_code: str,
    db: Session,
) -> list[CachedJobDescription]:
    browser = PlaywrightCdpBrowser(
        cdp_url=settings.boss_chrome_cdp_url,
        base_url=settings.boss_base_url,
        wait_seconds=settings.boss_wait_seconds,
    )
    collector = BossCollector(browser, city_name=city, city_code=city_code)

    existing_ids = set(
        row[0]
        for row in db.query(CachedJobDescription.job_id)
        .filter(CachedJobDescription.keyword == keyword, CachedJobDescription.city == city)
        .all()
    )

    results: list[CachedJobDescription] = []
    now = datetime.utcnow()
    expires_at = now + timedelta(hours=settings.crawl_cache_hours)

    for item in collector.iter_jobs(
        keywords=[keyword],
        max_pages=settings.crawl_max_pages,
        max_jobs_per_keyword=settings.crawl_max_jobs_per_keyword,
        seen_job_ids=existing_ids,
        wait_for_login=False,
    ):
        if isinstance(item, CrawlError):
            continue

        parsed = parse_raw_job(item)

        cached_jd = CachedJobDescription(
            job_id=item.job_id,
            keyword=keyword,
            city=city,
            job_title=item.job_title,
            company_name=item.company_name,
            salary_text=item.salary_text,
            experience_text=item.experience_text,
            education_text=item.education_text,
            description_text=item.description_text,
            company_text=item.company_text,
            job_url=item.job_url,
            job_tags=item.job_tags,
            requirement_text=parsed.requirement_text,
            bonus_text=parsed.bonus_text,
            skill_terms=parsed.skill_terms,
            matched_keywords=parsed.matched_keywords,
            salary_min_k=parsed.salary_min_k,
            salary_max_k=parsed.salary_max_k,
            exp_min_years=parsed.exp_min_years,
            exp_max_years=parsed.exp_max_years,
            education_level=parsed.education_level,
            crawled_at=now,
            expires_at=expires_at,
        )

        existing = (
            db.query(CachedJobDescription)
            .filter(CachedJobDescription.job_id == item.job_id)
            .first()
        )
        if existing:
            for col in [
                "job_title", "salary_text", "description_text", "skill_terms",
                "requirement_text", "bonus_text", "crawled_at", "expires_at",
            ]:
                setattr(existing, col, getattr(cached_jd, col))
            results.append(existing)
        else:
            db.add(cached_jd)
            results.append(cached_jd)

    db.commit()
    return results
