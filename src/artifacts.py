from __future__ import annotations

from datetime import datetime
import re
from pathlib import Path

from .storage import write_json


def artifact_basename(*, keyword: str, job_id: str, stage: str, now: datetime | None = None) -> str:
    current = now or datetime.now()
    cleaned_keyword = re.sub(r"[^A-Za-z0-9_-]+", "-", keyword).strip("-") or "unknown"
    cleaned_job_id = re.sub(r"[^A-Za-z0-9_-]+", "-", job_id).strip("-") or "unknown"
    return f"{current.strftime('%Y%m%d-%H%M%S')}-{stage}-{cleaned_keyword}-{cleaned_job_id}"


def write_text_artifact(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json_artifact(path: Path, payload: dict) -> None:
    write_json(path, payload)
