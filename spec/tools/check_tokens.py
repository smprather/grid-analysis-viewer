#!/usr/bin/env python3
"""Check the colour tokens of the Grid Analysis Viewer specification.

Reproduces the contrast and colour-difference figures quoted in
01-visual-system-and-tokens.md and runs the assertions of its section 1.6.
Standard library only.  Exit status 0 when every assertion holds, 1 otherwise.

Methods
  * Contrast: WCAG 2.x relative-luminance ratio.
  * Colour difference: CIEDE2000 (Sharma, Wu & Dalal 2005), D65.
  * Colour-vision deficiency: Machado, Oliveira & Fernandes (2009) matrices at
    severity 1.0, applied in linear sRGB.  "Worst-case dE" is the minimum over
    normal vision, protanopia, deuteranopia and tritanopia.

Usage
  python3 check_tokens.py          # report + assertions
  python3 check_tokens.py --quiet  # assertions only
"""

import math
import sys

# --------------------------------------------------------------------------
# Tokens (chapter 1)
# --------------------------------------------------------------------------

TOKENS = {
    "bg_app": "#14161A",
    "bg_panel": "#1B1E24",
    "bg_raised": "#323844",
    "bg_input": "#101216",
    "canvas_die": "#171A20",
    "border": "#2E333D",
    "control_border": "#5A6170",
    "border_strong": "#4A5160",
    "die_boundary": "#5A6170",
    "map_context": "#343A45",
    "off_fill": "#2A2F38",
    "text_primary": "#E6E8EC",
    "text_secondary": "#A3A9B5",
    "text_disabled": "#666D7A",
    "fail": "#FF7070",
    "fail_bg": "#3A1B1E",
    "ok": "#7FB2E5",
    "pass": "#6F93B8",
    "warn": "#E0A03A",
    "na": "#9AA1AE",
    "limit_mark": "#E6E8EC",
    "accent": "#4CC2FF",
    "accent_bg": "#12384D",
    "grid_power_1": "#FFD166",
    "grid_power_2": "#C3F0C3",
    "grid_ground": "#B8C0CC",
    "grid_power_1_switched": "#FFE7A8",
}

# Signoff ramp stops: (name, severity, colour).
SIGNOFF_RAMP = [
    ("signoff_pass_0", 0.0, "#2A3A50"),
    ("signoff_pass_g", 0.9, "#4F6B8F"),
    ("signoff_pass_1", 1.0, "#5F7EA3"),
    ("signoff_fail_1", 1.0, "#E23B4F"),
    ("signoff_fail_15", 1.5, "#FF6E8C"),
    ("signoff_fail_2", 2.0, "#FFFFFF"),
]

CASING = ("#000000", 220)          # colour, alpha (0-255)

# Where each text token is used (section 1.6: >= 4.5:1 on every surface it's used on).
TEXT_USAGE = {
    "text_primary": ["bg_panel", "bg_raised", "bg_input", "accent_bg", "fail_bg"],
    "text_secondary": ["bg_panel", "bg_raised", "bg_input", "accent_bg"],
    "fail": ["bg_panel", "bg_input", "accent_bg", "fail_bg"],
    "ok": ["bg_panel", "bg_input", "accent_bg"],
    "warn": ["bg_panel", "bg_input"],
    "na": ["bg_panel", "bg_input", "accent_bg"],
    "accent": ["bg_panel", "bg_input"],
}

# 11-step samples of sequential palettes (t = 0, 0.1, ... 1.0); Cividis has 10 steps.
PALETTE_SAMPLES = {
    "viridis": ["#440154", "#482475", "#414487", "#355F8D", "#2A788E", "#21918C",
                "#22A884", "#44BF70", "#7AD151", "#BDDF26", "#FDE725"],
    "inferno": ["#000004", "#160B39", "#420A68", "#6A176E", "#932667", "#BC3754",
                "#DD513A", "#F37819", "#FCA50A", "#F6D746", "#FCFFA4"],
    "cividis": ["#00224E", "#123570", "#3B496C", "#575D6D", "#707173", "#8A8779",
                "#A69D75", "#C4B56C", "#E4CF5B", "#FEE838"],
    "grayscale": ["#%02X%02X%02X" % (v, v, v) for v in range(0, 256, 25)] + ["#FFFFFF"],
}

