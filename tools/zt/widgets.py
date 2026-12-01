"""Rendering dei blocchi interattivi generati dalla pipeline md→HTML.

Convenzioni nei file markdown (fence con info string):

    ```quiz
    {"q": "Domanda?", "options": ["a", "b", "c"], "correct": "b", "why": "..."}
    ```
    Formato compatto alternativo (una domanda per blocco "Q:"):
    ```quiz
    Q: Domanda?
    - opzione A
    - opzione B *
    - opzione C
    ```

    ```quiz-final
    [{"q": "...", "options": [...], "correct": "a"}, ...]
    ```
    Quiz finale con pulsante "Correggi" e punteggio.

    ```playground-js | Titolo opzionale
    <codice JS eseguibile nel browser>
    ```
    ```playground-python | Titolo
    <codice Python eseguito via Pyodide>

    ```mermaid
    graph TD; A-->B;
    ```

    ```math
    \\int_0^1 x^2 dx
    ```

    > [!tip] / [!note] / [!warning] / [!danger] / [!java] ...
    -> box colorata (callout)
"""
import html
import json
import re

LETTERS = "abcdef"


# ---------------------------------------------------------------- quiz

def _parse_quiz_json(body: str):
    """Ritorna list[dict] o None se non è JSON."""
    body = body.strip()
    if not body:
        return None
    try:
        data = json.loads(body)
    except Exception:
        return None
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return None
    out = []
    for item in data:
        if not isinstance(item, dict):
            continue
        q = item.get("q") or item.get("question") or item.get("domanda")
        opts = item.get("options") or item.get("opzioni") or []
        if not q or not opts:
            continue
        out.append({
            "q": str(q),
            "options": [str(o) for o in opts],
            "correct": item.get("correct", item.get("risposta", 0)),
            "why": item.get("why") or item.get("spiegazione") or "",
        })
    return out or None


def _parse_quiz_lines(body: str):
    """Formato::
        Q: domanda
        - opzione
        - opzione *
    """
    questions = []
    cur = None
    for raw in body.splitlines():
        line = raw.rstrip()
        m = re.match(r"^\s*Q[:：]\s*(.+)$", line)
        if m:
            if cur:
                questions.append(cur)
            cur = {"q": m.group(1).strip(), "options": [], "correct": None, "why": ""}
            continue
        if cur is None:
            continue
        m = re.match(r"^\s*[-*•]\s+(.+?)\s*\*?\s*$", line)
        if m:
            text = m.group(1).strip()
            correct = line.rstrip().endswith("*")
            cur["options"].append(text)
            if correct:
                cur["correct"] = len(cur["options"]) - 1
        elif line.strip().startswith("!") and cur["options"]:
            cur["why"] = line.strip().lstrip("!").strip()
    if cur:
        questions.append(cur)
    for q in questions:
        if q["correct"] is None and q["options"]:
            q["correct"] = 0
    return [q for q in questions if q["options"]] or None


def _norm_correct(correct, n_opts):
    if isinstance(correct, int):
        return correct if 0 <= correct < n_opts else 0
    s = str(correct).strip().lower()
    if s in LETTERS:
        idx = LETTERS.index(s[0])
        return idx if idx < n_opts else 0
    try:
        idx = int(s)
        return idx if 0 <= idx < n_opts else 0
    except ValueError:
        return 0


