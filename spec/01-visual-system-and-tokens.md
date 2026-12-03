# 1. Visual System, Tokens, Type and Icons

All styling goes through one token and painting layer. Inline colour literals, per-widget colours
and unlisted glyphs are rejected by build-time lints, and the numeric rules in
[1.6](#assertions) are checked at build time too.

Contrast figures are WCAG 2.x ratios; colour differences are CIEDE2000 (ΔE), checked under normal
vision and simulated protanopia, deuteranopia and tritanopia (Machado et al., 2009, full severity).
They are reproduced by [`tools/check_tokens.py`](tools/check_tokens.py), which also runs the
assertions of [1.6](#assertions).

---

<a id="tokens"></a>
## 1.1 Colour tokens

### Surfaces and chrome

| Token | Value | Use |
|---|---|---|
| `bg_app` | `#14161A` | window background, splitter gutters, failing-bar hatch ink (alpha 150) |
| `bg_panel` | `#1B1E24` | panel surfaces: header, scope bar, KPI strip, Navigator, Inspector, Distribution, Tables, status bar |
| `bg_raised` | `#323844` | buttons, inactive segments, table headers (1.42:1 against `bg_panel`) |
| `bg_input` | `#101216` | fields, bar troughs, the canvas outside the die |
| `canvas_die` | `#171A20` | the canvas inside the die, so empty die area reads differently from off-die space |
| `border` | `#2E333D` | structural dividers only (not controls) |
| `control_border` | `#5A6170` | outlines of inputs, segmented controls and buttons (2.69:1 against `bg_panel`) |
| `border_strong` | `#4A5160` | hovered control borders, active swatch outlines |
| `die_boundary` | `#5A6170` | the die rectangle (3.02:1 against the canvas) |
| `map_context` | `#343A45` | instances outside F (1.64:1 against the canvas) |
| `off_fill` | `#2A2F38` | domains that are off in this run, with an `OFF` label and the domain outline |
| `legend_bg` | `rgba(5, 8, 12, 204)` | translucent plate under canvas overlays (legend and minimap) |

### Text

| Token | Value | Contrast on `bg_panel` | Use |
|---|---|---:|---|
| `text_primary` | `#E6E8EC` | 13.61:1 | values, names, labels |
| `text_secondary` | `#A3A9B5` | 7.08:1 | section headers, form keys, units, headroom values, dimmed rows, the names of hidden layers and nets (beside an empty checkbox) |
| `text_disabled` | `#666D7A` | 3.21:1 | disabled controls only |

### Status and semantics

One palette serves everyone; there is no colour-blind mode. Pass/fail is blue against red,
which stays at least **34.1 ΔE** apart under every simulated vision type, and is always backed by
an icon and a word.

| Token | Value | Meaning |
|---|---|---|
| `fail` | `#FF7070` | violation: FAIL chip, failing values, positive over-limit, Fail icon (6.20:1 on `bg_panel`, 4.59:1 on a selected row) |
| `fail_bg` | `#3A1B1E` | behind the FAIL chip |
| `ok` | `#7FB2E5` | PASS and OK states, Check icon (7.48:1 on `bg_panel`) |
| `pass` | `#6F93B8` | passing histogram bars |
| `warn` | `#E0A03A` | warnings and the `INCOMPLETE` verdict, always with the Warn icon and text, never colour alone. It is only 9.1 ΔE from `fail` under some simulations, so the icon shape carries the difference. |
| `na` | `#9AA1AE` | missing values, NA badges and the NA map hatch (6.43:1 on `bg_panel`, 4.76:1 on a selected row) |
| `limit_mark` | `#E6E8EC`, dashed | limit lines and ticks. Neutral: at least 22 ΔE from every warm token under every vision type |
| `accent` | `#4CC2FF` | selection, the pinned object (its crosshair and its LRP trace), active cells and rows. A UI-state colour, kept apart from `ok` by use rather than by colour (4.1 ΔE under some simulations). |
| `accent_bg` | `#12384D` | selected rows, active SELECT chips, active segments |

<a id="signoff-ramps"></a>
### Signoff ramps

The default map encoding. Lightness rises with severity across the whole range, so the ramp also
works in grayscale; the hue changes at the limit, so pass and fail never depend on lightness alone.

| Stop | Severity `s` | Value | CIE L* | Contrast on the canvas |
|---|---|---|---:|---:|
| `signoff_pass_0` | 0 | `#2A3A50` | 24.0 | 1.62:1 (1.51:1 on `canvas_die`) |
| `signoff_pass_g` | `g` (0.9) | `#4F6B8F` | 44.5 | 3.42:1 |
| `signoff_pass_1` | 1.0, passing side | `#5F7EA3` | 51.8 | 4.46:1 |
| `signoff_fail_1` | 1.0, failing side | `#E23B4F` | 51.7 | 4.44:1 |
| `signoff_fail_15` | 1.5 | `#FF6E8C` | 65.2 | 7.02:1 |
| `signoff_fail_2` | 2.0 and above (clamp) | `#FFFFFF` | 100.0 | 18.75:1 |

- The two sides of the limit are at least **29.2 ΔE** apart under every vision type.
- The failing stops are at least **19.8 ΔE** from the power-rail gold, so the ramp contains no
  amber.
- Interpolation between stops is in OKLab.

### Canvas overlays

| Token | Value | Use |
|---|---|---|
| `casing` | `#000000`, alpha 220, 1 px | outline under every thin overlay: rails, via markers, outlines, crosshair, markers, rulers. Raises the worst case over the bundled palettes and the Signoff ramp from about 1.0:1 to at least 3.26:1. |
| `grid_power_1` | `#FFD166` | the first always-on power net |
| `grid_power_2` | `#C3F0C3` | a second always-on power net: a pale mint, at least 13.8 ΔE from every other UI and grid colour under every simulation. It is light on purpose: a mid-tone line can't stay legible against both dark and bright heatmap colours with a dark casing. |
| `grid_ground` | `#B8C0CC` | the ground net: a neutral light grey, so hue always means a power supply. Aqua was only 5.5 ΔE from the selection cyan, which the pinned crosshair also uses. |
| switched net | its parent's hue, lighter (`#FFE7A8` for `grid_power_1`), plus a hatch once shapes are wide enough | switched nets |
| `handle_body` | `#EEF8FF` | ramp handles; each carries a swatch of the palette colour at its position |

Further power nets take hues that pass the assertions in [1.6](#assertions). Every grid colour is
user-editable in the Power-grid appearance dialog.

---

<a id="type"></a>
## 1.2 Typography and numbers

- **Fonts are bundled:** IBM Plex Sans for UI text and IBM Plex Mono for every number, unit value,
  coordinate, cell name, instance path, net and layer name, pattern and file path (both under the
  SIL Open Font License). Bundling gives identical metrics on every host; the measured header width
  varies by about 50 px between the fallback fonts.
- **Widths come from font metrics.** The pixel values in this specification are design targets,
  not constants.

| Size | Weight | Use |
|---|---|---|
| 12 pt | SemiBold | KPI figures |
| 11 pt | SemiBold / Medium | the pinned object's name and verdict figures |
| 10 pt (base) | Regular / Medium | table cells, controls, chips, dialogs |
| 9 pt | Medium | uppercase section headers (0.5–0.6 px tracking), form keys, axis ticks, **the floor for anything that carries a value or a name**, including map cell labels and mV labels |
| 8 pt | Regular | redundant tags only (`PINNED`, `WORST #1`) |

### Numbers and units

- **Units in column headers**, numerals right-aligned in tabular monospace: `Value (%)`,
  `Over limit (%)`, `Limit (%)`, `Current (mA)`, `Size (µm)`. All limits are percentages, so a
  limit column never mixes units.
- **Signs:** over-limit amounts always carry a sign: `+` for a violation (in `fail`), true minus `−`
  for headroom (in `text_secondary`).
- **Grouping:** counts use thousands separators (`3,867,571`); large counts may abbreviate in tight
  slots (`3.87 M`), with the full figure in the tooltip.
- **Precision is fixed by unit**, so a column never changes its number of decimals:

  | Unit | Decimals | Example |
  |---|---:|---|
  | % of nominal (values, limits, over-limit, statistics) | 2 | `9.12 %`, `+2.62 %` |
  | severity | 2, with `×` | `1.40×` |
  | mV labels | 1 | `68.4 mV` |
  | V (nominals) | 3 | `0.750 V` |
  | Ω | 2 | `76.68 Ω` |
  | mW | 3 | `0.418 mW` |
  | mA | 2 | `3.02 mA` |
  | W/mm² | 2 | `2.41 W/mm²` |
  | µm | 1–3 by zoom; 3 for coordinates and sizes in the Inspector and tables; 0 for distances to pads | `214.600, 517.800 µm`, `169 µm away` |
  | trace tables: %, mV and Ω | 3 | `0.371 %`, `2.783 mV`, `16.000 Ω` |

  Percentile ranks print as `P0`…`P99` or `MAX` ([3.7](03-data-model-and-signoff-rules.md#worst)).
  A failing value never rounds to its limit ([3.5](03-data-model-and-signoff-rules.md#evaluation)).
  Preferences can switch every non-IR unit to scientific or engineering notation.
- Custom results show their declared unit with 3 significant digits.

---

## 1.3 Spacing and component heights

Everything snaps to a **4 px** unit. Splitter handles are 1 px in `border`.

| Element | Height |
|---|---|
| Menu bar | 24 px |
| Header | 40 px (26–28 px controls, 8 px padding and spacing) |
| Scope bar | 34 px (24 px chips) |
| KPI strip | 40 px |
| Panel title strips | 28 px |
| Tables tab strip | 30 px |
| Status bar | 24 px |
| Collapsed side column | 40 px wide |
| Layers sidebar | 148 px wide when open, docked beside the map and never over it; nothing when closed |

Control hit areas are at least 20 × 20 px.

---

<a id="icons"></a>
## 1.4 Icons and glyphs

Text may use only an **allowed-glyph list**: Latin-1, general punctuation, and the arrows, math
operators and Greek letters in use (`← → ↑ ↓ ‹ › ▾ ▸ · × − ≥ ≤ Σ µ Ω ∪`), all covered by the bundled
fonts and checked by lint. Everything else is a painted icon, which never renders as an empty box on
a minimal X11 host.

| Icon | Meaning (one meaning only) |
|---|---|
| `Fail` (solid triangle) | fail. Never negation, which is the word `NOT`. |
| `Check` | pass. Never "enabled". |
| `Close` | close or remove. Always painted, never the text `×`, which means "times" in severities. |
| `Chevron` | dropdowns and the filter funnel |
| `Copy`, `Help`, `Maximize` / `Restore`, `Collapse` | as named |
| `Pin` | the pinned object |
| `Switch` | a power switch on the map and in lists |
| `Warn` (circle with `!`) | warnings and messages. Its shape differs from Fail because the two colours are close for some viewers. |

Visibility (of a layer, a net or an overlay) is always a checkbox, empty when hidden; there is no
eye icon.

---

## 1.5 Status encoding

- **Neutral table rows.** Even when every visible row fails, rows keep `bg_panel`; only the status
  icon and the failing figures use `fail`. Selection uses `accent_bg` and a 3 px `accent` bar on the
  pinned row.
- **Never colour alone.** Fail and pass pair colour with an icon and a word (`FAIL`, `PASS`);
  failing
  histogram bars carry a 45° hatch; limit lines are dashed; missing values are hatched in `na`.
- **Transparent swatches** sit on a 4 px checkerboard (`#161D27` / `#212A37`).
- **Heatmap palettes** are checked in the Advanced colour window (lightness monotonicity, simulated
  colour-vision deficiencies and grayscale); see
  [6.5](06-distribution-and-color.md#advanced-colour).

---

<a id="assertions"></a>
## 1.6 Build-time assertions

| Rule | Threshold |
|---|---|
| Text tokens on every surface they're used on | ≥ 4.5:1 (≥ 3:1 for 14 pt bold and larger) |
| Control outlines against their surface | ≥ 2.5:1 |
| `fail` vs `ok` | ≥ 30 ΔE under normal, protan, deutan and tritan simulation (measured 34.1) |
| `na` vs `fail` and `ok` | ≥ 10 ΔE under every simulation (20.5 and 12.7) |
| `warn` | exempt: never shown without its icon and text |
| Signoff ramp | L* monotonic in severity; the two sides of 1.0 ≥ 25 ΔE apart under every simulation (29.2) |
| Each palette's first entry | ≥ 1.5:1 against `canvas_die` (trim points: Viridis t = 0.10, Cividis 0.12, Inferno 0.27, Grayscale 0.20) |
| Grid-net colours (always-on nets and ground) | ≥ 10 ΔE from each other and from `fail`, `accent`, `ok` and `limit_mark` under every simulation (lowest: 10.3). A switched net's lighter variant is exempt: it also carries a hatch. |
| Cased overlays (grid colours, `accent`) | ≥ 3.0:1 worst case over every bundled palette sample and the Signoff ramp (lowest: 3.26) |
| Overlay tokens | each declares its casing |
| UI strings | only allowed glyphs |

[`tools/check_tokens.py`](tools/check_tokens.py) checks every rule that can be computed and prints
the figures quoted in this chapter.
