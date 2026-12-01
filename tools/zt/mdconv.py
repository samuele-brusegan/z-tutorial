"""Conversione markdown -> pagina tutorial HTML stile Z-Tutorial."""
import html
import json
import re
import shutil
import unicodedata
from pathlib import Path

import mistune
import yaml
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.util import ClassNotFound

from . import widgets

PUBLIC = Path(__file__).resolve().parent.parent.parent / "public"
ASSETS_IMG = PUBLIC / "assets" / "img"

SPECIAL_FENCES = ("quiz-final", "quiz", "playground", "mermaid", "math", "callout")


# ---------------------------------------------------------------- util

def slugify(text: str, fallback: str = "tutorial") -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or fallback


def _unescape_fence_body(body: str) -> str:
    return body


# ---------------------------------------------------------------- preprocess md

def _extract_special_fences(md: str):
    """Sostituisce i fence speciali con placeholder @@ZTBLK_n@@."""
    blocks = []

    def repl(m):
        info = m.group(1).strip()
        first = info.split()[0].lower() if info.split() else ""
        if first in SPECIAL_FENCES or any(first.startswith(s) for s in ("playground",)):
            idx = len(blocks)
            blocks.append((info, m.group(2)))
            return "@@ZTBLK_%d@@\n" % idx
        return m.group(0)

    # fence: ```info\n body \n```  (``` da sola a fine riga)
    pattern = re.compile(r"^```([^\n`]*)\n(.*?)^```[ \t]*$",
                         re.MULTILINE | re.DOTALL)
    md = pattern.sub(repl, md)
    return md, blocks


def _convert_callouts(md: str) -> str:
    """> [!tipo] Titolo\\n> testo  ->  fence callout."""
    lines = md.split("\n")
    out = []
    i = 0
    while i < len(lines):
        m = re.match(r"^>\s*\[!(\w[\w-]*)\]\s*(.*)$", lines[i])
        if m:
            ctype, title = m.group(1), m.group(2).strip()
            body = []
            i += 1
            while i < len(lines) and (lines[i].startswith(">") or lines[i].strip() == ""):
                if lines[i].startswith(">"):
                    body.append(re.sub(r"^>\s?", "", lines[i]))
                else:
                    body.append("")
                i += 1
            info = ctype + ((" " + title) if title else "")
            out.append("```callout %s\n%s\n```" % (info, "\n".join(body)))
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def _convert_embeds_and_wikilinks(md: str, note_dir: Path, notes_dirs, slug: str):
    """![[img.png]] -> ![](/assets/img/slug/file) con copia; [[pagina|alias]] -> alias."""
    img_dir = ASSETS_IMG / slug

    def embed_repl(m):
        raw = m.group(1)
        parts = [p.strip() for p in raw.split("|")]
        target = parts[0]
        alt = parts[1] if len(parts) > 1 else Path(target).stem
        t = Path(target)
        candidates = [note_dir / t] + [Path(d) / t for d in notes_dirs]
        src = next((c for c in candidates if c.exists() and c.is_file()), None)
        if src is None:
            return "*[%s: file non trovato]*" % html.escape(target)
        img_dir.mkdir(parents=True, exist_ok=True)
        dest = img_dir / src.name
        if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
            shutil.copy2(src, dest)
        return "![%s](/assets/img/%s/%s)" % (
            alt.replace("]", ""), slug, html.escape(dest.name, quote=True))

    md = re.sub(r"!\[\[([^\]]+)\]\]", embed_repl, md)

    wiki = []

    def wiki_repl(m):
        target, alias = m.group(1), m.group(2)
        label = alias or target.split("/")[-1]
        idx = len(wiki)
        wiki.append(label)
        return "@@ZTWIKI_%d@@" % idx

    md = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", wiki_repl, md)
    return md, wiki


# ---------------------------------------------------------------- markdown renderer

class ZTRenderer(mistune.HTMLRenderer):
    def __init__(self, slug):
        super().__init__()
        self.slug = slug
        self.fmt = HtmlFormatter(nowrap=True)

    def block_code(self, code, info=None):
        info = (info or "").strip()
        lang = info.split()[0] if info else ""
        try:
            lexer = get_lexer_by_name(lang) if lang else TextLexer()
        except ClassNotFound:
            lexer = TextLexer()
        highlighted = highlight(code.rstrip("\n"), lexer, self.fmt)
        label = html.escape(lang or "code")
        return (
            '<div class="code-block"><div class="code-header">'
            '<div class="dots"><span></span><span></span><span></span></div>%s</div>'
            '<pre class="codehilite">%s</pre></div>' % (label, highlighted)
        )

    def image(self, text, url, title=None):
        cls = ' class="gen-img"'
        title_attr = ' title="%s"' % html.escape(title) if title else ""
        return '<img src="%s" alt="%s"%s%s>' % (
            html.escape(url, quote=True), html.escape(text or ""), cls, title_attr)


def _md_render(text: str, slug: str) -> str:
    r = ZTRenderer(slug)
    md = mistune.create_markdown(renderer=r, plugins=[
        "table", "task_lists", "url",
        "strikethrough", "mark", "insert", "superscript", "subscript"])
    return md(text)


