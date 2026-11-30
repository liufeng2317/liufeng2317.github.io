#!/usr/bin/env python3
"""Draw the schematic cover images for the featured papers (images/papers/*.png).

The curves are illustrative, not samples from the datasets. SVGs are rendered with
headless Chromium so the site's self-hosted fonts are used:

    pip install playwright && python -m playwright install chromium
    python3 scripts/make_covers.py
"""
import math, random, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "papers"
FONTS = (ROOT / "assets" / "fonts").as_uri()
INK, MUTED, LINE, BG = "#17181b", "#6b6d72", "#dcd6c9", "#fbfaf6"
ACCENT, COOL, OLIVE = "#d1431a", "#23708a", "#7a6a12"
W, H = 1600, 900
TAU = 2 * math.pi

def head(title, subtitle):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<style>
@font-face {{ font-family: IS; src: url("{FONTS}/instrument-serif.woff2"); }}
@font-face {{ font-family: IN; src: url("{FONTS}/inter-var.woff2"); font-weight: 400 700; }}
@font-face {{ font-family: JM; src: url("{FONTS}/jetbrains-mono-var.woff2"); font-weight: 400 500; }}
.t {{ font-family: IS, Georgia, serif; fill: {INK}; }}
.m {{ font-family: JM, monospace; fill: {MUTED}; letter-spacing: .08em; }}
.s {{ font-family: IN, sans-serif; fill: {INK}; }}
</style>

