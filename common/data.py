"""Loaders for the workshop data."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = ROOT / ".cache"


def load_corpus() -> list[dict]:
    """Return [{"id": "09-payments-design", "text": "..."}] for every corpus document."""
    return [{"id": p.stem, "text": p.read_text()} for p in sorted((DATA / "corpus").glob("*.md"))]


def load_questions() -> list[dict]:
    return yaml.safe_load((DATA / "questions.yaml").read_text())["questions"]


def load_company() -> dict:
    return json.loads((DATA / "company.json").read_text())


def cache_path(name: str) -> Path:
    CACHE.mkdir(exist_ok=True)
    return CACHE / name