# ---------------------------------------------------------------- split pagine

def _split_pages(md: str):
    """Divide su '^## ' fuori da fence. Ritorna (preamble, [(heading, body)])."""
    lines = md.split("\n")
    pages = []
    preamble = []
    cur_heading = None
    cur_body = []
    in_fence = False

    def flush():
        nonlocal cur_heading, cur_body
        if cur_heading is not None:
            pages.append((cur_heading, "\n".join(cur_body)))
        cur_heading, cur_body = None, []

    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        m = re.match(r"^##\s+(.+?)\s*#*\s*$", line) if not in_fence else None
        if m:
            flush()
            cur_heading = m.group(1).strip()
            continue
        if cur_heading is None:
            preamble.append(line)
        else:
            cur_body.append(line)
    flush()
    return "\n".join(preamble), pages


# ---------------------------------------------------------------- assets

def _copy_images(html_out: str, note_dir: Path, notes_dirs, slug: str):
    """Risolve i path relativi delle immagini e li copia in assets/img/<slug>/."""
    img_dir = ASSETS_IMG / slug
    changed = False

    def repl(m):
        nonlocal changed
        src = html.unescape(m.group(1))
        if re.match(r"^(https?:|data:|/|#|mailto:)", src):
            return m.group(0)
        t = Path(src)
        candidates = [note_dir / t]
        for d in notes_dirs:
            candidates.append(Path(d) / t)
        found = next((c for c in candidates if c.exists() and c.is_file()), None)
        if found is None:
            return m.group(0)
        img_dir.mkdir(parents=True, exist_ok=True)
        dest = img_dir / found.name
        if not dest.exists() or dest.stat().st_mtime < found.stat().st_mtime:
            shutil.copy2(found, dest)
        changed = True
        return 'src="/assets/img/%s/%s"' % (slug, html.escape(dest.name, quote=True))

    return re.sub(r'src="([^"]+)"', repl, html_out)


# ---------------------------------------------------------------- html page

def _hero_html(meta: dict) -> str:
    title = meta.get("title") or "Tutorial"
    desc = meta.get("desc") or ""
    highlight_word = meta.get("highlight") or ""
    h1 = html.escape(title)
    if highlight_word:
        idx = h1.lower().find(html.escape(highlight_word).lower())
        if idx >= 0:
            end = idx + len(html.escape(highlight_word))
            h1 = (h1[:idx] + '<span class="highlight">' + h1[idx:end]
                  + '</span>' + h1[end:])
    sub = ('<p class="hero-sub">%s</p>' % desc) if desc else ""
    badge = html.escape(str(meta.get("classe") or "4IB"))
    return (
        '<header class="hero" id="hero">'
        '<div class="hero-badge">ITIS ZUCCANTE &mdash; %s</div>'
        '<h1>%s</h1>%s</header>' % (badge, h1, sub)
    )


