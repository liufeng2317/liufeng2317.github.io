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


def raster(x, y, w, h, nx, ny, fn, colors=None):
    """Grid of rects coloured by fn(u, v) in [0, 1] (u right, v down)."""
    out = '<g shape-rendering="crispEdges">'
    for i in range(nx):
        for j in range(ny):
            val = fn((i + .5) / nx, (j + .5) / ny)
            col = colors(val) if colors else ramp(val)
            out += f'<rect x="{x + i * w / nx:.2f}" y="{y + j * h / ny:.2f}" width="{w / nx + .6:.2f}" height="{h / ny + .6:.2f}" fill="{col}"/>'
    return out + '</g>'


def box(x, y, w, h, label, stroke=INK, fill=BG, size=15, color=INK, rx=12):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            f'<text class="m" x="{x + w / 2}" y="{y + h / 2 + size * .36:.1f}" font-size="{size}" text-anchor="middle" style="fill:{color}">{label}</text>')


def link(x1, y1, x2, y2, color=INK, dash=False, head=True, width=2):
    ang = math.atan2(y2 - y1, x2 - x1)
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"' + (' stroke-dasharray="6 5"' if dash else '') + '/>'
    if head:
        a, b = ang + 2.7, ang - 2.7
        s += f'<path d="M{x2},{y2} L{x2 + 11 * math.cos(a):.1f},{y2 + 11 * math.sin(a):.1f} L{x2 + 11 * math.cos(b):.1f},{y2 + 11 * math.sin(b):.1f} z" fill="{color}"/>'
    return s


def legend(lines):
    return "".join(f'<text class="m" x="1110" y="{146 + 38 * k}" font-size="17">{t}</text>' for k, t in enumerate(lines))


def label(x, y, text):
    return f'<text class="m" x="{x}" y="{y}" font-size="17">{text}</text>'


def velocity_field(seed):
    def fn(u, v):
        vv = v + .07 * math.sin(TAU * 1.2 * u + seed)
        val = .12 + math.floor(vv * 5) / 5 * .8
        if ((u - .62) / .17) ** 2 + ((v - .68) / .12) ** 2 < 1:
            val = 1
        return val
    return fn


def drfwi():
    s = head("DRFWI", "DEEP REPARAMETERIZATION FOR FULL-WAVEFORM INVERSION")
    s += legend(["ROBUST TO NOISE · SPARSE ACQUISITION", "BUILT ON ADFWI"])
    top, ph = 300, 340
    # latent input z
    zx, zw = 110, 200
    s += label(zx, top - 24, "LATENT INPUT z")
    rng = random.Random(4)
    noise = [[rng.random() for _ in range(14)] for _ in range(10)]
    s += raster(zx, top, zw, ph, 10, 14, lambda u, v: noise[int(u * 10)][int(v * 14)], lambda t: f"#{int(235 - 90 * t):02x}{int(230 - 90 * t):02x}{int(220 - 80 * t):02x}")
    s += f'<rect x="{zx}" y="{top}" width="{zw}" height="{ph}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    # U-Net G_theta
    nx0 = 400
    s += label(nx0, top - 24, "NEURAL NETWORK G<tspan font-size=\"13\" dy=\"4\">θ</tspan>")
    heights = [250, 190, 130, 90, 130, 190, 250]
    bw, gap = 34, 44
    cy = top + 150
    xs = [nx0 + 20 + k * (bw + gap) for k in range(len(heights))]
    for k in range(3):
        a, b = xs[k] + bw / 2, xs[-1 - k] + bw / 2
        yy = cy - heights[k] / 2 - 18 - k * 6
        s += f'<path d="M{a},{cy - heights[k] / 2} V{yy} H{b} V{cy - heights[k] / 2}" fill="none" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="5 4"/>'
    for k, (x, hgt) in enumerate(zip(xs, heights)):
        s += f'<rect x="{x}" y="{cy - hgt / 2}" width="{bw}" height="{hgt}" rx="6" fill="{BG}" stroke="{ACCENT if k == 3 else INK}" stroke-width="2"/>'
        if k < len(xs) - 1:
            s += link(x + bw + 4, cy, xs[k + 1] - 6, cy, MUTED, width=1.6)
    chips = ["CNN", "U-NET", "MLP", "…"]
    for k, c in enumerate(chips):
        s += box(nx0 + 20 + k * 132, top + ph - 44, 112, 40, c, stroke=ACCENT if c == "U-NET" else LINE, color=ACCENT if c == "U-NET" else MUTED, rx=20)
    s += f'<text class="m" x="{nx0 + 20}" y="{top + ph + 26}" font-size="15">ARCHITECTURE BENCHMARK</text>'
    # multiparameter outputs (backbone-branch)
    ox = 1060
    s += label(ox, top - 24, "m = G(z) · Vp / Vs / ρ")
    for k, (name, seed) in enumerate((("ρ", 2.0), ("Vs", 1.2), ("Vp", .4))):
        x, y = ox + (2 - k) * 34, top + (2 - k) * 52
        s += raster(x, y, 340, 200, 60, 36, velocity_field(seed))
        s += f'<rect x="{x}" y="{y}" width="340" height="200" fill="none" stroke="{BG}" stroke-width="3"/>'
        s += f'<text class="t" x="{x + 14}" y="{y + 34}" font-size="30" style="fill:{BG}">{name}</text>'
    s += link(nx0 + 20 + 6 * (bw + gap) + bw + 10, cy, ox - 14, cy)
    s += link(zx + zw + 14, cy, nx0 + 6, cy)
    # gradient loop back to the network weights
    ly = top + ph + 105
    mx = ox + 210
    s += f'<path d="M{mx},{top + ph + 12} V{ly - 55}" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    tx = xs[3] + bw / 2
    s += f'<path d="M{mx - 115},{ly} H{tx} V{top + ph + 44}" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-dasharray="9 6"/>'
    s += f'<path d="M{tx},{top + ph + 34} l-7,12 h14 z" fill="{ACCENT}"/>'
    s += misfit_card(mx, ly)
    s += ad_chip((tx + mx - 115) / 2 + 20, ly, "∇ AUTOGRAD · ∂L/∂θ")
    return s + "</svg>"


