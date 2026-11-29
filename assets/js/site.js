(() => {
  'use strict';

  const root = document.documentElement;
  root.classList.add('js');
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const darkQuery = matchMedia('(prefers-color-scheme: dark)');
  const cssVar = (name) => getComputedStyle(root).getPropertyValue(name).trim();
  const colorListeners = [];
  const onColorsChange = (fn) => colorListeners.push(fn);
  const emitColors = () => colorListeners.forEach((fn) => fn());

  /* ---------- theme toggle ---------- */
  const isDark = () => (root.dataset.theme ? root.dataset.theme === 'dark' : darkQuery.matches);
  document.querySelector('.theme-toggle')?.addEventListener('click', () => {
    const next = isDark() ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (e) { /* storage unavailable */ }
    emitColors();
  });
  darkQuery.addEventListener?.('change', emitColors);

  /* ---------- top bar: border on scroll + active section ---------- */
  const topbar = document.querySelector('.topbar');
  const onScroll = () => topbar.classList.toggle('is-scrolled', window.scrollY > 8);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  const navLinks = [...document.querySelectorAll('.nav a')];
  if ('IntersectionObserver' in window) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        navLinks.forEach((a) => a.classList.toggle('is-active', a.getAttribute('href') === '#' + e.target.id));
      });
    }, { rootMargin: '-35% 0px -60% 0px' });
    document.querySelectorAll('main section[id]').forEach((s) => spy.observe(s));
  }

  /* ---------- reveal on scroll ---------- */
  const revealEls = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduceMotion) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    revealEls.forEach((el, i) => { el.style.transitionDelay = (i % 4) * 70 + 'ms'; io.observe(el); });
  } else {
    revealEls.forEach((el) => el.classList.add('is-in'));
  }

  /* ---------- publication list: filters, year labels, collapse ---------- */
  const COLLAPSED = 10;
  const chips = document.querySelectorAll('.chip');
  const pubList = document.querySelector('.pubs');
  const pubs = [...document.querySelectorAll('.pub')];
  const more = document.querySelector('.pubs__more');
  let expanded = false;
  const layoutPubs = () => {
    // Collapse only applies to the unfiltered list.
    const filtering = pubs.some((p) => p.hidden);
    const collapse = !expanded && !filtering && pubs.length > COLLAPSED;
    pubList?.classList.toggle('is-collapsed', collapse);
    if (more) more.hidden = !collapse;
    let prevYear = null;
    pubs.filter((p) => !p.hidden && !(collapse && p.classList.contains('is-overflow'))).forEach((p) => {
      p.classList.toggle('is-same-year', p.dataset.year === prevYear);
      prevYear = p.dataset.year;
    });
  };
  pubs.forEach((p, i) => p.classList.toggle('is-overflow', i >= COLLAPSED));
  chips.forEach((chip) => chip.addEventListener('click', () => {
    const f = chip.dataset.filter;
    chips.forEach((c) => {
      c.classList.toggle('is-active', c === chip);
      c.setAttribute('aria-pressed', String(c === chip));
    });
    pubs.forEach((p) => { p.hidden = f !== 'all' && p.dataset.topic !== f; });
    layoutPubs();
  }));
  more?.addEventListener('click', () => { expanded = true; layoutPubs(); });
  layoutPubs();

  /* ---------- GitHub stars ---------- */
  const starIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.5l2.94 5.96 6.56.95-4.75 4.63 1.12 6.54L12 17.5l-5.87 3.08 1.12-6.54L2.5 9.41l6.56-.95z"/></svg>';
  const starEls = document.querySelectorAll('.stars[data-repo]');
  const repos = [...new Set([...starEls].map((el) => el.dataset.repo))];
  repos.forEach(async (repo) => {
    const key = 'stars:' + repo;
    let count = null;
    try { count = sessionStorage.getItem(key); } catch (e) { /* storage unavailable */ }
    if (count === null) {
      try {
        const res = await fetch('https://api.github.com/repos/' + repo);
        if (!res.ok) return;
        count = String((await res.json()).stargazers_count);
        try { sessionStorage.setItem(key, count); } catch (e) { /* storage unavailable */ }
      } catch (e) { return; }
    }
    starEls.forEach((el) => {
      if (el.dataset.repo === repo) {
        el.innerHTML = starIcon + count;
        el.title = count + ' stars on GitHub';
      }
    });
  });

  /* ---------- helpers ---------- */
  const mulberry32 = (a) => () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const TAU = Math.PI * 2;

  function fitCanvas(canvas) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  /* ==========================================================================
     Live seismogram
     One sample per frame; the pen sits near the right edge and history
     scrolls left. Pointer motion excites ground noise, clicks (and an
     occasional automatic event) inject a synthetic P + S + coda wavetrain.
     ========================================================================== */
  const canvas = document.getElementById('seismo');
  const readout = document.querySelector('.seismo__readout');
  if (canvas) {
    const STEP = 1.6;          // px per sample
    const DT = 0.05;           // seconds per sample (for the S–P readout)
    const rand = Math.random;
    let ctx, W, H, N, buf, head = 0, k = 0;
    let lp1 = 0, lp2 = 0, excite = 0;
    let events = [], markers = [];
    let colors = {};
    let running = false, visible = true, lastUser = -Infinity, nextAuto = 0, readoutTimer = 0;

    const readColors = () => {
      colors = { trace: cssVar('--trace'), grid: cssVar('--grid'), accent: cssVar('--accent'), muted: cssVar('--muted'), bg: cssVar('--bg') };
    };

    function eventValue(ev, t) {
      if (t < 0) return 0;
      let v = 0;
      const envP = (1 - Math.exp(-t / 1.5)) * Math.exp(-t / 22);
      v += ev.A * 0.32 * envP * (Math.sin(TAU * t / 4.2 + ev.ph[0]) + 0.6 * Math.sin(TAU * t / 2.7 + ev.ph[1]));
      const ts = t - ev.sp;
      if (ts >= 0) {
        const envS = (1 - Math.exp(-ts / 2.5)) * Math.exp(-ts / 38);
        v += ev.A * envS * (Math.sin(TAU * ts / 7.5 + ev.ph[2]) + 0.55 * Math.sin(TAU * ts / 5.1 + ev.ph[3]));
        v += ev.A * 0.5 * Math.exp(-ts / 85) * (rand() - 0.5) * (1 - Math.exp(-ts / 6));
      }
      return v;
    }

    function nextSample() {
      // microseism + band-limited instrument noise
      lp1 += 0.18 * ((rand() - 0.5) - lp1);
      lp2 += 0.55 * ((rand() - 0.5) - lp2);
      let v = 0.05 * Math.sin(TAU * k / 140) + 0.03 * Math.sin(TAU * k / 57 + 1.3) + 0.12 * lp1;
      v += excite * lp2 * 2.2;
      excite *= 0.965;
      for (const ev of events) v += eventValue(ev, k - ev.k0);
      events = events.filter((ev) => k - ev.k0 < ev.sp + 420);
      k++;
      return v;
    }

    function quake(mag, fromUser) {
      const sp = Math.round(30 + rand() * 60);   // S–P time in samples
      const A = 0.22 * Math.pow(1.85, mag - 2.5);
      events.push({ k0: k, sp, A, ph: [rand() * TAU, rand() * TAU, rand() * TAU, rand() * TAU] });
      markers.push({ k: k, label: 'P' }, { k: k + sp, label: 'S' });
      const spSec = sp * DT;
      if (readout) {
        readout.textContent = `${fromUser ? 'event' : 'auto-detected'} · M${mag.toFixed(1)} · S−P ${spSec.toFixed(1)} s · Δ≈${Math.round(8 * spSec)} km`;
        readout.classList.add('is-event');
        clearTimeout(readoutTimer);
        readoutTimer = setTimeout(() => {
          readout.textContent = 'move to shake · click to quake';
          readout.classList.remove('is-event');
        }, 7000);
      }
    }

    function resize() {
      ({ ctx, w: W, h: H } = fitCanvas(canvas));
      const n = Math.ceil(W / STEP) + 2;
      if (!buf || n !== N) {
        const old = buf ? ordered() : null;
        N = n; buf = new Float32Array(N); head = 0;
        if (old) {
          const take = old.slice(Math.max(0, old.length - N));
          buf.set(take, N - take.length);
        } else {
          for (let i = 0; i < N; i++) buf[i] = nextSample();
        }
      }
      draw();
    }

    function ordered() {
      const out = new Float32Array(N);
      for (let i = 0; i < N; i++) out[i] = buf[(head + i) % N];
      return out;
    }

    function draw() {
      const penX = W * (W < 640 ? 0.92 : 0.88);
      const mid = H * 0.55;
      const amp = H * 0.4;
      ctx.clearRect(0, 0, W, H);

      // scrolling time grid: minor line every 20 samples, major every 100
      ctx.lineWidth = 1;
      const first = Math.floor((k - (penX / STEP)) / 20) * 20;
      for (let s = first; s <= k; s += 20) {
        const x = penX - (k - s) * STEP;
        if (x < 0) continue;
        ctx.strokeStyle = colors.grid;
        ctx.globalAlpha = s % 100 === 0 ? 1 : 0.45;
        ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, 0); ctx.lineTo(Math.round(x) + 0.5, H); ctx.stroke();
      }
      ctx.globalAlpha = 1;

      // future (unrecorded) zone
      ctx.setLineDash([2, 4]);
      ctx.strokeStyle = colors.grid;
      ctx.beginPath(); ctx.moveTo(penX, mid); ctx.lineTo(W, mid); ctx.stroke();
      ctx.setLineDash([]);

      // phase-arrival markers
      ctx.font = '500 10.5px "JetBrains Mono", ui-monospace, monospace';
      ctx.textAlign = 'center';
      markers = markers.filter((m) => penX - (k - m.k) * STEP > -20);
      for (const m of markers) {
        if (m.k > k) continue;
        const x = penX - (k - m.k) * STEP;
        ctx.strokeStyle = colors.accent;
        ctx.globalAlpha = 0.65;
        ctx.beginPath(); ctx.moveTo(x, 14); ctx.lineTo(x, H - 6); ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.fillStyle = colors.accent;
        ctx.fillText(m.label, x, 10);
      }

      // the trace
      ctx.strokeStyle = colors.trace;
      ctx.lineWidth = 1.35;
      ctx.lineJoin = 'round';
      ctx.beginPath();
      let lastY = mid;
      for (let i = 0; i < N; i++) {
        const v = buf[(head + i) % N];
        const x = penX - (N - 1 - i) * STEP;
        const y = mid - Math.tanh(v) * amp;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        lastY = y;
      }
      ctx.stroke();

      // fade older history into the page (erase toward the left edge)
      const fw = Math.min(160, W * 0.2);
      const fade = ctx.createLinearGradient(0, 0, fw, 0);
      fade.addColorStop(0, 'rgba(0,0,0,1)');
      fade.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.globalCompositeOperation = 'destination-out';
      ctx.fillStyle = fade;
      ctx.fillRect(0, 0, fw, H);
      ctx.globalCompositeOperation = 'source-over';

      // pen
      ctx.fillStyle = colors.accent;
      ctx.beginPath(); ctx.arc(penX, lastY, 3.5, 0, TAU); ctx.fill();
      ctx.globalAlpha = 0.18;
      ctx.beginPath(); ctx.arc(penX, lastY, 9, 0, TAU); ctx.fill();
      ctx.globalAlpha = 1;
    }

    function frame(now) {
      if (!running) return;
      buf[head] = nextSample();
      head = (head + 1) % N;
      if (now > nextAuto && now - lastUser > 9000) {
        quake(2 + rand() * 1.6, false);
        nextAuto = now + 9000 + rand() * 7000;
      }
      draw();
      requestAnimationFrame(frame);
    }

    const start = () => {
      if (running || reduceMotion || !visible || document.hidden) return;
      running = true; requestAnimationFrame(frame);
    };
    const stop = () => { running = false; };

    readColors();
    resize();
    onColorsChange(() => { readColors(); draw(); });
    new ResizeObserver(() => resize()).observe(canvas);

    if (reduceMotion) {
      // Static snapshot: record a small event into the buffer once.
      quake(3.4, false);
      for (let i = 0; i < N * 0.6; i++) { buf[head] = nextSample(); head = (head + 1) % N; }
      if (readout) readout.textContent = 'STN SJTU · recorded event';
      draw();
    } else {
      nextAuto = performance.now() + 1400;
      const hero = document.querySelector('.hero');
      let lx = null, ly = null;
      hero.addEventListener('pointermove', (e) => {
        if (lx !== null) {
          const d = Math.hypot(e.clientX - lx, e.clientY - ly);
          excite = Math.min(0.9, excite + d / 900);
        }
        lx = e.clientX; ly = e.clientY;
      }, { passive: true });
      hero.addEventListener('pointerleave', () => { lx = ly = null; });
      canvas.addEventListener('click', () => {
        lastUser = performance.now();
        quake(3 + rand() * 2.2, true);
      });
      new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? start() : stop(); }).observe(canvas);
      document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
      start();
    }
  }

  /* ---------- research-card glyphs: one stylised trace per theme ---------- */
  const glyphs = document.querySelectorAll('.interest__trace');
  const glyphShapes = {
    // monitoring: quiet noise with a train of small detected events
    1: (x, r) => 0.08 * (r() - 0.5) + [0.28, 0.52, 0.76].reduce((s, c, j) => {
      const t = (x - c) * 60;
      return s + (t > 0 ? (0.35 + j * 0.12) * Math.exp(-t / 4) * Math.sin(t * 1.9) : 0);
    }, 0),
    // large earthquake: P, then a big S with long coda
    2: (x, r) => {
      const tp = (x - 0.18) * 80, ts = (x - 0.36) * 80;
      let v = 0.05 * (r() - 0.5);
      if (tp > 0) v += 0.25 * Math.exp(-tp / 10) * Math.sin(tp * 1.6);
      if (ts > 0) v += 0.95 * (1 - Math.exp(-ts / 2)) * Math.exp(-ts / 22) * (Math.sin(ts * 0.9) + 0.4 * (r() - 0.5));
      return v;
    },
    // inversion: a dispersed surface-wave train (frequency rises with time)
    3: (x) => {
      const t = Math.max(0, x - 0.1);
      const env = Math.exp(-Math.pow((x - 0.5) / 0.24, 2));
      return 0.8 * env * Math.sin(TAU * (4 * t + 14 * t * t));
    },
  };
  function drawGlyphs() {
    const ink = cssVar('--muted'), accent = cssVar('--accent');
    glyphs.forEach((c) => {
      if (!c.clientWidth) return;
      const { ctx: g, w, h } = fitCanvas(c);
      const seed = Number(c.dataset.seed) || 1;
      const shape = glyphShapes[seed] || glyphShapes[1];
      const r = mulberry32(seed * 977);
      const n = Math.max(60, Math.floor(w / 1.5));
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const x = i / n;
        pts.push([x * w, h / 2 - Math.tanh(shape(x, r)) * h * 0.45]);
      }
      const grad = g.createLinearGradient(0, 0, w, 0);
      grad.addColorStop(0, ink);
      grad.addColorStop(0.55, ink);
      grad.addColorStop(1, accent);
      g.strokeStyle = grad;
      g.lineWidth = 1.4;
      g.lineJoin = 'round';
      g.beginPath();
      pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
      g.stroke();
    });
  }
  drawGlyphs();
  onColorsChange(drawGlyphs);
  if (glyphs.length) new ResizeObserver(drawGlyphs).observe(glyphs[0].parentElement.parentElement);
})();
