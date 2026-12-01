# Z-Tutorial — ITIS Zuccante

Hub di tutorial interattive per studenti 4IB e 5IB dell'ITIS C. Zuccante di Mestre.

## Struttura file
- `data.php` — dati dei tutorial (array PHP, aggiungine di nuovi qui)
- `src/Router.php` — classe router minimale
- `views/` — template PHP (home.php, tutorial.php, graph.php, 404.php)
- `public/` — document root web
  - `index.php` — front controller PHP
  - `routes.php` — definizione delle rotte
  - `tutorials/` — pagine HTML dei singoli tutorial (`js-tutorial.html`, `matematica.html`, `packet-tracer.html`, `javafx-maven.html`, `grafi.html`)
  - `assets/css/` — fogli di stile (`styles.css`, `matematica.css`, `pt-styles.css`)
  - `assets/js/` — script (`tutorial.js`, `matematica.js`, `pt-script.js`, `javafx-maven.js`)

Negli HTML referenzia gli asset con path assoluti: `/assets/css/...`, `/assets/js/...`. I link "back" (logo nav e "← Tutti") puntano a `/`, mai a `index.php`.

## Routing (PHP, come actv-live)
- `/` → home page con griglia di tutti i tutorial (ricerca + filtri)
- `/graph` → grafo force-directed delle note (canvas, stile Obsidian)
- `/id/0` → apre il tutorial con id 0 (definito in `data.php`)
- Se il tutorial ha un file → redirect al file HTML
- Se non è pronto → pagina "in arrivo"
- Route non trovata → 404

## Servito via
Docker compose nginx con server_name `z-tutorial`:
URL locale: http://z-tutorial/
`nginx/conf.d/z-tutorial.conf` → nginx con root su `/var/www/html/z-tutorial/public`, try_files verso `/index.php` (tutti i file statici sono ora dentro `public/`, non serve più una location dedicata)

## Stack
- PHP router personalizzato (ispirato a actv-live)
- Single page per tutorial, no framework
- CSS custom properties (giallo #f7df1e tema JS per il primo tutorial)
- Nginx + PHP-FPM via Docker Compose

## Design
- Dark theme (#0d1117)
- Font: Space Mono (heading), JetBrains Mono (code), DM Sans (body)
- Accenti diretti (è, à, ù, ì, é — non HTML entities)
- Badge: "ITIS ZUCCANTE — 4IB · 5IB" (NON 4A)

When editing the HTML, always use real accented characters (è, à, ù, ì, é) NOT apostrophe (not e', a', u', i'). Use HTML entities only for structural HTML needs (&lt;script&gt;, etc.) inside code blocks.

Every tutorial in `data.php` has a `'class'` field: `'4IB'` or `'5IB'`
(la classe a cui è rivolto l'appunto). La home mostra filtri per classe
e badge su ogni card; `/graph` usa lo stesso campo per il filtro.
Le pagine HTML dei tutorial 5IB portano il badge "5IB" nel proprio header.

## Pipeline md → tutorial (tools/)

Conversione automatica di appunti Markdown (es. da Obsidian) in pagine
tutorial HTML interattive, senza AI nella parte deterministica.

- `tools/convert.py <file.md>` — converte in `public/tutorials/<slug>.html`,
  registra in `data.php`, aggiorna `tools/.zt-state.json`.
  Opzioni: `--slug`, `--no-register`, `--preview`.
- `tools/gestionale.py` — gestionale web locale su http://127.0.0.1:8787
  (lista appunti, stati, conversione manuale, watch sugli mtime, config).
  Se le note sono in un repo git (es. obsidian-repo → Gitea), mostra
  branch/dirty/ahead-behind, link diretti ai file sul remote e bottoni
  Pull / Commit & Push (stile "Vault Sync"). Il repo di z-tutorial stesso
  è escluso dalle operazioni git.
- `tools/arricchisci.py <file.md>` — passo AI opzionale: genera
  `<file>.ai-draft.md` con blocchi quiz da revisionare. Provider
  configurabili nel gestionale (⚙ Config → Provider AI): claude, codex,
  devin, ollama oppure comando custom (`ai_cmd` in `tools/config.json`,
  placeholder `{prompt}`/`{prompt_file}` oppure stdin).
- Venv: `tools/.venv` (creato con `python3 -m venv tools/.venv &&
  tools/.venv/bin/pip install -r tools/requirements.txt`).
- Config: `tools/config.json` (notes_dirs, site_url, ai_cmd, porta).

### Convenzioni Markdown supportate
- Frontmatter YAML: `title, slug, category, level, easy|medium|hard, desc,
  tags, pages, highlight, icon, classe` (`classe: 5` o `5IB` → badge 5IB,
  default 4IB).
- `## Titolo` → nuova pagina/sezione con nav link e paginazione.
- `> [!tip|note|warning|danger|java|python|js|esempio]` → callout.
- `![[immagine.png|alt]]` → copia in `public/assets/img/<slug>/`.
- `[[wikilink|alias]]` → badge testuale.
- Fence speciali:
  - ` ```quiz ` — mini quiz auto-grading (JSON o formato `Q:`/`-`/`*`)
  - ` ```quiz-final ` — quiz finale con punteggio (array JSON)
  - ` ```playground-js ` / ` ```playground-python ` — codice eseguibile
    (JS in iframe sandbox, Python via Pyodide)
  - ` ```mermaid ` — diagramma (CDN caricato solo se usato)
  - ` ```math ` — formula KaTeX (CDN solo se usato)
- Asset generici: `public/assets/css/gen.css`, `public/assets/js/gen.js`
  (caricati dalle pagine generate; affiancano styles.css).
