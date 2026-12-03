# 3. Data Model, Supplies and Signoff Rules

This chapter defines what the viewer measures and what it claims. Every panel in chapters 4–8
computes from these definitions; none of them redefines a term. The file formats that carry this
data are in [chapter 10](10-run-bundle-and-file-formats.md). Examples use the golden runs
([3.9](#golden-runs)).

---

<a id="session"></a>
## 3.1 A session is one analysis run with many results

- A session holds **exactly one analysis run**. A run is one execution of the analysis tool's
  script, for one scenario. It has one set of nominal voltages, one supply topology and one design.
- One run usually produces **several results**: static IR drop, dynamic IR drop, effective
  resistance, least-resistance paths, power and more. The run lists them in a **result catalog**
  ([3.1.1](#results)), and the viewer can show any of them by selection, one at a time, on the
  same canvas.
- Loading a second run (comparison, delta display, correlation plots) is a later feature
  ([9.2](09-roadmap-and-future.md#multi-run)). The data model is built for it now:
  - every value is keyed by **(run, result, item)**, where an item is an arc, an instance or a tile,
    and a session holds a list of runs that today has one entry;
  - nominals, supply topology and the result catalog belong to a run, never to the session;
  - an arc's identity (instance name + power pin) is stable across runs, and an arc that exists in
    only one run can be represented;
  - the session file stores the run list with a fingerprint per input file
    ([8.6](08-interaction-and-state.md#sessions)).

### How a run reaches the viewer

The viewer reads a run through a **run source**. This specification defines one run source, the
**run bundle**: a directory with a manifest and tables in standard formats
([10.1](10-run-bundle-and-file-formats.md#run-sources)). Another run source, for example one that
reads an analysis tool's own output, can be added outside this repository. It must deliver the same
logical content and pass the same load checks. The rest of this specification doesn't depend on
which run source was used.

A run provides:

| Content | Holds |
|---|---|
| Run identity | design name, run name, creation time, producer |
| Supplies | every supply net with its kind, nominal voltage (and where it came from), switched parent, power state and domain region ([3.2](#supplies)) |
| Instances and masters | instance names and masters; per master, cell classes, attributes and the role of each power pin |
| Arcs | every (instance, power pin) pair with its power net and ground pin ([3.3](#arcs)): the run's **inventory**, which the verdict must cover ([3.8](#verdict)) |
| Result catalog | the results and their values ([3.1.1](#results)) |
| Pads | location, net, layer and current of each voltage source |
| Switches, when present | per power switch: nets, state, voltage across it, drop at its input, current; and which switches feed which arcs |
| LRP traces, when present | the resistor-by-resistor least-resistance paths of some pins ([3.10](#traces)) |
| Power groups and waveforms, when present | power per group and current over time |
| Grid statistics, when present | per net and layer: nodes, resistors, current sources, pads, worst drop |

### Design files

| Input | Provides |
|---|---|
| DEF | instances and their placement, die area, and the power-grid (PG-net) shapes and vias. Instances and PG shapes are **always loaded together, in one atomic load**; there is no separate "load power grid" step. |
| LEF and tech LEF | layer stack and order (the browsable stack is defined in [5.7](05-map-power-grid-and-layers.md#layers)), routing directions, sheet and via resistances, via geometry, cell sizes and pin shapes |

The run, the DEF and the LEFs are always present, and they load together when a session starts.
The run names the DEF and LEF files it was analyzed with, so their paths are pre-filled; a file that
changed after the run was created is flagged. A loaded file can't be replaced during a session
([2.6](02-workspace-layout-and-top-chrome.md#input-files)). The subset of DEF and LEF that the viewer
reads is in [10.5](10-run-bundle-and-file-formats.md#def-lef).

A run source that can't deliver the run's identity, supplies, instances, masters and arcs can't
open a session: there are no report-only sessions, because a verdict needs the inventory.

<a id="results"></a>
### 3.1.1 The result catalog

Each result has an **id**, a **kind**, a **label** shown in the UI, a **carrier** (what its values
are attached to) and its values. A run may hold several results of the same kind (for example two
dynamic analyses with different stimulus); they are told apart by label. Where the viewer needs
"the" result of a kind (the Inspector's *Why* section, hotspot measures), it uses the first one in
catalog order.

| Kind | Carrier | Quantities | Unit of record | Shown as |
|---|---|---|---|---|
| `ir_dynamic` | arc | window × metric: `WIN·EFF`, `WIN·PWR`, `WIN·GND`, `ELAPSE·EFF`, … | % of nominal | % (mV) |
| `ir_static` | arc | metric: `EFF`, `PWR`, `GND` | % of nominal | % (mV) |
| `reff` (effective resistance) | arc | `PWR` (power pin), `GND` (ground pin), `EFF` = `PWR + GND` (the loop) | Ω | Ω |
| `lrp` (least-resistance path resistance) | arc | `PWR`, `GND`, `EFF` = `PWR + GND`; each pin also names the pad its path reaches | Ω | Ω |
| `power` | instance | `total`, `internal`, `switching`, `leakage`; optionally frequency and toggle rate | W | mW |
| `current` | arc | `peak`, `average` | A | mA |
| `power_density` | tile | `total` | W/mm² | W/mm² |
| `custom` | arc, instance or tile | as declared by the run | as declared | as declared |

**The signoff result.** Exactly one IR result carries the rules and the design verdict: the one the
run marks as signoff, or else the first `ir_dynamic` result, or else the first `ir_static` result.
Every other result is a **display result**: it can be viewed, coloured, filtered and selected on,
but it has no rules, no verdict and no Signoff colour mode. A run with no IR result has no verdict;
the header says `NO VERDICT · display only` ([3.8](#verdict)).

**Carriers.**

- **Arc** results have one value per arc and per quantity. A view picks one arc per instance
  ([3.6](#views)).
- **Instance** results have one value per instance. The net selection ([5.6](05-map-power-grid-and-layers.md#nets))
  keeps an instance when any of its arcs is on a selected net.
- **Tile** results have one value per tile of a regular grid over the die (origin, tile size and
  tile count are in the run). They describe area, not instances:
  - the map draws tiles, not instances, in the heatmap layer;
  - statistics and the histogram count tiles;
  - FILTER, SELECT and the net selection don't change which tiles are drawn or counted. The scope
    bar says so (`tile result · filters don't apply`);
  - in FILTER and SELECT, an instance takes the value of the tile that contains its centre, so
    `Power density ≥ 2.0 W/mm²` selects the instances in those tiles.

### Checks on load

Validation runs whenever the run or a design file loads. Results appear in the Input Files
dialog and the message log, and are recorded in the session.

- **Stop** and **Refuse** end the load (a refusal can be overridden in the Input Files dialog).
  A load that ends changes nothing: the current session stays as it was (atomic publication,
  [2.6](02-workspace-layout-and-top-chrome.md#input-files)).
- **Error**, **Warning** and **Info** are reported, and the load continues. Errors that leave the
  evidence short make the verdict `INCOMPLETE` ([3.8](#verdict)).

| Check | Catches | Severity |
|---|---|---|
| The run is readable and of a supported format version | wrong directory, newer producer | **Stop** |
| Exactly one ground net in the run | switched grounds, analog-style blocks | **Stop**, naming the ground nets found |
| Every power net has a nominal, or inherits one through the topology tree | incomplete supply data | Error; affected arcs are NA (`no nominal`) |
| Every switched net has an always-on parent, and the tree has no cycles | malformed topology | Error |
| At most one result is marked signoff, and it is an IR result | malformed catalog | Error; the first rule of [3.1.1](#results) applies |
| Every result's values reference existing arcs, instances or tiles; tiles lie inside the die | truncated or mismatched tables | Error |
| No arc appears twice in the arcs table, and no item twice in one result | overlapping or merged data | **Stop**, naming the file and the first repeated item ([10.4](10-run-bundle-and-file-formats.md#bundle-validation)) |
| Instance names: run ↔ DEF `COMPONENTS` match rate | different netlist or ECO iteration | Error below 99%; refuse below 90% unless overridden |
| Inventory: every DEF component whose LEF macro has a power pin is in the run, unless the macro's LEF class is physical-only (`CORE SPACER`, `CORE WELLTAP`, `ENDCAP`) | instances the analysis skipped | Error with the count; the verdict is `INCOMPLETE` and lists them |
| Design name: DEF `DESIGN` vs the run | wrong block | **Refuse** unless overridden |
| Placement, when the run carries instance centres: run vs DEF (sampled) | re-placed design | Warning with the % moved |
| Die area vs instance envelope | wrong floorplan or units | Error |
| Masters: every master in the run has a LEF macro, and every arc's pins are power or ground pins of it | wrong LEF | Error, with the % affected |
| Supply identity: every supply net of the run is a DEF `SPECIALNETS` net with the matching `+ USE` (`POWER` or `GROUND`), and its `+ VOLTAGE`, when the DEF gives one, is within 1 mV of the run's nominal | wrong power intent or nominal | Error; the net is *unverified* and the verdict is `INCOMPLETE` |
| DEF power or ground special nets that aren't supplies of the run | nets the run didn't analyze | Warning |
| Layers and units: DEF vs LEF; every trace layer exists in the tech LEF | wrong tech LEF | Error |
| Pads lie inside the die, on a layer of the stack | wrong units or design | Error |
| LRP traces: the source exists, element nets match the pin's net (or its parent after a switch), cumulative sums agree with the elements, the total resistance matches the `lrp` result, and the total drop matches the trace's basis result ([3.10](#traces)) | inconsistent trace data | Warning per check, with the number of traces affected |
| Timestamps: a design file is newer than the run | results may predate this DEF or LEF | Warning |

---

<a id="supplies"></a>
## 3.2 Supplies

### Nominals and topology come from the run

- Each supply net's **nominal voltage** comes from the run, together with where it came from (for
  example `run.log:1842`). If the analysis set a net more than once, the run carries the effective
  (last) value.
- The run also holds the **supply topology**: always-on parents and the switched nets they feed
  through power switches. **A switched net inherits its parent's nominal.** Topology comes only
  from the run: a switched net is one the run gives a parent, never one whose name suggests it.
- Each supply net's identity is checked against the DEF, and its nominal against the DEF's
  `+ VOLTAGE` where there is one ([load checks](#session)). A net that fails is *unverified*.
- A power net with neither a nominal nor a parent is an error. Its arcs show `%` as NA with the
  reason `no nominal`. The viewer never falls back to a single design-wide VDD.
- A switched net may carry its **domain region**: one or more rectangles, used for the domain
  outline and the `OFF` fill. Without it, the region is the bounding box of the net's DEF shapes.

### One ground net

A session supports exactly one ground net. The check runs at load and stops with a message naming
the ground nets it found. Footer switches (switched grounds) and analog-style blocks with several
grounds are out of scope.

<a id="power-states"></a>
### Power states

Each switched net has a state for the run:

| State | Meaning | Treatment |
|---|---|---|
| `on` | analyzed with its switches on | normal |
| `off` | not analyzed in this run, or its switches are off | Its primary-pin arcs are excluded from the verdict, KPIs, histograms, colour-range statistics and worst lists, and counted separately. On the map the domain gets a flat neutral fill labelled `OFF`. Pins on always-on nets inside it (retention backup pins, always-on cells, isolation cells, switch inputs) are still evaluated. |

The verdict names what it didn't evaluate: `✓ PASS · VDD_MATH_SW off (1,519,236 pins not
evaluated)`.

Sanity checks, reported in the message log and stamped on exports:

- **Looks off:** a net marked `on` where more than half of the arcs have a `PWR` drop of at least
  90% of nominal: *"Were the switches enabled in this run?"*
- **Ideal switches:** switched nets that are `on` exist but the run has no switch data, or every
  switch of an `on` domain shows a voltage across it below 0.01% of nominal: *"Switch drop not
  modelled; results on VDD_MATH_SW are optimistic."*
- **Never-on switches:** switches in an `on` domain carrying less than 1% of the domain's mean
  switch current.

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

`failing` counts instances whose chosen arc in the signoff view (`WIN·EFF` by default) fails.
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

A power switch has an arc for its own (always-on) input supply. Its output pin feeds the switched
net, so it is a source, not an arc (switch data lives in the Switches table,
[7.5](07-navigator-inspector-and-tables.md#switches)).

Every arc-carried value is stored per arc. In each view an instance is represented by one chosen
arc ([3.6](#views)). Counts say what they count: `655 failing instances (655 arcs)`.

**Pin roles** (primary, backup, secondary) and **cell classes** (for example logic, sequential,
clock, retention, switch, memory, filler, always-on, isolation, level shifter) come with the run's
masters. Both are filter facets and rule selectors. Masters may also carry free **attributes**
(for example a threshold-voltage flavour such as `ulvt`), which are filter facets only.

### IR quantities

| | Meaning |
|---|---|
| Window `WIN` | worst switching window (dynamic results) |
| Window `ELAPSE` | whole simulated interval (dynamic results) |
| Metric `PWR` | drop on the arc's power pin |
| Metric `GND` | bounce on the instance's ground pin |
| Metric `EFF` | rail-to-rail compression: the worst reduction of the voltage between the power pin and the ground pin |

- Window names come from the run. `WIN` and `ELAPSE` are the usual pair; the first two windows are
  on keys `1` and `2`.
- **Static results:** `EFF = PWR + GND` exactly, and a run may omit `EFF` and let the viewer add the
  two.
- **Dynamic results:** each metric is the worst over time within the window, taken separately, so
  `EFF ≤ PWR + GND`; the two are equal only when the worst drop and the worst bounce happen
  together. The run must provide all three.
- Static results have no window dimension, and the window control is disabled with a reason
  rather than removed.

<a id="units"></a>
### Units: percent is the unit of record for IR

- Every IR value is a **percentage of the arc's power-net nominal**. The ground nominal is 0 V, so
  this is the nominal of the power/ground pair. `GND` bounce is also a percentage of the arc's
  power-net nominal.
- **mV is a label on a single value**, converted with that arc's own nominal: the Inspector, the
  hover readout, table cells, over-limit amounts. It is never an input and never the basis of a
  computation.
- **Anything that combines arcs stays in %**: sorting and ranking, filters, histogram bins and axes,
  the colour range, means and sums, limit lines. It may be relabelled in mV only when every arc in
  view has the same nominal, for example a view of one power net.
- Readouts show `%` or `% (mV)`. That is a view preference: `U`, the View menu, or Preferences.
- Non-IR results keep their own units (Ω, mW, mA, W/mm²), with the fixed precisions of
  [1.2](01-visual-system-and-tokens.md#type).

The golden worst instance reads `WIN·EFF 9.12 % (68.4 mV)`, `WIN·PWR 5.84 % (43.8 mV)`,
`WIN·GND 3.28 % (24.6 mV)` on its 0.750 V net.

<a id="na"></a>
### Missing values carry a reason

| Reason | Counts as |
|---|---|
| `off` | excluded by the supply's power state; not unknown |
| `unconnected` | **an error**: the verdict fails, and the arcs are listed (`DISCONNECTED n`) |
| `no nominal` | unknown, with an error naming the net |
| `no activity` | unknown (dynamic results: the instance never switched) |
| `no data` | unknown: the result has no value for this item (no row, or a null without a reason) |

Unknown is never a pass. Under the rule set's default unknown policy, unknown arcs turn a verdict
that would pass into `INCOMPLETE`; under policy `fail` they count as failing ([3.8](#verdict)).
Negative values (overshoot) are kept and binned. Instances in the run but not placed in the DEF
are counted in the verdict and listed, with a note on the map.

**Reasons come from the run, never from inference.** `off` comes from the supply's power state,
`unconnected` and `no activity` from the reason the run gives for a missing value. A missing value
without a reason is `no data`: the viewer never turns it into a zero, an `off` or a disconnection.
Values from different results are never combined into one quantity; the static `EFF` a run may
omit is the `PWR + GND` of the same result row.

---

<a id="rules"></a>
## 3.4 Signoff rules

Rules apply to the **signoff result** only ([3.1.1](#results)).

### Source and protection

- Rules come from a **rules file** ([10.6](10-run-bundle-and-file-formats.md#rules-file)): the
  project's (`--rules`, or the `GAV_RULES` environment variable) or, as a last resort, the built-in
  rule set: one `default` rule at 10.0% on the first window's `EFF` (on `EFF` for a static signoff
  result). The header's Rules chip shows the source and the number of rules plus switch rules:
  `Rules: project (6+1)` or `Rules: built-in (1)`.
- Any edit (limit, enable, order, selector) puts the session in **WHAT-IF**: an amber outline on the
  verdict chip, a `WHAT-IF · 2 changes [Review] [Revert]` badge, and the diff recorded in sessions,
  screenshots and exports. `Rules → Save as…` writes a new rules file and leaves WHAT-IF.
- Numeric rule fields respond to the mouse wheel only while focused.

### What a rule is

| Part | Content |
|---|---|
| Name | e.g. `clk_tree` |
| Selector | static attributes only, combined with AND: cell (glob or regex), instance path (glob or regex), power net (optionally with its switched children), cell class, pin role, placement region. Several values for one attribute combine with OR. |
| Applies to | one or more quantities of the signoff result; default `WIN·EFF` for dynamic results, `EFF` for static |
| Limit | **a percentage of nominal**, and nothing else |

- **GND rules name their power nets.** A rule that applies to `GND` must have a power-net selector.
  It covers the ground pins of arcs on those nets, and its percentage is of that net's nominal.
  Different power nets can have different GND limits.
- **Selectors can't depend on values.** Drop ranges, failing, at-risk, colour bands and values of
  any result are rejected with an explanation: a limit that depends on the value it limits is
  circular. Saved selections (Sets, [4.4](04-filtering-selection-and-kpis.md#sets)) can't become
  rules.
- A glob matches the whole name (`*` any run of characters, `?` one character, `[…]` a class); a
  regex is unanchored unless it uses `^` or `$`; matching is case-sensitive unless the pattern says
  otherwise.

### Resolution

- Rule-set property **Resolution**: `First match (ordered)` (default) or `Strictest match` (the
  matching rule with the smallest limit).
- Resolution is **per arc and per quantity**. Under first match, the first enabled rule in priority
  order that matches the arc and applies to the quantity supplies the limit. The rule set must end
  with a rule named `default` with an empty selector; a rules file without one is rejected.
- **Audit**, per rule: Matched · Governs · Overlaps (also matched by a higher-priority rule) ·
  Failing. Warnings: invalid pattern; governs nothing (fully shadowed); a looser rule wins over a
  stricter one that also matches.

Other rule-set properties: the **guard band** `g` for AT RISK (default 0.9) and the **unknown
policy** ([3.3](#na)).

### Switch rules

A rules file may also limit the **voltage across power switches**, as a percentage of the switched
net's nominal, in one window of the signoff result. A switch fails when its Vds exceeds the limit.
Switch rules count in the design verdict as their own row ([3.8](#verdict)). Switch currents are
shown, not limited.

The Rules editor is described in [4.5](04-filtering-selection-and-kpis.md#rules-editor).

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
| S1 | `switch_vds` | switches feeding `VDD_MATH_SW` | WIN Vds | 2.5% |

Per-arc resolution in action: `u_sram_17`'s array arc (on `VDD_SRAM`) is governed by `sram_array`,
its periphery arc (on `VDD_CORE`) by `sram_periphery`.

---

<a id="evaluation"></a>
## 3.5 Evaluating an arc

| Term | Definition |
|---|---|
| Severity `s` | value ÷ limit, both in % |
| Fail | `value > limit + 10⁻⁶` (in %), which is `s > 1` without floating-point noise. An arc exactly at its limit passes. One predicate serves every view, filter, export and report. |
| Over limit | value − limit, in % (with an mV label): `+` is a violation, `−` is headroom |
| AT RISK | passing, and `s > g` |
| Diagnostic | a quantity of the signoff result that no rule applies to: viewable, filterable and colourable in Ramp/Bands; contributes nothing to the verdict |

**Honest rounding:** a failing value never displays as equal to its limit. If the over-limit amount
is below display resolution, precision increases (`+0.004 %`) or the value renders as `+<0.01 %`.

---

<a id="views"></a>
## 3.6 Views: which arc colours an instance

A **view** is a result, a quantity of it (window and metric, or field), and a **selection of power
nets**: all of them by default, chosen in the Nets list ([5.6](05-map-power-grid-and-layers.md#nets)).
For arc results, each instance offers **candidates**:

| Metric | Candidates per instance | Value of each candidate |
|---|---|---|
| `EFF` | its arcs on the selected power nets | compression (IR) or loop resistance (Reff, LRP) of that arc |
| `PWR` | its power pins on the selected nets | drop on, or resistance to, that pin |
| `GND` | its single ground pin, once for each arc on the selected nets | bounce (as % of each arc's power net) or ground-pin resistance |

**One rule chooses the candidate:** the highest severity among candidates that have a limit, or,
if none has a limit, the highest value. The chosen candidate supplies everything for the instance
in that view: its colour in every mode, its hover readout, its rank, its FAILING count and its
histogram value. The Inspector lists every candidate and marks the chosen one. Instance and tile
results have one value per instance or tile, so there is nothing to choose.

`EFF` is the **compression view**, `PWR` with one net selected is a **single-net view**, and `GND`
is the **ground-net view**. An instance with no candidate in the view is neither drawn nor counted.

`u_sram_17` has its periphery on `VDD_CORE` (0.750 V), its array on `VDD_SRAM` (0.850 V), and 13.5
mV of ground bounce:

| View | Arc | Value | Limit | Severity |
|---|---|---|---|---|
| WIN·EFF | periphery | 3.80 % | 5.0 % | 0.76× |
| WIN·EFF | array | 3.59 % | 4.0 % | **0.90×, chosen** |
| WIN·GND | periphery | 1.80 % | 4.0 % | 0.45× |
| WIN·GND | array | 1.59 % | 3.0 % | **0.53×, chosen** |

The periphery arc has the higher percentage in both views, but the array arc is closer to its
limit. For the same bounce, the arc whose limit is smallest in volts (limit % × nominal) is chosen,
which is how a higher-voltage net can be the worse one.

**Display results** have no rules, so their candidate is always the highest value. Their
statistics are P50, P99 and PEAK, plus an optional count above an **exploration limit**, labelled
as not a signoff rule.

---

<a id="worst"></a>
## 3.7 Worst, peak and summary statistics

- **Worst** ranks instances by the chosen candidate's severity in the signoff view; ties go to the
  higher %, then to the instance name in byte order. One ordering feeds every list, marker, badge,
  rank column and the `N` / `Shift+N` stepper, whichever result is on the map.
- **PEAK** is the highest value in the set: a physical figure, reported separately from Worst.
- **Σ over-limit** (%·inst) and **mean over-limit** (% per failing instance) summarise how far over
  the failing instances are. `Σ (s − 1)` (limit-units) is offered where limits differ widely.
- **Percentiles** use the nearest-rank method: with `n` values sorted ascending, `Pq` is the value at
  rank `⌈q·n/100⌉` (1-based). Distribution statistics are tail-aware: P50, P99, P99.9 and PEAK.
- **Percentile rank** (`P97` next to a value in the Inspector) places one value in a group: with
  `b` values below it and `e` equal to it among `n`, the rank is `100·(b + e/2)/n`, shown rounded
  down as `P0`…`P99`, or as `MAX` when the value is the group's largest. The group is named: the
  instance's supply net (the chosen arc's power net), its master, or the domain.

---

<a id="verdict"></a>
## 3.8 The verdict

- The **design verdict** covers every arc of the run's inventory, every quantity of the signoff
  result that a rule applies to, every switch rule, and the current rules. FILTER, SELECT, the net
  selection, the result on the map, colour mode and layer visibility never change it. The header's
  verdict chip always shows it, in one of four states:

| State | When | Chip |
|---|---|---|
| `FAIL` | an arc or a switch fails, an arc is `unconnected`, or an unknown counts as failing under policy `fail` | `▲ FAIL 655`: Fail icon, `fail` colour. The figure counts failing instances and is left out when only disconnections fail the run. |
| `INCOMPLETE` | nothing fails, but the evidence doesn't cover the run (below) | `⚠ INCOMPLETE · 12 no data`: Warn icon, `warn` colour, never PASS styling |
| `PASS` | nothing fails, and the evidence covers the run | `✓ PASS`: Check icon, `ok` colour |
| `NO VERDICT` | the run has no IR result | `NO VERDICT · display only`, neutral; the rules controls are disabled with that reason |

- **The evidence covers the run** when every arc of the inventory that isn't excluded by an `off`
  state has a value in every quantity a rule applies to, every DEF component with a power pin is in
  the run (physical-only cells aside), and every supply net is verified ([3.1](#session)). Unknown
  arcs, components missing from the run and unverified nets each keep the verdict from passing.
- The chip names what wasn't evaluated, what's unknown and what's missing, for example
  `▲ FAIL 655 · 37 disconnected · 12 no data`, `⚠ INCOMPLETE · 3 instances not in the run` or
  `✓ PASS · VDD_MATH_SW off (1,519,236 pins not evaluated)`. Its popover lists each group with a
  `[Select]`.
- **PASS styling** (check icon, OK colour) belongs to the design verdict alone. A subset with zero
  failures is shown neutral, never as a pass.
- In WHAT-IF the verdict is computed normally and labelled `WHAT-IF`.
- The **verdict matrix** breaks the verdict down. Clicking a cell switches the view to it:

```
VERDICT  ▲ FAIL 655 · dynamic_vec · Rules: project (6+1)        by [quantity | supply]
             EFF      PWR      GND
  WIN        655       —        0          — = no rule applies (diagnostic)
  ELAPSE       —       —        —
  SWITCH Vds   0 of 1,248

  supply           nominal   state   WIN·EFF   WIN·GND    worst
  VDD_CORE         0.750 V   on           65         0    1.24×
  └ VDD_MATH_SW    0.750 V   on          590         0    1.40×
  VDD_SRAM         0.850 V   on            0         0    0.90×
```

Scope metrics (the KPI strip) are separate and always labelled with their scope
([4.6](04-filtering-selection-and-kpis.md#kpi-strip)).

---

<a id="golden-runs"></a>
## 3.9 Golden runs

Synthetic reference data for every example, test and screenshot in this specification. Chapter 11
says how to generate it ([11.2](11-synthetic-data.md#golden)); its **anchors table**
([11.5](11-synthetic-data.md#anchors)) lists every figure the generator guarantees and the
implementation is tested against. Figures in mockups that aren't anchors are illustrative.

**Run `dynamic_vec`** of `core_tile_top`, 3,867,571 instances, 3,886,979 arcs. Its catalog holds a
dynamic IR result (signoff), a static IR result, Reff, LRP resistance with LRP traces, power, and
power density on 50 µm tiles.

| Item | Value |
|---|---|
| Supplies | `VDD_CORE` 0.750 V, always-on, 28 pads · `VDD_MATH_SW`, switched from `VDD_CORE` by 1,248 header switches, inherits 0.750 V, powers `u_core_top/u_math_cluster_*` (1,519,236 instances, including 18,204 retention flops with a backup pin on `VDD_CORE`) · `VDD_SRAM` 0.850 V, 4 pads: the array pins of 1,204 dual-rail SRAMs, whose periphery pins are on `VDD_CORE` · `VSS`, 32 pads, the only ground |
| Rules | the six rules and one switch rule of [3.4](#golden-rules) |
| Verdict | **FAIL**: WIN·EFF 655 failing (`clk_tree` 612, `default` 43); WIN·GND 0; switch Vds 0; by supply `VDD_MATH_SW` 590, `VDD_CORE` 65, `VDD_SRAM` 0 |
| Worst | `u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_14`, `CLKBUF_X16_ULVT`, on `VDD_MATH_SW`: WIN·EFF 9.12 % (68.4 mV) against `clk_tree` 6.5 %, so **1.40× and +2.62 % over**. WIN·PWR 5.84 % (43.8 mV); WIN·GND 3.28 % (24.6 mV), 0.82× of `vss_core`. ELAPSE: EFF 4.10 %, PWR 2.65 %, GND 1.45 %. WIN·PWR splits into `VDD_CORE` grid 2.08 % · switches 1.84 % · `VDD_MATH_SW` grid 1.92 %. |
| Worst, other results | static IR EFF 2.31 % (PWR 1.42 %, GND 0.89 %); Reff EFF 76.68 Ω (PWR 54.27, GND 22.41; P97 in `VDD_MATH_SW`); LRP PWR 64.19 Ω to `vsrc_VDD_5`, 169 µm away; LRP GND 26.84 Ω to `vsrc_VSS_9`; power 0.418 mW (switching 0.221 mW, P99 in the net, P91 among `CLKBUF_X16_ULVT`); local power within 10 µm 3.1× the net's median |
| Second worst | `…/u_clk_spine/u_clk_buf_9`: 8.73 %, 1.34×, +2.23 % |
| Peak | `u_core_top/u_alu_3/u_mul/reg_7` on `VDD_CORE`: 9.47 % (71.0 mV) against `default` 8.0 %, so 1.18× |
| Dual-rail example | `u_core_top/u_sram_17`, `SRAM_DP_2048x64`: see [3.6](#views) |
| Statistics (design, WIN·EFF) | P50 1.90 % · P99 4.10 % · PEAK 9.47 % · AT RISK 2,318 · Σ over-limit 182.60 %·inst, mean 0.28 % |
| Scope example | FILTER `rule = clk_tree › WIN·EFF ≥ 2.0 %` → 1,842 instances, 612 failing. SELECT box (120, 400)–(310, 620) µm → 318 instances, 142 failing, 41 at risk; P50 6.12 % · P99 8.60 % · PEAK 9.12 % |
| Hotspots | 9, ordered by worst severity: H1 (412 failing, regional, `VDD_MATH_SW`, worst +2.62 %), H2 (158, cluster, `VDD_MATH_SW`, +1.61 %), H3 (1, isolated, `VDD_CORE`, +1.56 %), H4 … H9 |
| Switches | worst Vds `u_psw_c03_2` 2.31 % (17.3 mV) at 3.02 mA; current max/mean 2.6×; none never-on. The 4 switches feeding `u_clk_buf_14` average 1.84 % (13.8 mV), P62 of the domain. |
| LRP trace | the power pin of `u_clk_buf_14`: 28 elements from the pin through switch `u_psw_c02_11` to `vsrc_VDD_5`, 64.19 Ω and 1.420 % (10.650 mV) in total ([7.6](07-navigator-inspector-and-tables.md#trace-tab)) |

**Run `idle`** of the same block: `VDD_MATH_SW` is off. Its 1,519,236 primary pins are excluded, and
the 18,204 retention backup pins on `VDD_CORE` are evaluated. Verdict:
`✓ PASS · VDD_MATH_SW off (1,519,236 pins not evaluated)`.

**Conformance fixtures**, small variants of `idle` ([11.4.1](11-synthetic-data.md#fixtures)), cover
the evidence rules row by row: values missing for some arcs, a component missing from the run,
disconnected arcs, and a result that lists one arc twice.

---

<a id="traces"></a>
## 3.10 LRP traces

A **least-resistance path (LRP)** runs from one instance pin, through the power grid and any power
switch on the way, to the pad that feeds it. The analysis tool computes it; the viewer **renders
what the run provides and computes nothing about the path**: it draws the trace on the map
([5.11](05-map-power-grid-and-layers.md#trace-overlay)) and lists it in the Trace tab
([7.6](07-navigator-inspector-and-tables.md#trace-tab)).

- A run may hold traces for any subset of pins, typically the worst ones. Each trace belongs to one
  **(instance, pin)** and names its **source** pad.
- A trace is an ordered list of **elements**, numbered from 1 at the pin to the last element at
  the source:

| Element | Carries |
|---|---|
| `wire` | layer, net, start and end point, width, resistance, IR drop |
| `via` | cut layer, net, location, cut count, resistance, IR drop |
| `switch` | the switch instance, its location, resistance and voltage across it (its IR drop). The net changes here from the switched net to its parent. |

- Optional per element: current, cumulative resistance, cumulative drop, and any further columns
  the run adds (shown as optional table columns, never interpreted).
- **Cumulative values** run from the pin: at element *k* they are the sums over elements 1…*k*. When
  the run doesn't provide them, the viewer computes them. When it does, the viewer shows the run's
  values and warns if they differ from the sums by more than 0.1%.
- **The drop basis.** Element drops come from one IR result of the run, named as the trace's
  **basis** (usually the static result). The drops of a trace add up to the pin's drop in that
  result (`PWR` for a power pin, `GND` for the ground pin): the voltage difference between the pad
  and the pin doesn't depend on the path taken. A difference of more than 1% raises a warning.
- **Percentages** use the nominal of the pin's supply. A switched net inherits its parent's nominal,
  so one base serves the whole trace.
- The `lrp` result holds the same total resistance for every traced pin, and a value for untraced
  pins too. The Inspector's *Fed from* line and the Pads table's *pins fed* count come from it.
