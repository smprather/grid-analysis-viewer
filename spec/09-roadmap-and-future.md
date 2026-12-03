# 9. Roadmap, Future Capabilities and Validation

This chapter lists what the design deliberately leaves for later waves, and what it already does to
make each one cheap to add. It ends with the plan for validating the design with users.

---

<a id="multi-run"></a>
## 9.1 Multi-run loading and delta display

A session holds one analysis run today ([3.1](03-data-model-and-signoff-rules.md#session)). Loading
a second run turns the viewer into a **delta display**: the fix-and-verify loop (add straps or vias,
re-run, compare) is the most frequent IR workflow after first triage.

**Planned:**
- `File → Compare with run…` loads a second run read-only, labelled `REF` with its own provenance.
  Arcs are matched by identity, and the match report comes first
  (`3,861,004 matched · 6,567 only in current · 402 only in REF`).
- **Delta view** `current − REF`, in % and in severity, on a diverging palette centred on 0
  (Cool-Warm is already bundled). KPI deltas (`FAILING 655 → 598 (−57)`) and SELECT presets for
  *new failures*, *fixed* and *persisting*.
- **Correlation plots** that pop out: per-arc scatter of REF against current, coloured by severity
  and brushed both ways with the map.
- Colour ranges are the same for both runs by default. Because % is the unit of record, runs at
  different voltages compare fairly without extra work.

**Already in place:** values keyed by (run, arc); a run list in the session file with a
fingerprint per run; nominals, topology and analysis type per run; views and statistics that take
the run as an input; a colour pipeline with room for a diverging delta mode; a general plot pop-out
window; and a slot in the header's run chip.

<a id="power-up"></a>
## 9.2 Power-up analysis

Turning a switched domain on draws in-rush current through the switches, usually in a staged
enable chain. Signoff checks the wake-up time, the peak in-rush current, and the droop on the
domains that are already running.

- Load power-up results as their own analysis family. The headline map is the **time for each pin
  to reach 95 % of nominal**, a scalar the heatmap already handles; it shows the enable chain
  sweeping across the domain. Per-switch turn-on times go in the Switches table.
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

<a id="bookmarks"></a>
## 9.3 Bookmarks and annotations

`Ctrl+B` saves a **view bookmark**: camera, pinned object, layer state and bracket, measurement
rulers and an optional note. Bookmarks live in the Navigator's Views tab, persist in sessions and
export as a list for review meetings. A **pin annotation** places a text callout at a world
coordinate that appears in screenshots. Headless rendering of every bookmark as a stamped PNG
follows in [9.7](#ci).

<a id="waivers"></a>
## 9.4 Waivers

A **waiver file** (selector, rule, reason, owner, optional expiry) is loaded like the rules file.
Waived violations stay visible (hatched fail colour on the map, a `WAIVED` chip in the Inspector)
and are counted separately: `FAIL 655 (48 waived, 607 open)`. The verdict passes only when no
violations are open. Expired waivers revert to open and are flagged. Exclude remains a view
filter, never a waiver ([4.3](04-filtering-selection-and-kpis.md#keep-exclude)).

<a id="review-marks"></a>
## 9.5 Review tools

- **Review marks:** mark a hotspot or instance *reviewed*, *fix needed*, *waiver candidate* or
  *explained*, with a note. Marks persist in the session, and the Navigator shows progress
  (`reviewed 3/9`).
- **Picked set:** `Ctrl+click` on the map or on table rows toggles membership in a `Picked (7)`
  facet, which can be copied as a name list or exported.
- **Multi-row table selection:** `Ctrl` / `Shift` + click, then *Add to picked*, *Select these*,
  *Copy as TSV*, *Copy names*.
- **Funnel reordering:** drag FILTER stages to reorder them. AND is commutative, so only the
  per-stage counts change.

<a id="unification"></a>
## 9.6 Unifying the Signoff and Ramp modes

Signoff and Ramp already colour the same arc per instance, through one colour and legend pipeline
([5.3](05-map-power-grid-and-layers.md#colour-modes)). What still differs is the axis (×limit or %)
and whether 1.0 is a hard break. A unified mode would be one palette on the ×limit axis, with the
limit as a landmark on the legend and % in the readouts. The Signoff ramp tokens are already
lightness-monotonic across the limit ([1.1](01-visual-system-and-tokens.md#signoff-ramps)), which
is the property a unified palette needs.

<a id="ci"></a>
## 9.7 Headless reports and CI gating

- `--report out.json`: the verdict matrix, per-rule counts, worst items, hotspots with classes, the
  at-risk count, and the provenance.
- `--fail-on-violation`: a non-zero exit status on FAIL, so an IR verdict can gate a flow.
- `--bookmarks session.gav.json --out-dir pngs/`: every bookmark rendered as a stamped PNG.

<a id="grid-data"></a>
## 9.8 The power grid coloured by data

- A **Voltage** colour mode for grid shapes, on the heatmap's palette and range, so drop along the
  grid and drop at the cells read on one scale. Power nets use % of the net's nominal; the ground
  net
  uses mV, because a shared ground has no single % base.
- **Fly-lines** from the pinned instance to its feeding switches and pads, labelled with path
  resistance; the true path when its geometry is available.
- A **V(t) sparkline** in the Inspector where the run has per-instance voltage waveforms, with the
  WIN band marked.
- **Electromigration** (current density against EM limits) is not in scope today. Decide whether it
  will be, since the personas say "EMIR".

<a id="density"></a>
## 9.9 Power-density contours

Power density is already its own analysis family. Later, draw it as **isolines** over the IR
heatmap, so "is this bowl under a power-density peak?" reads in one view, without two rasters
competing.

<a id="docking"></a>
## 9.10 Dockable panels and multiple monitors

Make the Navigator, Inspector, Distribution, Tables and the Advanced colour window dockable: float,
tab together, re-dock. Add `View → Reset layout` and named layouts. Layouts are stored in
preferences (personal ergonomics), never in sessions.

<a id="other-future"></a>
## 9.11 Other items

- **Timing criticality:** with slack data, a `criticality` attribute turns "655 failing" into "655
  failing, 31 on paths with less than 20 ps of slack".
- **Light export theme** for screenshots and headless rendering, validated by the same assertions
  as the dark theme ([1.6](01-visual-system-and-tokens.md#assertions)).
- **Qt 6:** Qt 5.15's standard support has ended, and HiDPI fractional scaling, Wayland,
  accessibility and font-feature APIs (OpenType tabular figures) only move forward in Qt 6. If the
  deployment hosts allow it, port before the UI grows further. If they force Qt 5, say so here,
  because it explains choices such as monospace for every number.

---

<a id="validation"></a>
## 9.12 Validating the design

### Usability study

- **Participants:** 6–8 engineers, mixing power-integrity specialists with physical-design
  engineers who fix IR violations, including at least one who works mainly over a remote desktop.
- **Material:** the golden runs ([3.9](03-data-model-and-signoff-rules.md#golden-runs)) and one real
  design with power gating.
- **Tasks:**
  - Does the block pass, and what fails?
  - Where are the violations: spikes or bowls?
  - Why does the worst hotspot fail?
  - Which rule governs a given instance?
  - Add switches, or fix the mesh?
  - Does the block pass in `idle`?
  - Trace a pinned cell's power connection from M1 to the top mesh.
- **Traps:**
  - start with a filter applied, and count how often the filtered count is reported as the block
    verdict;
  - open `idle` and ask whether the block passes and what was evaluated;
  - with readouts in mV, ask which supply is in the worst shape.
- **Comprehension probe:** afterwards, ask what `EFF`, `ELAPSE`, `×limit`, `Over limit +2.62 %`,
  `AT RISK` and *arc* mean.
- **A/B comparisons:**
  - zoom about the pointer vs centre on the pointer (time to target, overshoot);
  - casing on vs off (rail-gap detection);
  - the bracket vs checkboxes alone (time to trace a connection).

### Targets

| Measure | Target |
|---|---|
| Verdict read after load | ≤ 10 s; **no** misreads in the filter trap |
| Root-cause hypothesis for one hotspot | ≤ 2 min |
| Comprehension probe | ≥ 80 % correct without help |
| SUS (or UMUX-Lite) | ≥ 75 |

### Performance budgets

Reference VM, on a local display and over a remote desktop, 50 M instances, power grid loaded:

| Interaction | p95 budget |
|---|---|
| Map hover → status bar | ≤ 16 ms |
| FILTER or SELECT edit → all views | ≤ 250 ms (progress shown beyond 300 ms) |
| Pan or zoom frame at full-chip zoom | ≤ 33 ms |
| Bracket step (`PgUp` / `PgDn`) → redraw | ≤ 33 ms |
| Run load | staged progress and atomic publication; throughput target and peak RSS measured cold and warm |

The gate is the **reference workload on a real remote display as well as a local one**: pan and
zoom deltas measured on smaller synthetic designs are development signals, never gate evidence. A
frame that redraws identically everywhere is still a full repaint over the network; measure
input-to-preview and input-to-exact-frame separately before adopting a coalesced preview or
trading memory for a tile cache.

### Ongoing

- The colour assertions of [1.6](01-visual-system-and-tokens.md#assertions) run in CI.
- Conformance fixtures are **row-level**: per-arc values and the awkward cases — missing arcs,
  overlapping rules, report-only and incomplete runs — checked against golden-run rows
  ([3.9](03-data-model-and-signoff-rules.md#golden-runs)), not aggregate counts alone.
- Opt-in, local-only command-usage counters show which features are used before the next pruning
  round.
- A keyboard-only run-through of the main tasks before each release.
