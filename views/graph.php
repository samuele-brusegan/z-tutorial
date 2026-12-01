<?php
// ============================================================
// VIEW: Grafo delle note — force-directed graph stile Obsidian
// ============================================================
$catNames = [
    'js'  => 'JavaScript', 'html' => 'HTML',   'css'  => 'CSS',
    'db'  => 'Database',   'git'  => 'Git',    'net'  => 'Networking',
    'networking' => 'Networking', 'java' => 'Java', 'algo' => 'Algoritmi',
    'math' => 'Matematica', 'storia' => 'Storia', 'gpoi' => 'GPOI',
];
$nodes = array_map(function ($t) use ($catNames) {
    return [
        'id'       => $t['id'],
        'title'    => $t['title'],
        'category' => $t['category'],
        'catName'  => $catNames[$t['category']] ?? $t['category'],
        'level'    => $t['level'],
        'class'    => $t['class'] ?? '4IB',
        'ready'    => !empty($t['file']),
        'tags'     => $t['tags'],
    ];
}, array_values($tutorials));
?>
<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mappa degli appunti — ITIS Zuccante</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Mono:wght@400;700&family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400&display=swap" rel="stylesheet">
    <style>
        :root {
            --js-yellow: #f7df1e; --bg-dark: #0d1117; --bg-card: #161b22;
            --border: #30363d; --text: #e6edf3; --text-muted: #8b949e;
            --c-blue: #58a6ff; --c-green: #3fb950; --c-purple: #bc8cff;
            --c-orange: #ffa657; --c-red: #f85149; --c-pink: #ff7b72;
        }
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
        html, body { height: 100%; overflow: hidden; }
        body {
            font-family: 'DM Sans', sans-serif; background: var(--bg-dark);
            color: var(--text);
        }
        body::before {
            content: ''; position: fixed; inset: 0;
            background: radial-gradient(ellipse 80% 50% at 50% -20%, #f7df1e0a, transparent),
                        radial-gradient(ellipse 60% 40% at 80% 60%, #bc8cff08, transparent);
            pointer-events: none;
        }
        .topbar {
            position: fixed; top: 0; left: 0; right: 0; z-index: 10;
            display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;
            padding: 0.7rem 1.25rem;
            background: #0d1117dd; backdrop-filter: blur(16px);
            border-bottom: 1px solid var(--border);
        }
        .brand {
            font-family: 'Space Mono', monospace; font-weight: 700;
            font-size: 1rem; color: var(--js-yellow); text-decoration: none;
        }
        .badge {
            font-family: 'JetBrains Mono', monospace; font-size: 0.65rem;
            color: var(--bg-dark); background: var(--js-yellow);
            padding: 0.15rem 0.6rem; border-radius: 999px; font-weight: 700;
        }
        .spacer { flex: 1; }
        .filter-btn {
            font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
            padding: 0.3rem 0.8rem; border-radius: 999px;
            border: 1px solid var(--border); background: var(--bg-card);
            color: var(--text-muted); cursor: pointer; transition: all .2s;
        }
        .filter-btn:hover { border-color: var(--js-yellow); color: var(--js-yellow); }
        .filter-btn.active { border-color: var(--js-yellow); background: #f7df1e18; color: var(--js-yellow); font-weight: 600; }
        .legend {
            position: fixed; left: 1.25rem; bottom: 1rem; z-index: 10;
            background: #0d1117cc; backdrop-filter: blur(12px);
            border: 1px solid var(--border); border-radius: 12px;
            padding: 0.75rem 1rem; display: flex; flex-direction: column; gap: 0.35rem;
        }
        .legend-title {
            font-family: 'JetBrains Mono', monospace; font-size: 0.62rem;
            text-transform: uppercase; letter-spacing: .1em; color: var(--text-muted);
            margin-bottom: 0.2rem;
        }
        .legend-item {
            display: flex; align-items: center; gap: 0.5rem;
            font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: var(--text-muted);
        }
        .legend-dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }
        .hint {
            position: fixed; right: 1.25rem; bottom: 1rem; z-index: 10;
            font-family: 'JetBrains Mono', monospace; font-size: 0.65rem;
            color: var(--text-muted); text-align: right; line-height: 1.7;
        }
        #graph { position: fixed; inset: 0; cursor: grab; touch-action: none; }
        #graph.dragging { cursor: grabbing; }
        #graph.hovering { cursor: pointer; }
        #tooltip {
            position: fixed; z-index: 20; pointer-events: none;
            background: var(--bg-card); border: 1px solid var(--border);
            border-radius: 10px; padding: 0.6rem 0.85rem; max-width: 260px;
            opacity: 0; transition: opacity .12s;
            box-shadow: 0 8px 32px #00000066;
        }
        #tooltip .tt-title {
            font-family: 'Space Mono', monospace; font-size: 0.8rem; font-weight: 700;
        }
        #tooltip .tt-meta {
            font-family: 'JetBrains Mono', monospace; font-size: 0.62rem;
            color: var(--text-muted); margin-top: 0.2rem;
        }
        #tooltip .tt-tags { margin-top: 0.35rem; display: flex; flex-wrap: wrap; gap: 0.25rem; }
        #tooltip .tt-tag {
            font-family: 'JetBrains Mono', monospace; font-size: 0.58rem;
            border: 1px solid var(--border); border-radius: 4px; padding: 0.05rem 0.35rem;
            color: var(--text-muted);
        }
    </style>
