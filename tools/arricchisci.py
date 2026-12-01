#!/usr/bin/env python3
"""Arricchisce una nota .md con blocchi quiz generati da AI (opzionale).

Richiede "ai_cmd" in tools/config.json. Produce <nota>.ai-draft.md
da revisionare manualmente prima di convertire.

Uso: tools/arricchisci.py appunti.md
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zt import ai  # noqa: E402


def main():
    if len(sys.argv) < 2:
        print("Uso: arricchisci.py <file.md>", file=sys.stderr)
        sys.exit(1)
    md = Path(sys.argv[1]).expanduser().resolve()
    if not md.exists():
        print("File non trovato: %s" % md, file=sys.stderr)
        sys.exit(1)
    res = ai.enrich(md)
    if res["ok"]:
        print("Bozza AI scritta in: %s" % res["draft_path"])
        print("Rivedila, poi sposta i blocchi ```quiz/```quiz-final nella nota")
        print("e lancia: tools/convert.py %s" % md)
    else:
        print("ERRORE: %s" % res["error"], file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
