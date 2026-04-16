from __future__ import annotations

from pathlib import Path

from .storage import append_jsonl, read_jsonl, write_jsonl


def write_daily_queue(path: Path, items: list[dict]) -> None:
    write_jsonl(path, items)


def read_daily_queue(path: Path) -> list[dict]:
    return read_jsonl(path)


def append_review(path: Path, payload: dict) -> None:
    append_jsonl(path, payload)


def read_reviews(path: Path) -> list[dict]:
    return read_jsonl(path)
