/* ========================================
   GEN.JS — comportamento generico pagine
   generate dalla pipeline md -> HTML
   (affianca gli script specifici dei tutorial)
   ======================================== */
document.addEventListener('DOMContentLoaded', () => {

    /* ============================================================
       PAGINE / NAV / DOTS
       ============================================================ */
    const pages      = document.querySelectorAll('.section.page');
    const totalPages = pages.length;
    const storageKey = 'zt-page-' + location.pathname;
    let currentPage  = Math.min(
        Math.max(1, parseInt(sessionStorage.getItem(storageKey) || '1', 10) || 1),
        totalPages || 1);

    const navLinks  = document.querySelectorAll('.nav-link');
    const pageDots  = document.getElementById('page-dots');
    const pageInput = document.getElementById('page-input');
    const btnPrev   = document.getElementById('btn-prev');
    const btnNext   = document.getElementById('btn-next');
    const pagination = document.getElementById('pagination');

    if (totalPages > 1 && pageDots && pageInput && btnPrev && btnNext) {
        if (pagination) pagination.style.display = '';
        for (let i = 1; i <= totalPages; i++) {
            const dot = document.createElement('span');
            dot.className = 'dot' + (i === currentPage ? ' active' : '');
            dot.dataset.page = i;
            dot.style.cursor = 'pointer';
            dot.title = 'Vai a ' + i;
            dot.addEventListener('click', () => goTo(i));
            pageDots.appendChild(dot);
        }

        function updateUI() {
            pages.forEach(p => {
                p.classList.toggle('hidden', Number(p.dataset.index) !== currentPage);
            });
            navLinks.forEach(link => {
                const target = link.dataset.page;
                const pageEl = document.getElementById('page-' + target)
                            || document.getElementById(target);
                const idx = pageEl ? Number(pageEl.dataset.index) : null;
                link.classList.toggle('active', idx === currentPage);
            });
            pageDots.querySelectorAll('.dot').forEach(d => {
                d.classList.toggle('active', Number(d.dataset.page) === currentPage);
            });
            pageInput.value = currentPage;
            pageInput.max = totalPages;
            btnPrev.classList.toggle('disabled', currentPage === 1);
            btnNext.classList.toggle('disabled', currentPage === totalPages);
        }

        function goTo(index) {
            if (index < 1 || index > totalPages) return;
            currentPage = index;
            sessionStorage.setItem(storageKey, currentPage);
            updateUI();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
        window.__ztGoTo = goTo;

        btnPrev.addEventListener('click', () => goTo(currentPage - 1));
        btnNext.addEventListener('click', () => goTo(currentPage + 1));

        navLinks.forEach(link => {
            link.addEventListener('click', e => {
                e.preventDefault();
                const target = link.dataset.page;
                const pageEl = document.getElementById('page-' + target)
                            || document.getElementById(target);
                if (pageEl) goTo(Number(pageEl.dataset.index));
            });
        });

        const commitInput = () => {
            const val = parseInt(pageInput.value, 10);
            if (!isNaN(val) && val >= 1 && val <= totalPages) goTo(val);
            else pageInput.value = currentPage;
        };
        pageInput.addEventListener('change', commitInput);
        pageInput.addEventListener('keydown', e => { if (e.key === 'Enter') commitInput(); });

        updateUI();
    } else if (pagination) {
        pagination.style.display = 'none';
    }

    /* ============================================================
       MINI QUIZ (auto-grading)
       ============================================================ */
    document.querySelectorAll('.quiz-option-mini input[type="radio"]').forEach(input => {
        input.addEventListener('change', () => {
            const wrapper = input.closest('.mini-quiz');
            const question = wrapper.querySelector('.quiz-question');
            const feedback = wrapper.querySelector('.mini-quiz-feedback');
            const correct = question.dataset.correct;
            const selected = input.value;

            wrapper.querySelectorAll('.quiz-option-mini').forEach(opt => {
                opt.classList.remove('selected', 'correct', 'wrong');
            });
            const chosenOpt = input.closest('.quiz-option-mini');
            chosenOpt.classList.add('selected');

            if (selected === correct) {
                chosenOpt.classList.add('correct');
                if (feedback) {
                    feedback.className = 'mini-quiz-feedback show ok';
                    feedback.textContent = 'Corretto!';
                }
            } else {
                chosenOpt.classList.add('wrong');
                wrapper.querySelectorAll('.quiz-option-mini').forEach(opt => {
                    if (opt.dataset.value === correct) opt.classList.add('correct');
                });
                if (feedback) {
                    feedback.className = 'mini-quiz-feedback show fail';
                    feedback.textContent = 'Sbagliato. La risposta corretta è evidenziata in verde.';
                }
            }
            wrapper.querySelectorAll('.quiz-option-mini').forEach(opt => {
                opt.classList.add('disabled');
            });
        });
    });

    /* ============================================================
       QUIZ FINALE
       ============================================================ */
    const submitBtn = document.getElementById('btn-submit-quiz');
    if (submitBtn) {
        // evidenziazione selezione
        document.querySelectorAll('.quiz-option input[type="radio"]').forEach(input => {
            input.addEventListener('change', () => {
                const q = input.closest('.quiz-question');
                q.querySelectorAll('.quiz-option').forEach(opt => opt.classList.remove('selected'));
                input.closest('.quiz-option').classList.add('selected');
            });
        });

        submitBtn.addEventListener('click', () => {
            const questions = document.querySelectorAll('.quiz-question');
            let score = 0;
            questions.forEach(q => {
                const correct = q.dataset.correct;
                const selected = q.querySelector('input[type="radio"]:checked');
                q.querySelectorAll('.quiz-option').forEach(opt => {
                    opt.classList.add('disabled');
                    const input = opt.querySelector('input');
                    if (input.value === correct) opt.classList.add('correct');
                    if (selected && opt.classList.contains('selected') && input.value !== correct) {
                        opt.classList.add('wrong');
                    }
                });
                if (selected && selected.value === correct) score++;
            });
            const total = questions.length;
            const scoreBox = document.getElementById('quiz-score');
            const scoreVal = document.getElementById('score-val');
            const scoreLabel = document.getElementById('score-label');
            scoreVal.textContent = score + ' / ' + total;
            if (score === total) scoreLabel.textContent = 'Perfetto! Hai capito tutto alla grande!';
            else if (score >= total * 0.7) scoreLabel.textContent = 'Buon lavoro! Rivedi solo qualche concetto.';
            else if (score >= total * 0.4) scoreLabel.textContent = 'Non male, ma ripassa alcuni argomenti.';
            else scoreLabel.textContent = 'Conviene rileggere le spiegazioni e riprovare.';
            scoreBox.classList.add('visible');
            scoreBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
    }

    /* ============================================================
       PLAYGROUND JS (iframe sandbox + console catturata)
       ============================================================ */
    const PG_HARNESS = `
        <style>body{font-family:monospace;font-size:13px;padding:12px}</style>
        <script>
        (function(){
            var send=function(){parent.postMessage({__ztpg:true,args:Array.prototype.slice.call(arguments)},'*')};
            ['log','info','warn','error','debug'].forEach(function(k){
                var orig=console[k]?console[k].bind(console):function(){};
                console[k]=function(){send.apply(null,[k].concat(Array.prototype.slice.call(arguments)));orig.apply(null,arguments)};
            });
            window.addEventListener('error',function(e){send('error',e.message+' @'+e.lineno)});
        })();
        <\/script>`;

    function runJsPlayground(pg) {
        const src = pg.querySelector('.pg-src').value;
        const frame = pg.querySelector('.pg-frame');
        const out = pg.querySelector('.pg-output');
        const status = pg.querySelector('.pg-status');
        out.hidden = false;
        frame.hidden = false;
        out.textContent = '';
        status.textContent = 'in esecuzione…';
        const doc = '<!DOCTYPE html><html><head>' + PG_HARNESS + '</head><body>' +
            '<script>try{\n' + src.replace(/<\/script/gi, '<\\/script') +
            '\n}catch(e){console.error(e)}<\/script></body></html>';
        frame.srcdoc = doc;
    }

    window.addEventListener('message', e => {
        if (!e.data || !e.data.__ztpg) return;
        const frame = e.source && e.source.frameElement;
        if (!frame) return;
        const pg = frame.closest('.playground');
        if (!pg) return;
        const out = pg.querySelector('.pg-output');
        const status = pg.querySelector('.pg-status');
        const line = e.data.args.map(a => {
            try { return typeof a === 'object' ? JSON.stringify(a) : String(a); }
            catch (_) { return String(a); }
        }).join(' ');
        out.textContent += line + '\n';
        out.scrollTop = out.scrollHeight;
        status.textContent = 'pronto';
    });

    document.querySelectorAll('.playground').forEach(pg => {
        const runBtn = pg.querySelector('.pg-run');
        const clearBtn = pg.querySelector('.pg-clear');
        const out = pg.querySelector('.pg-output');
        const frame = pg.querySelector('.pg-frame');
        const status = pg.querySelector('.pg-status');

        if (pg.dataset.lang === 'python') {
            runBtn.textContent = '▶ Esegui (Pyodide)';
            let pyodideP = null;
            runBtn.addEventListener('click', async () => {
                out.hidden = false;
                out.textContent = '';
                frame.hidden = true;
                status.textContent = 'carico Python…';
                try {
                    if (!pyodideP) {
                        pyodideP = (async () => {
                            const s = document.createElement('script');
                            s.src = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js';
                            document.head.appendChild(s);
                            await new Promise((res, rej) => { s.onload = res; s.onerror = rej; });
                            return await loadPyodide();
                        })();
                    }
                    const py = await pyodideP;
                    status.textContent = 'esecuzione…';
                    let logs = '';
                    py.setStdout({ batched: t => { logs += t + '\n'; } });
                    py.setStderr({ batched: t => { logs += 'stderr: ' + t + '\n'; } });
                    await py.runPythonAsync(pg.querySelector('.pg-src').value);
                    out.textContent = logs || '(nessun output)';
                    status.textContent = 'pronto';
                } catch (err) {
                    out.textContent = 'Errore: ' + (err.message || err);
                    status.textContent = 'errore';
                }
                out.scrollTop = out.scrollHeight;
            });
        } else {
            runBtn.addEventListener('click', () => runJsPlayground(pg));
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => {
                out.textContent = '';
                out.hidden = true;
                frame.hidden = true;
                if (status) status.textContent = '';
            });
        }
    });

    /* ============================================================
       MERMAID
       ============================================================ */
    if (window.mermaid && document.querySelector('.mermaid')) {
        try {
            mermaid.initialize({ startOnLoad: false, theme: 'dark',
                themeVariables: { darkMode: true, background: '#161b22',
                    primaryColor: '#f7df1e22', primaryTextColor: '#e6edf3',
                    lineColor: '#8b949e' } });
            mermaid.run({ querySelector: '.mermaid' });
        } catch (e) { /* mermaid non disponibile */ }
    }

    /* ============================================================
       KATEX ($$...$$)
       ============================================================ */
    if (window.katex) {
        document.querySelectorAll('.math-block').forEach(el => {
            const raw = el.textContent.trim();
            const expr = raw.replace(/^\$\$/, '').replace(/\$\$$/, '').trim();
            try {
                el.innerHTML = katex.renderToString(expr, { displayMode: true });
            } catch (e) {
                el.innerHTML = '<code>' + expr + '</code>';
            }
        });
    }
});