def _esc_inline(text: str) -> str:
    """Escapes HTML ma lascia passare `code` e **bold** semplici."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return text


def render_mini_quiz(q: dict, uid: str) -> str:
    correct_idx = _norm_correct(q["correct"], len(q["options"]))
    correct_letter = LETTERS[correct_idx]
    parts = ['<div class="mini-quiz" data-quiz-id="%s">' % uid]
    if q.get("why"):
        parts.append('<h3 style="margin-top:2rem;">Quiz veloce</h3>')
    parts.append('<div class="quiz-question" data-correct="%s">' % correct_letter)
    parts.append('<span class="q-text">%s</span>' % _esc_inline(q["q"]))
    parts.append('<div class="quiz-options-row">')
    for i, opt in enumerate(q["options"]):
        letter = LETTERS[i]
        parts.append(
            '<label class="quiz-option-mini" data-value="%s">'
            '<input type="radio" name="%s-%d" value="%s"> %s</label>'
            % (letter, uid, i, letter, _esc_inline(opt))
        )
    parts.append("</div></div>")
    if q.get("why"):
        parts.append(
            '<div class="mini-quiz-feedback" style="display:none">%s</div>'
            % _esc_inline(q["why"])
        )
    else:
        parts.append('<div class="mini-quiz-feedback"></div>')
    parts.append("</div>")
    return "".join(parts)


def render_quiz(body: str, uid: str) -> str:
    questions = _parse_quiz_json(body) or _parse_quiz_lines(body)
    if not questions:
        return ('<div class="callout callout-warning"><p>Blocco <code>quiz</code> '
                'non valido: atteso JSON o formato <code>Q:</code>/<code>-</code>.</p></div>')
    return "\n".join(render_mini_quiz(q, "%s-%d" % (uid, i))
                     for i, q in enumerate(questions))


def render_quiz_final(body: str, uid: str) -> str:
    data = _parse_quiz_json(body)
    if not data:
        return ('<div class="callout callout-warning"><p>Blocco <code>quiz-final</code> '
                'non valido: atteso un array JSON di domande.</p></div>')
    parts = ['<div class="quiz-section">']
    for i, q in enumerate(data, 1):
        correct_idx = _norm_correct(q["correct"], len(q["options"]))
        correct_letter = LETTERS[correct_idx]
        parts.append(
            '<div class="quiz-question" data-correct="%s">'
            '<span class="q-number">%d</span><span class="q-text">%s</span>'
            '<div class="quiz-options">' % (correct_letter, i, _esc_inline(q["q"]))
        )
        for j, opt in enumerate(q["options"]):
            letter = LETTERS[j]
            parts.append(
                '<label class="quiz-option"><input type="radio" name="%s-q%d" value="%s"> %s</label>'
                % (uid, i, letter, _esc_inline(opt))
            )
        parts.append("</div></div>")
    parts.append('<div style="text-align:center;"><button id="btn-submit-quiz" class="gen-btn">Correggi il quiz</button></div>')
    parts.append(
        '<div class="quiz-score" id="quiz-score">'
        '<div class="score-value" id="score-val"></div>'
        '<div class="score-label" id="score-label"></div></div>'
    )
    parts.append("</div>")
    return "".join(parts)


# ---------------------------------------------------------------- playground

def _parse_pg_info(info: str):
    """'playground-js | Titolo' -> (lang, title)."""
    info = info.strip()
    title = ""
    if "|" in info:
        info, title = [p.strip() for p in info.split("|", 1)]
    m = re.match(r"playground[- ]?(\w+)?$", info)
    lang = (m.group(1) if m and m.group(1) else "js").lower()
    if lang in ("js", "javascript"):
        lang = "js"
    elif lang in ("py", "python"):
        lang = "python"
    else:
        lang = "js"
    return lang, title or ("Playground %s" % lang.upper())


def render_playground(info: str, body: str, uid: str) -> str:
    lang, title = _parse_pg_info(info)
    body = body.replace("</", "<\\/")  # evita chiudere script/tag nel textarea
    return (
        '<div class="playground" data-lang="%s">'
        '<div class="code-header"><div class="dots"><span></span><span></span><span></span></div>'
        '%s</div>'
        '<textarea class="pg-src" spellcheck="false">%s</textarea>'
        '<div class="pg-bar">'
        '<button class="demo-btn pg-run" type="button">&#9654; Esegui</button>'
        '<button class="demo-btn pg-clear" type="button">Pulisci</button>'
        '<span class="pg-status"></span></div>'
        '<pre class="pg-output" hidden></pre>'
        '<iframe class="pg-frame" sandbox="allow-scripts" hidden></iframe>'
        '</div>' % (lang, html.escape(title), html.escape(body))
    )


# ---------------------------------------------------------------- diagrammi / math

def render_mermaid(body: str, uid: str) -> str:
    return '<div class="mermaid">%s</div>' % html.escape(body.strip())


def render_math(body: str, uid: str) -> str:
    expr = body.strip()
    if expr.startswith("$$") and expr.endswith("$$"):
        expr = expr[2:-2].strip()
    return '<div class="math-block">$$%s$$</div>' % html.escape(expr)


# ---------------------------------------------------------------- callout

CALLOUT_TYPES = {
    "tip", "note", "info", "warning", "danger", "important",
    "java", "python", "js", "esempio", "esempio-di-codice",
}


def render_callout(info: str, body: str, uid: str) -> str:
    # info: 'tip' oppure 'tip Titolo opzionale' — il body arriva già senza '> '
    parts = info.split(None, 1)
    ctype = parts[0].lower() if parts else "note"
    label = parts[1].strip() if len(parts) > 1 else ""
    if ctype not in CALLOUT_TYPES:
        ctype = "note"
    label_map = {
        "tip": "Suggerimento", "note": "Nota", "info": "Info",
        "warning": "Attenzione", "danger": "Pericolo", "important": "Importante",
        "java": "Java", "python": "Python", "js": "JavaScript",
        "esempio": "Esempio", "esempio-di-codice": "Esempio",
    }
    lbl = html.escape(label or label_map.get(ctype, ctype.capitalize()))
    # il body e' markdown gia' renderizzato? No: lo passiamo grezzo e
    # lo renderizziamo qui in modo minimale per paragrafi/code
    inner = _render_callout_body(body)
    return (
        '<div class="callout callout-%s"><span class="callout-label">%s</span>%s</div>'
        % (ctype, lbl, inner)
    )


def _render_callout_body(body: str) -> str:
    out = []
    para = []

    def flush():
        if para:
            out.append("<p>%s</p>" % " ".join(para))
            para.clear()

    for line in body.splitlines():
        s = line.strip()
        if s.startswith("```"):
            flush()
            continue
        if not s:
            flush()
            continue
        if s.startswith("- "):
            flush()
            out.append("<ul><li>%s</li></ul>" % _esc_inline(s[2:]))
            continue
        para.append(_esc_inline(s))
    flush()
    return "\n".join(out)
