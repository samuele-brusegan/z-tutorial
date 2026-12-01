"""Orchestrazione conversione: md -> html -> data.php -> stato."""
from pathlib import Path

from . import dataphp, mdconv, state
from .config import REPO_ROOT, load_config

TUTORIALS_DIR = REPO_ROOT / "public" / "tutorials"


def convert_file(md_path, register: bool = True, notes_dirs=None) -> dict:
    """Converte un file .md in public/tutorials/<slug>.html.
    Ritorna dict con slug, title, file, id, pages, error."""
    md_path = Path(md_path).expanduser().resolve()
    cfg = load_config()
    if notes_dirs is None:
        notes_dirs = [Path(d).expanduser() for d in cfg.get("notes_dirs", [])]

    result = {"md": str(md_path), "ok": False}
    try:
        html_doc, meta = mdconv.build_page(md_path, notes_dirs)
        out = TUTORIALS_DIR / (meta["slug"] + ".html")
        TUTORIALS_DIR.mkdir(parents=True, exist_ok=True)
        out.write_text(html_doc, encoding="utf-8")

        tid = dataphp.upsert_tutorial(meta, register=register)
        result.update({
            "ok": True,
            "slug": meta["slug"],
            "title": meta.get("title"),
            "file": meta["file"],
            "id": tid,
            "pages": meta.get("pages"),
        })
        state.update(md_path, ok=True, error=None, slug=meta["slug"],
                     file=meta["file"], title=meta.get("title"))
    except Exception as e:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(e).__name__, e)
        state.update(md_path, ok=False, error=result["error"])
    return result
