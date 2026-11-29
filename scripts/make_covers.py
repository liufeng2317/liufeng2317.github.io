#!/usr/bin/env python3
"""Draw the schematic cover images for OpenSWI and DispFormer (images/papers/*.png).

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
            ("Deep", "~300 km", "1.27 M", "samples", "deep", COOL),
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

def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for name, draw in (("openswi", openswi), ("dispformer", dispformer)):
            svg = pathlib.Path(tmp) / f"{name}.svg"
            svg.write_text(draw())
            page.goto(svg.as_uri())
            page.wait_for_timeout(500)  # let the web fonts load
            page.screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            print("wrote", OUT / f"{name}.png")
        browser.close()


if __name__ == "__main__":
    main()
