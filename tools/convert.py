#!/usr/bin/env python3
"""Converti un file .md in una pagina tutorial HTML.

Uso:
    tools/convert.py appunti.md [--slug mio-tutorial] [--no-register] [--preview]

La conversione e' deterministica (nessuna AI). Registra automaticamente
il tutorial in data.php e aggiorna lo stato per il gestionale.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zt import convert, state  # noqa: E402
from zt.config import REPO_ROOT  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="md -> tutorial HTML (Z-Tutorial)")
    ap.add_argument("md", help="file markdown da convertire")
    ap.add_argument("--slug", help="slug forzato (default: frontmatter o filename)")
    ap.add_argument("--no-register", action="store_true",
                    help="non registrare in data.php")
    ap.add_argument("--preview", action="store_true",
                    help="stampa path e URL di anteprima")
    args = ap.parse_args()

    md_path = Path(args.md).expanduser().resolve()
    if not md_path.exists():
        print("File non trovato: %s" % md_path, file=sys.stderr)
        sys.exit(1)

    if args.slug:
        # forza slug via frontmatter temporaneo? meglio: passare a build_page.
        # convert_file usa frontmatter/filename: per --slug scriviamo un
        # override nel frontmatter se manca.
        txt = md_path.read_text(encoding="utf-8")
        if not txt.startswith("---"):
            md_path = md_path  # niente da fare
        # approccio semplice: convert_file gestisce gia' slug da frontmatter;
        # --slug sovrascrive inserendo/aggiornando la chiave slug nel frontmatter
        import re
        txt = md_path.read_text(encoding="utf-8")
        if re.match(r"^---\s*\n", txt):
            txt = re.sub(r"(?m)^slug:.*$", "slug: %s" % args.slug,
                         txt, count=1)
            if "slug:" not in txt.split("---", 2)[1]:
                txt = txt.replace("---\n", "---\nslug: %s\n" % args.slug, 1)
        else:
            txt = "---\nslug: %s\n---\n\n" % args.slug + txt
        tmp = md_path.with_suffix(".zt-tmp.md")
        tmp.write_text(txt, encoding="utf-8")
        res = convert.convert_file(tmp, register=not args.no_register)
        tmp.unlink(missing_ok=True)
        # system state keyed su file originale
        state.update(md_path, **{k: v for k, v in res.items() if k != "md"})
    else:
        res = convert.convert_file(md_path, register=not args.no_register)

    if res["ok"]:
        print("OK  %s -> public/%s" % (res["title"], res["file"]))
        print("    id=%s  pages=%s" % (res.get("id"), res.get("pages")))
        if args.preview:
            print("    file://%s" % (REPO_ROOT / "public" / res["file"]))
    else:
        print("ERRORE: %s" % res.get("error"), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
