"""Paths and configuration loading."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("EB_ROOT", Path(__file__).resolve().parent.parent)).resolve()
CONFIG_DIR = ROOT / "brain" / "config"
DEPARTMENTS_DIR = ROOT / "brain" / "departments"
KNOWLEDGE_FILE = ROOT / "brain" / "knowledge" / "kb.jsonl"
PROJECTS_DIR = ROOT / "projects"
LOG_DIR = ROOT / "logs"
AUDIT_FILE = LOG_DIR / "audit.jsonl"


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def routing_config() -> dict:
    return load_json(CONFIG_DIR / "routing.json")


def agents_config() -> dict:
    return load_json(CONFIG_DIR / "agents.json")


def quality_config() -> dict:
    return load_json(CONFIG_DIR / "quality.json")


def ensure_dirs() -> None:
    for path in (PROJECTS_DIR, LOG_DIR, KNOWLEDGE_FILE.parent):
        path.mkdir(parents=True, exist_ok=True)
