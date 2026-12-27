(function () {
  // Tap a .zoom button to see its sprite full-screen at whole-pixel sizes (pixels stay square).
  // ‹ › (or swipe, or the arrow keys) step through the other sprites in the same grid, keeping the zoom.
  const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5M10.5 8v5M8 10.5h5"/></svg>';
  document.querySelectorAll('.zoom').forEach((b) => { b.innerHTML = ICON; });
  const box = document.createElement('div');
  box.className = 'zbox'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true');
  box.innerHTML = '<div class="zbar"><b></b><button type="button" data-z="-1" aria-label="Zoom out">−</button><span class="zl"></span><button type="button" data-z="1" aria-label="Zoom in">+</button><button type="button" class="zx" aria-label="Close">✕</button></div><div class="zpan"><img alt=""></div><div class="znav" hidden><button type="button" data-n="-1" aria-label="Previous">‹</button><span class="zc"></span><button type="button" data-n="1" aria-label="Next">›</button></div>';
  document.body.append(box);
  const img = box.querySelector('img'), lab = box.querySelector('b'), lvl = box.querySelector('.zl');
  const nav = box.querySelector('.znav'), count = box.querySelector('.zc'), pan = box.querySelector('.zpan');
  let z = 8, base = 64, back = null, list = [], at = 0;
  const set = (n) => { z = Math.max(2, Math.min(32, n)); img.style.width = base * z + 'px'; lvl.textContent = z + '×'; };
  const show = (b) => {
    const src = b.parentElement.querySelector('img');
    img.src = src.src; img.alt = src.alt; lab.textContent = b.dataset.label || src.alt;
    base = +(b.dataset.w || 64);
    // prints (data-smooth) scale smoothly; at 8x they show at the embedded image's own size
    img.style.imageRendering = b.dataset.smooth ? 'auto' : '';
    count.textContent = (at + 1) + ' of ' + list.length;
    nav.querySelector('[data-n="-1"]').disabled = at === 0;
    nav.querySelector('[data-n="1"]').disabled = at === list.length - 1;
  };
  const step = (d) => { const n = at + d; if (n < 0 || n >= list.length) return; at = n; back = list[at]; show(back); set(z); };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.zoom');
    if (!b) return;
    // the group is the grid this sprite's tile sits in (a round of candidates, the runs, the frames)
    const tw = b.closest('.tw'), grid = tw && tw.parentElement;
    list = grid ? [...grid.children].map((c) => c.querySelector(':scope > .zoom')).filter(Boolean) : [b];
    at = Math.max(0, list.indexOf(b));
    back = b; show(b);
    nav.hidden = list.length < 2;
    box.hidden = false; document.documentElement.style.overflow = 'hidden';
    set(Math.max(2, Math.floor(Math.min(pan.clientWidth - 32, pan.clientHeight - 32) / base)));
    box.querySelector('.zx').focus();
  });
  nav.querySelectorAll('[data-n]').forEach((b) => b.addEventListener('click', () => step(+b.dataset.n)));
  // swipe left or right to step, unless the sprite is wider than the screen and the swipe is a pan
  let tx = null, ty = 0;
  pan.addEventListener('touchstart', (e) => { if (e.touches.length === 1) { tx = e.touches[0].clientX; ty = e.touches[0].clientY; } else tx = null; }, { passive: true });
  pan.addEventListener('touchend', (e) => {
    if (tx === null || list.length < 2) return;
    const dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty; tx = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 2 * Math.abs(dy) && pan.scrollWidth <= pan.clientWidth + 1) step(dx < 0 ? 1 : -1);
  }, { passive: true });
  box.querySelectorAll('[data-z]').forEach((b) => b.addEventListener('click', () => set(z + (+b.dataset.z) * (z >= 12 ? 4 : z >= 6 ? 2 : 1))));
  img.addEventListener('dblclick', () => set(z * 2 > 32 ? 4 : z * 2));
  const close = () => { box.hidden = true; document.documentElement.style.overflow = ''; if (back) back.focus(); };
  box.querySelector('.zx').addEventListener('click', close);
  document.addEventListener('keydown', (e) => {
    if (box.hidden) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowLeft') step(-1);
    else if (e.key === 'ArrowRight') step(1);
  });
})();
