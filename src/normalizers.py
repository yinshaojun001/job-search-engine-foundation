from __future__ import annotations

import re


SALARY_PATTERN = re.compile(r"(?P<low>\d{1,3})\s*[-~—]\s*(?P<high>\d{1,3})\s*K(?:[·.](?P<months>\d{1,2})薪)?", re.I)
EXPERIENCE_RANGE_PATTERN = re.compile(r"(?P<low>\d+)\s*-\s*(?P<high>\d+)\s*年")
EXPERIENCE_MIN_PATTERN = re.compile(r"(?P<low>\d+)\s*年(?:及)?以上")
EXPERIENCE_SINGLE_PATTERN = re.compile(r"(?P<years>\d+)\s*年")
COMPANY_SIZE_PATTERN = re.compile(r"\d+\s*-\s*\d+\s*人|\d+\s*人以上")
COMPANY_STAGE_PATTERNS = [
    r"未融资",
    r"天使轮",
    r"A轮",
    r"B轮",
    r"C轮",
    r"D轮",
    r"已上市",
    r"不需要融资",
]
EDUCATION_LEVELS = ["博士", "硕士", "本科", "大专", "高中", "中专/中技", "初中及以下", "学历不限"]


def parse_salary_text(text: str) -> dict[str, int | None]:
    match = SALARY_PATTERN.search(text or "")
    if not match:
        return {"salary_min_k": None, "salary_max_k": None, "salary_months": None}
    return {
        "salary_min_k": int(match.group("low")),
        "salary_max_k": int(match.group("high")),
        "salary_months": int(match.group("months")) if match.group("months") else None,
    }


def parse_experience_text(text: str) -> dict[str, int | None]:
    haystack = text or ""
    if "经验不限" in haystack or "应届" in haystack:
        return {"exp_min_years": None, "exp_max_years": None}

    if match := EXPERIENCE_RANGE_PATTERN.search(haystack):
        return {"exp_min_years": int(match.group("low")), "exp_max_years": int(match.group("high"))}

    if match := EXPERIENCE_MIN_PATTERN.search(haystack):
        return {"exp_min_years": int(match.group("low")), "exp_max_years": None}

    if match := EXPERIENCE_SINGLE_PATTERN.search(haystack):
        years = int(match.group("years"))
        return {"exp_min_years": years, "exp_max_years": years}

    return {"exp_min_years": None, "exp_max_years": None}


def parse_education_text(text: str) -> dict[str, str]:
    haystack = text or ""
    for level in EDUCATION_LEVELS:
        if level in haystack:
            return {"education_level": level}
    return {"education_level": ""}


def normalize_company_text(text: str) -> dict[str, str]:
    haystack = text or ""
    stage = ""
    for pattern in COMPANY_STAGE_PATTERNS:
        match = re.search(pattern, haystack)
        if match:
            stage = match.group(0)
            break

    size_match = COMPANY_SIZE_PATTERN.search(haystack)
    return {
        "company_stage": stage,
        "company_size": size_match.group(0).replace(" ", "") if size_match else "",
    }
