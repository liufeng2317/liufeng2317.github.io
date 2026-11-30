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

  /* ---------- featured publications carousel ---------- */
  const track = document.querySelector('.carousel__track');
  if (track) {
    const slides = [...track.querySelectorAll('.paper')];
    const tabs = [...document.querySelectorAll('.carousel__tab')];
    const count = document.querySelector('.carousel__count b');
    let current = 0, target = null, targetTimer = 0;
    const pad = (i) => String(i + 1).padStart(2, '0');
    const mark = (i) => {
      if (i === current) return;
      current = i;
      tabs.forEach((t, k) => {
        t.classList.toggle('is-active', k === i);
        t.setAttribute('aria-selected', String(k === i));
      });
      if (count) count.textContent = pad(i);
    };
    const step = () => (slides.length > 1 ? slides[1].offsetLeft - slides[0].offsetLeft : 1);
    const nearest = () => Math.max(0, Math.min(slides.length - 1, Math.round(track.scrollLeft / step())));
    const settle = () => { target = null; mark(nearest()); };
    const go = (i) => {
      i = (i + slides.length) % slides.length;  // wrap around at both ends
      const far = Math.abs(i - current) > 2;     // long jumps (e.g. wrapping) switch instantly
      track.scrollTo({ left: slides[i].offsetLeft - slides[0].offsetLeft, behavior: reduceMotion || far ? 'instant' : 'smooth' });
      mark(i);
      // Ignore intermediate positions while the smooth scroll passes other slides.
      target = i;
      clearTimeout(targetTimer);
      targetTimer = setTimeout(settle, 1600);
    };
    tabs.forEach((t) => t.addEventListener('click', () => go(Number(t.dataset.index))));
    document.querySelectorAll('.carousel__btn').forEach((b) => b.addEventListener('click', () => go(current + Number(b.dataset.step))));
    const onKey = (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        go(current + (e.key === 'ArrowRight' ? 1 : -1));
      }
    };
    track.addEventListener('keydown', onKey);
    tabs.forEach((t) => t.addEventListener('keydown', onKey));
    // Keep tabs in sync when the track is swiped or scrolled directly.
    let ticking = false;
    track.addEventListener('scroll', () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        ticking = false;
        const i = nearest();
        if (target !== null) {
          if (i !== target) return;
          target = null;
        }
        mark(i);
      });
    }, { passive: true });
    track.addEventListener('scrollend', () => { clearTimeout(targetTimer); settle(); });
  }

  /* ---------- GitHub stars ---------- */
  const starIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.5l2.94 5.96 6.56.95-4.75 4.63 1.12 6.54L12 17.5l-5.87 3.08 1.12-6.54L2.5 9.41l6.56-.95z"/></svg>';
  const starEls = document.querySelectorAll('.stars[data-repo]');
  const repos = [...new Set([...starEls].map((el) => el.dataset.repo))];
  const loadStars = async (repo) => {
    const key = 'stars:' + repo;
    let count = null;
    try { count = sessionStorage.getItem(key); } catch (e) { /* storage unavailable */ }
    if (count === null) {
      try {
        const res = await fetch('https://api.github.com/repos/' + repo);
        if (!res.ok) return null;
        count = String((await res.json()).stargazers_count);
        try { sessionStorage.setItem(key, count); } catch (e) { /* storage unavailable */ }
      } catch (e) { return null; }
    }
    starEls.forEach((el) => {
      if (el.dataset.repo === repo) {
        el.innerHTML = starIcon + count;
        el.title = count + ' stars on GitHub';
      }
    });
    return Number(count);
  };
  Promise.all(repos.map(loadStars)).then((counts) => {
    // Total for the Open source header, shown only when every project loaded.
    const total = document.querySelector('.repos__total');
    const projectRepos = new Set([...document.querySelectorAll('.repo .stars')].map((el) => el.dataset.repo));
    const own = counts.filter((n, i) => projectRepos.has(repos[i]));
    if (total && own.length && own.every((n) => n !== null)) {
      total.querySelector('b').textContent = own.reduce((a, b) => a + b, 0);
      total.hidden = false;
    }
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
    let running = false, visible = true, lastUser = -Infinity, nextAuto = 0, readoutTimer = 0, eventId = 0;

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
      // Markers are the known injection times of this synthetic event's phases, not detections.
      const id = eventId++;
      events.push({ k0: k, sp, A, ph: [rand() * TAU, rand() * TAU, rand() * TAU, rand() * TAU] });
      markers.push({ k: k, label: 'P', id }, { k: k + sp, label: 'S', id });
      const spSec = sp * DT;
      if (readout) {
        readout.textContent = `${fromUser ? 'your quake' : 'synthetic event'} · M${mag.toFixed(1)} · S−P ${spSec.toFixed(1)} s · Δ≈${Math.round(8 * spSec)} km`;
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
      const pairs = {};
      for (const m of markers) {
        if (m.k > k) continue;
        const x = penX - (k - m.k) * STEP;
        (pairs[m.id] = pairs[m.id] || {})[m.label] = x;
        ctx.strokeStyle = colors.accent;
        ctx.globalAlpha = 0.65;
        ctx.beginPath(); ctx.moveTo(x, 28); ctx.lineTo(x, H - 6); ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.fillStyle = colors.accent;
        ctx.fillText(m.label, x, 10);
      }
      // Bracket joining each event's P and S, staggered so overlapping events stay readable.
      for (const [id, pr] of Object.entries(pairs)) {
        if (pr.P === undefined || pr.S === undefined) continue;
        const y = 17 + (id % 2) * 6;
        ctx.strokeStyle = colors.accent;
        ctx.globalAlpha = 0.55;
        ctx.beginPath(); ctx.moveTo(pr.P, y + 3); ctx.lineTo(pr.P, y); ctx.lineTo(pr.S, y); ctx.lineTo(pr.S, y + 3); ctx.stroke();
        ctx.globalAlpha = 1;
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
      // Automatic events wait until the previous one's coda has died down, so they never overlap.
      const quiet = events.every((ev) => k - ev.k0 > ev.sp + 220);
      if (now > nextAuto && now - lastUser > 9000 && quiet) {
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
      if (readout) readout.textContent = 'recorded event';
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

  /* ---------- research-card glyphs: one small diagram per theme ---------- */
  const glyphs = document.querySelectorAll('.interest__trace');

  function strokeTrace(g, fn, w, h, x0 = 0, x1 = 1) {
    const n = Math.max(60, Math.floor(((x1 - x0) * w) / 1.5));
    g.beginPath();
    for (let i = 0; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n;
      const y = h / 2 - Math.tanh(fn(x)) * h * 0.42;
      i ? g.lineTo(x * w, y) : g.moveTo(x * w, y);
    }
    g.stroke();
  }

  const glyphDraw = {
    // Monitoring: continuous record with small events, each flagged by a detection pick.
    MON(g, w, h, c) {
      const r = mulberry32(11);
      const noise = Array.from({ length: 400 }, () => r() - 0.5);
      const events = [[0.2, 0.5], [0.47, 0.9], [0.74, 0.65]];
      const fn = (x) => 0.07 * noise[Math.floor(x * 399)] + events.reduce((v, [t0, a]) => {
        const t = (x - t0) * 75;
        return v + (t > 0 ? a * (1 - Math.exp(-t)) * Math.exp(-t / 5) * Math.sin(t * 1.7) : 0);
      }, 0);
      g.strokeStyle = c.ink; g.lineWidth = 1.3;
      strokeTrace(g, fn, w, h);
      g.strokeStyle = c.accent; g.fillStyle = c.accent; g.lineWidth = 1;
      events.forEach(([t0]) => {
        const x = Math.round(t0 * w) + 0.5;
        g.globalAlpha = 0.55;
        g.beginPath(); g.moveTo(x, 9); g.lineTo(x, h - 2); g.stroke();
        g.globalAlpha = 1;
        g.beginPath(); g.moveTo(x - 3.5, 1.5); g.lineTo(x + 3.5, 1.5); g.lineTo(x, 7); g.closePath(); g.fill();
      });
    },

    // Inversion: synthetic (dashed) converging onto observed (solid) data.
    INV(g, w, h, c) {
      const wave = (x, shift = 0, amp = 1) => {
        const u = x - shift;
        return amp * 0.95 * Math.exp(-Math.pow((u - 0.5) / 0.26, 2)) * Math.sin(TAU * 5.5 * u);
      };
      g.strokeStyle = c.ink; g.lineWidth = 1.4;
      strokeTrace(g, (x) => wave(x), w, h);
      g.strokeStyle = c.accent; g.lineWidth = 1.4; g.setLineDash([3, 2.5]);
      strokeTrace(g, (x) => wave(x, 0.075 * Math.pow(1 - x, 1.6), 0.55 + 0.45 * x), w, h);
      g.setLineDash([]);
    },

    // AI4Science: a waveform feeding a small network; one active path to the output.
    AI(g, w, h, c) {
      const pad = 6;
      const ys = (n) => Array.from({ length: n }, (_, i) => pad + ((h - 2 * pad) * (i + 0.5)) / n);
      const layers = [[0.4, ys(3)], [0.6, ys(4)], [0.8, ys(3)]].map(([x, col]) => col.map((y) => [x * w, y]));
      const out = [0.95 * w, h / 2];
      const inEnd = [0.25 * w, h / 2];
      const active = [1, 2, 0];
      const line = (a, b) => { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); };

      // input waveform
      g.strokeStyle = c.ink; g.lineWidth = 1.3;
      strokeTrace(g, (x) => 0.75 * Math.exp(-Math.pow((x - 0.12) / 0.07, 2)) * Math.sin(TAU * 14 * x), w, h, 0, 0.25);

      // edges
      g.lineWidth = 0.8; g.strokeStyle = c.ink; g.globalAlpha = 0.28;
      layers[0].forEach((n) => line(inEnd, n));
      for (let l = 0; l < layers.length - 1; l++) layers[l].forEach((a) => layers[l + 1].forEach((b) => line(a, b)));
      layers[2].forEach((n) => line(n, out));
      g.globalAlpha = 1;

      // highlighted path
      g.strokeStyle = c.accent; g.lineWidth = 1.4;
      const path = [inEnd, ...active.map((k, l) => layers[l][k]), out];
      g.beginPath(); path.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();

      // nodes
      g.lineWidth = 1.2;
      layers.forEach((col, l) => col.forEach((n, k) => {
        g.beginPath(); g.arc(n[0], n[1], 3.2, 0, TAU);
        g.fillStyle = k === active[l] ? c.accent : c.surface; g.fill();
        g.strokeStyle = k === active[l] ? c.accent : c.ink; g.stroke();
      }));
      g.beginPath(); g.arc(out[0], out[1], 4.2, 0, TAU); g.fillStyle = c.accent; g.fill();
    },
  };

  function drawGlyphs() {
    const colors = { ink: cssVar('--muted'), accent: cssVar('--accent'), surface: cssVar('--surface') };
    glyphs.forEach((cv) => {
      if (!cv.clientWidth) return;
      const { ctx: g, w, h } = fitCanvas(cv);
      g.lineJoin = 'round'; g.lineCap = 'round';
      (glyphDraw[cv.dataset.glyph] || glyphDraw.MON)(g, w, h, colors);
    });
  }
  drawGlyphs();
  onColorsChange(drawGlyphs);
  if (glyphs.length) new ResizeObserver(drawGlyphs).observe(glyphs[0].parentElement.parentElement);
})();
