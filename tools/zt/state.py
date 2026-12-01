"""Stato delle conversioni (.zt-state.json) per il gestionale."""
import json
import time
from pathlib import Path

from .config import STATE_PATH


def load() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False),
                          encoding="utf-8")


def update(md_path: Path, **fields) -> dict:
    state = load()
    key = str(md_path)
    entry = state.get(key, {})
    entry.update(fields)
    entry["checked_at"] = time.time()
    state[key] = entry
    save(state)
    return entry


def get(md_path: Path) -> dict:
    return load().get(str(md_path), {})
