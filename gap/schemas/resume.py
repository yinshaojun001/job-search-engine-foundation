from pydantic import BaseModel, Field


class ResumeSkill(BaseModel):
    name: str
    level: str = ""
    years: float | None = None


class ResumeExperience(BaseModel):
    company: str
    title: str
    duration_months: int | None = None
    start_date: str = ""
    end_date: str = ""
    description: str = ""
    tech_stack: list[str] = Field(default_factory=list)


class ResumeProject(BaseModel):
    name: str
    role: str = ""
    description: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class ResumeEducation(BaseModel):
    school: str
    degree: str
    major: str = ""
    graduation_year: int | None = None


class StructuredResume(BaseModel):
    name: str = ""
    title: str = ""
    total_years_experience: float | None = None
    skills: list[ResumeSkill] = Field(default_factory=list)
    experiences: list[ResumeExperience] = Field(default_factory=list)
    projects: list[ResumeProject] = Field(default_factory=list)
    education: list[ResumeEducation] = Field(default_factory=list)
    summary: str = ""
    expected_salary_k: int | None = None
    highlights: list[str] = Field(default_factory=list)
