"""Registrazione automatica dei tutorial in data.php."""
import re
from pathlib import Path

DATA_PHP = Path(__file__).resolve().parent.parent.parent / "data.php"


def php_str(s) -> str:
    s = str(s).replace("\\", "\\\\").replace("'", "\\'")
    return "'%s'" % s


def upsert_tutorial(meta: dict, register: bool = True) -> int | None:
    """Inserisce/aggiorna la entry in data.php. Ritorna l'id o None."""
    if not register:
        return None
    text = DATA_PHP.read_text(encoding="utf-8")
    file_rel = meta["file"]

    # cerca entry esistente con stesso file (id -> file, stesso blocco)
    existing = re.search(
        r"'id'\s*=>\s*(\d+),(?:(?!\n    \[).)*?'file'\s*=>\s*'%s'"
        % re.escape(file_rel),
        text, re.DOTALL)

    tags = ", ".join(php_str(t) for t in (meta.get("tags") or []))
    entry = (
        "    [\n"
        "        'id'       => %s,\n"
        "        'title'    => %s,\n"
        "        'category' => %s,\n"
        "        'level'    => %s,\n"
        "        'class'    => %s,\n"
        "        'desc'     => %s,\n"
        "        'tags'     => [%s],\n"
        "        'pages'    => %s,\n"
        "        'file'     => '%s',\n"
        "    ],\n"
    ) % (
        "__ID__",
        php_str(meta.get("title", "")),
        php_str(meta.get("category", "altro")),
        php_str(meta.get("level", "medium")),
        php_str(meta.get("classe") or "4IB"),
        php_str(meta.get("desc", "")),
        tags,
        php_str(meta.get("pages", "")),
        file_rel,
    )

    if existing:
        tid = int(existing.group(1))
        # confini del blocco entry: '\n    [' ... '\n    ],'
        start = text.rfind("\n    [", 0, existing.start()) + 1
        end_m = re.search(r"\n    \],", text[existing.start():])
        end = existing.start() + end_m.end() if end_m else len(text)
        new_entry = entry.replace("__ID__", str(tid))
        text = text[:start] + new_entry + text[end:]
    else:
        ids = [int(m) for m in re.findall(r"'id'\s*=>\s*(\d+)", text)]
        tid = (max(ids) + 1) if ids else 0
        new_entry = entry.replace("__ID__", str(tid))
        # inserisci prima della chiusura '];' dell'array
        idx = text.rfind("];")
        if idx == -1:
            raise RuntimeError("data.php: chiusura array non trovata")
        text = text[:idx] + new_entry + text[idx:]

    DATA_PHP.write_text(text, encoding="utf-8")
    return tid
