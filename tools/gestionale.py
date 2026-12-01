#!/usr/bin/env python3
"""Gestionale Z-Tutorial — UI web locale per la pipeline md -> HTML.

Avvio:  tools/.venv/bin/python tools/gestionale.py
Default: http://127.0.0.1:8787

Funzioni:
- lista appunti .md trovati in notes_dirs (config.json)
- stato conversione (aggiornato / errore / non convertito)
- conversione manuale o automatica (watch sugli mtime)
- bozza quiz via AI opzionale (richiede ai_cmd)
- modifica notes_dirs / site_url / ai_cmd
"""
import json
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zt import ai, convert, gitinfo, state  # noqa: E402
from zt.config import REPO_ROOT, load_config, save_config, expand  # noqa: E402

PUBLIC = REPO_ROOT / "public"
WATCH_INTERVAL = 15

_watch = {"on": False, "thread": None, "seen": {}}


# ---------------------------------------------------------------- scansione

def _iter_md_files():
    cfg = load_config()
    seen = set()
    for d in cfg.get("notes_dirs", []):
        root = expand(d)
        if root.is_file() and root.suffix == ".md":
            yield root
            continue
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.md")):
            if any(part.startswith(".") for part in p.parts):
                continue
            if p.name.endswith(".ai-draft.md"):
                continue
            if p in seen:
                continue
            seen.add(p)
            yield p


def _frontmatter_title(md_path: Path):
    try:
        head = md_path.read_text(encoding="utf-8", errors="replace")[:4096]
    except OSError:
        return None
    m = re.search(r"(?m)^title:\s*[\"']?(.+?)[\"']?\s*$", head)
    return m.group(1).strip() if m else None


_repo_cache = {}


def _repo_for(md_path: Path):
    """Repo git che contiene la nota (cache per directory).
    Esclude il repo di z-tutorial stesso: il gestionale non deve
    fare commit/push del proprio codice."""
    d = str(md_path.parent)
    if d not in _repo_cache:
        repo = gitinfo.repo_root(md_path.parent)
        _repo_cache[d] = None if repo == REPO_ROOT else repo
    return _repo_cache[d]


def _status_for(md_path: Path) -> dict:
    st = state.get(md_path)
    git_st = git_url = None
    repo = _repo_for(md_path)
    if repo:
        git_st, git_url = gitinfo.file_status(repo, md_path)
    html_file = None
    slug = st.get("slug")
    if slug:
        cand = PUBLIC / "tutorials" / (slug + ".html")
        if cand.exists():
            html_file = cand
    elif st.get("file"):
        cand = PUBLIC / st["file"]
        if cand.exists():
            html_file = cand

    md_mtime = md_path.stat().st_mtime
    html_mtime = html_file.stat().st_mtime if html_file else 0
    if st.get("ok") and html_file and html_mtime >= md_mtime:
        status = "aggiornato"
    elif st.get("error") and not html_file:
        status = "errore"
    elif html_file:
        status = "da rigenerare"
    else:
        status = "non convertito"
    return {
        "path": str(md_path),
        "name": md_path.name,
        "dir": str(md_path.parent),
        "slug": slug,
        "status": status,
        "error": st.get("error"),
        "title": st.get("title") or _frontmatter_title(md_path),
        "file": st.get("file"),
        "url": ("%s/%s" % (load_config().get("site_url", "http://z-tutorial"),
                           st["file"])) if st.get("file") else None,
        "preview": ("file://%s" % html_file) if html_file else None,
        "mtime": md_mtime,
        "git": git_st,
        "gitea": git_url,
    }


def list_notes() -> list:
    return [_status_for(p) for p in _iter_md_files()]


def list_repos() -> list:
    """Repo git che contengono le notes_dirs configurate."""
    repos = {}
    for p in _iter_md_files():
        repo = _repo_for(p)
        if repo:
            repos[str(repo)] = repo
    out = []
    for r in sorted(repos.values(), key=lambda x: x.name):
        info = gitinfo.repo_info(r)
        info["web"] = None
        host_repo = gitinfo._parse_remote(info["remote"])
        if host_repo[0]:
            info["web"] = "https://%s/%s" % host_repo
        out.append(info)
    return out


