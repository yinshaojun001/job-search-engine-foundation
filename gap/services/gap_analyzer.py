from collections import Counter

from gap.models.cached_jd import CachedJobDescription
from gap.schemas.resume import StructuredResume
from gap.services.llm_client import llm_generate_text


def analyze_gaps(
    *,
    resume: StructuredResume,
    jds: list[CachedJobDescription],
) -> dict:
    total_jds = len(jds)
    if total_jds == 0:
        return _empty_report()

    skill_gap = _analyze_skills(resume, jds)
    experience_gap = _analyze_experience(resume, jds)
    education_gap = _analyze_education(resume, jds)
    salary_positioning = _analyze_salary(resume, jds)
    market_summary = _build_market_summary(jds)
    overall_match_score = _compute_overall_score(skill_gap, experience_gap, education_gap)
    recommendations = _generate_recommendations(
        skill_gap=skill_gap,
        experience_gap=experience_gap,
    )
    narrative_report = _generate_narrative(
        resume=resume,
        skill_gap=skill_gap,
        experience_gap=experience_gap,
        education_gap=education_gap,
        salary_positioning=salary_positioning,
        market_summary=market_summary,
        recommendations=recommendations,
    )

    return {
        "overall_match_score": overall_match_score,
        "skill_gap": skill_gap,
        "experience_gap": experience_gap,
        "education_gap": education_gap,
        "salary_positioning": salary_positioning,
        "market_summary": market_summary,
        "recommendations": recommendations,
        "narrative_report": narrative_report,
    }


def _analyze_skills(resume: StructuredResume, jds: list[CachedJobDescription]) -> dict:
    total = len(jds)
    market_skills: Counter[str] = Counter()
    for jd in jds:
        for skill in jd.skill_terms or []:
            market_skills[skill.lower()] += 1

    resume_skill_names = {s.name.lower() for s in resume.skills}
    for exp in resume.experiences:
        for tech in exp.tech_stack:
            resume_skill_names.add(tech.lower())
    for proj in resume.projects:
        for tech in proj.tech_stack:
            resume_skill_names.add(tech.lower())

    missing = []
    matched = []
    for skill, count in market_skills.most_common(30):
        demand_pct = count / total * 100
        has_skill = skill in resume_skill_names
        item = {"skill": skill, "market_demand_pct": round(demand_pct, 1), "resume_has": has_skill}
        if has_skill:
            matched.append(item)
        else:
            if demand_pct >= 50:
                item["priority"] = "high"
            elif demand_pct >= 25:
                item["priority"] = "medium"
            else:
                item["priority"] = "low"
            missing.append(item)

    extra = [s for s in resume_skill_names if s not in market_skills]

    return {
        "missing": missing,
        "matched": matched,
        "extra": list(extra)[:20],
        "match_rate": len(matched) / max(len(matched) + len(missing), 1) * 100,
    }


