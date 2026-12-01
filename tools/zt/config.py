"""Config loader per la pipeline Z-Tutorial."""
import json
import os
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TOOLS_DIR.parent
CONFIG_PATH = TOOLS_DIR / "config.json"
STATE_PATH = TOOLS_DIR / ".zt-state.json"
VENV_PY = TOOLS_DIR / ".venv" / "bin" / "python"

DEFAULT_CONFIG = {
    # Directory (o glob) dove cercare gli appunti .md
    "notes_dirs": ["notes"],
    # URL base del sito per i link di anteprima nel gestionale
    "site_url": "http://z-tutorial",
    # Comando AI opzionale per arricchire le note (es. "ollama run llama3.1", "claude -p")
    # Il prompt va su stdin, la risposta su stdout. Vuoto = AI disabilitata.
    "ai_cmd": "",
    # Timeout in secondi per la chiamata AI
    "ai_timeout": 180,
    # Porta del gestionale
    "gestionale_port": 8787,
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(
        json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def expand(p: str) -> Path:
    path = Path(os.path.expanduser(os.path.expandvars(p)))
    if not path.is_absolute():
        path = TOOLS_DIR / path
    return path
