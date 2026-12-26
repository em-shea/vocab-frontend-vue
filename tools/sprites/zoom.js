(function () {
  // Tap a .zoom button to see its sprite full-screen at whole-pixel sizes (pixels stay square).
  const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5M10.5 8v5M8 10.5h5"/></svg>';
  document.querySelectorAll('.zoom').forEach((b) => { b.innerHTML = ICON; });
  const box = document.createElement('div');
  box.className = 'zbox'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true');
  box.innerHTML = '<div class="zbar"><b></b><button type="button" data-z="-1" aria-label="Zoom out">−</button><span class="zl"></span><button type="button" data-z="1" aria-label="Zoom in">+</button><button type="button" class="zx" aria-label="Close">✕</button></div><div class="zpan"><img alt=""></div>';
  document.body.append(box);
  const img = box.querySelector('img'), lab = box.querySelector('b'), lvl = box.querySelector('.zl');
  let z = 8, base = 64, back = null;
  const set = (n) => { z = Math.max(2, Math.min(32, n)); img.style.width = base * z + 'px'; lvl.textContent = z + '×'; };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.zoom');
    if (!b) return;
    const src = b.parentElement.querySelector('img');
    back = b; img.src = src.src; img.alt = src.alt; lab.textContent = b.dataset.label || src.alt;
    base = +(b.dataset.w || 64);
    // prints (data-smooth) scale smoothly; at 8x they show at the embedded image's own size
    img.style.imageRendering = b.dataset.smooth ? 'auto' : '';
    box.hidden = false; document.documentElement.style.overflow = 'hidden';
    const pan = box.querySelector('.zpan');
    set(Math.max(2, Math.floor(Math.min(pan.clientWidth - 32, pan.clientHeight - 32) / base)));
    box.querySelector('.zx').focus();
  });
  box.querySelectorAll('[data-z]').forEach((b) => b.addEventListener('click', () => set(z + (+b.dataset.z) * (z >= 12 ? 4 : z >= 6 ? 2 : 1))));
  img.addEventListener('dblclick', () => set(z * 2 > 32 ? 4 : z * 2));
  const close = () => { box.hidden = true; document.documentElement.style.overflow = ''; if (back) back.focus(); };
  box.querySelector('.zx').addEventListener('click', close);
  document.addEventListener('keydown', (e) => { if (!box.hidden && e.key === 'Escape') close(); });
})();
