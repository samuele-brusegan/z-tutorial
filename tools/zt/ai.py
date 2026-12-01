"""Arricchimento opzionale delle note tramite AI (provider esterni).

Nessuna chiamata AI avviene durante la conversione normale: l'AI e'
solo un passo semi-automatico opzionale che produce una bozza
(`*.ai-draft.md`) da revisionare prima di convertire.

Provider supportati (preset in PROVIDERS, scegli via config
"ai_provider" nella UI del gestionale o in tools/config.json):

- claude  : `claude -p`            (prompt via stdin)
- codex   : `codex exec`           (prompt via stdin)
- devin   : `devin -p --prompt-file {prompt_file}`
- ollama  : `ollama run <modello> {prompt}`
- custom  : comando libero in "ai_cmd" (placeholder {prompt} o
            {prompt_file}; se nessun placeholder, prompt via stdin)

La risposta attesa e' un blocco markdown con fence ```quiz / ```quiz-final.
"""
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

from .config import load_config

PROVIDERS = {
    "claude": {
        "label": "Claude Code",
        "template": "claude -p",
        "hint": "richiede claude CLI autenticata",
    },
    "codex": {
        "label": "OpenAI Codex",
        "template": "codex exec",
        "hint": "richiede codex CLI autenticata",
    },
    "devin": {
        "label": "Devin (Cognition)",
        "template": "devin -p --prompt-file {prompt_file}",
        "hint": "richiede devin CLI autenticata",
    },
    "ollama": {
        "label": "Ollama (locale)",
        "template": "ollama run llama3.1 {prompt}",
        "hint": "per cambiare modello usa il provider custom",
    },
    "custom": {
        "label": "Comando personalizzato",
        "template": "",
        "hint": "usa ai_cmd: placeholder {prompt} / {prompt_file} o stdin",
    },
}

PROMPT_TEMPLATE = """\
Sei un assistente didattico per studenti 4IB e 5IB di un ITIS (informatica).
Data questa nota Markdown, genera UN blocco quiz finale per un tutorial
web interattivo. Rispondi SOLO con il blocco markdown, nient'altro.

Formato richiesto (JSON array, 5-8 domande, 3-4 opzioni ciascuna,
"correct" = indice 0-based della risposta giusta):

```quiz-final
[
  {{"q": "domanda?", "options": ["a", "b", "c"], "correct": 1, "why": "breve spiegazione"}}
]
```

Se l'argomento si presta, puoi anche aggiungere 1-2 mini quiz inline
con blocchi ```quiz (stesso formato JSON ma oggetto singolo) da
inserire dopo le sezioni piu' importanti. Mantieni il linguaggio
delle domande coerente con la nota (italiano).

--- NOTA ---
{body}
"""


def resolve_cmd(cfg: dict) -> tuple[str, str]:
    """Ritorna (cmd, descrizione provider).

    ai_provider seleziona il preset; "custom" usa ai_cmd.
    Senza ai_provider: ai_cmd se valorizzato, altrimenti disabilitato.
    """
    provider = cfg.get("ai_provider") or ""
    if not provider:
        provider = "custom" if (cfg.get("ai_cmd") or "").strip() else ""
    if provider == "custom":
        return (cfg.get("ai_cmd") or "").strip(), "custom"
    tpl = PROVIDERS.get(provider, {}).get("template", "")
    return tpl, provider


def ai_available() -> bool:
    cfg = load_config()
    cmd, _ = resolve_cmd(cfg)
    return bool(cmd)


def _build_command(template: str, prompt: str, tmp_path: str) -> tuple[str, str | None]:
    """Sostituisce placeholder. Ritorna (cmd, stdin_o_None)."""
    if "{prompt_file}" in template:
        template = template.replace("{prompt_file}", tmp_path)
    if "{prompt}" in template:
        template = template.replace("{prompt}", shlex.quote(prompt))
        return template, None
    return template, prompt  # prompt via stdin


def enrich(md_path, max_chars: int = 12000) -> dict:
    """Chiede all'AI una bozza di quiz. Ritorna {ok, draft_path, output, error}."""
    cfg = load_config()
    template, provider = resolve_cmd(cfg)
    if not template:
        return {"ok": False,
                "error": "AI non configurata: scegli un provider o imposta ai_cmd"}

    md_path = Path(md_path).expanduser().resolve()
    raw = md_path.read_text(encoding="utf-8")
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", raw, flags=re.DOTALL)
    body = body[:max_chars]
    prompt = PROMPT_TEMPLATE.format(body=body)

    # prompt su file temporaneo per {prompt_file}
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".md", prefix="zt-ai-", delete=False, encoding="utf-8")
    tmp.write(prompt)
    tmp.close()

    try:
        cmd, stdin_data = _build_command(template, prompt, tmp.name)
        proc = subprocess.run(
            cmd, shell=True, input=stdin_data, capture_output=True,
            text=True, timeout=int(cfg.get("ai_timeout", 300)),
            cwd=str(md_path.parent),
        )
    except subprocess.TimeoutExpired:
        return {"ok": False,
                "error": "AI timeout dopo %ss" % cfg.get("ai_timeout", 300)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}
    finally:
        try:
            Path(tmp.name).unlink(missing_ok=True)
        except OSError:
            pass

    out = (proc.stdout or "").strip()
    if proc.returncode != 0 or not out:
        err = (proc.stderr or "").strip()[:500]
        return {"ok": False,
                "error": "AI cmd fallita (%d) [%s]: %s"
                        % (proc.returncode, provider, err or out[:200])}

    draft = md_path.with_suffix(".ai-draft.md")
    draft.write_text(
        "<!-- Bozza generata da AI (%s) — revisiona e sposta i blocchi quiz "
        "dentro la nota principale, poi riconverti. -->\n\n" % provider
        + out + "\n",
        encoding="utf-8")
    return {"ok": True, "draft_path": str(draft), "output": out,
            "provider": provider}
