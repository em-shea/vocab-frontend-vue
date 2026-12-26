(function () {
  // One saved document per (section collection, hero slug): tiles keep
  // {picks: [...]}, options keep {choice: n}; both keep {note, history}.
  const conn = document.getElementById('conn');
  const secs = [...document.querySelectorAll('.sec[data-coll]')];  // not the card-text block
  const state = new Map(), dirty = new Map(), busy = new Map(), timers = new Map();
  let db = null;
  const id = (s) => s.dataset.coll + '/' + s.dataset.slug;
  const keyOf = (v) => (/^\d+$/.test(v) ? +v : v);

  secs.forEach((s) => {
    state.set(id(s), { picks: [], choice: null, note: '', history: [] });
    s.querySelectorAll('.tile,.opt').forEach((b) => b.addEventListener('click', () => {
      const st = state.get(id(s)), v = keyOf(b.dataset.v);
      if (s.dataset.kind === 'tiles') {
        const i = st.picks.indexOf(v);
        if (i >= 0) st.picks.splice(i, 1); else st.picks.push(v);
      } else {
        st.choice = st.choice === v ? null : v;
      }
      render(s); queue(s, 300);
    }));
    const ta = s.querySelector('textarea');
    ta.addEventListener('input', () => { state.get(id(s)).note = ta.value; queue(s, 900); });
    ta.addEventListener('blur', () => { if (dirty.get(id(s))) queue(s, 0); });
  });

  function chosenText(s, st) {
    if (s.dataset.kind === 'tiles') return st.picks.length ? '· ' + st.picks.join(', ') : '';
    return st.choice ? '· option ' + st.choice : '';
  }
  function render(s) {
    const st = state.get(id(s));
    s.querySelectorAll('.tile,.opt').forEach((b) => {
      const v = keyOf(b.dataset.v);
      const on = s.dataset.kind === 'tiles' ? st.picks.includes(v) : st.choice === v;
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    s.querySelector('.chosen').textContent = chosenText(s, st);
    const ta = s.querySelector('textarea');
    if (document.activeElement !== ta && ta.value !== st.note) ta.value = st.note;
    const hd = s.querySelector('.hist'), ul = hd.querySelector('ul');
    ul.replaceChildren(...st.history.map((h) => {
      const li = document.createElement('li'); li.textContent = h.text;
      if (h.addressed) { const a = document.createElement('span'); a.className = 'ad'; a.textContent = 'Addressed: ' + h.addressed; li.append(a); }
      return li;
    }));
    hd.hidden = !st.history.length;
    if (s.dataset.coll === 'picks') showBase(s, st);
  }
  // Copy the picked sprite base(s) under the print.
  function showBase(s, st) {
    const fig = document.querySelector('.base[data-slug="' + s.dataset.slug + '"]');
    if (!fig) return;
    const out = st.picks.map((v) => s.querySelector('.tile[data-v="' + v + '"]')).filter(Boolean).map((t) => {
      const w = document.createElement('div'); w.className = 'tw';
      const b = document.createElement('div'); b.className = 'btile';
      b.append(t.querySelector('img').cloneNode());
      const z = t.parentElement.querySelector('.zoom');
      w.append(b); if (z) w.append(z.cloneNode(true));
      return w;
    });
    fig.querySelector('.bimgs').replaceChildren(...out);
    fig.hidden = !out.length;
  }
  const status = (s, m) => { s.querySelector('.st').textContent = m; };
  function queue(s, ms) {
    const k = id(s);
    dirty.set(k, true); clearTimeout(timers.get(k));
    if (!db) { status(s, 'Not saved: saving is unavailable in this view.'); return; }
    status(s, 'Saving…'); timers.set(k, setTimeout(() => save(s), ms));
  }
  async function save(s) {
    const k = id(s);
    if (busy.get(k)) { timers.set(k, setTimeout(() => save(s), 400)); return; }
    busy.set(k, true); dirty.set(k, false);
    const st = state.get(k);
    const body = { note: st.note, history: st.history, updated: new Date().toISOString() };
    if (s.dataset.kind === 'tiles') body.picks = [...st.picks].sort((a, b) => String(b).localeCompare(String(a), undefined, { numeric: true }));
    else body.choice = st.choice;
    try {
      await db.doc(k).set(body);
      if (!dirty.get(k)) status(s, 'Saved');
    } catch (e) {
      dirty.set(k, true);
      const code = e && e.code;
      status(s, code === 'not_granted' || code === 'permission_denied' ? 'You can view but not save here.' : 'Couldn’t save; tap again to retry.');
    } finally { busy.set(k, false); }
  }

  const to = setTimeout(() => { conn.textContent = 'Saving isn’t connected yet. You can still choose; tell Claude your picks in chat if it stays this way.'; }, 10000);
  const unavailable = () => { clearTimeout(to); conn.hidden = false; conn.textContent = 'Saving isn’t available in this view. Tell Claude your picks in chat instead.'; };
  if (!(window.claude && window.claude.use)) { unavailable(); return; }
  window.claude.use('db').then((d) => {
    if (!d) { unavailable(); return; }
    db = d;
    const colls = [...new Set(secs.map((s) => s.dataset.coll))];
    colls.forEach((c) => db.collection(c).onSnapshot((snap) => {
      clearTimeout(to); conn.hidden = true;
      snap.docs.forEach((doc) => {
        const k = c + '/' + doc.id;
        if (!state.has(k) || dirty.get(k) || busy.get(k)) return;
        const v = doc.data() || {};
        state.set(k, {
          picks: Array.isArray(v.picks) ? [...v.picks] : [],
          choice: typeof v.choice === 'number' ? v.choice : null,
          note: typeof v.note === 'string' ? v.note : '',
          history: Array.isArray(v.history) ? v.history.filter((h) => h && typeof h === 'object').map((h) => ({ text: String(h.text || ''), addressed: String(h.addressed || '') })) : [],
        });
        secs.filter((s) => id(s) === k).forEach(render);
      });
    }, () => { clearTimeout(to); conn.hidden = false; conn.textContent = 'Couldn’t load saved choices. You can still choose; tell Claude in chat if saving fails.'; }));
  }).catch(unavailable);
})();