def build_page(md_path: Path, notes_dirs) -> tuple[str, dict]:
    """Ritorna (html, meta). meta include slug, title, category, level, desc, tags."""
    raw = md_path.read_text(encoding="utf-8")

    # frontmatter YAML
    meta = {}
    body = raw
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", raw, re.DOTALL)
    if fm:
        try:
            meta = yaml.safe_load(fm.group(1)) or {}
        except Exception:
            meta = {}
        body = raw[fm.end():]

    slug = slugify(str(meta.get("slug") or md_path.stem))
    meta.setdefault("title", md_path.stem.replace("-", " ").replace("_", " ").title())
    meta.setdefault("category", "altro")
    meta.setdefault("level", "medium")
    meta.setdefault("desc", "")
    meta.setdefault("tags", [])
    classe = str(meta.get("classe") or meta.get("class") or "4IB").strip().upper()
    meta["classe"] = "5IB" if classe.startswith("5") else "4IB"
    meta["slug"] = slug
    meta["file"] = "tutorials/%s.html" % slug

    note_dir = md_path.parent

    # 1) embed ![[...]] e wikilink (prima dei fence, per non toccare codice)
    body, wiki_labels = _convert_embeds_and_wikilinks(body, note_dir, notes_dirs, slug)

    # 2. callout blockquote -> fence callout
    body = _convert_callouts(body)

    # 3. fence speciali -> placeholder
    body, special = _extract_special_fences(body)

    # 4 dividi in pagine su '## '
    preamble, pages = _split_pages(body)

    # 5. render mistune per ogni chunk e sostituisci widget
    uid_base = slug
    used_mermaid = used_math = used_py = False

    def render_chunk(text: str) -> str:
        nonlocal used_mermaid, used_math, used_py
        html_out = _md_render(text, slug)

        def widget_html(idx: int) -> str:
            nonlocal used_mermaid, used_math, used_py
            info, code = special[idx]
            first = info.split()[0].lower() if info.split() else ""
            if first == "quiz-final":
                return widgets.render_quiz_final(code, "%s-fq" % uid_base)
            if first == "quiz":
                return widgets.render_quiz(code, "%s-q" % uid_base)
            if first.startswith("playground"):
                lang, _ = widgets._parse_pg_info(info)
                if lang == "python":
                    used_py = True
                return widgets.render_playground(info, code, "%s-pg%d" % (uid_base, idx))
            if first == "mermaid":
                used_mermaid = True
                return widgets.render_mermaid(code, "%s-m%d" % (uid_base, idx))
            if first == "math":
                used_math = True
                return widgets.render_math(code, "%s-k%d" % (uid_base, idx))
            if first == "callout":
                cinfo = info.split(None, 1)
                cbody_info = cinfo[1] if len(cinfo) > 1 else ""
                return widgets.render_callout(cbody_info, code, "%s-c%d" % (uid_base, idx))
            return html.escape(code)

        # widget su riga propria: <p> wrappato va rimosso
        html_out = re.sub(r"<p>@@ZTBLK_(\d+)@@</p>",
                          lambda m: widget_html(int(m.group(1))), html_out)
        html_out = re.sub(r"@@ZTBLK_(\d+)@@",
                          lambda m: widget_html(int(m.group(1))), html_out)
        # wikilink
        for i, label in enumerate(wiki_labels):
            html_out = html_out.replace("@@ZTWIKI_%d@@" % i,
                                        '<span class="wikilink">%s</span>' % html.escape(label))
        return html_out

    # raccoglie (anchor, label, html) per ogni sezione/pagina
    sections = []

    # preamble -> sezione intro (se non vuota)
    preamble_clean = preamble.strip()
    if preamble_clean:
        preamble_clean = re.sub(r"^#\s+.+$", "", preamble_clean, flags=re.MULTILINE).strip()
    if preamble_clean:
        sections.append((
            "intro", "Intro",
            '<div class="section-number">__N__</div><h2>Introduzione</h2>%s'
            % render_chunk(preamble_clean)))

    for heading, chunk in pages:
        anchor = slugify(heading, "sezione")
        # garantisce unicita' degli anchor
        base, n = anchor, 2
        existing = {a for a, _, _ in sections}
        while anchor in existing:
            anchor = "%s-%d" % (base, n)
            n += 1
        sections.append((
            anchor, heading,
            '<div class="section-number">__N__</div><h2>%s</h2>%s'
            % (html.escape(heading), render_chunk(chunk))))

    total_pages = len(sections)
    sections_html = []
    nav_links = []
    for i, (anchor, label, inner) in enumerate(sections, 1):
        sections_html.append(
            '<section class="section page%s" id="page-%s" data-index="%d">%s</section>'
            % (" hidden" if i > 1 else "", anchor, i,
               inner.replace("__N__", str(i))))
        nav_links.append(
            '<a class="nav-link%s" data-page="%s">%s</a>'
            % (" active" if i == 1 else "", anchor, html.escape(label)[:24]))

    # CDN condizionali
    cdn = []
    if used_mermaid:
        cdn.append('<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>')
    if used_math:
        cdn.append('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">')
        cdn.append('<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>')
    cdn_html = "\n    ".join(cdn)

    pages_label = meta.get("pages") or ("%d pagine" % max(total_pages, 1))
    logo = html.escape(str(meta.get("icon") or "</>"))

    doc = """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>%s</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Mono:wght@400;700&family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/assets/css/styles.css">
    <link rel="stylesheet" href="/assets/css/gen.css">
    %s
</head>
<body>
    <nav class="nav">
        <div class="nav-inner">
            <a href="/" class="nav-logo">%s</a>
            <a href="/" class="nav-logo" style="margin-left:-0.5rem;opacity:.4;font-size:.8rem;">&larr; Tutti</a>
            <div class="nav-links">
                %s
            </div>
        </div>
    </nav>

    <div class="container">
        %s
        %s

        <div class="pagination" id="pagination">
            <button class="page-btn" id="btn-prev"><span class="arrow">&#9664;</span> Precedente</button>
            <div class="page-center">
                <label>Argomento:</label>
                <div class="page-dots" id="page-dots"></div>
                <input type="number" id="page-input" min="1" max="%d" value="1" aria-label="Numero pagina">
            </div>
            <button class="page-btn" id="btn-next">Successivo <span class="arrow">&#9654;</span></button>
        </div>

        <footer class="footer">
            <p>Tutorial per l'<strong>ITIS Zuccante</strong> di Mestre &mdash; %s &middot; 2026</p>
            <p style="margin-top:.5rem;">Generato da Z-Tutorial tools</p>
        </footer>
    </div>

    <script src="/assets/js/gen.js"></script>
</body>
</html>
""" % (
        html.escape(str(meta["title"])) + " — ITIS Zuccante",
        cdn_html,
        logo,
        "\n                ".join(nav_links),
        _hero_html(meta),
        "\n        ".join(sections_html),
        max(total_pages, 1),
        html.escape(str(meta.get("classe") or "4IB")),
    )

    doc = _copy_images(doc, note_dir, notes_dirs, slug)
    meta["pages"] = pages_label
    return doc, meta