# --------------------------------------------------------------------------
# Colour maths
# --------------------------------------------------------------------------

MACHADO = {
    "protan": ((0.152286, 1.052583, -0.204868),
               (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968),
               (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779),
               (-0.078411, 0.930809, 0.147602),
               (0.004733, 0.691367, 0.303900)),
}
VISIONS = ("normal", "protan", "deutan", "tritan")


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def s2l(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def l2s(c):
    c = max(0.0, min(1.0, c))
    v = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return v * 255.0


def rel_lum(hexcol):
    r, g, b = (s2l(c) for c in hex_to_rgb(hexcol))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def blend(fg, bg, alpha):
    """Composite fg over bg with alpha 0-255, in sRGB space (as a painter does)."""
    a = alpha / 255.0
    f, b = hex_to_rgb(fg), hex_to_rgb(bg)
    return rgb_to_hex([a * f[i] + (1 - a) * b[i] for i in range(3)])


def simulate(hexcol, kind):
    if kind == "normal":
        return hexcol
    lin = [s2l(c) for c in hex_to_rgb(hexcol)]
    m = MACHADO[kind]
    out = [sum(m[r][k] * lin[k] for k in range(3)) for r in range(3)]
    return rgb_to_hex([l2s(c) for c in out])


def to_lab(hexcol):
    r, g, b = (s2l(c) for c in hex_to_rgb(hexcol))
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b
    xn, yn, zn = 0.95047, 1.0, 1.08883

    def f(t):
        d = 6 / 29
        return t ** (1 / 3) if t > d ** 3 else t / (3 * d * d) + 4 / 29

    fx, fy, fz = f(x / xn), f(y / yn), f(z / zn)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def ciede2000(lab1, lab2):
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360 if (a1p or b1) else 0.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360 if (a2p or b2) else 0.0
    dLp, dCp = L2 - L1, C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dhp = h2p - h1p
        if dhp > 180:
            dhp -= 360
        elif dhp < -180:
            dhp += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        hbp = (h1p + h2p + 360) / 2
    else:
        hbp = (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30))
         + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6))
         - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dtheta = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dtheta)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2
                     + Rt * (dCp / Sc) * (dHp / Sh))


def de_worst(a, b):
    """Smallest CIEDE2000 difference over normal vision and the three simulations."""
    return min(ciede2000(to_lab(simulate(a, k)), to_lab(simulate(b, k))) for k in VISIONS)