def _analyze_experience(resume: StructuredResume, jds: list[CachedJobDescription]) -> dict:
    resume_years = resume.total_years_experience or 0
    market_mins = [jd.exp_min_years for jd in jds if jd.exp_min_years is not None]
    market_maxs = [jd.exp_max_years for jd in jds if jd.exp_max_years is not None]

    if not market_mins:
        return {"resume_years": resume_years, "market_median_min": None, "assessment": "市场数据不足"}

    median_min = sorted(market_mins)[len(market_mins) // 2]
    median_max = sorted(market_maxs)[len(market_maxs) // 2] if market_maxs else None

    if resume_years >= median_min:
        assessment = "经验达标"
    elif resume_years >= median_min - 1:
        assessment = "经验略低，但在可接受范围"
    else:
        assessment = "经验不足，建议积累更多项目经验"

    return {
        "resume_years": resume_years,
        "market_median_min": median_min,
        "market_median_max": median_max,
        "assessment": assessment,
    }


def _analyze_education(resume: StructuredResume, jds: list[CachedJobDescription]) -> dict:
    EDU_RANK = {"博士": 5, "硕士": 4, "本科": 3, "大专": 2, "高中": 1, "": 0}

    resume_level = ""
    if resume.education:
        resume_level = resume.education[0].degree

    market_levels: Counter[str] = Counter()
    for jd in jds:
        if jd.education_level:
            market_levels[jd.education_level] += 1

    most_common_level = market_levels.most_common(1)[0][0] if market_levels else ""
    resume_rank = EDU_RANK.get(resume_level, 0)
    market_rank = EDU_RANK.get(most_common_level, 0)

    if resume_rank >= market_rank:
        assessment = "学历达标"
    elif resume_rank == market_rank - 1:
        assessment = "学历略低于主流要求，可通过经验弥补"
    else:
        assessment = "学历低于市场主流要求"

    return {
        "resume_level": resume_level,
        "market_most_common": most_common_level,
        "market_distribution": dict(market_levels),
        "assessment": assessment,
    }


def _analyze_salary(resume: StructuredResume, jds: list[CachedJobDescription]) -> dict:
    salaries_min = [jd.salary_min_k for jd in jds if jd.salary_min_k]
    salaries_max = [jd.salary_max_k for jd in jds if jd.salary_max_k]

    if not salaries_min:
        return {"market_data_available": False}

    salaries_min.sort()
    market_min = salaries_min[len(salaries_min) // 2]
    market_max = sorted(salaries_max)[len(salaries_max) // 2] if salaries_max else None
    p25_min = salaries_min[len(salaries_min) // 4]
    p75_min = salaries_min[len(salaries_min) * 3 // 4]

    result = {
        "market_data_available": True,
        "market_median_min_k": market_min,
        "market_median_max_k": market_max,
        "market_p25_k": p25_min,
        "market_p75_k": p75_min,
        "resume_expectation_k": resume.expected_salary_k,
    }

    if resume.expected_salary_k:
        if resume.expected_salary_k < p25_min:
            result["positioning"] = "低于市场水平"
        elif resume.expected_salary_k <= p75_min:
            result["positioning"] = "市场中位水平"
        else:
            result["positioning"] = "高于市场水平"
    else:
        result["positioning"] = "未设定期望薪资"

    return result


def _build_market_summary(jds: list[CachedJobDescription]) -> dict:
    all_skills: Counter[str] = Counter()
    companies = set()
    for jd in jds:
        for s in jd.skill_terms or []:
            all_skills[s] += 1
        companies.add(jd.company_name)

    return {
        "total_jobs_analyzed": len(jds),
        "unique_companies": len(companies),
        "top_skills": [{"skill": s, "count": c} for s, c in all_skills.most_common(15)],
    }


def _compute_overall_score(skill_gap: dict, experience_gap: dict, education_gap: dict) -> dict:
    skill_score = skill_gap.get("match_rate", 0)
    exp_score = 80 if "达标" in experience_gap.get("assessment", "") else 40
    edu_score = 90 if "达标" in education_gap.get("assessment", "") else 50

    overall = round(skill_score * 0.6 + exp_score * 0.25 + edu_score * 0.15, 1)

    if overall >= 75:
        level = "高度匹配"
    elif overall >= 50:
        level = "中等匹配"
    else:
        level = "需要提升"

    return {"score": overall, "level": level}


def _generate_recommendations(*, skill_gap, experience_gap) -> list[dict]:
    recs = []

    high_missing = [s for s in skill_gap.get("missing", []) if s.get("priority") == "high"]
    if high_missing:
        skills_str = ", ".join(s["skill"] for s in high_missing[:5])
        recs.append({
            "priority": "high",
            "category": "技能补充",
            "action": f"优先学习以下高需求技能: {skills_str}",
            "reason": "这些技能在超过50%的目标岗位中被要求",
        })

    if "不足" in experience_gap.get("assessment", ""):
        recs.append({
            "priority": "high",
            "category": "经验积累",
            "action": "通过开源项目或副业积累相关领域实战经验",
            "reason": experience_gap["assessment"],
        })

    med_missing = [s for s in skill_gap.get("missing", []) if s.get("priority") == "medium"]
    if med_missing:
        skills_str = ", ".join(s["skill"] for s in med_missing[:5])
        recs.append({
            "priority": "medium",
            "category": "技能拓展",
            "action": f"建议了解: {skills_str}",
            "reason": "这些技能在25-50%的目标岗位中出现",
        })

    return recs


def _generate_narrative(*, resume, skill_gap, experience_gap, education_gap,
                        salary_positioning, market_summary, recommendations) -> str:
    context = f"""
Resume: {resume.name}, {resume.title}, {resume.total_years_experience} years experience
Skills matched: {len(skill_gap['matched'])}, Skills missing: {len(skill_gap['missing'])}
Top missing skills: {[s['skill'] for s in skill_gap['missing'][:5]]}
Experience assessment: {experience_gap['assessment']}
Education assessment: {education_gap['assessment']}
Market: {market_summary['total_jobs_analyzed']} jobs from {market_summary['unique_companies']} companies
Salary range: {salary_positioning.get('market_median_min_k', '?')}-{salary_positioning.get('market_median_max_k', '?')}K
Recommendations: {[r['action'] for r in recommendations]}
"""

    prompt = f"""Based on the following gap analysis data, write a concise, actionable report in Chinese (Markdown format).
Structure: 总体评估 → 技能差距 → 经验评估 → 薪资定位 → 行动建议

Data:
{context}
"""

    return llm_generate_text(
        system_prompt="你是一位资深职业顾问。根据简历与市场数据的对比分析，撰写简洁、可执行的差距分析报告。使用 Markdown 格式。",
        user_content=prompt,
    )


def _empty_report() -> dict:
    return {
        "overall_match_score": {"score": 0, "level": "数据不足"},
        "skill_gap": {"missing": [], "matched": [], "extra": [], "match_rate": 0},
        "experience_gap": {"resume_years": 0, "market_median_min": None, "assessment": "无市场数据"},
        "education_gap": {"resume_level": "", "market_most_common": "", "assessment": "无市场数据"},
        "salary_positioning": {"market_data_available": False},
        "market_summary": {"total_jobs_analyzed": 0, "unique_companies": 0, "top_skills": []},
        "recommendations": [],
        "narrative_report": "未能获取足够的市场数据进行分析。",
    }
