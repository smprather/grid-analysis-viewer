# 4. Filtering, Selection, Sets and the KPI Strip

The viewer keeps three things apart: **subsetting** what you look at (FILTER), **highlighting** part
of it for comparison (SELECT), and **signoff** (rules and the verdict, chapter 3). Nothing in this
chapter changes the design verdict.

---

<a id="set-model"></a>
## 4.1 The set model

| Set | Definition |
|---|---|
| **D** | every instance of the run |
| **F** ⊆ D | instances passing every enabled FILTER chip (an ordered AND funnel; any chip can be negated). With no chips, F = D. |
| **Sel** ⊆ F | instances matching the SELECT expression, when SELECT has chips |
| **A** | the active set: Sel when SELECT is active, otherwise F, minus instances with no value in the current view |

- Sets contain instances. What an instance shows is decided by the **view** (result, quantity and
  net selection, [3.6](03-data-model-and-signoff-rules.md#views)), which picks one arc per instance.
- Instances without a value in the view are left out of A and counted, by reason, in the `NA`
  slot of the KPI strip ([3.3](03-data-model-and-signoff-rules.md#na)).
- Selection is criteria-based and evaluated inside F, so `|Sel|` can change when FILTER changes.
  When it does, the SELECT count flashes briefly so the change isn't a surprise.
- **Tile results** describe area, not instances: while one is on the map, the tiles are drawn and
  counted whatever F and Sel are, and the scope bar says `tile result · filters don't apply`. F and
  Sel still apply to instance outlines, tables and the signoff figures
  ([3.1.1](03-data-model-and-signoff-rules.md#results)).

| View | Outside F (`D \ F`) | Unselected (`F \ Sel`) | Selected |
|---|---|---|---|
| Map | die silhouette in `map_context` | dimmed, or hidden under *Selection only* | full colour; boxes outlined in `accent` |
| Distribution | excluded | muted backdrop bars, or hidden under *Selection only* | foreground bars |
| KPI strip | excluded | the `(… in filter)` figures | the headline figures |
| Tables | excluded | dimmed rows, or hidden under *Selection only* | full-contrast rows |

**Selection in context / Selection only** (`O`) is one global toggle, mirrored in the map,
Distribution and Tables headers.

---

<a id="scope-bar"></a>
## 4.2 The scope bar

One **34 px** bar holds FILTER on the left and SELECT on the right, split 60/40 by a draggable
divider.

```
FILTER  rule = clk_tree  ›  WIN·EFF ≥ 2.0 %   1,842 of 3,867,571  ✕ ║ SELECT  Box A ∪ B   318   [Keep] [Exclude]  ✕
FILTER  All 3,867,571 instances   [+ Filter  /]                      ║ SELECT  Drag on map or histogram   [+ Select]
```

- When F ≠ D, the FILTER zone is tinted and the KPI strip says `IN FILTER`. Not looking at the
  whole design must be impossible to miss.
- **No hidden filters.** Any control that removes instances or arcs from view appears in the scope
  bar. A narrowed net selection shows as `nets: VDD_CORE +1`
  ([5.6](05-map-power-grid-and-layers.md#nets)). Hiding geometry (power-grid nets, layers) doesn't
  count; it hides shapes, not instances.
- Chips that don't fit collapse into an overflow chip, `+3 ▾`.

### Chips

```
 rule = clk_tree  42,180   ›   WIN·EFF ≥ 2.0 %  1,842 ✕      NOT  cell ~ ^FILL   3,861,002
 └──────── click: edit ─────────┘                └ ✕ on hover   └ negation as a word, never "!"
 disabled:  r̶u̶l̶e̶ ̶=̶ ̶c̶l̶k̶_̶t̶r̶e̶e̶   (50% opacity, struck through, count shown as "off")
```

- **Click the body** to edit in an anchored popover: enable switch, NOT switch, pattern or bounds,
  live count, delete. Counts recompute on a 150 ms debounce while typing.
- **`✕`** appears on hover with a hit area of at least 20×20 px. Middle-click also removes.
- Enable/disable is in the popover and the context menu, and `Space` toggles a focused chip. There
  is no checkbox glyph in the chip, because `✓` means PASS elsewhere.
- Chips are reachable from the keyboard: `Tab` into the bar, arrows between chips, `Enter` to edit,
  `Delete` to remove.
- Each FILTER chip shows the count remaining after it. Hovering shows how many it removed.
- **Value chips name their result and quantity** and keep them when the view changes: switching to
  GND, or to another result, doesn't silently re-evaluate a filter made on `WIN·EFF`. The signoff
  result's quantities are written bare (`WIN·EFF ≥ 2.0 %`, `Failing (WIN·EFF)`); other results carry
  their label (`Reff·EFF ≥ 100 Ω`, `Power density ≥ 2.0 W/mm²`). Values are entered in the result's
  unit; for IR, always in %, and when every arc in scope has one nominal the popover shows the mV
  equivalent as a hint.

### `+ Filter` categories

Failing · At risk · Value range (any result and quantity; `≥`, `≤`, between) · Rule (governed by /
matched by) · Cell (glob/regex) · Instance path (glob/regex) · Cell class · Attribute · Pin role ·
Region (box) · Hotspot · Fed by pad · Fed by switch · Has LRP trace · Set.

### SELECT combines by facet

Each kind of criterion is a **facet**: Box, Cell, Rule, Value range (one facet per result and
quantity), Failing, At risk, Hotspot, Fed by, Set.

- **Within a facet, chips combine with OR**; boxes can also be subtracted.
- **Across facets, chips combine with AND.**
- Each facet shows as one compound chip: `Box: A ∪ B − C` · `Cell: CLKBUF_X16 ∪ CLKBUF_X8` ·
  `WIN·EFF 3.0–4.5 %` · `Reff·EFF ≥ 100 Ω` · `Failing`.

| Gesture | Effect on SELECT |
|---|---|
| Map drag | replace the Box facet with one box |
| `Shift` + map drag | add a box (∪) |
| `Ctrl+Shift` + map drag | subtract a box (−) |
| `Ctrl` + map drag | zoom box; SELECT untouched |
| Histogram drag | replace the Value facet of the result and quantity on the histogram |
| Cells-table row click / `Ctrl`+click | replace / extend the Cell facet |
| Pads or Switches row click | replace the Fed-by facet |
| FAILING tile, `Ctrl+Shift+F` | toggle the Failing facet |
| Inspector `Select cell` / a rule name | replace the Cell / Rule facet |

"Failing CLKBUF instances in this box with Reff over 100 Ω" takes four gestures, and no gesture
wipes out facets it didn't touch.

---

<a id="keep-exclude"></a>
## 4.3 Keep, Exclude, Clear

- **Keep** (`K`) turns each SELECT facet into a FILTER chip and clears SELECT.
- **Exclude** (`X`) appends `NOT (whole SELECT expression)` to FILTER and clears SELECT.
- **Clear selection** (`Ctrl+D`) and **clear filters** (`Ctrl+Backspace`) act only when focus is
  outside a text field, where those chords edit text. `Esc` never clears SELECT.

Exclude hides instances from the *view*. It isn't a waiver: excluded violations still count in the
design verdict. Waivers are planned ([9.8](09-roadmap-and-future.md#waivers)).

---

<a id="sets"></a>
## 4.4 Sets

A **Set** is a saved SELECT expression: an exploration bookmark that can be recalled, never a rule.

- `[Sets ▾]` sits at the left of the SELECT zone: recall, save the current expression, rename,
  delete.
- `Sets ▾ → Members of rule…` offers both **governed by** and **matched by**, which differ when
  rules overlap.
- Sets are saved in the session. A set can't become a rule; rule selectors are static attributes
  only ([3.4](03-data-model-and-signoff-rules.md#rules)).

---

<a id="find"></a>
## 4.5 Find and the quick filter

- **Find** (`Ctrl+F`) *locates*. It searches instance or cell names (glob/regex toggle), shows
  `12 matches`, and `Enter` / `Shift+Enter` step through them, pinning and zooming each. Two buttons
  promote the result into the set model: **Select all 12** and **Filter to matches**. Table rows
  always show F or Sel, nothing else.
- **Quick filter** (`/`) opens a one-line query with autocomplete. Each term becomes one chip;
  `Enter` adds to FILTER, `Shift+Enter` to SELECT. The `+ Filter` menu shows the equivalent query
  text, so the syntax teaches itself.

```
/  cell:CLKBUF*  rule:clk_tree  eff>2%  reff.eff>100  not inst:u_dft/*
   keys: cell inst rule class attr role eff pwr gnd failing atrisk box hotspot fedby trace set
         <result id>.<quantity>  (Tab completes names, result ids and quantities)
```

- `eff`, `pwr` and `gnd` are the signoff result's metrics in the current window; `win.eff` names the
  window explicitly.
- `<result id>.<quantity>` reaches any result: `static.eff>1.5%`, `reff.pwr>60`, `power.total>0.2mW`,
  `pdens.total>2`. A bare number takes the result's display unit (%, Ω, mW, W/mm²); a unit suffix
  overrides it.

<a id="rules-editor"></a>
### The Rules editor

The header's Rules chip (`T`) opens the **Rules** dialog. Rules are defined in
[3.4](03-data-model-and-signoff-rules.md#rules); this is where they are edited, and every edit
enters WHAT-IF.

| Column | Notes |
|---|---|
| Order (drag handle) | priority under *first match*; greyed under *strictest match* |
| Name · Selector | pattern type stated (`glob` / `regex`), case flag, anchoring stated |
| Applies to · Limit | `WIN·EFF · 6.5 %`. Limits are percentages only. A rule that applies to GND must name its power nets. |
| Matched · Governs · Overlaps · Failing | live recount on a debounce while typing |
| ⚠ | invalid pattern · governs nothing · a looser rule wins over a stricter one that also matches |

Also in the dialog:
- **switch rules**: switched nets, window and Vds limit, with failing counts;
- a **"Which rule governs…?"** box: type an instance name and see the resolution trace, arc by arc;
- the rule-set source, resolution policy, guard band and unknown policy;
- the WHAT-IF diff with **Revert** and **Save as…**;
- import and export ([10.6](10-run-bundle-and-file-formats.md#rules-file)).

---

<a id="kpi-strip"></a>
## 4.6 The KPI strip

One **40 px** row of figures for the **active set in the current view**, always prefixed with its
scope. Every slot is always present, so nothing shifts when a selection is made, NA appears or the
result on the map changes.

```
IN SELECTION 318 of 1,842 | FAILING 142 (612 in filter) | WORST 1.40×  +2.62 % | AT RISK 41    | P50 6.12  P99 8.60  PEAK 9.12 % | NA 0
IN DESIGN 3,867,571       | FAILING 655                 | WORST 1.40×  +2.62 % | AT RISK 2,318 | P50 1.90  P99 4.10  PEAK 9.47 % | NA 0
```

| Slot | Shows | Click |
|---|---|---|
| Scope | `IN DESIGN`, `IN FILTER` or `IN SELECTION`, with counts | — |
| FAILING | failing instances in A, with the in-filter figure when SELECT is active. Shown with the fail colour and icon when > 0. A scoped zero is shown neutral, never as a pass. | toggles the Failing facet (`Ctrl+Shift+F`) |
| WORST | the worst instance's severity and over-limit ([3.7](03-data-model-and-signoff-rules.md#worst)); the tooltip adds its cell, Σ over-limit and mean over-limit | pins and zooms to the worst instance |
| AT RISK | instances with `g < s ≤ 1` | toggles the At-risk facet |
| Statistics | P50, P99 and PEAK; P99.9 and PEAK's cell in the tooltip | — |
| NA | instances with no value in the view, by reason (`off`, `unconnected`, `no nominal`, `no activity`, `no data`) | selects them |

**With a display result on the map** the same slots show:

```
IN DESIGN 3,867,571       | ABOVE 100.00 Ω 31,204       | HIGHEST 412.30 Ω  FILL_X1 | FAILING (signoff) 655 | P50 21.40  P99 88.10  PEAK 412.30 Ω | NA 0
```

| Slot | Shows |
|---|---|
| ABOVE | the count above the result's **exploration limit**, labelled as not a signoff rule, in neutral styling; `—` until a limit is set. Click to set it; it is saved per result in the session and drawn on the histogram as a dashed line labelled `exploration limit`. |
| HIGHEST | the highest value in A and its master cell; click pins and zooms to it |
| FAILING (signoff) | the signoff failing count in the same scope, styled as FAILING |
| Statistics | P50, P99 and PEAK in the result's unit |

For a **tile result**, the scope slot reads `TILES 1,600`, ABOVE and HIGHEST count and name tiles,
statistics are over tiles, and NA counts tiles without data. FAILING (signoff) keeps the design
figure.

- Clickable slots have a hover state, a pointer cursor and a tooltip naming the action and its
  shortcut.
- Every acronym and label is expanded once, in its tooltip.