def selftest():
    # Sharma, Wu & Dalal (2005), test pairs 1, 7 and 17.
    cases = [((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
             ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
             ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492)]
    for l1, l2, want in cases:
        got = ciede2000(l1, l2)
        assert abs(got - want) < 1e-3, (l1, l2, got, want)


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

class Report:
    def __init__(self, quiet):
        self.quiet, self.failures = quiet, []

    def line(self, text=""):
        if not self.quiet:
            print(text)

    def check(self, label, value, op, limit, unit=""):
        ok = value >= limit if op == ">=" else value <= limit
        mark = "ok  " if ok else "FAIL"
        self.line(f"  [{mark}] {label}: {value:.2f}{unit} (needs {op} {limit}{unit})")
        if not ok:
            self.failures.append(f"{label}: {value:.2f}{unit} (needs {op} {limit}{unit})")


def palette_trim(samples, floor_against, floor):
    """First t (interpolated between samples) at which the palette reaches `floor` contrast."""
    n = len(samples) - 1
    for i in range(n):
        c0 = contrast(samples[i], floor_against)
        if c0 >= floor:
            return i / n
        c1 = contrast(samples[i + 1], floor_against)
        if c1 >= floor:
            return (i + (floor - c0) / (c1 - c0)) / n
    return 1.0


def main(argv):
    selftest()
    r = Report(quiet="--quiet" in argv)
    T = TOKENS

    r.line("1. Text tokens on the surfaces they are used on (>= 4.5:1)")
    for tok, surfaces in TEXT_USAGE.items():
        for s in surfaces:
            r.check(f"{tok} on {s}", contrast(T[tok], T[s]), ">=", 4.5, ":1")

    r.line("\n2. Control outlines (>= 2.5:1)")
    r.check("control_border vs bg_panel", contrast(T["control_border"], T["bg_panel"]), ">=", 2.5, ":1")
    r.check("die_boundary vs bg_input", contrast(T["die_boundary"], T["bg_input"]), ">=", 3.0, ":1")

    r.line("\n3. Status colours (worst-case dE over normal, protan, deutan, tritan)")
    r.check("fail vs ok", de_worst(T["fail"], T["ok"]), ">=", 30)
    r.check("na vs fail", de_worst(T["na"], T["fail"]), ">=", 10)
    r.check("na vs ok", de_worst(T["na"], T["ok"]), ">=", 10)
    r.line(f"  [info] warn vs fail: {de_worst(T['warn'], T['fail']):.2f} (exempt: never without its icon and text)")
    r.line(f"  [info] accent vs ok: {de_worst(T['accent'], T['ok']):.2f} (separated by use, not colour)")
    for w in ("fail", "warn", "grid_power_1"):
        r.check(f"limit_mark vs {w}", de_worst(T["limit_mark"], T[w]), ">=", 20)

    r.line("\n4. Signoff ramp")
    labs = [(name, s, col, to_lab(col)[0]) for name, s, col in SIGNOFF_RAMP]
    for name, s, col, L in labs:
        r.line(f"  {name:16s} s={s:<4} {col}  L*={L:5.1f}  "
               f"{contrast(col, T['bg_input']):5.2f}:1 on bg_input, {contrast(col, T['canvas_die']):5.2f}:1 on canvas_die")
    passing = [L for name, _, _, L in labs if name.startswith("signoff_pass")]
    failing = [L for name, _, _, L in labs if name.startswith("signoff_fail")]
    mono = all(b > a for a, b in zip(passing, passing[1:])) and all(b > a for a, b in zip(failing, failing[1:]))
    r.check("L* rises along each side (1 = yes)", 1.0 if mono else 0.0, ">=", 1)
    r.check("|L*(pass_1) - L*(fail_1)|", abs(passing[-1] - failing[0]), "<=", 1.0)
    r.check("pass_1 vs fail_1", de_worst(SIGNOFF_RAMP[2][2], SIGNOFF_RAMP[3][2]), ">=", 25)
    r.check("pass_0 on canvas_die", contrast(SIGNOFF_RAMP[0][2], T["canvas_die"]), ">=", 1.5, ":1")
    for name, s, col in SIGNOFF_RAMP[3:]:
        r.line(f"  [info] {name} vs grid_power_1: {de_worst(col, T['grid_power_1']):.2f}")

    r.line("\n5. Grid-net colours (worst-case dE >= 10; switched variants exempt)")
    grid = ["grid_power_1", "grid_power_2", "grid_ground"]
    for i, a in enumerate(grid):
        for b in grid[i + 1:]:
            r.check(f"{a} vs {b}", de_worst(T[a], T[b]), ">=", 10)
        for o in ("fail", "accent", "ok", "limit_mark"):
            r.check(f"{a} vs {o}", de_worst(T[a], T[o]), ">=", 10)
    r.line(f"  [info] grid_power_1 vs its switched variant: "
           f"{de_worst(T['grid_power_1'], T['grid_power_1_switched']):.2f} (also hatched)")

    r.line("\n6. Palettes: where each must start to reach 1.5:1 on canvas_die")
    for name, samples in PALETTE_SAMPLES.items():
        t = palette_trim(samples, T["canvas_die"], 1.5)
        r.line(f"  {name:10s} untrimmed first entry {contrast(samples[0], T['canvas_die']):.2f}:1 -> start at t = {t:.2f}")

    r.line("\n7. Cased overlays: worst case over palette samples and the Signoff ramp")
    backgrounds = [c for s in PALETTE_SAMPLES.values() for c in s] + [c for _, _, c in SIGNOFF_RAMP]
    casing_col, casing_alpha = CASING
    for o in ("grid_power_1", "grid_power_2", "grid_ground", "accent"):
        bare = min(contrast(T[o], b) for b in backgrounds)
        cased = min(max(contrast(T[o], b), contrast(blend(casing_col, b, casing_alpha), b)) for b in backgrounds)
        r.line(f"  {o:13s} bare {bare:.2f}:1   with casing {cased:.2f}:1")
        r.check(f"{o} cased", cased, ">=", 3.0, ":1")

    if r.failures:
        print(f"\n{len(r.failures)} assertion(s) failed:")
        for f in r.failures:
            print(f"  {f}")
        return 1
    r.line("\nAll assertions hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
