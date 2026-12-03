# Grid Analysis Viewer: GUI Design Specification

This directory specifies the **Grid Analysis Viewer** (`grid-analysis-viewer`), a native desktop
application (Qt Widgets with a Rust core engine) for reviewing and debugging power grids: IR-drop
signoff first, and grid electromigration (EM) next ([9.11](09-roadmap-and-future.md#grid-data)). It
is written for UX designers, EDA workflow architects, human-factors reviewers and implementers, and
can be read without the C++ or Rust source.

All examples use the synthetic golden runs ([3.9](03-data-model-and-signoff-rules.md#golden-runs)),
generated as chapter 11 describes.

---

## Document map

| Chapter | Scope |
|---|---|
| [1. Visual system, tokens, type and icons](01-visual-system-and-tokens.md) | colour tokens (measured), Signoff ramps, bundled fonts, number precision, the 9 pt floor, allowed glyphs, build-time assertions |
| [2. Workspace, top chrome and dialogs](02-workspace-layout-and-top-chrome.md) | the window, pixel budget, collapse and responsive rules, header and result selector, status bar, menus, Input Files, empty state, dialogs and Preferences |
| [3. Data model, supplies and signoff rules](03-data-model-and-signoff-rules.md) | one run per session, the result catalog, load checks, supplies and topology, arcs, units, rules, evaluation, views, worst and percentiles, the verdict, golden runs, LRP traces |
| [4. Filtering, selection, sets and the KPI strip](04-filtering-selection-and-kpis.md) | the set model, the scope bar, faceted SELECT, Keep and Exclude, Sets, Find and the quick filter, the Rules editor, the KPI strip |
| [5. Map, power grid and layers](05-map-power-grid-and-layers.md) | canvas anatomy and drawing order, colour modes, aggregation, the power grid, the Nets list, the Layers sidebar and bracket, the Display popover, hover and picking, navigation, the LRP trace overlay |
| [6. Distribution and colour](06-distribution-and-color.md) | the histogram and survival strip, the ramp bar, Signoff ramps, the legend, the colour popover, the Advanced colour window |
| [7. Navigator, Inspector and tables](07-navigator-inspector-and-tables.md) | the triage column, hotspots, the polymorphic Inspector, the tables, the Switches table, the Trace tab, exports |
| [8. Keyboard, mouse, undo, sessions and provenance](08-interaction-and-state.md) | keymap, mouse, command palette, long operations, undo, sessions, provenance stamps, the command line, remote displays, degraded states |
| [9. Roadmap, future capabilities and validation](09-roadmap-and-future.md) | three horizons (Reff and LRP in depth, tiled power density and the two-run delta mode first), and the validation plan |
| [10. Run bundle and file formats](10-run-bundle-and-file-formats.md) | run sources, the run bundle (manifest and tables), the DEF and LEF the viewer reads, the rules file, the session file |
| [11. Synthetic data](11-synthetic-data.md) | the generator; the golden design, runs and anchors; layout-based and scale datasets; self-checks |

Section references like **3.6** mean chapter 3, section 3.6.

---

## 1. Domain and personas

IR-drop signoff engineers inspect designs of **100,000 to 50,000,000+ placed cells and macros**,
over power grids of **tens of millions of stripes, followpins and via arrays** on 15–40+ layers,
often with several power domains and power-switched rails. One analysis run produces several kinds
of result (static and dynamic IR drop, effective resistance, least-resistance paths, power), and the
engineer moves between them. In seconds, they need to answer:

1. **Verdict:** does this block pass? How many instances fail, which is the worst violation, and how
   many are about to fail?
2. **Spatial pattern:** are the violations isolated spikes (a missing via, a weak pin connection) or
   regional bowls (high resistance to the pads, a dense cluster of switching)?
3. **Physical root cause:** in a failing region, is there a strap gap, a missing or undersized via
   stack, a high-activity cluster, an overloaded pad, too few power switches, or ground bounce?
   Which layers carry the resistance between a failing cell and its pad?
4. **Governance:** which rule governs a failing instance, on which supply, and do rules overlap?

---

## 2. Design tenets

### 2.1 Dark, neutral chrome; colour means data

Panels and controls use low-chroma dark slate. Saturated colour is reserved for signoff status
(fail red against pass blue, safe for every type of colour vision without a special mode), for
selection and the pinned object (cyan), and for the canvas: the heatmap and the power grid.

### 2.2 One canvas

The map composites the heatmap of one result, instances, the power grid, supplies, switches, LRP
traces and diagnostics on one canvas. Turning the heatmap off leaves a clean layout and power-grid
viewer with the same camera, pin and selection; there is no separate layout tab. Results are
switched on that one canvas, never shown as competing rasters.

### 2.3 Signoff truth is separate from exploration

- The **design verdict** in the header is computed on the whole run, the signoff result and the
  current rules, and no filter, selection, net choice, result on the map or colour mode changes it.
  Scoped figures always say what they are about.
- **Percent of nominal is the unit of record for IR.** Every limit is a percentage; mV is a label
  on single values. A view picks one arc per instance by normalized severity, so the colour, the
  rank and the readout always describe the same thing.
- Signoff colouring normalises each instance by its own limit, so several rules and several supply
  voltages share one map.
- **Display results** (everything but the signoff result) have no limits and no verdict. They never
  borrow Signoff colouring.
- **A pass needs complete evidence.** The verdict is `PASS` only when the run's inventory is covered
  and its supplies are verified. Otherwise it says `INCOMPLETE` and what is missing, and never
  wears PASS styling ([3.8](03-data-model-and-signoff-rules.md#verdict)).

### 2.4 Nothing floats over the data

Map and histogram hover readouts are docked in the status bar by default, and name the master cell,
never a long instance path. Chrome controls keep ordinary floating tooltips, next to the control
they describe.

### 2.5 Nailed-down, validated inputs; stamped outputs

A loaded file can't be replaced during a session, inputs are cross-checked when they load, and
everything the viewer emits (screenshots, exports, sessions) carries its provenance.

### 2.6 Table and chrome hygiene

Units live in column headers; numerals are right-aligned and tabular; rows stay neutral; and every
pass/fail distinction pairs colour with a shape and a word.

### 2.7 The map gets the pixels

What changes constantly is on screen: drawn over the canvas, or, for the layer stack, in a narrow
sidebar docked beside it; what changes occasionally is in popovers; what changes rarely is in
dialogs. At the default window the map canvas is 926 × 747 px (778 px wide with the Layers sidebar
open), about 1,506 px wide with both side columns collapsed.

### 2.8 Render what the run says

The viewer displays analysis results; it doesn't recompute them. LRP traces are drawn exactly as the
run provides them, and every derived figure (percentiles, hotspots, the drop split) is defined in
this specification so its origin is never in doubt.

---

## 3. The triage loop

The layout follows the order in which IR review is actually done:

1. **Verdict:** the header's verdict chip, and the Navigator's verdict matrix by quantity or by
   supply.
2. **Where:** hotspots, classified as isolated, cluster, regional or secondary-pin spike, each with
   a likely cause (grid, activity or switches); `]` / `[` step through them.
3. **Why:** the Inspector's *Why*, *Where the drop goes* and *Other results* sections, with every
   figure set against its supply net's distribution; other results (Reff, static IR, power) one key
   away on the map.
4. **Trace:** the pinned instance's LRP trace on the map and in the Trace tab, element by element
   with the resistance per layer; the power grid, the Nets list and the layer bracket
   (`PgUp` / `PgDn`).
5. **Next:** `N` for the next worst instance, `]` for the next hotspot.
6. **Share:** stamped screenshots, exports with provenance, sessions with fingerprints, and a
   pasteable view reference.

---

<a id="glossary"></a>
## 4. Glossary

| Term | Meaning |
|---|---|
| Arc | one of an instance's power pins paired with its ground pin; arc results are stored per arc |
| AT RISK | passing, but within the guard band: `g < s ≤ 1` (default `g` = 0.9) |
| Bracket | the range selector beside the stack in the Layers sidebar that sweeps a window of layers up and down |
| Candidate | an arc (or pin) that could represent an instance in the current view |
| Carrier | what a result's values are attached to: arc, instance or tile |
| Display result | any result other than the signoff result: viewable, no limits, no verdict |
| EFF · PWR · GND | rail-to-rail compression · power-pin drop · ground-pin bounce. Static: `EFF = PWR + GND`; dynamic: `EFF ≤ PWR + GND`. For Reff and LRP, `EFF` is the loop through both pins. |
| Exploration limit | a per-result threshold for counting and a dashed line; never a rule |
| INCOMPLETE | the verdict when nothing fails but the evidence doesn't cover the run; never shown as a pass |
| Inventory | the run's arcs: everything the design verdict must cover |
| LRP | least-resistance path from a pin to a pad; its resistance is the `lrp` result |
| LRP trace | the element-by-element path of one pin's LRP, as the run provides it |
| Nominal | a supply net's nominal voltage, from the run; the base of every IR percentage |
| Over limit | value − limit, in %: `+` is a violation, `−` is headroom |
| Power state | `on` or `off` per switched net in a run |
| Reff | effective resistance between a pin and the pads of its net |
| Result | one kind of analysis output in a run (static IR, dynamic IR, Reff, LRP, power, …) |
| Result catalog | the list of a run's results |
| Rule | a selector, the quantities it applies to, and a limit in % |
| Run | one execution of the analysis, for one scenario; a session holds one |
| Run bundle | the on-disk form of a run that this repository reads ([10.2](10-run-bundle-and-file-formats.md#bundle)) |
| Set | a saved SELECT expression; never a rule |
| Severity `s` | value ÷ limit; fails when `s > 1` |
| Signoff result | the one IR result that carries the rules and the verdict |
| Supply net | a power or ground net; switched nets are fed from an always-on parent through power switches |
| Trace element | one resistor of an LRP trace: a wire, a via or a switch |
| View | a result, a quantity of it, and a selection of power nets |
| WHAT-IF | the state after any rule edit, labelled everywhere until saved or reverted |
| WIN · ELAPSE | worst switching window · whole simulated interval (dynamic results) |

---

<a id="conventions"></a>
## 5. Conventions in this specification

- **Numbers.** Figures that appear in the anchors table ([11.5](11-synthetic-data.md#anchors)) are
  exact: the golden dataset produces them, and the implementation is tested against them. Other
  figures in mockups (pixel counts, shape counts, percentiles not anchored, pad currents) are
  illustrative.
- **Mockups** are drawn in text. Symbols such as `▲` `✓` `⚠` `✕` `⌕` `⤢` `↶` `◂` `◆` `●` stand for the
  painted icons and handles of [1.4](01-visual-system-and-tokens.md#icons); they are not characters
  to render. Bar characters (`█ ▇ ▁`) stand for drawn bars.
- **"Disabled with a reason"** means the control stays in place, is greyed, and its tooltip gives
  the reason in the words quoted.
- **Names.** Instance names are `/`-separated; masters, nets and layers are as in the design files.

---

<a id="build-order"></a>
## 6. Building from this specification

A suggested order, each step usable on its own and tested against the golden anchors that apply to
it:

1. **Data:** the run-bundle reader and writer and the DEF/LEF reader
   ([10](10-run-bundle-and-file-formats.md)); `gav-synth golden` and `gav-synth check`
   ([11](11-synthetic-data.md)).
2. **Truth model:** supplies, arcs, units, rules, evaluation, views, worst, percentiles and the
   verdict ([3](03-data-model-and-signoff-rules.md)), headless, with the anchors as unit tests.
3. **Map:** the canvas, heatmap, power grid, layers and bracket, hover and picking, navigation
   ([5](05-map-power-grid-and-layers.md)).
4. **Chrome:** header and result selector, scope bar, KPI strip, status bar, Input Files
   ([2](02-workspace-layout-and-top-chrome.md), [4](04-filtering-selection-and-kpis.md)).
5. **Triage:** Navigator, hotspots, Inspector, tables, the Trace tab and overlay
   ([7](07-navigator-inspector-and-tables.md)).
6. **Distribution and colour** ([6](06-distribution-and-color.md)).
7. **State:** undo, sessions, provenance, the command line, degraded states
   ([8](08-interaction-and-state.md)).
8. **Scale:** `gav-synth scale` and the performance budgets ([9.17](09-roadmap-and-future.md#validation)).

---

<a id="open-questions"></a>
## 7. Open questions

1. **Timing data.** Timing windows and slack could explain simultaneous switching and rank failures
   by criticality ([9.16](09-roadmap-and-future.md#other-future)). Which form would the analysis
   flow provide?
2. **EM data.** Grid EM is in scope ([9.11](09-roadmap-and-future.md#grid-data)). Which form will
   the analysis flow provide: utilization per shape and via, or currents and limits separately? For
   which current measures (average, RMS, peak)?
3. **Qt version.** Qt 5 or Qt 6 as the deployment floor
   ([9.16](09-roadmap-and-future.md#other-future))?
4. **Grid-net colours.** Few colours stay distinct for colour-blind viewers and legible with casing:
   two power nets (gold and a pale mint) and a grey ground pass every rule. A third always-on power
   net would need weaker separation, with casing and labels carrying the difference. Is that
   acceptable?
5. **Team defaults.** The guard band (0.9), the hotspot settings (20 µm radius, 1 member, the class
   and cause thresholds) and the switch Vds limit (2.5 % in the golden runs) should come from the
   project's methodology.
6. **Resistance rules.** Reff limits in Ω ([9.3](09-roadmap-and-future.md#reff)): per cell class,
   per master, or per net? And should they share the IR verdict chip or have their own?
