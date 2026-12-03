# 3. Data Model, Supplies and Signoff Rules

This chapter defines what the viewer measures and what it claims. Every panel in chapters 4–8
computes from these definitions; none of them redefines a term. Examples use the golden runs
([3.9](#golden-runs)).

---

<a id="session"></a>
## 3.1 A session is one analysis run

- A session holds **exactly one analysis run**. Runs are single-scenario, so a session has one set
  of nominal voltages, one supply topology and one set of results.
- Loading a second run (comparison, delta display, correlation plots) is a later feature
  ([9.1](09-roadmap-and-future.md#multi-run)). The data model is built for it now:
  - every value is keyed by **(run, arc)**, and a session holds a list of runs that today has one
    entry;
  - nominals, supply topology and analysis type belong to a run, never to the session;
  - an arc's identity (instance path + power pin) is stable across runs, and an arc that exists in
    only one run can be represented;
  - the session file stores the run list with a fingerprint per run
    ([8.6](08-interaction-and-state.md#sessions)).

### What the viewer reads from the run directory

| Source | Provides |
|---|---|
| Instance voltage reports | per-arc power-pin drop and ground-pin bounce, per window |
| Log files | nominal voltage of each supply net; the supply topology tree (always-on → switched); the nets the run analyzed; the analysis type (static or dynamic) |
| Effective-resistance and least-resistance-path (LRP) reports | Reff per arc; LRP resistance and the feeding pad |
| Power and current reports | per-instance power (internal, switching, leakage) and activity, from a logical power analysis (netlist, activity and parasitic loads; no placement); power-group current waveforms |
| Voltage-source (pad) reports | location, net and current of each pad |
| Switch report, when present | per-switch input and output voltage, current and state |

### Collateral

| Input | | Enables |
|---|---|---|
| DEF | required | instances and their placement, die area, and the power-grid (PG-net) shapes. Instances and PG shapes are **always read together, atomically**; there is no separate "load power grid" step. |
| LEF and tech LEF | required | layer stack (the browsable one is defined in [5.7](05-map-power-grid-and-layers.md#layers)), routing directions, via geometry |
| Liberty | optional | cell classes (clock, sequential, macro, switch, retention, isolation, level shifter, always-on) and supply-pin roles, for filters and rules |
| Timing windows | optional | *not yet specified* ([open questions](README.md#open-questions)) |
| Auxiliary data | optional | *not yet specified* |

The run, the DEF and the LEFs are always present, and they load together when a session starts. When
the run's logs record which DEF and LEF files the analysis read, those paths are pre-filled, and a
file that changed since the run is flagged. A loaded file can't be replaced during a session;
Liberty, timing windows and auxiliary data can be unloaded
([2.6](02-workspace-layout-and-top-chrome.md#input-files)).

<a id="report-only"></a>
### Report-only sessions

A voltage report can also be opened **alone**, without the DEF and the LEFs. The session is then
**report-only**: the map and every geometry panel are unavailable with a reason, and the header
shows the **report check** rather than a design verdict ([3.8](#verdict)). Report-only is for
inspecting and processing the report — including in batch — never for claiming a full run.

### Checks on load

Validation runs whenever the run or a collateral file loads. Results appear in the Input Files
dialog and the message log, and are recorded in the session.

| Check | Catches | Severity |
|---|---|---|
| Exactly one ground net in the run | switched grounds, analog-style blocks | **Stop**, naming the ground nets found |
| Every supply net has a nominal, or inherits one through the topology tree | incomplete logs | Error; affected arcs are NA (`no nominal`) |
| The topology tree parses, and every switched net has a parent | malformed or truncated log | Error |
| Instance names: reports ↔ DEF `COMPONENTS` match rate | different netlist or ECO iteration | Error below 99%; refuse below 90% unless overridden |
| Design name: DEF `DESIGN` vs the run | wrong block | Error |
| Placement: report bbox vs DEF location (sampled) | re-placed design | Warning with the % moved |
| Die area vs instance envelope | wrong floorplan or units | Error |
| PG nets: DEF `SPECIALNETS` vs the run's supply nets | wrong power intent | Warning |
| Layers and units: DEF vs LEF | wrong tech LEF | Error |
| Timestamps: DEF newer than the run | results may predate this DEF | Warning |
| Liberty coverage of cell masters | partial libraries | Info, with the % covered |

---

<a id="supplies"></a>
## 3.2 Supplies

### Nominals and topology come from the run's logs

- Each supply net's **nominal voltage** is read from the run's logs, together with the file and
  line it came from. If a net is set more than once, the effective (last) value is used.
- The logs also hold the **supply topology** as an ASCII tree: always-on parents and the switched
  nets they feed through power switches. **A switched net inherits its parent's nominal.**
- A net with neither a nominal nor a parent is an error. Its arcs show `%` as NA with the reason
  `no nominal`. The viewer never falls back to a single design-wide VDD.
- Topology is never inferred from net names; the tree comes from the log. Supply identities and
  nominals are verified against independent evidence before a verdict claims them
  ([3.8](#verdict)).

### One ground net

A session supports exactly one ground net. The check runs at load and stops with a message naming
the ground nets it found. Footer switches (switched grounds) and analog-style blocks with several
grounds are out of scope.

<a id="power-states"></a>
### Power states

Each switched net has a state for the run, taken from the logs:

| State | Meaning | Treatment |
|---|---|---|
| `on` | analyzed with its switches on | normal |
| `off` | not analyzed in this run, or its switches are off | Its primary-pin arcs are excluded from the verdict, KPIs, histograms, colour-range statistics and worst lists, and counted separately. On the map the domain gets a flat neutral fill labelled `OFF`. Pins on always-on nets inside it (retention backup pins, always-on cells, isolation cells, switch inputs) are still evaluated. |

The verdict names what it didn't evaluate: `✓ PASS · VDD_MATH_SW off (1,519,236 pins not
evaluated)`.

Sanity checks, reported in the message log and stamped on exports:

- **Looks off:** a net marked `on` with most of its pins below 10% of nominal voltage: *"Were the
  switches enabled in this run?"*
- **Ideal switches:** switched nets exist but there is no switch report, or every switch shows
  ≈ 0 V across it: *"Switch drop not modelled; results on VDD_MATH_SW are optimistic."*
- **Never-on switches:** switches carrying almost no current while their neighbours carry normal
  current.

### The Supplies table

Shown in the run popover (the header's run chip,
[2.2](02-workspace-layout-and-top-chrome.md#header)),
and the basis of the Navigator's verdict-by-supply view:

```
SUPPLIES                                                          run  dynamic_vec
  net              nominal   from                 fed by                  state    failing
  VDD_CORE         0.750 V   run.log:1842         28 pads                 on            65
  └ VDD_MATH_SW    0.750 V   ← VDD_CORE (tree)    1,248 header switches   on           590
  VDD_SRAM         0.850 V   run.log:1843         4 pads                  on             0
  VSS              0 V       run.log:1844         32 pads                 ground         —
```

Clicking a net selects its arcs. The same tree drives the Nets list
([5.6](05-map-power-grid-and-layers.md#nets)) and the power-grid colour families.

---

<a id="arcs"></a>
## 3.3 Arcs, quantities and units

### Arcs

An **arc** is one of an instance's power pins paired with its ground pin. Most instances have one
arc. These have several:

- dual-rail SRAMs: periphery on the logic net, array on the SRAM net;
- level shifters: one pin on each side's net;
- retention flops: primary pin on a switched net, backup pin on its always-on parent;
- always-on buffers and isolation cells inside switched domains: a secondary power pin.

A power switch has an arc for its own supply. Its output pin feeds the switched net, so it is a
source, not an arc (switch data lives in the Switches table,
[7.6](07-navigator-inspector-and-tables.md#switches)).

Every value is stored per arc. In each view an instance is represented by one chosen arc
([3.6](#views)). Counts say what they count: `655 failing instances (655 arcs)`.

**Pin roles** (primary, backup, secondary) and **cell classes** come from Liberty `pg_pin` and cell
attributes. Both are filter facets and rule selectors.

### Quantities

| | Meaning |
|---|---|
| Window `WIN` | worst switching-window value (dynamic runs) |
| Window `ELAPSE` | whole simulated interval (dynamic runs) |
| Metric `PWR` | drop on the arc's power pin |
| Metric `GND` | bounce on the instance's ground pin |
| Metric `EFF` | rail-to-rail compression, `PWR + GND` |

Static runs have no window dimension, and the window control is hidden rather than disabled.
Whether static results deserve a dedicated mode is an open question
([README](README.md#open-questions)).

<a id="units"></a>
### Units: percent is the unit of record

- Every value is a **percentage of the arc's power-net nominal**. The ground nominal is 0 V, so this
  is the nominal of the power/ground pair, and because the three metrics share it,
  `EFF % = PWR % + GND %`.
- **mV is a label on a single value**, converted with that arc's own nominal: the Inspector, the
  hover readout, table cells, over-limit amounts. It is never an input and never the basis of a
  computation.
- **Anything that combines arcs stays in %**: sorting and ranking, filters, histogram bins and axes,
  the colour range, means and sums, limit lines. It may be relabelled in mV only when every arc in
  view has the same nominal, for example a view of one power net.
- Readouts show `%` or `% (mV)`. That is a view preference: `U`, the View menu, or Preferences.

The golden worst instance reads `EFF 9.12 % (68.4 mV)`, `PWR 5.84 % (43.8 mV)`,
`GND 3.28 % (24.6 mV)` on its 0.750 V net.

<a id="na"></a>
### Missing values carry a reason

| Reason | Counts as |
|---|---|
| `off` | excluded by power state; not unknown |
| `unconnected` | **an error**: counted against the verdict and listed (`DISCONNECTED n`) |
| `no nominal` | unknown, with an error naming the net |
| `no activity` | unknown (dynamic runs: the instance never switched) |
| `no data` | unknown |

Unknown is never a pass. The verdict reports unknowns (`PASS · 12 unknown`), and a rule-set
property decides whether they count as unknown (default) or fail. Negative values (overshoot) are
kept and binned. Instances without placement are counted in the verdict and listed, with a note on
the map.

Each reason needs its own evidence: `off` from the run's power-state entries, `unconnected` from
connection evidence (a connectivity report, or the DEF's pin-to-grid geometry), `no activity` from
activity data. A value the expected inventory promises but the report omits is **missing** — an
error that makes the evidence incomplete ([3.8](#verdict)), never a zero, an `off` or a
disconnection. And percentages are never combined across independently aggregated sources: `EFF`
is `PWR + GND` within one arc's report, and power or ground quantities from separate reports are
never summed into a signoff quantity.

---

<a id="rules"></a>
## 3.4 Signoff rules

### Source and protection

- Rules come from a **rules file**: the project's (`--rules`, or an environment variable) or, as a
  last resort, a built-in default. The header's Rules chip shows the source: `Rules: project (6)`.
- Any edit (limit, enable, order, selector) puts the session in **WHAT-IF**: an amber outline on the
  verdict chip, a `WHAT-IF · 2 changes [Review] [Revert]` badge, and the diff recorded in sessions,
  screenshots and exports. `Rules → Save as…` writes a new rules file and leaves WHAT-IF.
- Numeric rule fields respond to the mouse wheel only while focused.

### What a rule is

| Part | Content |
|---|---|
| Name | e.g. `clk_tree` |
| Selector | static attributes only: cell glob/regex, instance-path glob/regex, power net (optionally with its switched children), Liberty cell class, pin role, placement region |
| Applies to | one or more quantities; default `WIN·EFF` for dynamic runs, `EFF` for static |
| Limit | **a percentage of nominal**, and nothing else |

- **GND rules name their power nets.** A rule that applies to `GND` must have a power-net selector.
  It covers the ground pins of arcs on those nets, and its percentage is of that net's nominal.
  Different power nets can have different GND limits.
- **Selectors can't depend on values.** Drop ranges, failing, at-risk and colour bands are rejected
  with an explanation: a limit that depends on the value it limits is circular. Saved selections
  (Sets, [4.4](04-filtering-selection-and-kpis.md#sets)) can't become rules.
- A glob matches the whole name; a regex is unanchored unless it uses `^` or `$`; case sensitivity
  is a flag on the selector.

### Resolution

- Rule-set property **Resolution**: `First match (ordered)` (default) or `Strictest match`.
- Resolution is **per arc and per quantity**. Under first match, the first enabled rule in priority
  order that matches the arc and applies to the quantity supplies the limit. The `default` rule is
  always last and is a percentage.
- **Audit**, per rule: Matched · Governs · Overlaps (also matched by a higher-priority rule) ·
  Failing. Warnings: invalid pattern; governs nothing (fully shadowed); a looser rule wins over a
  stricter one that also matches.

Other rule-set properties: the **guard band** `g` for AT RISK (default 0.9) and the **unknown
policy** ([3.3](#na)). The Rules editor is described in
[4.5](04-filtering-selection-and-kpis.md#rules-editor).

<a id="golden-rules"></a>
### The golden rule set

| # | Rule | Selector | Applies to | Limit |
|---|---|---|---|---|
| 1 | `clk_tree` | cell `CLKBUF*`, `CLKINV*` | WIN·EFF | 6.5% |
| 2 | `sram_array` | power net `VDD_SRAM` | WIN·EFF | 4.0% |
| 3 | `sram_periphery` | cell `SRAM*` | WIN·EFF | 5.0% |
| 4 | `vss_core` | power net `VDD_CORE` and its switched children | WIN·GND | 4.0% |
| 5 | `vss_sram` | power net `VDD_SRAM` | WIN·GND | 3.0% |
| 6 | `default` | everything | WIN·EFF | 8.0% |

Per-arc resolution in action: `u_sram_17`'s array arc (on `VDD_SRAM`) is governed by `sram_array`,
its periphery arc (on `VDD_CORE`) by `sram_periphery`.

---

<a id="evaluation"></a>
## 3.5 Evaluating an arc

| Term | Definition |
|---|---|
| Severity `s` | value ÷ limit, both in % |
| Fail | `s > 1`. An arc exactly at its limit passes. One predicate serves every view, filter, export and report. |
| Over limit | value − limit, in % (with an mV label): `+` is a violation, `−` is headroom |
| AT RISK | `g < s ≤ 1` |
| Diagnostic | a quantity no rule applies to: viewable, filterable and colourable in Ramp/Bands; contributes nothing to the verdict |

**Honest rounding:** a failing value never displays as equal to its limit. If the over-limit amount
is below display resolution, precision increases (`+0.004 %`) or the value renders as `+<0.01 %`.

---

<a id="views"></a>
## 3.6 Views: which arc colours an instance

A **view** is a metric (`EFF | PWR | GND`), a window, and a **selection of power nets**: all of them
by default, chosen in the Nets list ([5.6](05-map-power-grid-and-layers.md#nets)). In a view, each
instance offers **candidates**:

| Metric | Candidates per instance | Value of each candidate |
|---|---|---|
| `EFF`, compression | its arcs on the selected power nets | compression, % of that arc's power net |
| `PWR` | its power pins on the selected nets | drop, % of that net |
| `GND` | its single ground bounce, judged against each selected arc's GND rule | bounce, % of each arc's power net |

**One rule chooses the candidate:** the highest severity among candidates that have a limit, or,
if none has a limit, the highest %. The chosen candidate supplies everything for the instance in
that view: its colour in both Signoff and Ramp modes, its hover readout, its rank, its FAILING
count and its histogram value. The Inspector lists every candidate and marks the chosen one.

`EFF` is the **compression view**, `PWR` with one net selected is a **single-net view**, and `GND`
is the **ground-net view**. An instance with no candidate in the view is neither drawn nor counted.

`u_sram_17` has its periphery on `VDD_CORE` (0.750 V), its array on `VDD_SRAM` (0.850 V), and 13.5
mV of ground bounce:

| View | Arc | Value | Limit | Severity |
|---|---|---|---|---|
| EFF | periphery | 3.80 % | 5.0 % | 0.76× |
| EFF | array | 3.59 % | 4.0 % | **0.90×, chosen** |
| GND | periphery | 1.80 % | 4.0 % | 0.45× |
| GND | array | 1.59 % | 3.0 % | **0.53×, chosen** |

The periphery arc has the higher percentage in both views, but the array arc is closer to its
limit. For the same bounce, the arc whose limit is smallest in volts (limit % × nominal) is chosen,
which is how a higher-voltage net can be the worse one.

**Non-IR families** (Reff, LRP, current, power) are exploration views without rules or a verdict.
Their statistics are P50, P99 and PEAK, plus a count above an optional exploration limit that is
labelled as not a signoff rule.

---

<a id="worst"></a>
## 3.7 Worst, peak and summary statistics

- **Worst** ranks instances by the chosen candidate's severity; ties go to the higher %, then to the
  name. One ordering feeds every list, marker, badge, rank column and the `N` / `Shift+N` stepper.
- **PEAK** is the highest % in the set: a physical figure, reported separately from Worst.
- **Σ over-limit** (%·inst) and **mean over-limit** (% per failing instance) summarise how far over
  the failing instances are. `Σ (s − 1)` (limit-units) is offered where limits differ widely.
- Distribution statistics are tail-aware: P50, P99, P99.9 and PEAK.

---

<a id="verdict"></a>
## 3.8 The verdict

- The **design verdict** covers every arc of the run, every quantity a rule applies to, and the
  current rules. FILTER, SELECT, the net selection, colour mode and layer visibility never change
  it. The header's verdict chip always shows it.
- It names what it didn't evaluate and what's unknown, for example `▲ FAIL 655 · 37 disconnected`
  or `✓ PASS · VDD_MATH_SW off · 12 unknown`.
- **PASS styling** (check icon, OK colour) belongs to the design verdict alone. A subset with zero
  failures is shown neutral, never as a pass.
- In WHAT-IF the verdict is computed normally and labelled `WHAT-IF`.

### What the verdict needs

The design verdict is shown only when the loaded evidence covers the whole run; otherwise the
header shows a **report check**, and says why (below).

- **Expected inventory.** The run states what to expect — the arcs it covers and the supply nets it
  analysed. Every expected arc must be present in the results or accounted for by `off`. A report
  that omits instances, arcs or supplies is **incomplete**, and says what is missing.
- **Verified supplies.** Supply identities and nominals come from the run's logs and are checked
  against independent evidence ([3.2](#supplies)). A net name alone proves nothing.
- **One ground net**, and no arc or supply covered twice: overlapping reports are refused.
- **Nothing is inferred.** Topology never comes from net names; a disconnection never from an
  unavailable sample; a missing value is never reclassified as `off` or as unknown ([3.3](#na)).

The **verdict matrix** breaks the verdict down. Clicking a cell switches the view to it:

```
VERDICT  ▲ FAIL 655 · dynamic_vec · Rules: project (6)          by [quantity | supply]
             EFF      PWR      GND
  WIN        655       —        0          — = no rule applies (diagnostic)
  ELAPSE       —       —        —

  supply           nominal   state   WIN·EFF   WIN·GND    worst
  VDD_CORE         0.750 V   on           65         0    1.24×
  └ VDD_MATH_SW    0.750 V   on          590         0    1.40×
  VDD_SRAM         0.850 V   on            0         0    0.90×
```

Scope metrics (the KPI strip) are separate and always labelled with their scope
([4.6](04-filtering-selection-and-kpis.md#kpi-strip)).

**The report check.** In a report-only session ([3.1](#report-only)) or with incomplete evidence,
the header shows a **report check**: the loaded report's canonical effective-drop quantity
evaluated against the current limits, with failing and unknown counts — or `unavailable`. It is
named a check, never PASS-styled, and never the design verdict. The same rule covers a scoped
zero: a subset with no failures is neutral, never a pass
([4.6](04-filtering-selection-and-kpis.md#kpi-strip)).

---

<a id="golden-runs"></a>
## 3.9 Golden runs

Synthetic reference data for every example, test and screenshot in this specification.

**Run `dynamic_vec`** (dynamic analysis) of `core_tile_top`, 3,867,571 instances.

| Item | Value |
|---|---|
| Supplies | `VDD_CORE` 0.750 V, always-on, 28 pads · `VDD_MATH_SW`, switched from `VDD_CORE` by 1,248 header switches, inherits 0.750 V, powers `u_core_top/u_math_cluster_*` (1,519,236 instances, including 18,204 retention flops with a backup pin on `VDD_CORE`) · `VDD_SRAM` 0.850 V, 4 pads: the array pins of 1,204 dual-rail SRAMs, whose periphery pins are on `VDD_CORE` · `VSS`, 32 pads, the only ground |
| Rules | the six rules of [3.4](#golden-rules) |
| Verdict | **FAIL**: WIN·EFF 655 failing (`clk_tree` 612, `default` 43); WIN·GND 0; by supply `VDD_MATH_SW` 590, `VDD_CORE` 65, `VDD_SRAM` 0 |
| Worst | `u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_14`, `CLKBUF_X16_ULVT`, on `VDD_MATH_SW`: EFF 9.12 % (68.4 mV) against `clk_tree` 6.5 %, so **1.40× and +2.62 % over**. PWR 5.84 % (43.8 mV); GND 3.28 % (24.6 mV), 0.82× of `vss_core`. ELAPSE: EFF 4.10 %, PWR 2.65 %, GND 1.45 %. PWR splits into `VDD_CORE` grid 2.08 % · switches 1.84 % · `VDD_MATH_SW` grid 1.92 %. Reff 142.8 Ω (P97); switching power 0.221 mW (P99); fed from `vsrc_VDD_12`, LRP 64.1 Ω, 412 µm away. |
| Second worst | `…/u_clk_spine/u_clk_buf_9`: 1.34×, +2.23 % |
| Peak | `u_core_top/u_alu_3/u_mul/reg_7` on `VDD_CORE`: 9.47 % (71.0 mV) against `default` 8.0 %, so 1.18× |
| Dual-rail example | `u_core_top/u_sram_17`, `SRAM_DP_2048x64`: see [3.6](#views) |
| Statistics (design) | P50 1.9 % · P99 4.1 % · PEAK 9.5 % · AT RISK 2,318 · Σ over-limit 182.6 %·inst, mean 0.28 % |
| Scope example | FILTER `rule = clk_tree › Drop ≥ 2.0 %` → 1,842 instances, 612 failing. SELECT box (120, 400)–(310, 620) µm → 318 instances, 142 failing, 41 at risk; P50 3.4 % · P99 8.6 % · PEAK 9.1 % |
| Hotspots | 9, including H1 (412 failing, regional, worst +2.62 %), H2 (198, cluster, +1.61 %), H3 (1, isolated, +1.31 %) |
| Switches | worst Vds `u_psw_c03_2` 2.31 % (17.3 mV) at 3.02 mA; current max/mean 2.6×; none never-on. The 4 switches feeding `u_clk_buf_14` average 1.84 % (13.8 mV), P62 of the domain. |

**Run `idle`** of the same block: `VDD_MATH_SW` is off. Its 1,519,236 primary pins are excluded, and
the 18,204 retention backup pins on `VDD_CORE` are evaluated. Verdict:
`✓ PASS · VDD_MATH_SW off (1,519,236 pins not evaluated)`.