</head>
<body>
    <div class="topbar">
        <a href="/" class="brand">&lt;/&gt; Tutorial</a>
        <span class="badge">ITIS ZUCCANTE — 4IB · 5IB</span>
        <span style="font-family:'JetBrains Mono',monospace;font-size:.72rem;color:var(--text-muted)">Mappa degli appunti</span>
        <span class="spacer"></span>
        <button class="filter-btn active" data-cls="all">Tutti</button>
        <button class="filter-btn" data-cls="4IB">4IB</button>
        <button class="filter-btn" data-cls="5IB">5IB</button>
        <a href="/" class="filter-btn" style="text-decoration:none">← Griglia</a>
    </div>

    <div class="legend" id="legend"></div>
    <div class="hint">trascina i nodi · rotella per zoom<br>clic su un nodo per aprirlo</div>
    <div id="tooltip"></div>
    <canvas id="graph"></canvas>

    <script>
    const RAW_NODES = <?= json_encode($nodes, JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT) ?>;

    const CAT_COLORS = {
        js: '#f7df1e', html: '#ffa657', css: '#58a6ff', db: '#bc8cff',
        git: '#3fb950', net: '#ff7b72', networking: '#ff7b72', java: '#58a6ff',
        algo: '#3fb950', math: '#a78bfa', storia: '#ffa657', gpoi: '#ffb454',
        altro: '#8b949e'
    };

    // ---------- costruisci nodi e archi ----------
    const nodes = RAW_NODES.map((n, i) => ({
        ...n,
        x: Math.cos(i / RAW_NODES.length * Math.PI * 2) * (80 + Math.random() * 60),
        y: Math.sin(i / RAW_NODES.length * Math.PI * 2) * (80 + Math.random() * 60),
        vx: 0, vy: 0,
        r: n.ready ? 11 : 8,
        color: CAT_COLORS[n.category] || '#8b949e',
        hidden: false,
        pinned: false,
    }));

    const edges = [];
    for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
            const a = nodes[i], b = nodes[j];
            const shared = a.tags.filter(t => b.tags.includes(t)).length;
            const sameCat = a.category === b.category ? 1 : 0;
            const w = shared * 2 + sameCat;
            if (w > 0) edges.push({ a, b, w, shared });
        }
    }

    // ---------- legenda ----------
    const legend = document.getElementById('legend');
    legend.innerHTML = '<div class="legend-title">Materie</div>';
    const seen = new Set();
    nodes.forEach(n => {
        if (seen.has(n.category)) return;
        seen.add(n.category);
        legend.innerHTML += `<div class="legend-item"><span class="legend-dot" style="background:${n.color}"></span>${n.catName}</div>`;
    });

    // ---------- canvas / viewport ----------
    const canvas = document.getElementById('graph');
    const ctx = canvas.getContext('2d');
    const tooltip = document.getElementById('tooltip');
    let W = 0, H = 0, dpr = 1;
    let cam = { x: 0, y: 0, zoom: 1 };
    let clsFilter = 'all';

    function resize() {
        dpr = window.devicePixelRatio || 1;
        W = window.innerWidth; H = window.innerHeight;
        canvas.width = W * dpr; canvas.height = H * dpr;
        canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    }
    window.addEventListener('resize', resize);
    resize();

    // schermo = center + (world + cam) * zoom
    function screenToWorld(sx, sy) {
        return {
            x: (sx - W / 2) / cam.zoom - cam.x,
            y: (sy - H / 2) / cam.zoom - cam.y,
        };
    }

    // ---------- fisica ----------
    const REPULSION = 2600;
    const SPRING_K = 0.015;
    const SPRING_LEN = 130;
    const GRAVITY = 0.004;
    const DAMPING = 0.86;
    const ALPHA = 1;

    function step() {
        const visible = nodes.filter(n => !n.hidden);
        // repulsione tra tutte le coppie
        for (let i = 0; i < visible.length; i++) {
            for (let j = i + 1; j < visible.length; j++) {
                const a = visible[i], b = visible[j];
                let dx = a.x - b.x, dy = a.y - b.y;
                let d2 = dx * dx + dy * dy;
                if (d2 < 1) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = 1; }
                const d = Math.sqrt(d2);
                const f = REPULSION / d2 * ALPHA;
                const fx = (dx / d) * f, fy = (dy / d) * f;
                if (!a.pinned) { a.vx += fx; a.vy += fy; }
                if (!b.pinned) { b.vx -= fx; b.vy -= fy; }
            }
        }
        // molle sugli archi + gravita' verso il centro
        edges.forEach(e => {
            if (e.a.hidden || e.b.hidden) return;
            const dx = e.b.x - e.a.x, dy = e.b.y - e.a.y;
            const d = Math.hypot(dx, dy) || 1;
            const f = (d - SPRING_LEN * (1 + 0.15 * e.w)) * SPRING_K * ALPHA * e.w;
            const fx = (dx / d) * f, fy = (dy / d) * f;
            if (!e.a.pinned) { e.a.vx += fx; e.a.vy += fy; }
            if (!e.b.pinned) { e.b.vx -= fx; e.b.vy -= fy; }
        });
        visible.forEach(n => {
            if (n.pinned) return;
            n.vx -= n.x * GRAVITY * ALPHA;
            n.vy -= n.y * GRAVITY * ALPHA;
            n.vx *= DAMPING; n.vy *= DAMPING;
            n.x += n.vx; n.y += n.vy;
        });
    }

    // ---------- render ----------
    function draw() {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.fillStyle = '#0d1117';
        ctx.fillRect(0, 0, W, H);
        ctx.save();
        ctx.translate(W / 2 + cam.x * cam.zoom, H / 2 + cam.y * cam.zoom);
        ctx.scale(cam.zoom, cam.zoom);

        // archi
        edges.forEach(e => {
            if (e.a.hidden || e.b.hidden) return;
            const dim = hoverNode && e.a !== hoverNode && e.b !== hoverNode;
            const alpha = 0.10 + Math.min(0.25, e.w * 0.05);
            ctx.strokeStyle = `rgba(230, 237, 243, ${dim ? alpha * 0.15 : alpha})`;
            ctx.lineWidth = 1 + e.w * 0.6;
            ctx.beginPath();
            ctx.moveTo(e.a.x, e.a.y);
            ctx.lineTo(e.b.x, e.b.y);
            ctx.stroke();
        });

        // nodi
        nodes.forEach(n => {
            if (n.hidden) return;
            const dim = hoverNode && n !== hoverNode && !neighbors.has(n);
            ctx.globalAlpha = dim ? 0.25 : (n.ready ? 1 : 0.55);
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
            ctx.fillStyle = n.color;
            ctx.fill();
            if (!n.ready) {
                ctx.setLineDash([3, 3]);
                ctx.strokeStyle = '#8b949e';
                ctx.lineWidth = 1.2;
                ctx.beginPath();
                ctx.arc(n.x, n.y, n.r + 3, 0, Math.PI * 2);
                ctx.stroke();
                ctx.setLineDash([]);
            } else {
                ctx.strokeStyle = '#0d1117';
                ctx.lineWidth = 2;
                ctx.stroke();
            }
            // etichetta
            ctx.globalAlpha = dim ? 0.15 : (n.ready ? 0.9 : 0.45);
            ctx.fillStyle = '#e6edf3';
            ctx.font = '600 10px "JetBrains Mono", monospace';
            ctx.textAlign = 'center';
            const label = n.title.length > 26 ? n.title.slice(0, 25) + '…' : n.title;
            ctx.fillText(label, n.x, n.y + n.r + 13);
            ctx.globalAlpha = 1;
        });
        ctx.restore();
    }

    // ---------- interazione ----------
    let hoverNode = null;
    const neighbors = new Set();
    let drag = null;      // {type:'node'|'pan', node?, sx, sy, camX, camY, moved}

    function pickNode(sx, sy) {
        const w = screenToWorld(sx, sy);
        for (let i = nodes.length - 1; i >= 0; i--) {
            const n = nodes[i];
            if (n.hidden) continue;
            const dx = w.x - n.x, dy = w.y - n.y;
            if (dx * dx + dy * dy <= (n.r + 4) * (n.r + 4)) return n;
        }
        return null;
    }

    function updateHover(sx, sy) {
        const n = pickNode(sx, sy);
        if (n === hoverNode) return;
        hoverNode = n;
        neighbors.clear();
        if (n) {
            edges.forEach(e => {
                if (e.a === n) neighbors.add(e.b);
                if (e.b === n) neighbors.add(e.a);
            });
            showTooltip(n, sx, sy);
        } else {
            tooltip.style.opacity = 0;
        }
        canvas.classList.toggle('hovering', !!n);
    }

    function showTooltip(n, sx, sy) {
        tooltip.innerHTML =
            `<div class="tt-title">${n.title}</div>` +
            `<div class="tt-meta">${n.catName} · ${n.level} · ${n.class}${n.ready ? '' : ' · in arrivo'}</div>` +
            (n.tags.length ? `<div class="tt-tags">${n.tags.map(t => `<span class="tt-tag">${t}</span>`).join('')}</div>` : '');
        tooltip.style.opacity = 1;
        const tw = tooltip.offsetWidth, th = tooltip.offsetHeight;
        let tx = sx + 14, ty = sy + 14;
        if (tx + tw > W - 8) tx = sx - tw - 14;
        if (ty + th > H - 8) ty = sy - th - 14;
        tooltip.style.left = tx + 'px';
        tooltip.style.top = ty + 'px';
    }

    canvas.addEventListener('mousemove', e => {
        if (drag && drag.type === 'node' && drag.node) {
            const w = screenToWorld(e.clientX, e.clientY);
            drag.node.x = w.x; drag.node.y = w.y;
            drag.node.vx = drag.node.vy = 0;
            drag.moved = true;
            return;
        }
        if (drag && drag.type === 'pan') {
            cam.x = drag.camX + (e.clientX - drag.sx) / cam.zoom;
            cam.y = drag.camY + (e.clientY - drag.sy) / cam.zoom;
            drag.moved = true;
            return;
        }
        updateHover(e.clientX, e.clientY);
        if (hoverNode) showTooltip(hoverNode, e.clientX, e.clientY);
    });

    canvas.addEventListener('mousedown', e => {
        const n = pickNode(e.clientX, e.clientY);
        if (n) {
            drag = { type: 'node', node: n, sx: e.clientX, sy: e.clientY, moved: false };
            n.pinned = true;
        } else {
            drag = { type: 'pan', sx: e.clientX, sy: e.clientY, camX: cam.x, camY: cam.y, moved: false };
            canvas.classList.add('dragging');
        }
    });

    window.addEventListener('mouseup', e => {
        if (!drag) return;
        if (drag.type === 'node' && drag.node) {
            drag.node.pinned = false;
            // click senza trascinamento -> apri il tutorial
            if (!drag.moved && drag.node.ready) {
                window.location.href = '/id/' + drag.node.id;
            }
        }
        drag = null;
        canvas.classList.remove('dragging');
    });

    canvas.addEventListener('wheel', e => {
        e.preventDefault();
        const old = cam.zoom;
        const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
        const zoom = Math.min(3, Math.max(0.3, old * factor));
        // mantieni il punto nel mondo sotto il cursore
        const w = screenToWorld(e.clientX, e.clientY);
        cam.x = (e.clientX - W / 2) / zoom - w.x;
        cam.y = (e.clientY - H / 2) / zoom - w.y;
        cam.zoom = zoom;
    }, { passive: false });

    // ---------- touch (mobile): drag nodi, pan, pinch-zoom ----------
    let pinch = null;

    canvas.addEventListener('touchstart', e => {
        e.preventDefault();
        if (e.touches.length === 2) {
            const [t1, t2] = e.touches;
            pinch = {
                d: Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY) || 1,
                zoom: cam.zoom,
                cx: (t1.clientX + t2.clientX) / 2,
                cy: (t1.clientY + t2.clientY) / 2,
                camX: cam.x, camY: cam.y,
            };
            if (drag && drag.node) drag.node.pinned = false;
            drag = null;
            return;
        }
        const t = e.touches[0];
        const n = pickNode(t.clientX, t.clientY);
        if (n) {
            drag = { type: 'node', node: n, sx: t.clientX, sy: t.clientY, moved: false };
            n.pinned = true;
        } else {
            drag = { type: 'pan', sx: t.clientX, sy: t.clientY, camX: cam.x, camY: cam.y, moved: false };
        }
    }, { passive: false });

    canvas.addEventListener('touchmove', e => {
        e.preventDefault();
        if (pinch && e.touches.length === 2) {
            const [t1, t2] = e.touches;
            const d = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY) || 1;
            const cx = (t1.clientX + t2.clientX) / 2, cy = (t1.clientY + t2.clientY) / 2;
            const zoom = Math.min(3, Math.max(0.3, pinch.zoom * d / pinch.d));
            // mantieni il punto del mondo sotto il centro iniziale del pinch
            const wx = (pinch.cx - W / 2) / pinch.zoom - pinch.camX;
            const wy = (pinch.cy - H / 2) / pinch.zoom - pinch.camY;
            cam.x = (cx - W / 2) / zoom - wx;
            cam.y = (cy - H / 2) / zoom - wy;
            cam.zoom = zoom;
            return;
        }
        if (!drag) return;
        const t = e.touches[0];
        if (Math.hypot(t.clientX - drag.sx, t.clientY - drag.sy) > 8) drag.moved = true;
        if (!drag.moved) return;
        if (drag.type === 'node' && drag.node) {
            const w = screenToWorld(t.clientX, t.clientY);
            drag.node.x = w.x; drag.node.y = w.y;
            drag.node.vx = drag.node.vy = 0;
        } else if (drag.type === 'pan') {
            cam.x = drag.camX + (t.clientX - drag.sx) / cam.zoom;
            cam.y = drag.camY + (t.clientY - drag.sy) / cam.zoom;
        }
    }, { passive: false });

    canvas.addEventListener('touchend', e => {
        if (e.touches.length < 2) pinch = null;
        if (e.touches.length > 0) return;
        if (drag && drag.type === 'node' && drag.node) {
            drag.node.pinned = false;
            // tap senza trascinamento -> apri il tutorial
            if (!drag.moved && drag.node.ready) {
                window.location.href = '/id/' + drag.node.id;
            }
        }
        drag = null;
    });

    // ---------- filtro classe ----------
    document.querySelectorAll('.filter-btn[data-cls]').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-btn[data-cls]').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            clsFilter = btn.dataset.cls;
            nodes.forEach(n => { n.hidden = clsFilter !== 'all' && n.class !== clsFilter; });
        });
    });

    // ---------- loop ----------
    function loop() {
        for (let i = 0; i < 3; i++) step();
        draw();
        requestAnimationFrame(loop);
    }
    loop();
    </script>
</body>
</html>
