# Grid Analysis Viewer: GUI Design Specification

This directory specifies the **Grid Analysis Viewer** (`grid-analysis-viewer`), a native desktop
application (Qt Widgets with a Rust core engine) for IR-drop signoff. It is written for UX
designers, EDA workflow architects, human-factors reviewers and implementers, and can be read
without the C++ or Rust source.

All examples use synthetic design, cell, instance and net names, and every number comes from the
golden runs ([3.9](03-data-model-and-signoff-rules.md#golden-runs)).



---

## Document map

| Chapter | Scope |
|---|---|
| [1. Visual system, tokens, type and icons](01-visual-system-and-tokens.md) | colour tokens (measured), Signoff ramps, bundled fonts, the 9 pt floor, allowed glyphs, build-time assertions |
| [2. Workspace, top chrome and dialogs](02-workspace-layout-and-top-chrome.md) | the window, pixel budget, collapse and responsive rules, header, status bar, menus, Input Files, empty state, dialogs and Preferences |
| [3. Data model, supplies and signoff rules](03-data-model-and-signoff-rules.md) | one run per session, inputs and load checks, supplies and topology, arcs, units, rules, evaluation, views, worst, the verdict, golden runs |
| [4. Filtering, selection, sets and the KPI strip](04-filtering-selection-and-kpis.md) | the set model, the scope bar, faceted SELECT, Keep and Exclude, Sets, Find and the quick filter, the Rules editor, the KPI strip |
| [5. Map, power grid and layers](05-map-power-grid-and-layers.md) | canvas anatomy and drawing order, colour modes, aggregation, the power grid, the Nets list, the Layers sidebar and bracket, hover and picking, navigation |
| [6. Distribution and colour](06-distribution-and-color.md) | the histogram and survival strip, the ramp bar, Signoff ramps, the legend, the colour popover, the Advanced colour window |
| [7. Navigator, Inspector and tables](07-navigator-inspector-and-tables.md) | the triage column, hotspots, the polymorphic Inspector, the tables, the Switches table, exports |
| [8. Keyboard, mouse, undo, sessions and provenance](08-interaction-and-state.md) | keymap, mouse, command palette, long operations, undo, sessions, provenance stamps, headless use, remote displays, degraded states |
| [9. Roadmap, future capabilities and validation](09-roadmap-and-future.md) | multi-run delta mode, power-up analysis, bookmarks, waivers, review tools, mode unification, CI, and the validation plan |

Section references like **3.6** mean chapter 3, section 3.6.

---

## 1. Domain and personas

IR-drop signoff engineers inspect designs of **100,000 to 50,000,000+ placed cells and macros**,
over power grids of **tens of millions of stripes, followpins and via arrays** on 15–40+ layers,
often with several power domains and power-switched rails. In seconds, they need to answer:

1. **Verdict:** does this block pass? How many instances fail, which is the worst violation, and how
   many are about to fail?
2. **Spatial pattern:** are the violations isolated spikes (a missing via, a weak pin connection) or
   regional bowls (high resistance to the pads, a dense cluster of switching)?
3. **Physical root cause:** in a failing region, is there a strap gap, a missing via stack, a
   high-activity cluster, an overloaded pad, too few power switches, or ground bounce?
4. **Governance:** which rule governs a failing instance, on which supply, and do rules overlap?

---

## 2. Design tenets

### 2.1 Dark, neutral chrome; colour means data

Panels and controls use low-chroma dark slate. Saturated colour is reserved for signoff status
(fail red against pass blue, safe for every type of colour vision without a special mode), for
selection (cyan), and for the canvas: the heatmap and the power grid.

### 2.2 One canvas

The map composites the IR raster, instances, the power grid, supplies, switches and diagnostics on
one canvas. Turning the heatmap off leaves a clean layout and power-grid viewer with the same
camera, pin and selection; there is no separate layout tab.

### 2.3 Signoff truth is separate from exploration

- The **design verdict** in the header is computed on the whole run and the current rules, and no
  filter, selection, net choice or colour mode changes it. Scoped figures always say what they are
  about.
- **Percent of nominal is the unit of record.** Every spec is a percentage; mV is a label on single
  values. A view picks one arc per instance by normalized severity, so the colour, the rank and the
  readout always describe the same thing.
- Signoff colouring normalises each instance by its own limit, so several rules and several supply
  voltages share one map.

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

What changes constantly is on screen, mostly drawn over the canvas, with the layer stack in one
docked sidebar while tracing; what changes occasionally is in popovers; what changes rarely is in
dialogs. At the default window the map canvas is 926 × 747 px,
about 1,506 px wide with both side columns collapsed.

---

## 3. The triage loop

The layout follows the order in which IR review is actually done:

1. **Verdict:** the header's verdict chip, and the Navigator's verdict matrix by quantity or by
   supply.
2. **Where:** hotspots, classified as spikes, clusters, bowls, switch-limited or secondary-pin
   spikes; `]` / `[` step through them.
3. **Why:** the Inspector's *Why* and *Where the drop goes* sections, with every figure set against
   its supply net's distribution.
4. **Trace:** the power grid, the Nets list and the layer bracket (`PgUp` / `PgDn`).
5. **Next:** `N` for the next worst instance, `]` for the next hotspot.
6. **Share:** stamped screenshots, exports with provenance, sessions with fingerprints, and a
   pasteable view reference.

---

<a id="glossary"></a>
## 4. Glossary

| Term | Meaning |
|---|---|
| Arc | one of an instance's power pins paired with its ground pin; values are stored per arc |
| AT RISK | passing, but within the guard band: `g < s ≤ 1` (default `g` = 0.9) |
| Candidate | an arc (or pin) that could represent an instance in the current view |
| EFF · PWR · GND | rail-to-rail compression · power-pin drop · ground-pin bounce; `EFF = PWR + GND` |
| WIN · ELAPSE | worst switching window · whole simulated interval (dynamic runs) |
| Nominal | a supply net's nominal voltage, read from the run's logs; the base of every percentage |
| Over limit | value − limit, in %: `+` is a violation, `−` is headroom |
| Power state | `on` or `off` per switched net in a run |
| Rule | a selector, the quantities it applies to, and a limit in % |
| Set | a saved SELECT expression; never a rule |
| Severity `s` | value ÷ limit; fails when `s > 1` |
| Supply net | a power or ground net; switched nets are fed from an always-on parent through power switches |
| View | a metric, a window and a selection of power nets |
| WHAT-IF | the state after any rule edit, labelled everywhere until saved or reverted |
| Bracket | the range selector beside the layer list that sweeps a window of layers up and down the stack |

---

<a id="open-questions"></a>
## 5. Open questions

1. **Timing windows and auxiliary data.** What do these optional inputs enable? No feature uses
   them yet.
2. **Static results.** Static analysis has no time windows. Should static results get a dedicated
   mode, with its own quantities, defaults and layout, or stay a run without a window dimension, as
   now?
3. **Electromigration.** Is EM in scope? The personas say "EMIR"; the design covers IR only.
4. **Qt version.** Qt 5 or Qt 6 as the deployment floor
   ([9.11](09-roadmap-and-future.md#other-future))?
5. **Grid-net colours.** Few colours stay distinct for colour-blind viewers and legible with casing:
   two power nets (gold and a pale mint) and a grey ground pass every rule. A third always-on power
   net would need weaker separation, with casing and labels carrying the difference. Is that
   acceptable?
6. **Team defaults.** The guard band (0.9), the hotspot clustering radius and minimum members, and
   the switch Vds limit (2.5 % in the golden runs) should come from the project's methodology.
