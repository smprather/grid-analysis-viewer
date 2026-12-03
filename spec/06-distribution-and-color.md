# 6. Distribution and Colour

The **Distribution** panel shows the shape of the current view's values and doubles as the colour
legend. The **colour popover** changes how values map to colour; the **Advanced colour** window
holds the rarely used editing tools. All three work on the result on the map and its chosen
candidate per instance ([3.6](03-data-model-and-signoff-rules.md#views)), so the histogram, the map
and the KPIs always count the same thing. For a tile result they count tiles.

---

<a id="distribution"></a>
## 6.1 The Distribution panel

It sits in the right column below the Inspector, can be collapsed, maximized (`Ctrl+2`) or popped
out into its own window.

```
+---------------------------------------------------------------------------+
| DISTRIBUTION     x [% | ×limit]     [In context | Only]          ⚙    ⤢   |
+---------------------------------------------------------------------------+
| N(≥x) 3.87M ‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾\______________________________ 1   surv  |
| count                                          ┊ limit 1.0                |
|  10^5 |  ██                                    ┊                          |
|  10^3 |  █████▅                                ┊                          |
|  10^1 |  ████████▄▂                         ·  ┊ ▒▒                       |
|     1 |  ██████████▅▃▂▁_____________________▁__┊_▒▒_▁____▁_______ +       |
|       0.0   0.25   0.5   0.75   0.9g  1.0   1.25   1.5 ×limit             |
|        P50 ▴        P99 ▴                                                 |
|       [ passing ramp ======================|== failing ramp ========== ]  |
+---------------------------------------------------------------------------+
```

### Header

- **x axis**: `%` or `×limit` for the signoff result. In Signoff colour mode the default is
  `×limit`.
  - `×limit` has **one limit line**, at 1.0, whatever the number of rules; a guard-band mark at `g`;
    and no bins split between passing and failing. The histogram is then the Signoff legend.
  - `%` plots the chosen candidate's percentage, with one line per rule in view. It is relabelled
    in mV only when every arc in view shares one nominal.
  - A display result is plotted in its own unit (% for IR, Ω, mW, W/mm² …); `×limit` is disabled
    with the reason `no limits`. Its exploration limit, when set, is a dashed line labelled
    `exploration limit` ([4.6](04-filtering-selection-and-kpis.md#kpi-strip)).
- **In context | Only** mirrors the global *Selection in context / Selection only* toggle (`O`).
- **`⚙`** holds the settings that are rarely changed: bins (auto, about 30 nice steps, or a count
  from 5 to 250), the right-edge clip (an overflow `+` bucket), the y scale (log by default),
  percentile ticks and the survival strip.

### Encodings

- **Log counts by default**, with the baseline below 1, so a bin holding one instance is still at
  least 2 px tall. IR distributions are heavily right-skewed: a handful of failing instances must
  stay visible next to millions of quiet ones. The same rule applies to every count bar in the
  app.
- **Bars are painted with their colour from the map** in every mode, so the histogram doubles as a
  legend. In Signoff mode failing bars also carry a 45° hatch.
- **Survival** is a thin strip above the histogram, sharing only its x axis: `N(≥ x)` in counts,
  from the size of the active set down to **1**, on a log scale, with % as a secondary label. It
  answers "how many are at or above this value?" all the way into the tail. There is no second y
  axis on the histogram itself.
- **Negative values** extend the bins below 0 when the data has them; otherwise bins start at 0.
- With SELECT active, **In context** draws the selection's bars over muted bars for the rest of F.

### Reference marks

| Mark | Rendering |
|---|---|
| Limit(s) | neutral dashed line, labelled |
| Guard band `g` | dotted, unlabelled |
| Percentiles (P50, P90, P99, P99.9) | short labelled ticks on the x axis, not full-height lines |
| Hover probe | thin accent line with a value badge |
| SELECT value range | an accent-tinted band |

### Interaction

- **Hover probe:** hovering an instance on the map, or pinning one, marks its value on the
  histogram.
- **Brushing:** hovering a bar for about 150 ms highlights its members on the map as emphasis
  (outlines or halos), without dimming anything else. The status bar shows the bin's range, count,
  share and survival count. In remote-display mode brushing happens on click instead
  ([8.9](08-interaction-and-state.md#remote)).
- **Drag across the plot** to replace the SELECT value facet
  ([4.2](04-filtering-selection-and-kpis.md#scope-bar)).
- **Wheel over the plot** zooms the x axis only. It never changes the map's colours.

<a id="ramp-bar"></a>
### The ramp bar

A 22 px bar under the plot shares its x axis and is present in **every** mode, so the plot never
jumps when the mode changes. In Signoff mode it shows the Signoff ramp: the passing segment, the
break at 1.0, and the failing segment.

In Ramp and Bands modes:

- Drag the `cool` or `hot` handle to set that end of the range. Handles snap to 0, min, max,
  percentiles and limits; hold `Shift` while dragging for no snapping. (`Alt` is never used with the
  mouse: Linux window managers take Alt+drag.)
- Drag the bar between the handles to slide the whole range at constant width.
- Wheel over the ramp bar zooms the range; `Ctrl`+wheel over the plot does the same.
- Double-click the bar to return to the automatic range.

Handles are neutral and carry a swatch of the palette colour at their position.

---

<a id="colour-modes-detail"></a>
## 6.2 Colour modes and ramps

| Mode | Maps | Range |
|---|---|---|
| **Signoff** (default for the signoff result; not offered for display results) | severity of the chosen candidate | fixed: the passing ramp up to 1.0, the failing ramp from 1.0 to the clamp at 2.0× |
| **Ramp** (default for display results) | the chosen candidate's value on a palette | automatic `min → P99.5` by default, or set with the handles or the popover |
| **Bands** | the value in 2–12 discrete bands | generated equal, by quantile, or anchored at the limits (signoff result) or the exploration limit (display results) |

Each result keeps its own colour state ([5.3](05-map-power-grid-and-layers.md#colour-modes)); the
popover and the ramp bar always edit the state of the result on the map.

- The **Signoff ramps** are tokens ([1.1](01-visual-system-and-tokens.md#signoff-ramps)): a
  steel-blue
  passing ramp, and a failing ramp that brightens with severity within one hue family (crimson →
  coral → near-white). The failing ramp contains no amber, which would collide with the power rail,
  the limit lines and the warning colour.
- Values beyond the range are shown on the legend with **extension arrows and counts**
  (`▼ 0 below`, `▲ 19,338 above`). *Highlight above* gives them a distinct colour so they don't
  pass for values at the range end.

---

<a id="legend"></a>
## 6.3 The legend

The legend is an overlay in the map's bottom-left corner: a 12 px bar about 160 px long, with
labels, on a translucent plate. It states the mode, the unit and the aggregation
(`×limit · Max per pixel`). When the heatmap is off, it shows the power-grid key (net or layer
colours) instead. Clicking it opens the colour popover.

<a id="colour-popover"></a>
## 6.4 The colour popover

Anchored to the legend (and to a `⚙` at the end of the ramp bar), it holds what people actually
change:

```
HEATMAP COLOURS                                          ✕
Mode       [ Signoff | Ramp | Bands ]
Aggregate  [ Max | Mean | Median | P90 | Failing % ]   per pixel
Palette    [▇▇▇▇ Viridis ▾]   [Reverse]
Range      [ 0.00 ] – [ 4.12 ] %         [ Auto: P99.5 ▾ ]
Scale      [ Linear | Log ]
Outside    below [ Clamp ▾ ]   above [ Clamp ▾ ]   [ Highlight above ]
           ▼ 0 below  ·  ▲ 19,338 above
Bands      [ 6 ]   [ Equal | Quantile | At limits ]
                                        [ Advanced… ]   [ Reset ]
```

- **Auto ranges:** P99.5 (default, `min → P99.5`), min → max, P1 → P99, and 0 → limit for the
  signoff result. The Range fields use the result's unit.
- **Outside the range:** below `Clamp | Transparent | Colour`; above `Clamp | Colour`.
  `Transparent` lets the dark die show through; plain black is not offered, because it is
  1.12:1 against the canvas.
- **Bands are never a hidden filter.** Each band row offers *Select band* and *Filter to band*. If a
  band is hidden for contour slicing, it is struck through on the legend and the scope bar shows
  `2 bands hidden`.
- **Hints appear where the problem is visible:** under the legend or histogram, dismissible, with
  one-click fixes. For example: *"98.4 % of instances fall in the bottom 12 % of the range"*
  `[Use P99.5]` `[Log scale]`.

<a id="advanced-colour"></a>
## 6.5 The Advanced colour window

`Advanced…` opens a floating, non-modal window, synchronized with the map, for what is rarely
needed:

| Section | Content |
|---|---|
| Palette and stops | the stop editor (click to add a stop, drag to move, drag off the bar to delete), OKLab or sRGB interpolation, reverse, even out |
| Perceptual checks | OKLab lightness plot with a `MONOTONIC ✓` badge; the palette under normal vision, deuteranopia, protanopia, tritanopia and grayscale, each of which can be previewed on the map |
| Transfer | `√x`, `γ` (0.25–4.0), `Equalize`. With Equalize, the legend shows its nonlinear tick spacing. |
| Bands table | per-band bounds, colours, counts and shares |
| Presets and specs | built-in and saved presets; the colour specification as JSON (copy, paste, import, export) so teams can standardize |

**Palettes** (all trimmed for a dark canvas, so their first entry is at least 1.5:1 against the
canvas, checked at build time): Viridis, Cividis, Inferno, Grayscale, Cool-Warm (diverging, kept
for future run comparisons) and Turbo (a familiar banded look for correlating with other tools'
screenshots, never the default).

Deliberately not offered: a diverging auto-range centred on the limit or a two-slope transfer
(Signoff mode already does this); black below the range (1.12:1 against the canvas); a separate
vision-simulation control (the perceptual-check strips do it); a separate diagnostics page (hints
appear inline); and range locking across scenarios (a session is one run).
