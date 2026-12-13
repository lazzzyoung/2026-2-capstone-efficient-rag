/* Reveal owns slide/fragment state; the toolbar only drives its public API. */
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const deck = new Reveal({
  width: 1280, height: 720, margin: 0.035, minScale: 0.1, maxScale: 2,
  center: false, controls: false, progress: true, hash: true,
  transition: reducedMotion.matches ? 'none' : 'fade', transitionSpeed: 'fast',
  backgroundTransition: 'none', navigationMode: 'linear', view: 'slide', scrollActivationWidth: null,
  pdfSeparateFragments: false, pdfMaxPagesPerSlide: 1,
  autoSlide: 0, autoPlayMedia: false, help: false
});
window.lectureDeck = deck;
const byId = id => document.getElementById(id);
const slides = Array.from(document.querySelectorAll('.slides > section'));
let timer = null;
let playing = false;
const autoplayInterval = 2400;

function icons() { lucide.createIcons({ attrs: { 'aria-hidden': 'true' } }); }
function isFinished() { return deck.isLastSlide() && !deck.availableFragments().next; }

function sync() {
  const current = deck.getCurrentSlide();
  if (!current) return;
  const visible = Array.from(current.querySelectorAll('.fragment.visible[data-takeaway]'));
  current.querySelector('.takeaway').textContent = visible.at(-1)?.dataset.takeaway || current.dataset.takeaway;
  byId('position').textContent = `${slides.indexOf(current) + 1} / ${slides.length}`;
  byId('notes-text').textContent = current.querySelector('.notes')?.textContent || '';
  byId('prev').disabled = deck.isFirstSlide() && !deck.availableFragments().prev;
  byId('next').disabled = isFinished();
  byId('overview').setAttribute('aria-pressed', String(deck.isOverview()));
  if (playing && isFinished()) stopAutoplay();
}

function playIcon() {
  const button = byId('autoplay');
  button.innerHTML = `<i data-lucide="${playing ? 'pause' : 'play'}"></i>`;
  button.setAttribute('aria-pressed', String(playing));
  button.setAttribute('aria-label', playing ? '자동 재생 일시 정지' : '자동 재생');
  button.title = button.getAttribute('aria-label');
  icons();
}

function stopAutoplay() {
  clearTimeout(timer);
  timer = null;
  playing = false;
  playIcon();
}

function schedule() {
  clearTimeout(timer);
  if (!playing) return;
  timer = setTimeout(() => {
    if (isFinished()) { stopAutoplay(); return; }
    deck.next();
    sync();
    schedule();
  }, autoplayInterval);
}

function replay() {
  stopAutoplay();
  const { h, v } = deck.getIndices();
  deck.slide(h, v, -1);
  sync();
}

function toggleNotes(open) {
  byId('notes-panel').hidden = !open;
  byId('notes').setAttribute('aria-expanded', String(open));
  if (open) { stopAutoplay(); byId('close-notes').focus(); }
  else byId('notes').focus();
}

byId('prev').onclick = () => { stopAutoplay(); deck.prev(); sync(); };
byId('next').onclick = () => { stopAutoplay(); deck.next(); sync(); };
byId('replay').onclick = replay;
byId('autoplay').onclick = () => {
  if (playing) { stopAutoplay(); return; }
  if (deck.isOverview()) deck.toggleOverview(false);
  if (isFinished()) deck.slide(0, 0, -1);
  playing = true;
  playIcon();
  schedule();
};
byId('overview').onclick = () => { stopAutoplay(); deck.toggleOverview(); sync(); };
byId('notes').onclick = () => toggleNotes(byId('notes-panel').hidden);
byId('close-notes').onclick = () => toggleNotes(false);
byId('fullscreen').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch { byId('status').textContent = '이 브라우저에서는 전체 화면을 사용할 수 없습니다.'; }
};
byId('fullscreen').hidden = !document.fullscreenEnabled;
document.addEventListener('fullscreenchange', () => {
  byId('fullscreen').setAttribute('aria-pressed', String(Boolean(document.fullscreenElement)));
});
document.addEventListener('visibilitychange', () => { if (document.hidden) stopAutoplay(); });
document.addEventListener('keydown', event => {
  if (event.ctrlKey || event.metaKey || event.altKey || /INPUT|TEXTAREA/.test(event.target.tagName)) return;
  if (['ArrowRight','ArrowLeft','ArrowDown','ArrowUp',' ','Home','End','PageDown','PageUp'].includes(event.key)) stopAutoplay();
  if (event.key.toLowerCase() === 'r') { event.preventDefault(); replay(); }
  if (event.key === 'Escape' && !byId('notes-panel').hidden) { event.stopImmediatePropagation(); toggleNotes(false); }
}, true);
reducedMotion.addEventListener('change', event => deck.configure({ transition: event.matches ? 'none' : 'fade' }));

icons();
slides.forEach(slide => { slide.querySelector('.takeaway').textContent = slide.dataset.takeaway; });
deck.initialize().then(() => {
  ['slidechanged','fragmentshown','fragmenthidden','overviewshown','overviewhidden'].forEach(name => deck.on(name, sync));
  deck.on('overviewshown', stopAutoplay);
  sync();
  if (new URLSearchParams(location.search).has('print-pdf')) {
    slides.forEach(slide => {
      const final = Array.from(slide.querySelectorAll('[data-takeaway]')).at(-1);
      if (final) slide.querySelector('.takeaway').textContent = final.dataset.takeaway;
    });
  }
  document.documentElement.dataset.ready = 'true';
});