<text class="t" x="80" y="150" font-size="104">{title}</text>
<text class="m" x="84" y="200" font-size="22">{subtitle}</text>
'''

def path(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)

def panel(x, y, w, h, xl, yl):
    """Axes box with mono labels."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
            f'<text class="m" x="{x + w/2}" y="{y + h + 30}" font-size="15" text-anchor="middle">{xl}</text>'
            f'<text class="m" x="{x - 14}" y="{y + h/2}" font-size="15" text-anchor="middle" transform="rotate(-90 {x - 14} {y + h/2})">{yl}</text>')

def vs_profile(rng, kind):
    """Return list of (vs, depth) in unit square: vs in [0,1], depth in [0,1] downward."""
    if kind == "shallow":     # few layers, strong steps
        n = rng.randint(3, 6); ds = sorted(rng.random() for _ in range(n - 1))
        v = rng.uniform(.08, .3); pts = [(v, 0)]
        for d in ds:
            pts.append((v, d)); v = min(.95, v + rng.uniform(.04, .25)); pts.append((v, d))
        pts.append((v, 1)); return pts
    if kind == "deep":        # crust + mantle: low-velocity crust, Moho jump, gentle gradient
        moho = rng.uniform(.12, .28); v0 = rng.uniform(.15, .3)
        pts = [(v0, 0), (v0, moho * .45), (v0 + .12, moho * .45), (v0 + .12, moho)]
        v = rng.uniform(.6, .72); pts.append((v, moho))
        for i in range(1, 11):
            d = moho + (1 - moho) * i / 10; pts.append((min(.97, v + .2 * (i / 10) ** .7 + rng.uniform(-.02, .02)), d))
        return pts
    # real: smoother, noisier
    pts, v = [], rng.uniform(.1, .25)
    for i in range(41):
        d = i / 40; v = min(.95, v + rng.uniform(0, .045) * (1.2 - d)); pts.append((v, d))
    return pts

def disp_curve(rng, group=False):
    """Monotone-ish dispersion curve, unit square: period in [0,1] -> velocity in [0,1]."""
    a, b, c = rng.uniform(.35, .6), rng.uniform(2.5, 6), rng.uniform(.05, .2)
    pts = []
    for i in range(61):
        p = i / 60
        v = c + a * (1 - math.exp(-b * p)) + .15 * p
        if group:
            v = c * .7 + a * (1 - math.exp(-b * .8 * p)) - .08 * math.exp(-((p - .25) / .1) ** 2) + .18 * p
        pts.append((p, max(0, min(1, v))))
    return pts

def openswi():
    rng = random.Random(7)
    s = head("OpenSWI", "BENCHMARK DATASET · SURFACE-WAVE DISPERSION INVERSION")
    cols = [("Shallow", "~3 km", "22.1 M", "samples", "shallow", ACCENT),
            ("Deep", "~300 km", "1.26 M", "samples", "deep", COOL),
            ("Real", "observed", "Long Beach", "+ CSRM", "real", OLIVE)]
    cw, gap, x0, top = 430, 55, 110, 300
    for k, (name, depth, num, unit, kind, col) in enumerate(cols):
        x = x0 + k * (cw + gap)
        s += f'<circle cx="{x + 8}" cy="{top - 32}" r="8" fill="{col}"/>'
        s += f'<text class="s" x="{x + 26}" y="{top - 24}" font-size="30" font-weight="600">{name}</text>'
        s += f'<text class="m" x="{x + cw}" y="{top - 24}" font-size="17" text-anchor="end">{depth}</text>'
        # Vs profiles (left) and dispersion curves (right)
        pw, ph = 170, 360
        px, py = x + 28, top + 10
        s += panel(px, py, pw, ph, "Vs", "DEPTH")
        n = 26 if kind != "real" else 12
        for _ in range(n):
            pts = [(px + 8 + v * (pw - 16), py + 6 + d * (ph - 12)) for v, d in vs_profile(rng, kind)]
            s += f'<path d="{path(pts)}" fill="none" stroke="{col}" stroke-width="1.6" stroke-opacity=".28"/>'
        pts = [(px + 8 + v * (pw - 16), py + 6 + d * (ph - 12)) for v, d in vs_profile(random.Random(k + 1), kind)]
        s += f'<path d="{path(pts)}" fill="none" stroke="{INK}" stroke-width="2.4"/>'
        qx = px + pw + 45; qw = cw - pw - 75
        s += panel(qx, py, qw, ph, "PERIOD", "VELOCITY")
        for g in (False, True):
            for _ in range(n):
                pts = disp_curve(rng, g)
                if kind == "real":
                    pts = pts[::5]
                    s += "".join(f'<circle cx="{qx + 8 + p * (qw - 16):.1f}" cy="{py + ph - 8 - v * (ph - 16):.1f}" r="2.6" fill="{INK if not g else col}" fill-opacity=".45"/>' for p, v in pts)
                else:
                    pp = [(qx + 8 + p * (qw - 16), py + ph - 8 - v * (ph - 16)) for p, v in pts]
                    s += f'<path d="{path(pp)}" fill="none" stroke="{INK if not g else col}" stroke-width="1.4" stroke-opacity="{.16 if not g else .3}"' + (' stroke-dasharray="5 4"' if g else '') + '/>'
        # count
        s += f'<text class="t" x="{x + 28}" y="{top + ph + 120}" font-size="64">{num}</text>'
        s += f'<text class="m" x="{x + 30}" y="{top + ph + 156}" font-size="17">{unit.upper()}</text>'
    # legend
    s += f'<line x1="1110" y1="140" x2="1150" y2="140" stroke="{INK}" stroke-width="2" stroke-opacity=".6"/><text class="m" x="1162" y="146" font-size="17">PHASE VELOCITY</text>'
    s += f'<line x1="1110" y1="178" x2="1150" y2="178" stroke="{ACCENT}" stroke-width="2" stroke-dasharray="5 4"/><text class="m" x="1162" y="184" font-size="17">GROUP VELOCITY</text>'
    return s + "</svg>"

def dispformer():
    rng = random.Random(3)
    s = head("DispFormer", "PRETRAINED TRANSFORMER · DISPERSION-CURVE INVERSION")
    # left: dispersion curves of different lengths, sampled into tokens
    px, py, pw, ph = 110, 300, 380, 360
    s += panel(px, py, pw, ph, "PERIOD", "VELOCITY")
    spans = [(0, 1), (.15, .7), (.35, .95)]
    cols = [INK, COOL, ACCENT]
    for (a, b), col in zip(spans, cols):
        base = disp_curve(rng)
        pts = [(p, v) for p, v in base if a <= p <= b]
        pp = [(px + 10 + p * (pw - 20), py + ph - 10 - v * (ph - 20)) for p, v in pts]
        s += f'<path d="{path(pp)}" fill="none" stroke="{col}" stroke-width="2.2"/>'
        s += "".join(f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" fill="{BG}" stroke="{col}" stroke-width="1.8"/>' for x, y in pp[::6])
    s += f'<text class="m" x="{px}" y="{py - 24}" font-size="17">ANY-LENGTH INPUT</text>'
    # token strip -> transformer
    tx, ty = 560, 330
    s += f'<text class="m" x="{tx}" y="{py - 24}" font-size="17">TOKENS</text>'
    for i in range(9):
        col = [INK, COOL, ACCENT][i % 3]
        s += f'<rect x="{tx}" y="{ty + i * 34}" width="44" height="24" rx="5" fill="{BG}" stroke="{col}" stroke-width="2"/>'
    # transformer block with attention arcs
    bx, by, bw, bh = 680, 300, 330, 360
    s += f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="22" fill="#f3f0e8" stroke="{INK}" stroke-width="2"/>'
    for j in range(3):
        ly = by + 78 + j * 92
        s += f'<rect x="{bx + 30}" y="{ly}" width="{bw - 60}" height="70" rx="12" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>'
        s += f'<text class="m" x="{bx + bw / 2}" y="{ly + 41}" font-size="16" text-anchor="middle">{["SELF-ATTENTION", "FEED-FORWARD", "SELF-ATTENTION"][j]}</text>'
    nodes = [(bx + 52 + i * 37.5, by + 64) for i in range(7)]
    for i in range(len(nodes)):
        for k2 in range(i + 1, len(nodes)):
            if rng.random() < .45:
                (x1, y1), (x2, _) = nodes[i], nodes[k2]
                s += f'<path d="M{x1},{y1} Q{(x1 + x2) / 2},{y1 - 12 - (x2 - x1) * .16} {x2},{y1}" fill="none" stroke="{ACCENT}" stroke-width="1.5" stroke-opacity=".55"/>'
    s += "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{ACCENT}"/>' for x, y in nodes)
    s += f'<text class="m" x="{bx + bw / 2}" y="{by + bh + 34}" font-size="17" text-anchor="middle">PHYSICS-CONSTRAINED</text>'
    # arrows
    for x1, x2 in ((500, 548), (612, 668), (1022, 1080)):
        s += f'<path d="M{x1},{py + ph / 2} L{x2},{py + ph / 2}" stroke="{INK}" stroke-width="2.4"/><path d="M{x2},{py + ph / 2} l-12,-7 v14 z" fill="{INK}"/>'
    # output Vs profile
    ox, oy, ow, oh = 1110, 300, 380, 360
    s += panel(ox, oy, ow, oh, "Vs", "DEPTH")
    s += f'<text class="m" x="{ox}" y="{py - 24}" font-size="17">VELOCITY PROFILE</text>'
    truth = vs_profile(random.Random(21), "deep")
    s += f'<path d="{path([(ox + 12 + v * (ow - 24), oy + 8 + d * (oh - 16)) for v, d in truth])}" fill="none" stroke="{INK}" stroke-width="2.4"/>'
    pred = [(min(.98, v + .025 * math.sin(d * 19)), d) for v, d in truth]
    s += f'<path d="{path([(ox + 12 + v * (ow - 24), oy + 8 + d * (oh - 16)) for v, d in pred])}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="7 5"/>'
    # workflow chips
    cy = 760
    for i, (label, col) in enumerate((("PRETRAIN", INK), ("ZERO-SHOT", COOL), ("FEW-SHOT", ACCENT))):
        cx = 110 + i * 300
        s += f'<rect x="{cx}" y="{cy}" width="230" height="64" rx="32" fill="{BG}" stroke="{col}" stroke-width="2"/>'
        s += f'<text class="m" x="{cx + 115}" y="{cy + 40}" font-size="19" text-anchor="middle" style="fill:{col}">{label}</text>'
        if i < 2:
            s += f'<path d="M{cx + 238},{cy + 32} L{cx + 290},{cy + 32}" stroke="{MUTED}" stroke-width="2"/><path d="M{cx + 292},{cy + 32} l-11,-6 v12 z" fill="{MUTED}"/>'
    s += f'<text class="m" x="1010" y="{cy + 40}" font-size="17">SYNTHETIC → REAL DATA</text>'
    s += f'<line x1="1110" y1="140" x2="1150" y2="140" stroke="{INK}" stroke-width="2.4"/><text class="m" x="1162" y="146" font-size="17">REFERENCE</text>'
    s += f'<line x1="1110" y1="178" x2="1150" y2="178" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="7 5"/><text class="m" x="1162" y="184" font-size="17">PREDICTION</text>'
    return s + "</svg>"

RAMP = ["#f2e9d8", "#e3cda4", "#c9a173", "#8e917b", "#3f7484", "#1f4e60"]


def ramp(v):
    """Map v in [0, 1] onto the earth-tone ramp (light = slow, dark = fast)."""
    v = max(0.0, min(1.0, v)) * (len(RAMP) - 1)
    i = min(int(v), len(RAMP) - 2); t = v - i
    a, b = (tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in (RAMP[i], RAMP[i + 1]))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def arrow(x1, y, x2, color=INK):
    return f'<path d="M{x1},{y} L{x2},{y}" stroke="{color}" stroke-width="2.4"/><path d="M{x2},{y} l-12,-7 v14 z" fill="{color}"/>'


def ad_chip(cx, cy, label):
    """Badge on the gradient loop: a tiny computational graph (forward black, backward red) plus a label."""
    w, h = 132 + len(label) * 12.3, 58
    x, y = cx - w / 2, cy - h / 2
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{BG}" stroke="{ACCENT}" stroke-width="2"/>'
    gx, gy = x + 26, cy
    nodes = [(gx, gy), (gx + 30, gy - 13), (gx + 30, gy + 13), (gx + 60, gy)]
    for a, b in ((0, 1), (0, 2), (1, 3), (2, 3)):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        s += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="1.6"/>'
    s += f'<path d="M{gx + 60},{gy + 6} Q{gx + 30},{gy + 30} {gx},{gy + 6}" fill="none" stroke="{ACCENT}" stroke-width="1.6" stroke-dasharray="3 3"/>'
    s += f'<path d="M{gx},{gy + 6} l7,3 l-2,-7 z" fill="{ACCENT}"/>'
    s += "".join(f'<circle cx="{nx}" cy="{ny}" r="5" fill="{BG}" stroke="{INK}" stroke-width="1.6"/>' for nx, ny in nodes)
    s += f'<text class="m" x="{gx + 84}" y="{cy + 7}" font-size="19" style="fill:{ACCENT};font-weight:500">{label}</text>'
    return s


def misfit_card(cx, cy):
    """Small card with a decreasing loss curve, showing the inversion converges."""
    w, h = 230, 110
    x, y = cx - w / 2, cy - h / 2
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{BG}" stroke="{ACCENT}" stroke-width="2"/>'
    s += f'<text class="m" x="{x + 16}" y="{y + 26}" font-size="15" style="fill:{ACCENT}">MISFIT L</text>'
    s += f'<text class="m" x="{x + w - 16}" y="{y + 26}" font-size="13" text-anchor="end">ITERATION →</text>'
    ax, ay, aw, ah = x + 18, y + 38, w - 36, h - 52
    s += f'<path d="M{ax},{ay} V{ay + ah} H{ax + aw}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    rng = random.Random(5)
    pts = [(ax + 4 + i / 30 * (aw - 8), ay + ah - 4 - (.06 + .9 * math.exp(-i / 5.5) + .03 * rng.random()) * (ah - 8)) for i in range(31)]
    s += f'<path d="{path(pts)}" fill="none" stroke="{ACCENT}" stroke-width="2.2"/>'
    s += f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.5" fill="{ACCENT}"/>'
    return s


def ricker(t, f=14):
    a = (math.pi * f * t) ** 2
    return (1 - 2 * a) * math.exp(-a)


def adfwi():
    s = head("ADFWI", "AUTOMATIC-DIFFERENTIATION FULL-WAVEFORM INVERSION")
    s += f'<text class="m" x="1110" y="146" font-size="17">ACOUSTIC · ELASTIC · ANISOTROPIC</text>'
    s += f'<text class="m" x="1110" y="184" font-size="17">PYTORCH · CPU / GPU</text>'
    top, ph, pw = 300, 340, 380
    xs = (110, 610, 1110)
    # 1) velocity model: folded layers + a fast anomaly
    x0 = xs[0]; nx, nz = 96, 86
    s += f'<text class="m" x="{x0}" y="{top - 24}" font-size="17">MODEL m = (Vp, Vs, ρ)</text><g shape-rendering="crispEdges">'
    for i in range(nx):
        for j in range(nz):
            x, z = (i + .5) / nx, (j + .5) / nz
            zz = z + .07 * math.sin(TAU * 1.2 * x + .6)
            v = .12 + math.floor(zz * 5) / 5 * .8
            if ((x - .64) / .16) ** 2 + ((z - .7) / .11) ** 2 < 1:
                v = 1
            s += f'<rect x="{x0 + i * pw / nx:.2f}" y="{top + j * ph / nz:.2f}" width="{pw / nx + .6:.2f}" height="{ph / nz + .6:.2f}" fill="{ramp(v)}"/>'
    s += f'</g><rect x="{x0}" y="{top}" width="{pw}" height="{ph}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    # 2) forward modelling: wavefronts and a reflection
    x1 = xs[1]; sx, sy, iy = x1 + pw / 2, top + 14, top + ph * .62
    s += f'<text class="m" x="{x1}" y="{top - 24}" font-size="17">FORWARD MODELING</text>'
    s += f'<clipPath id="wf"><rect x="{x1}" y="{top}" width="{pw}" height="{ph}"/></clipPath>'
    s += f'<clipPath id="up"><rect x="{x1}" y="{top}" width="{pw}" height="{iy - top}"/></clipPath>'
    s += f'<rect x="{x1}" y="{top}" width="{pw}" height="{ph}" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>'
    s += f'<line x1="{x1}" y1="{iy}" x2="{x1 + pw}" y2="{iy}" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 5"/><g clip-path="url(#wf)">'
    for k, r in enumerate((60, 110, 160, 210, 260)):
        col = ACCENT if k % 2 == 0 else COOL
        s += f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="none" stroke="{col}" stroke-width="2.2" stroke-opacity="{.95 - k * .15:.2f}"/>'
    s += '</g><g clip-path="url(#up)">'
    for k, r in enumerate((iy - sy + 60, iy - sy + 110)):
        s += f'<circle cx="{sx}" cy="{2 * iy - sy}" r="{r}" fill="none" stroke="{INK}" stroke-width="1.6" stroke-opacity="{.45 - k * .15:.2f}" stroke-dasharray="4 4"/>'
    s += '</g>'
    s += "".join(f'<path d="M{x1 + 18 + i * (pw - 36) / 13:.1f},{top + 4} l-6,-0 l6,10 l6,-10 z" fill="{INK}" fill-opacity=".55"/>' for i in range(14))
    s += f'<path d="M{sx},{sy - 9} l3,6 6,1 -4.5,4.5 1,6.5 -5.5,-3 -5.5,3 1,-6.5 -4.5,-4.5 6,-1 z" fill="{ACCENT}"/>'
    sy0 = top + ph - 74
    s += f'<rect x="{x1 + .75}" y="{sy0}" width="{pw - 1.5}" height="{top + ph - sy0 - .75}" fill="{BG}"/>'
    s += f'<line x1="{x1}" y1="{sy0}" x2="{x1 + pw}" y2="{sy0}" stroke="{LINE}" stroke-width="1.5"/>'
    labels = ["u₀", "u₁", "u₂", "…", "uₙ"]
    ux = [x1 + 44 + k * (pw - 88) / 4 for k in range(5)]
    uy = sy0 + 30
    for k in range(4):
        s += f'<line x1="{ux[k] + 15}" y1="{uy}" x2="{ux[k + 1] - 19}" y2="{uy}" stroke="{INK}" stroke-width="1.6"/><path d="M{ux[k + 1] - 15},{uy} l-8,-4.5 v9 z" fill="{INK}"/>'
        s += f'<path d="M{ux[k + 1] - 6},{uy + 14} Q{(ux[k] + ux[k + 1]) / 2},{uy + 34} {ux[k] + 6},{uy + 14}" fill="none" stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="3 3"/>'
    for k, lab in enumerate(labels):
        if lab == "…":
            s += f'<text class="m" x="{ux[k]}" y="{uy + 6}" font-size="18" text-anchor="middle" style="fill:{INK}">…</text>'
        else:
            s += f'<circle cx="{ux[k]}" cy="{uy}" r="15" fill="{BG}" stroke="{INK}" stroke-width="1.6"/>'
            s += f'<text class="m" x="{ux[k]}" y="{uy + 5}" font-size="14" text-anchor="middle" style="fill:{INK};letter-spacing:0">{lab}</text>'
    # 3) shot gather: left observed, right synthetic
    x2 = xs[2]; ntr, nt = 26, 160
    s += f'<text class="m" x="{x2}" y="{top - 24}" font-size="17">OBSERVED | SYNTHETIC</text>'
    s += f'<rect x="{x2}" y="{top}" width="{pw}" height="{ph}" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>'
    s += f'<line x1="{x2 + pw / 2}" y1="{top}" x2="{x2 + pw / 2}" y2="{top + ph}" stroke="{LINE}" stroke-width="1.5"/>'
    dx = (pw - 30) / (ntr - 1)
    for i in range(ntr):
        off = (i - (ntr - 1) / 2) / ((ntr - 1) / 2)
        syn = off > 0
        shift = .025 if syn else 0
        arrivals = [(abs(off) * .55 + .04, .8)] + [(math.sqrt(t0 ** 2 + (off * .45) ** 2) + shift * (k + 1), a)
                                                    for k, (t0, a) in enumerate(((.3, .9), (.52, .7), (.76, .55)))]
        cx = x2 + 15 + i * dx
        pts = []
        for j in range(nt + 1):
            t = j / nt
            amp = sum(a * ricker(t - ta) for ta, a in arrivals)
            pts.append((cx + amp * dx * .9, top + 6 + t * (ph - 12)))
        s += f'<path d="{path(pts)}" fill="none" stroke="{ACCENT if syn else INK}" stroke-width="1.2" stroke-opacity=".85"/>'
    # forward arrows and the AD gradient loop back to the model
    s += arrow(xs[0] + pw + 14, top + ph / 2, xs[1] - 14) + arrow(xs[1] + pw + 14, top + ph / 2, xs[2] - 14)
    ly = top + ph + 105
    s += f'<path d="M{x2 + pw / 2},{top + ph + 12} V{ly - 55}" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    s += f'<path d="M{x2 + pw / 2 - 115},{ly} H{x0 + pw / 2} V{top + ph + 24}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    s += f'<path d="M{x0 + pw / 2},{top + ph + 12} l-7,12 h14 z" fill="{ACCENT}"/>'
    s += misfit_card(x2 + pw / 2, ly)
    s += ad_chip((x0 + pw / 2 + x2 + pw / 2 - 115) / 2, ly, "∇ AUTOGRAD · ∂L/∂m")
    return s + "</svg>"


def adsurf():
    s = head("ADsurf", "AUTOMATIC-DIFFERENTIATION MULTIMODAL SURFACE-WAVE INVERSION")
    s += f'<circle cx="1118" cy="140" r="6" fill="{ACCENT}" stroke="{BG}" stroke-width="2"/><text class="m" x="1136" y="146" font-size="17">OBSERVED MULTIMODAL PICKS</text>'
    s += f'<rect x="1108" y="170" width="22" height="14" fill="{COOL}" fill-opacity=".22"/><text class="m" x="1136" y="184" font-size="17">UNCERTAINTY</text>'
    top, ph = 300, 340
    # 1) layered model
    cx, cw = 110, 230
    layers = [(.12, .14), (.16, .26), (.18, .4), (.2, .58), (.16, .74), (.18, .9)]
    s += f'<text class="m" x="{cx}" y="{top - 24}" font-size="17">LAYERED MODEL</text>'
    y = top
    sub = "₁₂₃₄₅₆"
    for k, (h, v) in enumerate(layers):
        hh = h * ph
        s += f'<rect x="{cx}" y="{y:.1f}" width="{cw}" height="{hh:.1f}" fill="{ramp(v)}"/>'
        label = f"h{sub[k]} · Vs{sub[k]}" if k < len(layers) - 1 else f"Vs{sub[k]}  half-space"
        s += f'<text class="m" x="{cx + 14}" y="{y + hh / 2 + 6:.1f}" font-size="16" style="fill:{INK if v < .6 else BG}">{label}</text>'
        y += hh
    s += f'<rect x="{cx}" y="{top}" width="{cw}" height="{ph}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    # 2) determinant map with mode valleys
    mx, mw, nx, ny = 460, 500, 160, 110
    modes = [(0, lambda f: .18 + .62 * math.exp(-3.2 * f)),
             (.22, lambda f: .3 + .7 * math.exp(-3.4 * (f - .22))),
             (.5, lambda f: .42 + .58 * math.exp(-3.6 * (f - .5)))]
    s += f'<text class="m" x="{mx}" y="{top - 24}" font-size="17">DETERMINANT |F(c, f)|</text><g shape-rendering="crispEdges">'
    for i in range(nx):
        for j in range(ny):
            f, c = (i + .5) / nx, 1 - (j + .5) / ny
            d = min((abs(c - m(f)) for f0, m in modes if f >= f0), default=1)
            s += f'<rect x="{mx + i * mw / nx:.2f}" y="{top + j * ph / ny:.2f}" width="{mw / nx + .6:.2f}" height="{ph / ny + .6:.2f}" fill="{ramp(math.exp(-d / .03) * .95)}"/>'
    s += '</g>'
    for f0, m in modes:
        for k in range(9):
            f = f0 + .04 + k * (1 - f0 - .08) / 8
            s += f'<circle cx="{mx + f * mw:.1f}" cy="{top + (1 - m(f)) * ph:.1f}" r="5.5" fill="{ACCENT}" stroke="{BG}" stroke-width="2"/>'
    s += panel(mx, top, mw, ph, "FREQUENCY", "PHASE VELOCITY")
    # 3) Vs profile with uncertainty band
    px, pw = 1110, 380
    s += f'<text class="m" x="{px}" y="{top - 24}" font-size="17">Vs PROFILE</text>'
    s += panel(px, top, pw, ph, "Vs", "DEPTH")
    zs, vs = [0], []
    for h, v in layers:
        zs.append(zs[-1] + h); vs.append(v)
    X = lambda v: px + 20 + v * (pw - 40)
    Y = lambda z: top + 8 + z * (ph - 16)
    def steps(dv):
        pts = []
        for k, v in enumerate(vs):
            w = v + dv * (.5 + zs[k])
            pts += [(X(w), Y(zs[k])), (X(w), Y(zs[k + 1]))]
        return pts
    lo, hi = steps(-.06), steps(.06)
    s += f'<path d="{path(lo + hi[::-1])} Z" fill="{COOL}" fill-opacity=".22" stroke="none"/>'
    s += f'<path d="{path(steps(0))}" fill="none" stroke="{INK}" stroke-width="2.6"/>'
    # arrows
    s += arrow(cx + cw + 16, top + ph / 2, mx - 44) + arrow(mx + mw + 16, top + ph / 2, px - 40)
    ly = top + ph + 105
    mxc = mx + mw - 80
    s += f'<path d="M{mxc},{top + ph + 12} V{ly - 55}" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    s += f'<path d="M{mxc - 115},{ly} H{cx + cw / 2} V{top + ph + 24}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    s += f'<path d="M{cx + cw / 2},{top + ph + 12} l-7,12 h14 z" fill="{ACCENT}"/>'
    s += misfit_card(mxc, ly)
    s += ad_chip((cx + cw / 2 + mxc - 115) / 2, ly, "∇ AUTOGRAD · ∂L/∂(h, Vs)")
    return s + "</svg>"


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for name, draw in (("adfwi", adfwi), ("adsurf", adsurf), ("openswi", openswi), ("dispformer", dispformer)):
            svg = pathlib.Path(tmp) / f"{name}.svg"
            svg.write_text(draw())
            page.goto(svg.as_uri())
            page.wait_for_timeout(500)  # let the web fonts load
            page.screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            print("wrote", OUT / f"{name}.png")
        browser.close()


if __name__ == "__main__":
    main()
