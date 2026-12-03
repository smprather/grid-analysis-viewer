# 9. Roadmap, Future Capabilities and Validation

This chapter lists what the design deliberately leaves for later, in three horizons, and what is
already in place to make each item cheap to add. It ends with the plan for validating the design
with users.

---

<a id="horizons"></a>
## 9.1 How to read this roadmap

- **Horizon 1 (next):** resistance and comparison. Effective resistance and LRP tracing are the top
  priorities, followed by tiled power density and the two-run delta mode.
- **Horizon 2:** signoff workflow and data breadth, including grid electromigration (EM).
- **Horizon 3:** polish and platform.
- **Not planned: decoupling-capacitance features**: no decap maps, decap-insertion guidance or
  decap-starved hotspot causes. At current nodes a decap's series resistance is too high for the
  frequency content of ~10 ps edges, so decaps don't reduce dynamic IR drop. Fix guidance
  ([9.16](#other-future)) suggests grid, via and switch changes and spreading cells instead.

Items within a horizon are in priority order. Each lists what is **already in place**, so the
architecture keeps room for it now.

---

## Horizon 1: resistance and comparison

<a id="multi-run"></a>
## 9.2 Two-run delta mode

A session holds one analysis run today ([3.1](03-data-model-and-signoff-rules.md#session)). Loading
a second run turns the viewer into a **delta display**: the fix-and-verify loop (add straps or vias,
re-run, compare) is the most frequent IR workflow after first triage.

**Planned:**
- `File → Compare with run…` loads a second run read-only, labelled `REF` with its own provenance.
  Arcs are matched by identity and results by kind and label, and the match report comes first
  (`3,861,004 matched · 6,567 only in current · 402 only in REF`).
- **Delta view** `current − REF` for any result present in both: IR in % and in severity, Reff and
  LRP in Ω, power in mW. It uses a diverging palette centred on 0 (Cool-Warm is already bundled).
  KPI deltas (`FAILING 655 → 598 (−57)`) and SELECT presets for *new failures*, *fixed* and
  *persisting*.
- **Trace comparison:** the same pin's LRP trace in both runs, side by side in the Trace tab and
  overlaid on the map in two styles, with the per-layer difference in resistance.
- **Correlation plots** that pop out: per-arc scatter of REF against current, coloured by severity
  and brushed both ways with the map ([9.6](#scatter)).
- Colour ranges are the same for both runs by default. Because % is the unit of record, runs at
  different voltages compare fairly without extra work.

**Already in place:** values keyed by (run, result, item); a run list in the session file with a
fingerprint per input; nominals, topology and the result catalog per run; views and statistics
that take the run as an input; a colour pipeline with room for a diverging delta mode; a general
plot pop-out window; and a slot in the header's run chip.

<a id="reff"></a>
## 9.3 Effective resistance in depth

Reff is on the map, in hover, the Inspector and the hotspot measures today, as a display result.
Next:

- **Resistance rules:** limits in Ω per cell class, master or net (`Reff·EFF ≤ 60 Ω for clock cells`),
  with their own verdict row and Signoff colouring for Reff. They are a second rule family, separate
  from the % IR rules, so an IR limit can never be written in Ω by mistake. This gives grid-quality
  signoff before stimulus exists.
- **Resistance hotspots:** clusters of high-Reff pins, found and classified like IR hotspots, so weak
  grid areas show up independently of activity.
- **Reff breakdown by layer**, when the analysis tool provides it: how much of each pin's Reff sits
  in each layer and via level, as a stacked bar in the Inspector and a per-layer heatmap.
- **Grid-only Reff on tiles**, when the tool provides Reff at regular grid points rather than at
  instance pins, for early floorplan reviews.

**Already in place:** the `reff` result kind with `PWR`, `GND` and loop `EFF`; percentile ranks per
supply net; display results with their own colour state; the exploration limit; `custom` results
for any per-layer data a tool can provide.

<a id="lrp-depth"></a>
## 9.4 LRP tracing in depth

Today one trace is shown at a time: the pinned instance's, for one pin. Next:

- **Several traces at once:** the worst N instances, every pin fed by one pad, or the members of a
  hotspot, drawn together with the selected one emphasized.
- **Per-layer aggregation across traces:** *By layer* for a set of traces, which answers "which layer
  dominates H1's paths?" in one table.
- **Trace from a pad:** every traced path that ends at a pad, drawn as a tree, with the share of the
  pad's pins in each branch.
- **Follow trace:** stepping through Trace-tab rows moves the layer bracket so the element's layer is
  always inside it.
- **Point-to-point resistance** between any two objects (pin to pin, pin to pad, pad to clamp), when
  the analysis tool provides it, shown with the same table and overlay as a trace.

**Already in place:** the trace data model and its element types; the overlay and the Trace tab;
per-layer grouping; *Move bracket to this layer*; extra trace columns passed through untouched.

<a id="density"></a>
## 9.5 Tiled power density computed by the viewer

Power density is a tile result when the run provides it. Next, the viewer computes it itself:

- **Derived tiles** from any instance power result (total or one component), at a tile size the user
  picks (5–500 µm, default 50 µm), so density is available even when the run lacks it, and at a size
  matched to the grid pitch.
- **Isolines** of power density drawn over the IR heatmap, so "is this bowl under a power-density
  peak?" reads in one view, without two rasters competing.
- **Reff × density** on the same tiles, as an early estimate of where drop will concentrate.

**Already in place:** tile results, their drawing, statistics and hover; the local-power measure of
the Inspector and the hotspots.

<a id="scatter"></a>
## 9.6 Scatter and correlation plots within one run

Any two quantities per instance, plotted against each other: Reff against WIN·EFF, power against
WIN·EFF, static against dynamic. Points are coloured by signoff severity, brushing works both ways
with the map, and the plot pops out like the Distribution. A grid-limited hotspot sits high on
Reff; an activity-limited one sits high on power.

**Already in place:** every result keyed by the same arcs and instances; the pop-out window; brushing.

---

## Horizon 2: signoff workflow and data breadth

<a id="power-up"></a>
## 9.7 Power-up analysis

Turning a switched domain on draws in-rush current through the switches, usually in a staged
enable chain. Signoff checks the wake-up time, the peak in-rush current, and the droop on the
domains that are already running.

- Load power-up results as their own result kinds. The headline map is the **time for each pin to
  reach 95 % of nominal**, a scalar the heatmap already handles; it shows the enable chain sweeping
  across the domain. Per-switch turn-on times go in the Switches table.
- During a power-up run the ramping supply's state is `ramping`: its pins are judged by wake-up
  time, not by static drop. The other supplies are live and judged normally, as victims.
- Limits for wake-up time, peak in-rush current and victim droop (in % of the victim's own nominal):

```
POWER-UP  VDD_MATH_SW   run math_wakeup
  wake-up time (to 95 % of 0.750 V)     1.62 µs   limit 2.0 µs    ✓
  peak in-rush current                  412 mA    limit 500 mA    ✓
  worst droop on VDD_CORE during ramp   5.1 %     limit 5.0 %     ▲  u_core_top/u_alu_3/…
```

- Waveforms of supply voltage over time per domain (minimum, mean and maximum over its pins), of the
  parent at the worst victim, and of in-rush current, with enable-chain milestones marked.
- Later still: a time scrubber that animates the switched-rail voltage map through the ramp, and
  the enable chain drawn in turn-on order with gaps highlighted.

<a id="waivers"></a>
## 9.8 Waivers

A **waiver file** (selector, rule, reason, owner, optional expiry) is loaded like the rules file.
Waived violations stay visible (hatched fail colour on the map, a `WAIVED` chip in the Inspector)
and are counted separately: `FAIL 655 (48 waived, 607 open)`. The verdict passes only when no
violations are open. Expired waivers revert to open and are flagged. Exclude remains a view
filter, never a waiver ([4.3](04-filtering-selection-and-kpis.md#keep-exclude)).

<a id="bookmarks"></a>
## 9.9 Bookmarks, annotations and review tools

- **View bookmarks** (`Ctrl+B`): camera, pinned object, result and quantity, layer state and bracket,
  measurement rulers and an optional note. Bookmarks live in the Navigator's Views tab, persist in
  sessions and export as a list for review meetings.
- **Pin annotations:** a text callout at a world coordinate that appears in screenshots.

<a id="review-marks"></a>
- **Review marks:** mark a hotspot or instance *reviewed*, *fix needed*, *waiver candidate* or
  *explained*, with a note. Marks persist in the session, and the Navigator shows progress
  (`reviewed 3/9`).
- **Picked set:** `Ctrl+click` on the map or on table rows toggles membership in a `Picked (7)`
  facet, which can be copied as a name list or exported.
- **Multi-row table selection:** `Ctrl` / `Shift` + click, then *Add to picked*, *Select these*,
  *Copy as TSV*, *Copy names*.
- **Funnel reordering:** drag FILTER stages to reorder them. AND is commutative, so only the
  per-stage counts change.

<a id="ci"></a>
## 9.10 Headless reports and CI gating

- `--report out.json`: the verdict matrix, per-rule counts, worst items, hotspots with classes, the
  at-risk count, and the provenance.
- `--fail-on-violation`: a non-zero exit status on `FAIL`, and a different one on `INCOMPLETE`, so an
  IR verdict can gate a flow and missing evidence never passes for a pass.
- `--bookmarks session.gav.json --out-dir pngs/`: every bookmark rendered as a stamped PNG.

<a id="grid-data"></a>
## 9.11 Grid data and electromigration (EM)

- A **grid-shape carrier** for results: values per DEF shape or per grid node, so the grid itself can
  be coloured. First uses: **voltage** on the heatmap's palette and range, so drop along the grid
  and drop at the cells read on one scale (power nets in % of the net's nominal; the ground net in
  mV, because a shared ground has no single % base); and **current density**.
- **Grid electromigration** is in scope: the viewer is for EM and IR review, IR first. The run
  provides, per shape and via, the current and its **EM utilization**: current over the limit that
  applies to that shape, in %. Utilization is already normalized, so shapes of every layer and
  width share one Signoff-coloured grid, as arcs on different supplies share one IR map. EM gets
  its own rule family (limits on utilization, in %), its own row in the verdict matrix, worst lists
  and hotspots of shapes, and the bracket to walk a failing via stack. As with LRP traces, the
  viewer renders what the run computes and derives no limits itself.
- A **V(t) sparkline** in the Inspector where the run has per-instance voltage waveforms, with the
  window bands marked.

<a id="n-runs"></a>
## 9.12 More than two runs

- **Envelope view:** the worst value per arc across N runs (corners, stimulus sets), with the
  governing run named per instance.
- **Trends:** verdict and KPI figures across a series of runs (nightly regressions), as a small
  chart in the run popover and in headless reports.

<a id="byod"></a>
## 9.13 Your own data and scripting

- **Import a column** (CSV or Parquet keyed by instance name, or by tile) as a `custom` result from
  the GUI, for timing slack, congestion, temperature or anything else, without a new run.
- **A Python API** over the core's data model, from an embedded console and from batch scripts, for
  one-off queries and custom reports.
- **Plug-in run sources** registered at start-up ([10.1](10-run-bundle-and-file-formats.md#run-sources)).

---

## Horizon 3: polish and platform

<a id="unification"></a>
## 9.14 Unifying the Signoff and Ramp modes

Signoff and Ramp already colour the same arc per instance, through one colour and legend pipeline
([5.3](05-map-power-grid-and-layers.md#colour-modes)). What still differs is the axis (×limit or %)
and whether 1.0 is a hard break. A unified mode would be one palette on the ×limit axis, with the
limit as a landmark on the legend and % in the readouts. The Signoff ramp tokens are already
lightness-monotonic across the limit ([1.1](01-visual-system-and-tokens.md#signoff-ramps)), which
is the property a unified palette needs.

<a id="docking"></a>
## 9.15 Dockable panels and multiple monitors

Make the Navigator, Inspector, Distribution, Tables and the Advanced colour window dockable: float,
tab together, re-dock. Add `View → Reset layout` and named layouts. Layouts are stored in
preferences (personal ergonomics), never in sessions.

<a id="other-future"></a>
## 9.16 Other items

- **Timing criticality:** with slack data (a `custom` result today, [9.13](#byod)), a `criticality`
  attribute turns "655 failing" into "655 failing, 31 on paths with less than 20 ps of slack".
- **Grid integrity overlay**, computed from the DEF and tech LEF alone: via stacks with a single cut,
  missing vias where same-net shapes cross, dangling straps, and shapes not connected to any pad.
  These explain Reff and LRP outliers.
- **Backside power delivery:** the layer order of the tech LEF already allows layers below the
  devices ([10.5](10-run-bundle-and-file-formats.md#def-lef)). Next, mark the device level in the
  Layers sidebar and draw backside layers under the instance layer, with the bracket crossing it.
- **Fix guidance export:** hotspots with their likely cause and suggested actions (add straps,
  enlarge via arrays, add switches, spread cells), written as a file the place-and-route flow can
  read.
- **Light export theme** for screenshots and headless rendering, validated by the same assertions
  as the dark theme ([1.6](01-visual-system-and-tokens.md#assertions)).
- **Qt 6:** Qt 5.15's standard support has ended, and HiDPI fractional scaling, Wayland,
  accessibility and font-feature APIs (OpenType tabular figures) only move forward in Qt 6. If the
  deployment hosts allow it, port before the UI grows further. If they force Qt 5, say so here,
  because it explains choices such as monospace for every number.

---

<a id="validation"></a>
## 9.17 Validating the design

### Usability study

- **Participants:** 6–8 engineers, mixing power-integrity specialists with physical-design
  engineers who fix IR violations, including at least one who works mainly over a remote desktop.
- **Material:** the golden runs ([3.9](03-data-model-and-signoff-rules.md#golden-runs)), a
  layout-based dataset ([11.6](11-synthetic-data.md#layout)) and one real design with power gating.
- **Tasks:**
  - Does the block pass, and what fails?
  - Where are the violations: spikes or bowls?
  - Why does the worst hotspot fail?
  - Which rule governs a given instance?
  - Add switches, or fix the mesh?
  - Does the block pass in `idle`?
  - Trace a pinned cell's power connection from M1 to the top mesh.
  - Which layer contributes most resistance to the worst instance's path to its pad?
  - Is H1 limited by the grid or by activity?
- **Traps:**
  - start with a filter applied, and count how often the filtered count is reported as the block
    verdict;
  - open `idle` and ask whether the block passes and what was evaluated;
  - open `idle_gap` ([11.4.1](11-synthetic-data.md#fixtures)) and ask whether the block passes;
  - with readouts in mV, ask which supply is in the worst shape;
  - leave Reff on the map and ask for the verdict.
- **Comprehension probe:** afterwards, ask what `EFF`, `ELAPSE`, `×limit`, `Over limit +2.62 %`,
  `AT RISK`, *arc*, *display result* and *cum drop* mean.
- **A/B comparisons:**
  - zoom about the pointer vs centre on the pointer (time to target, overshoot);
  - casing on vs off (rail-gap detection);
  - the bracket vs checkboxes alone (time to trace a connection);
  - the Trace tab alone vs the Trace tab with the overlay (time to name the dominant layer).

### Targets

| Measure | Target |
|---|---|
| Verdict read after load | ≤ 10 s; **no** misreads in the filter or display-result traps |
| Root-cause hypothesis for one hotspot | ≤ 2 min |
| Dominant layer of a traced path named | ≤ 30 s |
| Comprehension probe | ≥ 80 % correct without help |
| SUS (or UMUX-Lite) | ≥ 75 |

### Performance budgets

The gate is one reference workload: the reference VM, 50 M instances (a scale dataset,
[11.7](11-synthetic-data.md#scale)), power grid loaded, measured **on a local display and over a
real remote desktop**. Measurements on smaller designs, or of single code paths, guide development;
they are never evidence that a budget is met. An unchanged frame is still a full repaint over the
network, so remote figures are measured, not inferred from local ones.

| Interaction | p95 budget |
|---|---|
| Map hover → status bar | ≤ 16 ms |
| FILTER or SELECT edit → all views | ≤ 250 ms (progress shown beyond 300 ms) |
| Switch the result on the map → first full frame | ≤ 250 ms |
| Pin an instance → its trace drawn and the Trace tab filled | ≤ 100 ms |
| Pan or zoom at full-chip zoom: input → exact frame | ≤ 33 ms. A preview drawn before the exact frame is allowed only when input → preview and input → exact frame are both measured and reported. |
| Bracket step (`PgUp` / `PgDn`) → redraw | ≤ 33 ms |
| Run load | staged progress and atomic publication; first frame from the signoff result alone; cold and warm load time and peak memory reported; throughput target set by measurement |

### Ongoing

- The colour assertions of [1.6](01-visual-system-and-tokens.md#assertions) run in CI.
- The golden anchors ([11.5](11-synthetic-data.md#anchors)) run in CI, including the conformance
  fixtures, which are checked arc by arc, not by aggregate counts alone.
- Opt-in, local-only command-usage counters show which features are used before the next pruning
  round.
- A keyboard-only run-through of the main tasks before each release.