def trace():
    s = head("TRACE", "MULTI-AGENT SYSTEM · AUTONOMOUS PHYSICAL REASONING FOR SEISMOLOGY")
    s += legend(["104 BENCHMARK TASKS", "RIDGECREST 2019 · SANRIKU 2025–26"])
    top, ph = 300, 340
    # continuous waveforms
    wx, ww = 110, 330
    s += label(wx, top - 24, "CONTINUOUS WAVEFORMS")
    s += f'<rect x="{wx}" y="{top}" width="{ww}" height="{ph}" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>'
    rng = random.Random(9)
    events = [(.22, .7), (.48, 1.0), (.62, .5), (.8, .8)]
    for c, chan in enumerate(("HHZ", "HHN", "HHE")):
        yc = top + 60 + c * 110
        s += f'<text class="m" x="{wx + 12}" y="{yc - 30}" font-size="13">{chan}</text>'
        pts = []
        for i in range(301):
            u = i / 300
            v = .06 * (rng.random() - .5)
            for t0, a in events:
                t = (u - t0) * 90
                if t > 0:
                    v += a * (.35 if c == 0 else .5) * math.exp(-t / 6) * math.sin(t * (2.1 - .3 * c) + c)
            pts.append((wx + 10 + u * (ww - 20), yc - math.tanh(v) * 38))
        s += f'<path d="{path(pts)}" fill="none" stroke="{INK}" stroke-width="1.3"/>'
    for t0, _ in events:
        x = wx + 10 + t0 * (ww - 20)
        s += f'<line x1="{x}" y1="{top + 14}" x2="{x}" y2="{top + ph - 10}" stroke="{ACCENT}" stroke-width="1.2" stroke-opacity=".6"/>'
    # agent
    ax, aw = 530, 470
    s += label(ax, top - 24, "AGENT")
    s += f'<rect x="{ax}" y="{top}" width="{aw}" height="{ph}" rx="22" fill="#f3f0e8" stroke="{INK}" stroke-width="2"/>'
    s += box(ax + aw / 2 - 90, top + 26, 180, 50, "PLANNER", stroke=ACCENT, color=ACCENT)
    tools = ["DETECT", "LOCATE", "ANALYZE"]
    tx = [ax + 25 + k * 135 for k in range(3)]
    for k, t in enumerate(tools):
        s += box(tx[k], top + 140, 110, 50, t)
        s += link(ax + aw / 2, top + 76, tx[k] + 55, top + 136, MUTED, width=1.6)
        s += link(tx[k] + 55, top + 190, ax + aw / 2, top + 250, MUTED, width=1.6)
    s += box(ax + aw / 2 - 100, top + 254, 200, 50, "INTERPRETER")
    s += f'<path d="M{ax + aw / 2 + 100},{top + 279} C{ax + aw - 10},{top + 279} {ax + aw - 10},{top + 51} {ax + aw / 2 + 92},{top + 51}" fill="none" stroke="{ACCENT}" stroke-width="1.8" stroke-dasharray="6 5"/>'
    s += f'<path d="M{ax + aw / 2 + 90},{top + 51} l11,-6 v12 z" fill="{ACCENT}"/>'
    s += f'<text class="m" x="{ax + aw - 26}" y="{top + 118}" font-size="13" text-anchor="end" style="fill:{ACCENT}">REVISE</text>'
    # seismicity map
    mx, mw = 1090, 400
    s += label(mx, top - 24, "SEISMICITY → INTERPRETATION")
    s += f'<rect x="{mx}" y="{top}" width="{mw}" height="{ph}" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>'
    rng = random.Random(12)
    def tcol(t):
        a = tuple(int(COOL[k:k + 2], 16) for k in (1, 3, 5)); b = tuple(int(ACCENT[k:k + 2], 16) for k in (1, 3, 5))
        return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))
    faults = [((.18, .2), (.86, .86), .55), ((.3, .74), (.66, .4), .45)]
    for (x1, y1), (x2, y2), frac in faults:
        s += f'<line x1="{mx + x1 * mw}" y1="{top + y1 * ph}" x2="{mx + x2 * mw}" y2="{top + y2 * ph}" stroke="{LINE}" stroke-width="2"/>'
    dots = []
    for k in range(260):
        (x1, y1), (x2, y2), _ = faults[0] if rng.random() < .62 else faults[1]
        t = rng.random()
        u, v = x1 + (x2 - x1) * t + rng.gauss(0, .018), y1 + (y2 - y1) * t + rng.gauss(0, .018)
        dots.append((rng.random(), u, v))
    for when, u, v in sorted(dots):
        s += f'<circle cx="{mx + u * mw:.1f}" cy="{top + v * ph:.1f}" r="3" fill="{tcol(when)}" fill-opacity=".75"/>'
    def star(x, y, r):
        pts = [(x + (r if k % 2 == 0 else r * .45) * math.cos(-math.pi / 2 + k * math.pi / 5), y + (r if k % 2 == 0 else r * .45) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
        return f'<path d="{path(pts)} Z" fill="{ACCENT}" stroke="{BG}" stroke-width="2"/>'
    s += star(mx + .5 * mw, top + .55 * ph, 13) + star(mx + .36 * mw, top + .38 * ph, 18)
    s += f'<text class="m" x="{mx + .5 * mw + 18}" y="{top + .55 * ph + 22}" font-size="14" style="fill:{INK};paint-order:stroke;stroke:{BG};stroke-width:5;stroke-linejoin:round">Mw 6.4</text>'
    s += f'<text class="m" x="{mx + .36 * mw - 22}" y="{top + .38 * ph - 22}" font-size="14" style="fill:{INK};paint-order:stroke;stroke:{BG};stroke-width:5;stroke-linejoin:round">Mw 7.1</text>'
    # arrows
    s += link(wx + ww + 14, top + ph / 2, ax - 14, top + ph / 2) + link(ax + aw + 14, top + ph / 2, mx - 14, top + ph / 2)
    # evidence chain
    cy = top + ph + 100
    steps = ["OBSERVATIONS", "CATALOG", "ANALYSIS", "INTERPRETATION"]
    s += f'<text class="m" x="110" y="{cy + 6}" font-size="16" style="fill:{ACCENT}">AUDITABLE EVIDENCE CHAIN</text>'
    x = 420
    for k, st in enumerate(steps):
        w = 60 + len(st) * 12
        s += f'<rect x="{x}" y="{cy - 22}" width="{w}" height="44" rx="22" fill="{BG}" stroke="{INK}" stroke-width="1.8"/>'
        s += f'<path d="M{x + 18},{cy} l5,6 l10,-12" fill="none" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        s += f'<text class="m" x="{x + 42}" y="{cy + 6}" font-size="15" style="fill:{INK}">{st}</text>'
        if k < len(steps) - 1:
            s += f'<g fill="none" stroke="{MUTED}" stroke-width="2"><rect x="{x + w + 6}" y="{cy - 7}" width="22" height="14" rx="7"/><rect x="{x + w + 22}" y="{cy - 7}" width="22" height="14" rx="7"/></g>'
        x += w + 50
    return s + "</svg>"


def openearth():
    s = head("OpenEarth-Agent", "TOOL-CREATING AGENT · OPEN-ENVIRONMENT EARTH OBSERVATION")
    s += legend(["OPENEARTH-BENCH · 596 CASES", "SEVEN APPLICATION DOMAINS"])
    top, ph = 300, 340
    # multi-source data
    dx = 110
    s += label(dx, top - 24, "MULTI-SOURCE DATA")
    land = ["#c9b48a", "#8e917b", "#5f8a6a", "#3f7484", "#e3cda4"]
    rng = random.Random(3)
    blocks = [[rng.choice(land) for _ in range(9)] for _ in range(9)]
    tiles = [("DEM", lambda u, v: .5 + .5 * math.sin(6 * u + 4 * v) * math.cos(5 * v - 2 * u), None),
             ("SAR", lambda u, v: rng.random(), lambda t: f"#{int(110 + 120 * t):02x}{int(110 + 120 * t):02x}{int(110 + 120 * t):02x}"),
             ("OPTICAL", lambda u, v: 0, lambda t: None)]
    for k, (name, fn, col) in enumerate(tiles):
        x, y = dx + k * 40, top + k * 50
        if name == "OPTICAL":
            s += '<g shape-rendering="crispEdges">' + "".join(f'<rect x="{x + i * 26:.1f}" y="{y + j * 26:.1f}" width="26.6" height="26.6" fill="{blocks[i][j]}"/>' for i in range(9) for j in range(9)) + '</g>'
        elif name == "DEM":
            s += raster(x, y, 234, 234, 30, 30, fn)
        else:
            s += raster(x, y, 234, 234, 40, 40, fn, col)
        s += f'<rect x="{x}" y="{y}" width="234" height="234" fill="none" stroke="{BG}" stroke-width="3"/>'
        s += f'<text class="m" x="{x + 10}" y="{y + 24}" font-size="13" style="fill:{INK};font-weight:500;paint-order:stroke;stroke:{BG};stroke-width:5;stroke-linejoin:round">{name}</text>'
    # agent
    ax, aw = 530, 470
    s += label(ax, top - 24, "AGENT")
    s += f'<rect x="{ax}" y="{top}" width="{aw}" height="{ph}" rx="22" fill="#f3f0e8" stroke="{INK}" stroke-width="2"/>'
    s += box(ax + 30, top + 30, 150, 50, "PLAN")
    s += box(ax + aw - 210, top + 30, 180, 50, "CREATE TOOL", stroke=ACCENT, color=ACCENT)
    s += link(ax + 186, top + 55, ax + aw - 218, top + 55, MUTED, width=1.6)
    code = ["def new_tool(scene):", "    mask = segment(scene)", "    return area(mask)"]
    s += f'<rect x="{ax + aw - 270}" y="{top + 98}" width="240" height="90" rx="10" fill="{INK}"/>'
    for k, line in enumerate(code):
        s += f'<text class="m" x="{ax + aw - 256}" y="{top + 126 + k * 24}" font-size="13" style="fill:#f3f0e8;letter-spacing:0">{line}</text>'
    s += f'<text class="m" x="{ax + 30}" y="{top + 228}" font-size="14">TOOLBOX</text>'
    for k in range(6):
        s += f'<rect x="{ax + 30 + k * 40}" y="{top + 242}" width="32" height="30" rx="8" fill="{BG}" stroke="{LINE}" stroke-width="1.6"/>'
    for k in range(3):
        s += f'<rect x="{ax + 30 + k * 40}" y="{top + 284}" width="32" height="30" rx="8" fill="{ACCENT}" fill-opacity=".14" stroke="{ACCENT}" stroke-width="1.8"/>'
        s += f'<text class="m" x="{ax + 46 + k * 40}" y="{top + 304}" font-size="16" text-anchor="middle" style="fill:{ACCENT}">+</text>'
    s += f'<text class="m" x="{ax + 290}" y="{top + 262}" font-size="13">PRE-TRAINED MODELS</text>'
    s += f'<text class="m" x="{ax + 290}" y="{top + 304}" font-size="13" style="fill:{ACCENT}">CREATED ON DEMAND</text>'
    s += link(ax + aw - 150, top + 188, ax + 160, top + 280, ACCENT, dash=True, width=1.6)
    # outputs
    ox, ow = 1090, 400
    s += label(ox, top - 24, "OUTPUTS")
    tw = (ow - 16) / 2; th = (ph - 16) / 2
    seg = lambda u, v: [.15, .45, .7, .95][(int(u * 5 + 2 * math.sin(v * 4)) + int(v * 3)) % 4]
    s += raster(ox, top, tw, th, 24, 20, seg)
    chg = lambda u, v: .9 if ((u - .35) ** 2 + (v - .45) ** 2 < .03 or (u - .72) ** 2 + (v - .7) ** 2 < .02) else .1
    s += raster(ox + tw + 16, top, tw, th, 24, 20, chg, lambda t: ACCENT if t > .5 else "#d9d3c6")
    s += raster(ox, top + th + 16, tw, th, 24, 20, lambda u, v: .5 + .45 * math.sin(5 * u) * math.cos(4 * v))
    s += f'<rect x="{ox + tw + 16}" y="{top + th + 16}" width="{tw}" height="{th}" fill="#e3dccd"/>'
    for bx, by, bw2, bh2 in ((.12, .2, .25, .22), (.5, .15, .3, .3), (.3, .6, .35, .25)):
        s += f'<rect x="{ox + tw + 16 + bx * tw:.1f}" y="{top + th + 16 + by * th:.1f}" width="{bw2 * tw:.1f}" height="{bh2 * th:.1f}" fill="none" stroke="{ACCENT}" stroke-width="2.4"/>'
    s += link(dx + 314 + 14, top + ph / 2, ax - 14, top + ph / 2) + link(ax + aw + 14, top + ph / 2, ox - 14, top + ph / 2)
    # headline stat
    cy = top + ph + 110
    s += f'<text class="t" x="110" y="{cy + 18}" font-size="64">6</text><text class="m" x="156" y="{cy + 14}" font-size="16">PRE-TRAINED MODELS</text>'
    s += f'<text class="t" x="400" y="{cy + 18}" font-size="56" style="fill:{MUTED}">≈</text>'
    s += f'<text class="t" x="470" y="{cy + 18}" font-size="64" style="fill:{ACCENT}">104</text><text class="m" x="588" y="{cy + 14}" font-size="16">SPECIALIZED TOOLS</text>'
    s += f'<text class="m" x="860" y="{cy + 14}" font-size="15">TOOL-CREATING VS TOOL-CALLING AGENTS ON EARTH-BENCH</text>'
    return s + "</svg>"


WEATHER = ["#1f4e60", "#3f7484", "#9fb9b0", "#efe6d2", "#e3b07d", "#d1431a"]


def weather_col(t):
    t = max(0.0, min(1.0, t)) * (len(WEATHER) - 1)
    i = min(int(t), len(WEATHER) - 2); f = t - i
    a, b = (tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in (WEATHER[i], WEATHER[i + 1]))
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def wla():
    s = head("Weather Latent Autoencoder", "PIXEL SPACE → LATENT SPACE · ERA5-LATENT")
    s += legend(["ICML 2026 · ORAL", "PRESSURE-VARIABLE UNIFIED MODULE"])
    top, ph = 300, 340
    field = lambda u, v: .5 + .32 * math.sin(5.5 * u + 2.2 * math.sin(3 * v)) * math.cos(4.2 * v - 1.5 * u) + .18 * math.cos(9 * u * v)
    # pixel space stack
    px = 110
    s += label(px, top - 24, "PIXEL SPACE · LEVELS × VARIABLES")
    for k in range(3, 0, -1):
        s += f'<rect x="{px + k * 18}" y="{top + 40 - k * 14}" width="300" height="230" fill="{BG}" stroke="{LINE}" stroke-width="1.6"/>'
    s += raster(px, top + 40, 300, 230, 60, 46, field, weather_col)
    s += f'<rect x="{px}" y="{top + 40}" width="300" height="230" fill="none" stroke="{BG}" stroke-width="3"/>'
    s += f'<text class="m" x="{px}" y="{top + 300}" font-size="14">244.34 TB</text>'
    # encoder / latent / decoder
    ex = 476
    s += f'<path d="M{ex},{top + 40} L{ex + 130},{top + 110} L{ex + 130},{top + 200} L{ex},{top + 270} Z" fill="#f3f0e8" stroke="{INK}" stroke-width="2"/>'
    s += f'<text class="m" x="{ex + 62}" y="{top + 160}" font-size="14" text-anchor="middle">ENCODER</text>'
    lx = 680
    s += label(lx - 10, top - 24, "LATENT")
    rng = random.Random(8)
    lat = [[rng.random() for _ in range(8)] for _ in range(8)]
    s += raster(lx, top + 75, 160, 160, 8, 8, lambda u, v: .15 + .7 * lat[int(u * 8)][int(v * 8)], lambda t: weather_col(t))
    s += f'<g stroke="{BG}" stroke-width="2">' + "".join(f'<line x1="{lx + k * 20}" y1="{top + 75}" x2="{lx + k * 20}" y2="{top + 235}"/><line x1="{lx}" y1="{top + 75 + k * 20}" x2="{lx + 160}" y2="{top + 75 + k * 20}"/>' for k in range(1, 8)) + '</g>'
    s += f'<rect x="{lx}" y="{top + 75}" width="160" height="160" fill="none" stroke="{ACCENT}" stroke-width="2.4"/>'
    s += f'<text class="m" x="{lx + 80}" y="{top + 265}" font-size="14" text-anchor="middle" style="fill:{ACCENT}">UNIFIED</text>'
    s += f'<text class="m" x="{lx + 80}" y="{top + 300}" font-size="14" text-anchor="middle">0.43 TB</text>'
    dx = 910
    s += f'<path d="M{dx},{top + 110} L{dx + 130},{top + 40} L{dx + 130},{top + 270} L{dx},{top + 200} Z" fill="#f3f0e8" stroke="{INK}" stroke-width="2"/>'
    s += f'<text class="m" x="{dx + 68}" y="{top + 160}" font-size="14" text-anchor="middle">DECODER</text>'
    rx = 1110
    s += label(rx, top - 24, "RECONSTRUCTION")
    s += raster(rx, top + 40, 300, 230, 60, 46, field, weather_col)
    s += f'<rect x="{rx}" y="{top + 40}" width="300" height="230" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    for a, b in ((ex + 140, lx - 14), (lx + 174, dx - 10), (dx + 140, rx - 14)):
        s += link(a, top + 155, b, top + 155)
    # headline stat + downstream tasks
    cy = top + ph + 110
    s += f'<text class="t" x="110" y="{cy + 18}" font-size="64" style="fill:{MUTED}">244.34 TB</text>'
    s += f'<text class="t" x="420" y="{cy + 14}" font-size="52" style="fill:{MUTED}">→</text>'
    s += f'<text class="t" x="490" y="{cy + 18}" font-size="64" style="fill:{ACCENT}">0.43 TB</text>'
    s += f'<text class="m" x="760" y="{cy + 2}" font-size="15">FULL ERA5 → ERA5-LATENT</text>'
    s += f'<text class="m" x="760" y="{cy + 30}" font-size="15">DOWNSTREAM TASKS RUN IN LATENT SPACE</text>'
    return s + "</svg>"


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for name, draw in (("adfwi", adfwi), ("adsurf", adsurf), ("openswi", openswi), ("dispformer", dispformer),
                           ("drfwi", drfwi), ("trace", trace), ("openearth", openearth), ("wla", wla)):
            svg = pathlib.Path(tmp) / f"{name}.svg"
            svg.write_text(draw())
            page.goto(svg.as_uri())
            page.wait_for_timeout(500)  # let the web fonts load
            page.screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            print("wrote", OUT / f"{name}.png")
        browser.close()


if __name__ == "__main__":
    main()
