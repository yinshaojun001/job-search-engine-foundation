from pathlib import Path

from gap.schemas.resume import StructuredResume
from gap.services.llm_client import llm_extract_structured


RESUME_PARSE_SYSTEM_PROMPT = """\
You are a resume parser. Extract structured information from the given resume text.
Return a JSON object with these fields:
{
  "name": "candidate name",
  "title": "current or target job title",
  "total_years_experience": number or null,
  "skills": [{"name": "skill name", "level": "精通|熟练|了解|", "years": number_or_null}],
  "experiences": [{"company": "", "title": "", "duration_months": number_or_null, "start_date": "YYYY-MM", "end_date": "YYYY-MM or 至今", "description": "", "tech_stack": []}],
  "projects": [{"name": "", "role": "", "description": "", "tech_stack": [], "highlights": []}],
  "education": [{"school": "", "degree": "本科|硕士|博士|大专", "major": "", "graduation_year": number_or_null}],
  "summary": "brief self-description or career objective",
  "expected_salary_k": number_or_null,
  "highlights": ["key achievement 1", "key achievement 2"]
}
Parse in the language of the resume. Be thorough with skills extraction - include both \
explicitly listed skills and those mentioned in project/experience descriptions."""


def _extract_text_from_file(file_path: str) -> str:
    ext = Path(file_path).suffix.lower()
    if ext == ".pdf":
        import pdfplumber

        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n\n".join(text_parts)
    elif ext in (".doc", ".docx"):
        import docx

        doc = docx.Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def parse_resume(file_path: str) -> StructuredResume:
    raw_text = _extract_text_from_file(file_path)
    if not raw_text.strip():
        raise ValueError("Could not extract text from resume file")

    raw_text = raw_text[:15000]

    return llm_extract_structured(
        system_prompt=RESUME_PARSE_SYSTEM_PROMPT,
        user_content=raw_text,
        response_model=StructuredResume,
    )