# ---------------------------------------------------------------- watcher

def _watch_loop():
    while _watch["on"]:
        try:
            for p in _iter_md_files():
                mt = p.stat().st_mtime
                prev = _watch["seen"].get(str(p))
                _watch["seen"][str(p)] = mt
                if prev is None:
                    continue
                if mt > prev:
                    res = convert.convert_file(p)
                    print("[watch] %s -> %s" % (p.name, "OK" if res["ok"] else res.get("error")))
        except Exception as e:  # noqa: BLE001
            print("[watch] errore: %s" % e)
        time.sleep(WATCH_INTERVAL)


def set_watch(on: bool):
    _watch["on"] = on
    if on and (_watch["thread"] is None or not _watch["thread"].is_alive()):
        # popola 'seen' per non convertire tutto all'avvio
        for p in _iter_md_files():
            try:
                _watch["seen"][str(p)] = p.stat().st_mtime
            except OSError:
                pass
        _watch["thread"] = threading.Thread(target=_watch_loop, daemon=True)
        _watch["thread"].start()


# ---------------------------------------------------------------- HTTP

PAGE = r"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gestionale — Z-Tutorial</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Mono:wght@400;700&family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400&display=swap" rel="stylesheet">
<style>
:root{
  --yel:#f7df1e;--yel-glow:#f7df1e33;--bg:#0d1117;--card:#161b22;--border:#30363d;
  --text:#e6edf3;--muted:#8b949e;--green:#3fb950;--red:#f85149;--blue:#58a6ff;--purple:#bc8cff;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'DM Sans',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh;
  background-image:radial-gradient(ellipse 80% 50% at 50% -20%,#f7df1e0a,transparent),
                   radial-gradient(ellipse 60% 40% at 80% 60%,#bc8cff08,transparent)}
code,.mono{font-family:'JetBrains Mono',monospace}

/* NAV */
.nav{position:sticky;top:0;z-index:50;background:#0d1117dd;backdrop-filter:blur(14px);
  border-bottom:1px solid var(--border);padding:.7rem 0}
.nav-in{max-width:1100px;margin:0 auto;padding:0 1.5rem;display:flex;align-items:center;gap:1rem}
.logo{font-family:'Space Mono',monospace;font-weight:700;font-size:1.05rem;color:var(--yel);text-decoration:none}
.badge{font-family:'JetBrains Mono',monospace;font-size:.62rem;color:var(--bg);background:var(--yel);
  padding:.15rem .55rem;border-radius:999px;font-weight:700;letter-spacing:.05em}
.nav-right{margin-left:auto;display:flex;gap:.5rem;align-items:center}

/* LAYOUT */
.wrap{max-width:1100px;margin:0 auto;padding:1.8rem 1.5rem 4rem}
.hero h1{font-family:'Space Mono',monospace;font-size:clamp(1.4rem,3.5vw,2rem);font-weight:700}
.hero h1 .hl{color:var(--yel)}
.hero p{color:var(--muted);margin-top:.4rem;font-size:.95rem}

/* STATS */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.8rem;margin:1.4rem 0}
.stat{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:.9rem 1.1rem;
  cursor:pointer;transition:border-color .15s,transform .15s;text-align:left;color:inherit;font:inherit}
.stat:hover{border-color:var(--yel);transform:translateY(-2px)}
.stat.on{border-color:var(--yel);box-shadow:0 0 0 1px var(--yel-glow)}
.stat .n{font-family:'Space Mono',monospace;font-size:1.7rem;font-weight:700}
.stat .l{font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:.07em}
.stat.s-ok .n{color:var(--green)} .stat.s-out .n{color:var(--yel)}
.stat.s-err .n{color:var(--red)} .stat.s-new .n{color:var(--muted)}

/* TOOLBAR */
.toolbar{display:flex;gap:.6rem;align-items:center;margin-bottom:1rem;flex-wrap:wrap}
.search{flex:1;min-width:200px;background:var(--card);border:1px solid var(--border);border-radius:10px;
  color:var(--text);padding:.55rem .9rem;font-size:.88rem;outline:none;font-family:inherit}
.search:focus{border-color:var(--yel)}
.btn{font-family:'JetBrains Mono',monospace;font-size:.74rem;font-weight:600;padding:.5rem .95rem;
  border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--text);
  cursor:pointer;transition:all .15s;text-decoration:none;display:inline-flex;align-items:center;gap:.4rem}
.btn:hover{border-color:var(--yel);color:var(--yel)}
.btn.pri{background:var(--yel);color:#0d1117;border-color:var(--yel)}
.btn.pri:hover{filter:brightness(1.08);color:#0d1117}
.btn.ghost{background:transparent}
.btn:disabled{opacity:.45;cursor:default}
.watch-pill{display:inline-flex;align-items:center;gap:.45rem;font-family:'JetBrains Mono',monospace;
  font-size:.72rem;padding:.45rem .85rem;border-radius:999px;border:1px solid var(--border);
  background:var(--card);color:var(--muted);cursor:pointer;transition:all .15s}
.watch-pill.on{color:var(--yel);border-color:var(--yel)}
.watch-pill .dot{width:8px;height:8px;border-radius:50%;background:var(--border)}
.watch-pill.on .dot{background:var(--yel);animation:blink 1.2s infinite}
@keyframes blink{50%{opacity:.3}}

/* TABLE */
.panel{background:var(--card);border:1px solid var(--border);border-radius:14px;overflow:hidden}
table{width:100%;border-collapse:collapse}
th{text-align:left;font-family:'JetBrains Mono',monospace;font-size:.64rem;color:var(--muted);
  text-transform:uppercase;letter-spacing:.09em;padding:.7rem 1rem;border-bottom:1px solid var(--border)}
td{padding:.8rem 1rem;border-bottom:1px solid #21262d;vertical-align:middle;font-size:.86rem}
tbody tr{transition:background .12s}
tbody tr:hover{background:#ffffff07}
tbody tr:last-child td{border-bottom:none}
.t-title{font-weight:600}
.t-title small{display:block;color:var(--muted);font-weight:400;font-size:.74rem;margin-top:.15rem;
  font-family:'JetBrains Mono',monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:340px}
.st{font-family:'JetBrains Mono',monospace;font-size:.66rem;font-weight:700;padding:.22rem .6rem;
  border-radius:999px;border:1px solid;white-space:nowrap}
.st-aggiornato{color:var(--green);border-color:#3fb95044;background:#3fb95010}
.st-errore{color:var(--red);border-color:#f8514944;background:#f8514910}
.st-da-rigenerare{color:var(--yel);border-color:#f7df1e44;background:#f7df1e10}
.st-non-convertito{color:var(--muted);border-color:var(--border);background:#ffffff08}
.err{color:var(--red);font-size:.72rem;font-family:'JetBrains Mono',monospace;margin-top:.25rem;max-width:340px}
.actions{display:flex;gap:.4rem;flex-wrap:wrap}
.empty{text-align:center;color:var(--muted);padding:3rem 1rem;font-size:.9rem}

/* REPO / GITEA */
.repos{display:flex;gap:.7rem;flex-wrap:wrap;margin-bottom:1.1rem}
.repo{background:var(--card);border:1px solid var(--border);border-radius:12px;
  padding:.7rem 1rem;display:flex;align-items:center;gap:.8rem;flex-wrap:wrap}
.repo .rname{font-family:'Space Mono',monospace;font-weight:700;font-size:.85rem}
.repo .rname a{color:var(--text);text-decoration:none}
.repo .rname a:hover{color:var(--yel)}
.repo .rmeta{font-family:'JetBrains Mono',monospace;font-size:.66rem;color:var(--muted)}
.repo .rmeta b{color:var(--text);font-weight:600}
.dirty-n{color:var(--yel);font-weight:700}
.git-b{font-family:'JetBrains Mono',monospace;font-size:.62rem;padding:.14rem .5rem;
  border-radius:999px;border:1px solid;white-space:nowrap}
.git-modificato{color:var(--yel);border-color:#f7df1e44;background:#f7df1e10}
.git-nuovo{color:var(--blue);border-color:#58a6ff44;background:#58a6ff10}
.git-pulito{color:var(--muted);border-color:var(--border);background:#ffffff08}

/* CONFIG */
details.cfg{background:var(--card);border:1px solid var(--border);border-radius:14px;margin-bottom:1.2rem;overflow:hidden}
details.cfg summary{cursor:pointer;padding:.85rem 1.1rem;font-family:'Space Mono',monospace;
  font-size:.85rem;font-weight:700;list-style:none;display:flex;align-items:center;gap:.5rem}
details.cfg summary::before{content:'⚙';color:var(--yel)}
details.cfg .cfg-body{padding:0 1.1rem 1.1rem;border-top:1px solid var(--border)}
.cfg-grid{display:grid;grid-template-columns:1fr 1fr;gap:.9rem;margin-top:.9rem}
.cfg-grid label{font-size:.7rem;color:var(--muted);display:block;margin-bottom:.25rem;
  font-family:'JetBrains Mono',monospace;text-transform:uppercase;letter-spacing:.06em}
.cfg-grid input,.cfg-grid textarea{width:100%;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;color:var(--text);padding:.5rem .7rem;font-family:'JetBrains Mono',monospace;
  font-size:.78rem;outline:none}
.cfg-grid input:focus,.cfg-grid textarea:focus{border-color:var(--yel)}

/* TOAST */
#toasts{position:fixed;bottom:1.2rem;right:1.2rem;display:flex;flex-direction:column;gap:.5rem;z-index:99}
.toast{background:var(--card);border:1px solid var(--yel);border-radius:10px;padding:.65rem 1rem;
  font-size:.8rem;max-width:380px;box-shadow:0 8px 30px #00000066;animation:tin .2s ease}
.toast.err{border-color:var(--red)}
@keyframes tin{from{opacity:0;transform:translateY(8px)}}

.spin{display:inline-block;width:12px;height:12px;border:2px solid var(--border);
  border-top-color:var(--yel);border-radius:50%;animation:sp .7s linear infinite}
@keyframes sp{to{transform:rotate(360deg)}}
@media(max-width:700px){.cfg-grid{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<nav class="nav"><div class="nav-in">
  <a class="logo" href="/">&lt;/&gt; Gestionale</a>
  <span class="badge">ITIS ZUCCANTE — 4IB · 5IB</span>
  <div class="nav-right">
    <button class="watch-pill" id="watchBtn" onclick="toggleWatch()"><span class="dot"></span><span id="watchTxt">Watch off</span></button>
    <button class="btn ghost" onclick="load()">↻ Aggiorna</button>
  </div>
</div></nav>

<div class="wrap">
  <div class="hero">
    <h1>Appunti &rarr; <span class="hl">Tutorial</span></h1>
    <p>Pipeline Markdown → pagine HTML interattive. La conversione è deterministica:
       l'AI è solo un optional per abbozzare i quiz.</p>
  </div>

  <div class="stats" id="stats"></div>
  <div class="repos" id="repos"></div>

  <div class="toolbar">
    <input class="search" id="q" placeholder="Cerca per nome, cartella, slug…" oninput="render()">
    <button class="btn pri" id="convAll" onclick="convAll()">⚡ Converti obsolete</button>
  </div>

  <div class="panel"><table>
    <thead><tr><th>Appunto</th><th>Status</th><th>Tutorial</th><th style="text-align:right">Azioni</th></tr></thead>
    <tbody id="rows"></tbody>
  </table></div>
  <div class="empty" id="empty" style="display:none">Nessun appunto trovato nelle cartelle configurate.<br>
    Apri ⚙ Config per aggiungere una notes_dir (es. la cartella Obsidian).</div>

  <details class="cfg" id="cfgPanel">
    <summary>Config</summary>
    <div class="cfg-body">
      <div class="cfg-grid">
        <div><label>Cartelle appunti (una per riga)</label>
          <textarea id="notes_dirs" rows="4"></textarea></div>
        <div>
          <label>URL del sito (link "Sito")</label><input type="text" id="site_url">
          <label style="margin-top:.8rem">Provider AI</label>
          <select id="ai_provider" onchange="aiProviderChanged()"
            style="width:100%;background:var(--bg);border:1px solid var(--border);border-radius:8px;color:var(--text);padding:.5rem .7rem;font-family:'JetBrains Mono',monospace;font-size:.78rem"></select>
          <div class="mono" id="aiHint" style="font-size:.66rem;color:var(--muted);margin-top:.3rem"></div>
          <label style="margin-top:.6rem">Comando custom (solo se provider = personalizzato)</label>
          <input type="text" id="ai_cmd" placeholder="es. aichat --model gpt-4o {prompt}">
          <div class="mono" id="aiEff" style="font-size:.68rem;color:var(--yel);margin-top:.4rem"></div>
          <div class="mono" style="font-size:.68rem;color:var(--muted);margin-top:.4rem">
            Il prompt supporta {prompt} e {prompt_file}; senza placeholder va in stdin.
          </div>
        </div>
      </div>
      <div style="margin-top:1rem;display:flex;gap:.5rem">
        <button class="btn pri" onclick="saveCfg()">Salva configurazione</button>
        <span class="mono" id="aiState" style="font-size:.72rem;color:var(--muted);align-self:center"></span>
      </div>
    </div>
  </details>
</div>

<div id="toasts"></div>

<script>
let notes=[],repos=[],filter='all',cfg={},lastCfg=null;
const $=id=>document.getElementById(id);
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
function toast(t,err){const d=document.createElement('div');d.className='toast'+(err?' err':'');d.textContent=t;$('toasts').appendChild(d);setTimeout(()=>d.remove(),4000)}
async function j(u,o){const r=await fetch(u,o?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}:{});return r.json()}

async function load(){
  const [list,c,r]=await Promise.all([j('/api/list'),j('/api/config'),j('/api/repos')]);
  notes=list.notes;cfg=c;lastCfg=c;repos=r.repos||[];
  renderRepos();
  $('notes_dirs').value=(c.notes_dirs||[]).join('\n');
  $('site_url').value=c.site_url||'';
  $('ai_cmd').value=c.ai_cmd||'';
  const sel=$('ai_provider');
  sel.innerHTML=Object.entries(c.ai_providers||{}).map(([k,v])=>
    `<option value="${k}">${v.label}</option>`).join('');
  sel.value=c.ai_provider||'';
  aiProviderChanged();
  $('aiEff').textContent=c.ai_effective?('→ '+c.ai_effective):'';
  $('aiState').textContent=c.ai_available?'● AI configurata':'○ AI non configurata';
  setWatch(c.watch);
  render();
}
function setWatch(on){
  $('watchBtn').classList.toggle('on',!!on);
  $('watchTxt').textContent=on?'Watch attivo':'Watch off';
}
function counts(){
  const c={all:notes.length,aggiornato:0,'da rigenerare':0,errore:0,'non convertito':0};
  notes.forEach(n=>{const k=n.status in c?n.status:'non convertito';c[k]++});
  return c;
}
function render(){
  const c=counts(),q=($('q').value||'').toLowerCase();
  // stats
  $('stats').innerHTML=[
    ['all','Tutti',c.all,''],
    ['aggiornato','Aggiornati',c.aggiornato,'s-ok'],
    ['da rigenerare','Da rigenerare',c['da rigenerare'],'s-out'],
    ['errore','Errori',c.errore,'s-err'],
    ['non convertito','Non convertiti',c['non convertito'],'s-new'],
  ].map(([k,l,n,cls])=>`<button class="stat ${cls} ${filter===k?'on':''}" onclick="setF('${k}')">
      <div class="n">${n}</div><div class="l">${l}</div></button>`).join('');
  // rows
  const tb=$('rows');tb.innerHTML='';let shown=0;
  for(const n of notes){
    if(filter!=='all'&&n.status!==filter)continue;
    if(q&&!(n.name+' '+n.dir+' '+(n.slug||'')+' '+(n.title||'')).toLowerCase().includes(q))continue;
    shown++;
    const st='st-'+n.status.replace(/ /g,'-');
    const tr=document.createElement('tr');
    tr.innerHTML=`
      <td><div class="t-title">${esc(n.title&&n.title!==n.name?n.title:n.name)}
        <small>${esc(n.dir)}</small></div>
        ${n.error?`<div class="err">⚠ ${esc(n.error)}</div>`:''}</td>
      <td><span class="st ${st}">${n.status}</span>
        ${n.git?`<div style="margin-top:.3rem"><span class="git-b git-${n.git}">${n.git}</span></div>`:''}</td>
      <td class="mono" style="font-size:.74rem;color:var(--muted)">${n.slug?esc(n.slug):'—'}
        ${n.file?`<br><a href="${n.preview||'#'}" target="_blank" style="color:var(--blue)">${esc(n.file)}</a>`:''}</td>
      <td><div class="actions" style="justify-content:flex-end">
        <button class="btn pri" onclick="conv('${esc(n.path)}',this)">Converti</button>
        <button class="btn" onclick="ai('${esc(n.path)}',this)">AI quiz</button>
        ${n.preview?`<a class="btn ghost" href="${n.preview}" target="_blank">Anteprima</a>`:''}
        ${n.gitea?`<a class="btn ghost" href="${n.gitea}" target="_blank">Gitea ↗</a>`:''}
        ${n.url?`<a class="btn ghost" href="${n.url}" target="_blank">Sito ↗</a>`:''}
      </div></td>`;
    tb.appendChild(tr);
  }
  $('empty').style.display=(notes.length===0)?'block':'none';
  if(notes.length&&!shown){tb.innerHTML='<tr><td colspan="4" class="empty">Nessun risultato per i filtri attivi.</td></tr>'}
}
function renderRepos(){
  const el=$('repos');
  if(!repos.length){el.innerHTML='';return}
  el.innerHTML=repos.map(r=>{
    const syncBtn=r.dirty_count?`<button class="btn pri" onclick="gitSync('${esc(r.root)}',this)">⇡ Commit & Push (${r.dirty_count})</button>`:`<button class="btn" onclick="gitSync('${esc(r.root)}',this)">⇡ Sync</button>`;
    return `<div class="repo">
      <span class="rname">${r.web?`<a href="${r.web}" target="_blank">${esc(r.name)} ↗</a>`:esc(r.name)}</span>
      <span class="rmeta"><b>${esc(r.branch)}</b> · ${r.dirty_count?`<span class="dirty-n">${r.dirty_count} modifiche</span>`:'pulito'} · ${esc(r.last_commit||'')}</span>
      <span style="display:flex;gap:.35rem">
        <button class="btn ghost" onclick="gitPull('${esc(r.root)}',this)">⇣ Pull</button>
        ${syncBtn}
      </span></div>`;
  }).join('');
}
async function gitSync(repo,btn){
  busy(btn,true);toast('Git sync…');
  const r=await j('/api/git/sync',{repo});
  busy(btn,false);
  toast(r.ok?'✓ '+r.msg:(r.msg||'Errore'),!r.ok);
  if(r.log)console.log(r.log);
  load();
}
async function gitPull(repo,btn){
  busy(btn,true);toast('Git pull…');
  const r=await j('/api/git/pull',{repo});
  busy(btn,false);
  toast(r.ok?'✓ '+r.msg:(r.msg||'Errore'),!r.ok);
  load();
}
function setF(f){filter=f;render()}
function busy(btn,on){if(!btn)return;btn.disabled=on;btn.innerHTML=on?'<span class="spin"></span>':''}
async function conv(p,btn){busy(btn,true);toast('Conversione…');const r=await j('/api/convert',{path:p});busy(btn,false);toast(r.ok?'✓ '+r.slug:(r.error||'Errore'),!r.ok);load()}
async function ai(p,btn){busy(btn,true);toast('Chiamo AI, può richiedere un minuto…');const r=await j('/api/ai',{path:p});busy(btn,false);toast(r.ok?'Bozza in '+r.draft_path.split('/').pop():(r.error||'Errore'),!r.ok)}
async function convAll(){
  const todo=notes.filter(n=>n.status!=='aggiornato');
  if(!todo.length)return toast('Tutto aggiornato');
  $('convAll').disabled=true;
  let ok=0,fail=0;
  for(const n of todo){const r=await j('/api/convert',{path:n.path});r.ok?ok++:fail++}
  $('convAll').disabled=false;
  toast(`Fatto: ${ok} convertiti${fail?`, ${fail} errori`:''}`,fail>0);load();
}
function aiProviderChanged(){
  const p=$('ai_provider').value;
  const provs=(lastCfg&&lastCfg.ai_providers)||{};
  $('aiHint').textContent=(provs[p]&&provs[p].hint)||'';
  $('ai_cmd').disabled=(p!=='custom'&&p!=='');
  $('ai_cmd').style.opacity=$('ai_cmd').disabled?'.45':'1';
}
async function saveCfg(){
  const dirs=$('notes_dirs').value.split('\n').map(s=>s.trim()).filter(Boolean);
  await j('/api/config',{notes_dirs:dirs,site_url:$('site_url').value.trim(),
    ai_cmd:$('ai_cmd').value.trim(),ai_provider:$('ai_provider').value});
  toast('Config salvata');load();
}
async function toggleWatch(){await j('/api/watch',{on:!cfg.watch});load()}
load();setInterval(()=>{if(document.visibilityState==='visible')Promise.all([j('/api/list'),j('/api/repos')]).then(([d,r])=>{notes=d.notes;repos=r.repos||[];renderRepos();render()})},30000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self._send(200, PAGE, "text/html")
        elif u.path == "/api/list":
            self._json({"notes": list_notes()})
        elif u.path == "/api/repos":
            self._json({"repos": list_repos()})
        elif u.path == "/api/config":
            cfg = load_config()
            cmd, provider = ai.resolve_cmd(cfg)
            self._json({"notes_dirs": cfg.get("notes_dirs", []),
                        "site_url": cfg.get("site_url", ""),
                        "ai_cmd": cfg.get("ai_cmd", ""),
                        "ai_provider": cfg.get("ai_provider", ""),
                        "ai_effective": cmd,
                        "ai_providers": {k: {"label": v["label"], "hint": v["hint"]}
                                         for k, v in ai.PROVIDERS.items()},
                        "watch": _watch["on"],
                        "ai_available": ai.ai_available()})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            payload = {}

        if u.path == "/api/convert":
            p = Path(payload.get("path", "")).expanduser()
            if not p.exists():
                return self._json({"ok": False, "error": "file non trovato"}, 400)
            res = convert.convert_file(p)
            return self._json(res)

        if u.path == "/api/ai":
            p = Path(payload.get("path", "")).expanduser()
            if not p.exists():
                return self._json({"ok": False, "error": "file non trovato"}, 400)
            return self._json(ai.enrich(p))

        if u.path in ("/api/git/sync", "/api/git/pull"):
            repo = Path(payload.get("repo", "")).expanduser()
            allowed = {r["root"] for r in list_repos()}
            if str(repo.resolve()) not in allowed or not repo.is_dir():
                return self._json({"ok": False, "msg": "repo non autorizzato"}, 403)
            fn = gitinfo.sync if u.path == "/api/git/sync" else gitinfo.pull
            return self._json(fn(repo))

        if u.path == "/api/watch":
            set_watch(bool(payload.get("on")))
            return self._json({"ok": True, "watch": _watch["on"]})

        if u.path == "/api/config":
            cfg = load_config()
            for k in ("notes_dirs", "site_url", "ai_cmd", "ai_provider",
                      "ai_timeout", "gestionale_port"):
                if k in payload:
                    cfg[k] = payload[k]
            save_config(cfg)
            return self._json({"ok": True})

        self._json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):
        sys.stderr.write("[gestionale] " + fmt % args + "\n")


def main():
    cfg = load_config()
    port = int(cfg.get("gestionale_port", 8787))
    print("Gestionale Z-Tutorial su http://127.0.0.1:%d" % port)
    print("Notes dirs: %s" % ", ".join(cfg.get("notes_dirs", [])))
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
