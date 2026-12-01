(() => {
  const form = document.getElementById('verifica-chiusa');
  if (!form) return;
  const result = document.getElementById('verifica-risultato');
  const questions = [...form.querySelectorAll('fieldset[data-answer]')];
  form.addEventListener('submit', event => {
    event.preventDefault();
    const missing = questions.filter(q => !q.querySelector('input:checked'));
    if (missing.length) {
      result.textContent = `Mancano ${missing.length} risposte. Completa tutte le domande prima di correggere.`;
      missing[0].querySelector('input').focus();
      return;
    }
    let score = 0;
    questions.forEach((question, index) => {
      const selected = question.querySelector('input:checked');
      const correct = selected.value === question.dataset.answer;
      score += correct ? (index < 10 ? 1 : 2) : 0;
      question.classList.toggle('is-correct', correct);
      question.classList.toggle('is-incorrect', !correct);
      question.querySelectorAll('label').forEach(label => {
        const input = label.querySelector('input');
        label.classList.toggle('correct-answer', input.value === question.dataset.answer);
      });
      const explanation = question.querySelector('.exam-explanation');
      explanation.hidden = false;
      explanation.textContent = (correct ? 'Corretta. ' : 'Da rivedere. ') + explanation.dataset.original;
    });
    result.textContent = `Parti A e B: ${score} / 18 punti. Aggiungi la tua valutazione delle parti C e D per il totale su 40.`;
  });
  questions.forEach(question => {
    const explanation = question.querySelector('.exam-explanation');
    explanation.dataset.original = explanation.textContent;
  });
  form.addEventListener('reset', () => {
    result.textContent = '';
    questions.forEach(question => {
      question.classList.remove('is-correct', 'is-incorrect');
      question.querySelectorAll('label').forEach(label => label.classList.remove('correct-answer'));
      question.querySelector('.exam-explanation').hidden = true;
    });
  });
})();
