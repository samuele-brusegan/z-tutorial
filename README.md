# Z-Tutorial

Hub di tutorial interattive per studenti **4IB e 5IB** dell'ITIS C. Zuccante di Mestre.

## 📚 Contenuto

- **JavaScript** — tutorial introduttivo con esempi pratici
- **Packet Tracer** — guide per configurazioni di rete (in arrivo)

## 🏗️ Architettura

- Router PHP personalizzato (ispirato a actv-live)
- Front controller in `public/index.php`
- Routing definito in `public/routes.php`
- Template in `views/`
- Docker Compose con Nginx + PHP-FPM

## 🚀 Setup locale

```bash
docker compose up -d
```

URL: http://z-tutorial/

## 📁 Struttura

```
├── data.php                    # Dati dei tutorial
├── src/Router.php              # Classe router
├── views/                      # Template PHP
│   ├── home.php
│   ├── tutorial.php
│   ├── graph.php
│   └── 404.php
└── public/                     # Document root
    ├── index.php               # Front controller
    ├── routes.php              # Definizione rotte
    ├── tutorials/              # Pagine HTML dei tutorial
    │   ├── js-tutorial.html
    │   ├── matematica.html
    │   ├── packet-tracer.html
    │   ├── javafx-maven.html
    │   └── grafi.html
    └── assets/
        ├── css/                # styles.css, matematica.css, pt-styles.css, gen.css
        └── js/                 # tutorial.js, matematica.js, pt-script.js, javafx-maven.js, gen.js
├── tools/                     # Pipeline md → HTML (vedi CLAUDE.md)
│   ├── convert.py            #   converti un .md in tutorial HTML
│   ├── gestionale.py         #   gestionale web locale (:8787)
│   ├── arricchisci.py        #   bozze quiz via AI (opzionale)
│   ├── config.json           #   notes_dirs, site_url, ai_cmd
│   └── zt/                   #   moduli della pipeline
```

### Pipeline appunti → tutorial

```bash
tools/.venv/bin/python tools/convert.py appunti.md   # genera public/tutorials/<slug>.html
tools/.venv/bin/python tools/gestionale.py           # UI di gestione su :8787
```

Le note Markdown supportano frontmatter YAML, `##` come pagine, callout
`> [!tip]`, immagini `![[...]]`, quiz/playground/mermaid/math via fence
speciali. Dettagli in CLAUDE.md.

## 🎨 Design

- Dark theme (#0d1117)
- Font: Space Mono (heading), JetBrains Mono (code), DM Sans (body)
- Accenti diretti (è, à, ù, ì, é)
- Badge: "ITIS ZUCCANTE — 4IB · 5IB"
- `/graph` → mappa interattiva (force-directed) dei collegamenti tra appunti
