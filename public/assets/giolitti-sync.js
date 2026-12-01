(() => {
  const panel = document.querySelector('.audio-panel');
  const audio = panel?.querySelector('audio');
  const details = panel?.querySelector('details');
  if (!audio || !details) return;

  const src = new URL(audio.currentSrc || audio.getAttribute('src'), location.href);
  const match = src.pathname.match(/sincronizzato-(\d\d)\.mp3$/);
  if (!match) return;
  const scrollbox = document.createElement('div');
  scrollbox.className = 'transcript-scroll';
  for (const paragraph of [...details.querySelectorAll('p')]) scrollbox.append(paragraph);
  details.append(scrollbox);

  const label = document.createElement('label');
  label.className = 'transcript-follow';
  const follow = document.createElement('input');
  follow.type = 'checkbox'; follow.checked = true;
  label.append(follow, document.createTextNode(' Segui la parola durante l’ascolto'));
  details.insertBefore(label, scrollbox);

  const spans = [];
  const wordPattern = /[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu;
  for (const paragraph of scrollbox.querySelectorAll('p')) {
    const text = paragraph.textContent;
    const fragment = document.createDocumentFragment();
    let last = 0;
    for (const word of text.matchAll(wordPattern)) {
      fragment.append(document.createTextNode(text.slice(last, word.index)));
      const span = document.createElement('span');
      span.textContent = word[0]; span.className = 'transcript-word';
      fragment.append(span); spans.push(span);
      last = word.index + word[0].length;
    }
    fragment.append(document.createTextNode(text.slice(last)));
    paragraph.replaceChildren(fragment);
  }
  let times = null, active = -1, frame = 0;
  function update() {
    if (!times) return;
    const t = audio.currentTime;
    let low = 0, high = times.length;
    while (low < high) {
      const mid = (low + high) >>> 1;
      if (times[mid][0] <= t) low = mid + 1; else high = mid;
    }
    const index = low - 1;
    const next = index >= 0 && t < times[index][1] ? index : -1;
    if (next === active) return;
    if (active >= 0) spans[active].classList.remove('is-spoken');
    active = next;
    if (active < 0) return;
    const word = spans[active]; word.classList.add('is-spoken');
    if (follow.checked && details.open) {
      const wordRect = word.getBoundingClientRect();
      const box = scrollbox.getBoundingClientRect();
      if (wordRect.bottom > box.bottom - 20 || wordRect.top < box.top + 20) {
        scrollbox.scrollTo({top: scrollbox.scrollTop + wordRect.top - box.top - scrollbox.clientHeight / 3, behavior: 'auto'});
      }
    }
  }
  function tick() { update(); if (!audio.paused && !audio.ended) frame = requestAnimationFrame(tick); }
  audio.addEventListener('play', () => { details.open = true; cancelAnimationFrame(frame); tick(); });
  audio.addEventListener('pause', () => { cancelAnimationFrame(frame); update(); });
  audio.addEventListener('seeked', update);
  audio.addEventListener('timeupdate', update);
  audio.addEventListener('ended', () => { cancelAnimationFrame(frame); if (active >= 0) spans[active].classList.remove('is-spoken'); active = -1; });
  fetch(`/assets/audio/giolitti/sincronizzato-${match[1]}.json`)
    .then(response => { if (!response.ok) throw new Error('Dati non disponibili'); return response.json(); })
    .then(data => {
      if (!Array.isArray(data.words) || data.words.length !== spans.length) throw new Error('Trascrizione non corrispondente');
      times = data.words; update();
    })
    .catch(() => { label.remove(); const note = document.createElement('p'); note.textContent = 'Sincronizzazione non disponibile; puoi leggere comunque la trascrizione.'; details.insertBefore(note, scrollbox); });
})();
