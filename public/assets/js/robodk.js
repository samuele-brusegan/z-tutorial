document.addEventListener('DOMContentLoaded', () => {
    const pages = document.querySelectorAll('.page');
    const totalPages = pages.length;
    let currentPage = sessionStorage.getItem('robodk-page')
        ? Number(sessionStorage.getItem('robodk-page'))
        : 1;

    const navLinks = document.querySelectorAll('.nav-link');
    const pageDots = document.getElementById('page-dots');
    const pageInput = document.getElementById('page-input');
    const btnPrev = document.getElementById('btn-prev');
    const btnNext = document.getElementById('btn-next');

    for (let i = 1; i <= totalPages; i++) {
        const dot = document.createElement('span');
        dot.className = 'dot' + (i === currentPage ? ' active' : '');
        dot.dataset.page = i;
        dot.title = 'Vai a pagina ' + i;
        dot.addEventListener('click', () => goTo(i));
        pageDots.appendChild(dot);
    }

    function updateUI() {
        pages.forEach(page => {
            page.classList.toggle('hidden', Number(page.dataset.index) !== currentPage);
        });

        navLinks.forEach(link => {
            const target = link.dataset.page;
            const page = document.getElementById('page-' + target);
            link.classList.toggle('active', page && Number(page.dataset.index) === currentPage);
        });

        pageDots.querySelectorAll('.dot').forEach(dot => {
            dot.classList.toggle('active', Number(dot.dataset.page) === currentPage);
        });

        pageInput.value = currentPage;
        pageInput.max = totalPages;
        btnPrev.classList.toggle('disabled', currentPage === 1);
        btnNext.classList.toggle('disabled', currentPage === totalPages);
    }

    function goTo(index) {
        if (index < 1 || index > totalPages) return;
        currentPage = index;
        sessionStorage.setItem('robodk-page', currentPage);
        updateUI();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    btnPrev.addEventListener('click', () => goTo(currentPage - 1));
    btnNext.addEventListener('click', () => goTo(currentPage + 1));
    navLinks.forEach(link => {
        link.addEventListener('click', event => {
            event.preventDefault();
            const target = link.dataset.page;
            const page = document.getElementById('page-' + target);
            if (page) goTo(Number(page.dataset.index));
        });
    });

    pageInput.addEventListener('change', () => {
        const value = Number(pageInput.value);
        Number.isInteger(value) ? goTo(value) : updateUI();
    });

    // TOC interno: scroll fluido senza cambiare pagina
    document.querySelectorAll('.api-toc a').forEach(a => {
        a.addEventListener('click', event => {
            const href = a.getAttribute('href');
            if (!href || !href.startsWith('#')) return;
            const target = document.querySelector(href);
            if (target) {
                event.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // Quiz: selezione visiva
    document.querySelectorAll('.quiz-option input[type="radio"]').forEach(input => {
        input.addEventListener('change', () => {
            const q = input.closest('.quiz-question');
            q.querySelectorAll('.quiz-option').forEach(opt => opt.classList.remove('selected'));
            input.closest('.quiz-option').classList.add('selected');
        });
    });

    const btnSubmit = document.getElementById('btn-submit-quiz');
    if (btnSubmit) {
        btnSubmit.addEventListener('click', () => {
            const questions = document.querySelectorAll('#page-esempi .quiz-question');
            let score = 0;

            questions.forEach(q => {
                const correct = q.dataset.correct;
                const selected = q.querySelector('input[type="radio"]:checked');
                q.querySelectorAll('.quiz-option').forEach(opt => {
                    const input = opt.querySelector('input');
                    opt.classList.add('disabled');
                    if (input.value === correct) opt.classList.add('correct');
                    if (selected && input.checked && input.value !== correct) opt.classList.add('wrong');
                });
                if (selected && selected.value === correct) score++;
            });

            document.getElementById('score-val').textContent = score + ' / ' + questions.length;
            document.getElementById('score-label').textContent = score >= 4
                ? 'Bene: hai i fondamentali della Python API di RoboDK.'
                : 'Ripassa Robolink, Item e le funzioni di robomath.';
            document.getElementById('quiz-score').classList.add('visible');
        });
    }

    updateUI();
});
