"""Generates assets/banner.svg and assets/footer.svg for the profile README.

Pure SVG + SMIL animation so it renders inside GitHub's <img> sandbox
(no external fonts, scripts or images). The output is committed to the repo;
re-run this after editing the texts below:

    python .github/scripts/generate_banner.py assets
"""
import math
import random
import sys
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1200, 380
BG0, BG1 = "#060b17", "#0b1530"
CYAN, VIOLET, GREEN, PINK, AMBER = "#22d3ee", "#a78bfa", "#34d399", "#f472b6", "#fbbf24"
TEXT, MUTED, TRACE = "#e6edf3", "#7d8aa5", "#1a2b4a"
SANS = "'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', Consolas, 'SFMono-Regular', Menlo, 'DejaVu Sans Mono', monospace"

random.seed(7)


def plen(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def d_of(pts):
    return "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)


# ---------- circuit traces (kept to the edges so text stays clean) ----------
TRACES = [
    [(0, 40), (120, 40), (150, 70), (300, 70), (320, 50), (420, 50)],
    [(0, 345), (90, 345), (120, 315), (260, 315), (285, 340), (470, 340)],
    [(W, 30), (1110, 30), (1085, 55), (960, 55), (940, 35), (820, 35)],
    [(W, 352), (1120, 352), (1095, 330), (900, 330), (880, 352), (700, 352)],
    [(40, 0), (40, 25), (65, 50), (65, 120), (40, 145), (40, 230)],
    [(1165, H), (1165, 300), (1140, 275), (1140, 150)],
    [(560, 0), (560, 18), (585, 40), (700, 40), (720, 18), (760, 18)],
    [(520, H), (520, 365), (545, 345), (640, 345)],
    [(0, 200), (18, 200), (18, 260), (0, 280)],
]
PULSE_COLORS = [CYAN, VIOLET, CYAN, GREEN, VIOLET, CYAN, PINK, GREEN, CYAN]


def traces_svg():
    out = ['<g fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for i, pts in enumerate(TRACES):
        d = d_of(pts)
        L = plen(pts)
        col = PULSE_COLORS[i % len(PULSE_COLORS)]
        dur = 3.2 + (i % 4) * 0.9
        begin = (i * 0.7) % 3
        out.append(f'<path d="{d}" stroke="{TRACE}" stroke-width="2"/>')
        out.append(
            f'<path d="{d}" stroke="{col}" stroke-width="2.4" stroke-dasharray="46 {L + 60:.0f}" '
            f'filter="url(#glow)" opacity="0.95">'
            f'<animate attributeName="stroke-dashoffset" from="46" to="{-L:.0f}" dur="{dur:.1f}s" '
            f'begin="{begin:.1f}s" repeatCount="indefinite"/></path>'
        )
        # terminal node(s)
        for (x, y) in (pts[-1],):
            out.append(
                f'<circle cx="{x}" cy="{y}" r="4" fill="{BG0}" stroke="{col}" stroke-width="2">'
                f'<animate attributeName="r" values="3.5;5.5;3.5" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
    out.append("</g>")
    return "\n".join(out)


def binary_columns():
    cols = []
    xs = [618, 646, 1072, 1098, 1124]
    for k, x in enumerate(xs):
        bits = "".join(random.choice("01") for _ in range(26))
        lines = "".join(
            f'<tspan x="{x}" dy="15">{b}</tspan>' for b in bits
        )
        dur = 7 + k * 1.7
        cols.append(
            f'<text y="-380" font-family="{MONO}" font-size="12" fill="{GREEN}" opacity="0.13">{lines}'
            f'<animateTransform attributeName="transform" type="translate" from="0 0" to="0 780" '
            f'dur="{dur:.1f}s" begin="-{k * 2.3:.1f}s" repeatCount="indefinite"/></text>'
        )
    return "\n".join(cols)


# ---------- typing effect ----------
ROLES = [
    ("Automation & AI Developer", CYAN),
    ("Growth Ops @ Caffeine Army", VIOLET),
    ("Full Stack Developer", GREEN),
]
TX, TY, FS = 74, 236, 26
CW = FS * 0.6  # forced char width via textLength
STEP = 0.07  # seconds per char
HOLD = 1.8
ERASE_STEP = 0.03


def typing_svg():
    # Build a global timeline
    slots = []
    t = 0.0
    for text, col in ROLES:
        n = len(text)
        start = t
        t += n * STEP + HOLD + n * ERASE_STEP + 0.35
        slots.append((text, col, start, t))
    total = t

    parts = []
    caret_times, caret_x = [], []
    for idx, (text, col, start, end) in enumerate(slots):
        n = len(text)
        times, widths = [0.0], [0]
        for c in range(1, n + 1):
            times.append(start + c * STEP)
            widths.append(c * CW)
        hold_end = start + n * STEP + HOLD
        for c in range(n - 1, -1, -1):
            times.append(hold_end + (n - c) * ERASE_STEP)
            widths.append(c * CW)
        # dedupe and normalise
        kt, vals = [], []
        for tm, wv in zip(times, widths):
            k = round(tm / total, 5)
            if kt and k <= kt[-1]:
                k = kt[-1] + 0.00001
            kt.append(min(k, 1))
            vals.append(wv)
        if kt[-1] < 1:
            kt.append(1)
            vals.append(0)
        cid = f"type{idx}"
        parts.append(
            f'<clipPath id="{cid}"><rect x="{TX}" y="{TY - FS}" height="{FS + 12}" width="0">'
            f'<animate attributeName="width" values="{";".join(f"{v:.1f}" for v in vals)}" '
            f'keyTimes="{";".join(f"{k:.5f}" for k in kt)}" calcMode="discrete" dur="{total:.2f}s" repeatCount="indefinite"/>'
            f'</rect></clipPath>'
        )
        parts.append(
            f'<text x="{TX}" y="{TY}" font-family="{MONO}" font-size="{FS}" fill="{col}" '
            f'textLength="{n * CW:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#{cid})">{escape(text)}</text>'
        )
        for tm, wv in zip(times[1:], widths[1:]):
            caret_times.append(tm)
            caret_x.append(TX + wv + 3)
    # caret
    kt, xv = [0.0], [TX + 3]
    for tm, x in zip(caret_times, caret_x):
        k = round(tm / total, 5)
        if k <= kt[-1]:
            k = kt[-1] + 0.00001
        kt.append(min(k, 1))
        xv.append(x)
    if kt[-1] < 1:
        kt.append(1)
        xv.append(TX + 3)
    parts.append(
        f'<rect y="{TY - FS + 4}" width="3" height="{FS + 2}" fill="{TEXT}" x="{TX + 3}">'
        f'<animate attributeName="x" values="{";".join(f"{x:.1f}" for x in xv)}" '
        f'keyTimes="{";".join(f"{k:.5f}" for k in kt)}" calcMode="discrete" dur="{total:.2f}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="0.9s" repeatCount="indefinite"/>'
        f'</rect>'
    )
    return "\n".join(parts)


# ---------- code window ----------
CODE = [
    [("const ", VIOLET), ("daniel", CYAN), (" = {", TEXT)],
    [("  role", TEXT), (": ", MUTED), ('"Growth Ops @ Caffeine Army"', GREEN), (",", MUTED)],
    [("  focus", TEXT), (": [", MUTED), ('"Automation"', AMBER), (", ", MUTED), ('"AI"', AMBER), (", ", MUTED), ('"APIs"', AMBER), ("],", MUTED)],
    [("  stack", TEXT), (": [", MUTED), ('"n8n"', AMBER), (", ", MUTED), ('"Python"', AMBER), (", ", MUTED), ('"TS"', AMBER), ("],", MUTED)],
    [("  automationsShipped", TEXT), (": ", MUTED), ('"10+"', GREEN), (",", MUTED)],
    [("  coffee", TEXT), (": ", MUTED), ("Infinity", PINK), (",", MUTED)],
    [("};", TEXT)],
]
CX, CY, CWID, CH = 712, 92, 430, 222


def code_window():
    p = [
        f'<g transform="translate({CX} {CY})">',
        f'<rect width="{CWID}" height="{CH}" rx="12" fill="#0d1628" fill-opacity="0.92" stroke="#24375c"/>',
        f'<rect width="{CWID}" height="34" rx="12" fill="#111d35"/>',
        f'<rect y="22" width="{CWID}" height="12" fill="#111d35"/>',
        f'<circle cx="20" cy="17" r="6" fill="#ff5f57"/><circle cx="40" cy="17" r="6" fill="#febc2e"/><circle cx="60" cy="17" r="6" fill="#28c840"/>',
        f'<text x="{CWID / 2}" y="22" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUTED}">daniel.ts</text>',
    ]
    cycle = 14.0
    for i, line in enumerate(CODE):
        y = 64 + i * 23
        appear = 0.6 + i * 0.45
        k1 = appear / cycle
        k2 = (appear + 0.25) / cycle
        spans = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in line)
        p.append(
            f'<text x="44" y="{y}" font-family="{MONO}" font-size="14.5" xml:space="preserve" opacity="0">{spans}'
            f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{k1:.4f};{k2:.4f};0.94;1" dur="{cycle}s" repeatCount="indefinite"/></text>'
        )
        p.append(f'<text x="16" y="{y}" font-family="{MONO}" font-size="12" fill="#3b4d70">{i + 1}</text>')
    p.append("</g>")
    return "\n".join(p)


def banner():
    grid = (
        '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">'
        '<path d="M32 0H0V32" fill="none" stroke="#1b2a48" stroke-width="0.6"/></pattern>'
    )
    defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
<radialGradient id="glowA" cx="0.22" cy="0.45" r="0.5"><stop offset="0" stop-color="{CYAN}" stop-opacity="0.16"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
<radialGradient id="glowB" cx="0.8" cy="0.5" r="0.45"><stop offset="0" stop-color="{VIOLET}" stop-opacity="0.18"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{TEXT}"/><stop offset="0.45" stop-color="{TEXT}"/><stop offset="0.5" stop-color="{CYAN}"/><stop offset="0.55" stop-color="{TEXT}"/><stop offset="1" stop-color="{TEXT}"/>
  <animate attributeName="x1" values="-1.2;1" dur="6s" repeatCount="indefinite"/>
  <animate attributeName="x2" values="0;2.2" dur="6s" repeatCount="indefinite"/>
</linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="white" stop-opacity="0.15"/><stop offset="0.5" stop-color="white" stop-opacity="1"/><stop offset="1" stop-color="white" stop-opacity="0.15"/></linearGradient>
<mask id="gridMask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
{grid}
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>"""
    scan = (
        f'<rect x="0" y="-60" width="{W}" height="60" fill="url(#glowA)" opacity="0.35">'
        f'<animate attributeName="y" values="-60;{H}" dur="7s" repeatCount="indefinite"/></rect>'
    )
    left = f"""
<text x="{TX}" y="118" font-family="{MONO}" font-size="17" fill="{GREEN}">~/salvador-ba<tspan fill="{MUTED}"> $ </tspan><tspan fill="{TEXT}">whoami</tspan></text>
<text x="{TX - 3}" y="186" font-family="{SANS}" font-size="66" font-weight="800" letter-spacing="-1" fill="url(#nameGrad)">Daniel Tambon</text>
{typing_svg()}
<g font-family="{MONO}" font-size="14" fill="{MUTED}">
  <text x="{TX}" y="288">Salvador, Bahia, Brazil  <tspan fill="#3b4d70">|</tspan>  Software Engineering <tspan fill="{VIOLET}">@ UCSAL</tspan></text>
</g>"""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Daniel Tambon - Automation &amp; AI Developer">
<title>Daniel Tambon - Automation &amp; AI Developer</title>
{defs}
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridMask)" opacity="0.9"/>
<rect width="{W}" height="{H}" fill="url(#glowA)"/>
<rect width="{W}" height="{H}" fill="url(#glowB)"/>
{binary_columns()}
{scan}
{traces_svg()}
{left}
{code_window()}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="#1f3054"/>
</svg>"""
    (OUT / "banner.svg").write_text(svg, encoding="utf-8")


def footer():
    FW, FH = 1200, 120
    pts = [(0, 60), (330, 60), (360, 30), (840, 30), (870, 60), (FW, 60)]
    L = plen(pts)
    d = d_of(pts)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{FW}" height="{FH}" viewBox="0 0 {FW} {FH}" role="img" aria-label="Thanks for visiting">
<title>Thanks for visiting</title>
<defs><filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<path d="{d}" fill="none" stroke="{TRACE}" stroke-width="2"/>
<path d="{d}" fill="none" stroke="{CYAN}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="70 {L + 80:.0f}" filter="url(#glow)">
  <animate attributeName="stroke-dashoffset" from="70" to="{-L:.0f}" dur="4.5s" repeatCount="indefinite"/></path>
<path d="{d}" fill="none" stroke="{VIOLET}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="40 {L + 80:.0f}" filter="url(#glow)">
  <animate attributeName="stroke-dashoffset" from="{-L:.0f}" to="40" dur="6s" repeatCount="indefinite"/></path>
<text x="{FW / 2}" y="86" text-anchor="middle" font-family="{MONO}" font-size="16" fill="{MUTED}">thanks for stopping by <tspan fill="{CYAN}">&lt;/&gt;</tspan> valeu pela visita</text>
</svg>"""
    (OUT / "footer.svg").write_text(svg, encoding="utf-8")


banner()
footer()
print("ok")
