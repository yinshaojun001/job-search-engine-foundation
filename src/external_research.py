from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha1
import os
from pathlib import Path
import subprocess
from typing import Iterable

from .bi_analyzer import BIAnalysis


@dataclass(frozen=True)
class ResearchRun:
    query: str
    ok: bool
    stdout: str
    stderr: str


def _normalize_query(text: str) -> str:
    return " ".join(text.strip().split())


def _pick_top(counter_like: dict[str, int] | Iterable[tuple[str, int]], limit: int) -> list[str]:
    items = list(counter_like.items()) if isinstance(counter_like, dict) else list(counter_like)
    items.sort(key=lambda x: x[1], reverse=True)
    return [k for k, _ in items[:limit] if k]


def build_external_queries(bi: BIAnalysis, limit_per_group: int = 2) -> list[str]:
    frameworks = _pick_top(bi.agent_frameworks, limit_per_group)
    rag = _pick_top(bi.rag_stack, limit_per_group)
    industries = _pick_top(bi.industries, limit_per_group)

    queries: list[str] = []
    for fw in frameworks:
        queries.append(_normalize_query(f"AI agent orchestration {fw}"))
    for tool in rag:
        queries.append(_normalize_query(f"AI agent memory {tool}"))
    for ind in industries:
        queries.append(_normalize_query(f"AI agent tool integration {ind}"))

    queries.append("AI agent evaluation observability")
    deduped: list[str] = []
    seen: set[str] = set()
    for q in queries:
        key = q.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(q)
    return deduped[:10]


def _default_last30days_script_candidates() -> list[Path]:
    home = Path.home()
    env_path = os.getenv("LAST30DAYS_SCRIPT")
    return [
        Path(env_path) if env_path else None,
        home / ".agents" / "skills" / "last30days" / "scripts" / "last30days.py",
    ]


def find_last30days_script() -> Path | None:
    for candidate in _default_last30days_script_candidates():
        if candidate is None:
            continue
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def _fingerprint(queries: list[str]) -> str:
    data = "\n".join(queries).encode("utf-8")
    return sha1(data).hexdigest()[:12]


def run_last30days_query(script: Path, query: str, save_dir: Path, timeout_s: int) -> ResearchRun:
    proc = subprocess.run(
        ["python3", str(script), query, "--emit=compact", "--no-native-web", f"--save-dir={save_dir}"],
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    ok = proc.returncode == 0
    return ResearchRun(query=query, ok=ok, stdout=proc.stdout[-20000:], stderr=proc.stderr[-20000:])


def load_or_run_external_research(
    bi: BIAnalysis,
    run_date: str,
    base_dir: Path,
    timeout_s: int = 180,
) -> tuple[list[str], list[ResearchRun], Path | None]:
    queries = build_external_queries(bi)
    fp = _fingerprint(queries)
    output_dir = base_dir / run_date / fp
    output_dir.mkdir(parents=True, exist_ok=True)

    script = find_last30days_script()
    if not script:
        return queries, [], None

    runs: list[ResearchRun] = []
    for q in queries:
        runs.append(run_last30days_query(script, q, output_dir, timeout_s))
    return queries, runs, output_dir
