# 10. Run Bundle and File Formats

This chapter is the contract between the data and the viewer. It defines the **run bundle** (how a
run is stored on disk), the parts of DEF and LEF the viewer reads, the **rules file**, and the
session file's envelope. The meaning of everything stored here is in
[chapter 3](03-data-model-and-signoff-rules.md).

---

<a id="run-sources"></a>
## 10.1 Run sources

The viewer's core reads runs through a **run-source interface**: given a location, it delivers the
logical tables of [10.3](#tables) and the manifest content of [10.2](#manifest), with progress and
cancellation, or fails with a message.

- This repository implements one run source: the **run bundle reader** (`--run <dir>` or a
  directory opened in the GUI).
- Other run sources, for example one that reads an analysis tool's own output directory directly,
  can be added outside this repository. They register with the core under a name, deliver the same
  logical content and pass the same load checks ([3.1](03-data-model-and-signoff-rules.md#session)).
  A run source may also be a converter that writes a run bundle.
- Nothing outside the run-source layer knows which run source produced a run. Provenance records
  its name and the producer string from the manifest.

---

<a id="bundle"></a>
## 10.2 The run bundle

A run bundle is a directory:

```
dynamic_vec/
  manifest.json            run identity, design files, supplies, result catalog, table index
  instances.parquet
  masters.parquet
  arcs.parquet
  pads.parquet
  switches.parquet         optional
  feeders.parquet          optional
  traces.parquet           optional
  power_groups.parquet     optional
  waveforms.parquet        optional
  grid_stats.parquet       optional
  results/
    dyn.parquet
    static.parquet
    …
```

- **Tables are Apache Parquet** files: columnar, compressed and typed, readable from Rust (`arrow`
  and `parquet` crates) and Python (`pyarrow`). The manifest is JSON (UTF-8).
- Paths in the manifest are relative to the bundle directory unless absolute.
- **Item ids are row indices.** `instance_id` is the 0-based row of `instances.parquet`; `arc_id` is
  the 0-based row of `arcs.parquet`. Other tables refer to them, so rows must not be reordered
  independently.
- **Units are SI** in every stored value: volts, ohms, watts, amperes, seconds; lengths in
  micrometres; power density in W/mm². Display units (%, mV, mW, mA) are the viewer's business.
- **Floating-point values** are `float64` or `float32`; the reader accepts both. **Missing values**
  are nulls.
- **Strings** may be dictionary-encoded. Names are compared byte for byte.
- A reader **ignores unknown manifest keys and unknown columns**, and stops on a `format` it doesn't
  support.

<a id="manifest"></a>
### `manifest.json`

```json
{
  "format": "gav-run/1",
  "run": {
    "name": "dynamic_vec",
    "design": "core_tile_top",
    "created": "2026-11-28T14:05:00Z",
    "producer": "gav-synth 0.1 golden seed=1"
  },
  "design_files": {
    "def": "../design/core_tile_top.def.gz",
    "lef": ["../design/cells.lef", "../design/sram.lef"],
    "tech_lef": "../design/tech.lef"
  },
  "supplies": [
    {"net": "VDD_CORE", "kind": "power", "nominal_v": 0.750, "nominal_source": "run.log:1842"},
    {"net": "VDD_MATH_SW", "kind": "power", "parent": "VDD_CORE", "state": "on",
     "switch_type": "header", "regions_um": [[100, 300, 1100, 1300]]},
    {"net": "VDD_SRAM", "kind": "power", "nominal_v": 0.850, "nominal_source": "run.log:1843"},
    {"net": "VSS", "kind": "ground", "nominal_source": "run.log:1844"}
  ],
  "tables": {
    "instances": "instances.parquet",
    "masters": "masters.parquet",
    "arcs": "arcs.parquet",
    "pads": "pads.parquet",
    "switches": "switches.parquet",
    "feeders": "feeders.parquet",
    "traces": "traces.parquet",
    "power_groups": "power_groups.parquet",
    "waveforms": "waveforms.parquet",
    "grid_stats": "grid_stats.parquet"
  },
  "results": [
    {"id": "dyn", "kind": "ir_dynamic", "label": "Dynamic IR", "signoff": true,
     "carrier": "arc", "file": "results/dyn.parquet",
     "windows": [{"name": "WIN", "start_s": 1.050e-9, "end_s": 1.150e-9},
                 {"name": "ELAPSE", "start_s": 0.0, "end_s": 2.000e-9}]},
    {"id": "static", "kind": "ir_static", "label": "Static IR", "carrier": "arc",
     "file": "results/static.parquet"},
    {"id": "reff", "kind": "reff", "label": "Reff", "carrier": "arc", "file": "results/reff.parquet"},
    {"id": "lrp", "kind": "lrp", "label": "LRP resistance", "carrier": "arc",
     "file": "results/lrp.parquet"},
    {"id": "power", "kind": "power", "label": "Power", "carrier": "instance",
     "file": "results/power.parquet"},
    {"id": "pdens", "kind": "power_density", "label": "Power density", "carrier": "tile",
     "file": "results/pdens.parquet",
     "tiles": {"origin_um": [0, 0], "size_um": [50, 50], "count": [40, 40]}}
  ],
  "traces": {"basis": "static"}
}
```

| Key | Rules |
|---|---|
| `format` | `gav-run/1`. A later minor change adds keys only. |
| `run.name`, `run.design` | required. `design` must equal the DEF's `DESIGN`; otherwise the load is refused unless overridden ([3.1](03-data-model-and-signoff-rules.md#session)). |
| `run.created` | ISO 8601 UTC; compared with design-file timestamps ([3.1](03-data-model-and-signoff-rules.md#session)) |
| `run.producer` | free text naming whatever wrote the bundle; shown in provenance |
| `design_files` | the DEF (`.def` or `.def.gz`), the cell LEFs and the tech LEF the run was analyzed with |
| `supplies[]` | `net` and `kind` (`power` or `ground`) required. Power nets have `nominal_v`, or `parent` naming an always-on power net (then `state`: `on` or `off`, default `on`; `switch_type`: `header`). `nominal_source` and `regions_um` (a list of `[x0, y0, x1, y1]`) are optional. |
| `tables` | required: `instances`, `masters`, `arcs`. Optional: the rest; a missing table disables what depends on it, with a reason ([8.10](08-interaction-and-state.md#partial-states)). |
| `results[]` | `id` (unique; letters, digits, `_`), `kind`, `label`, `carrier`, `file` required. `signoff: true` on at most one IR result. `ir_dynamic` needs `windows` (names: capital letters and digits, up to 8 characters). `power_density` and tile-carried `custom` results need `tiles`. `custom` results need `fields` ([10.3](#tables)). |
| `traces.basis` | the id of the IR result whose drops the traces report ([3.10](03-data-model-and-signoff-rules.md#traces)) |

---

<a id="tables"></a>
## 10.3 Tables

### Core tables

**`instances.parquet`**: one row per instance in the run.

| Column | Type | Notes |
|---|---|---|
| `name` | string | full hierarchical name, `/`-separated |
| `master` | string | master (LEF macro) name |
| `x_um`, `y_um` | float, optional | placement centre as the analysis saw it, for the placement check |

**`masters.parquet`**: one row per master used.

| Column | Type | Notes |
|---|---|---|
| `name` | string | |
| `classes` | list of string | from `logic`, `sequential`, `clock`, `retention`, `switch`, `memory`, `filler`, `always_on`, `isolation`, `level_shifter`, `macro`; may be empty |
| `attributes` | list of string | free tags, for example `ulvt` |
| `pg_pins` | list of struct {`pin`: string, `use`: `power` / `ground` / `switched_output`, `role`: `primary` / `backup` / `secondary` / null} | every power and ground pin; `role` is null for ground pins and switched outputs |

**`arcs.parquet`**: one row per (instance, power pin).

| Column | Type | Notes |
|---|---|---|
| `instance_id` | uint32 | |
| `power_pin` | string | |
| `power_net` | string | a supply net of the manifest |
| `ground_pin` | string | |

The ground net is the session's single ground net. The arcs table is the run's **inventory**: the
design verdict covers every row ([3.8](03-data-model-and-signoff-rules.md#verdict)). No (instance,
power pin) pair appears twice.

### Result tables

Each result file has a key column for its carrier, then its value columns.

| Carrier | Key columns |
|---|---|
| `arc` | `arc_id` (uint32) |
| `instance` | `instance_id` (uint32) |
| `tile` | `ix`, `iy` (uint32): the tile's column and row, from the origin at the lower left |

Rows may be missing for items without data; that is `no data`, an unknown that keeps a signoff
verdict from passing ([3.8](03-data-model-and-signoff-rules.md#verdict)). Every result table may add
`na_reason` (string: `unconnected`, `no_activity` or `no_data`) to explain a null; `off` is never a
row's reason, because it comes from the supply's `state`. An item appears at most once in a result.

| Kind | Value columns |
|---|---|
| `ir_dynamic` | for each window `W`: `W.pwr_v`, `W.gnd_v`, `W.eff_v` (volts of drop or bounce, positive is worse) |
| `ir_static` | `pwr_v`, `gnd_v`, and optionally `eff_v` (otherwise `pwr_v + gnd_v`) |
| `reff` | `pwr_ohm`, `gnd_ohm` |
| `lrp` | `pwr_ohm`, `gnd_ohm`, `pwr_source`, `gnd_source` (pad names) |
| `power` | `total_w`, `internal_w`, `switching_w`, `leakage_w`; optional `freq_hz`, `toggle` |
| `current` | `peak_a`, `average_a` |
| `power_density` | `total_w_per_mm2` |
| `custom` | the columns listed in the manifest's `fields`: `[{"column": "slack_s", "label": "Slack", "unit": "s"}]`. Units from the list above are converted for display; other units are shown as written. |

### Supporting tables

**`pads.parquet`**: voltage sources.

| Column | Type | Notes |
|---|---|---|
| `name` | string | for example `vsrc_VDD_5` |
| `net` | string | |
| `layer` | string | a routing layer of the tech LEF |
| `x_um`, `y_um` | float | centre |
| `w_um`, `h_um` | float, optional | footprint |
| `current_a` | float, optional | in the signoff result's first window; static current for a static signoff result |

**`switches.parquet`**: power switches.

| Column | Type | Notes |
|---|---|---|
| `instance` | string | the switch instance name |
| `switched_net`, `parent_net` | string | |
| `state` | string | `on` or `off` |
| `W.vds_v`, `W.vin_drop_v`, `W.current_a` | float | per window `W` of the signoff result (no prefix for a static signoff result): voltage across the switch, drop of the parent net at the switch input, current through it |

**`feeders.parquet`**: which switches feed which arcs on switched nets.

| Column | Type | Notes |
|---|---|---|
| `arc_id` | uint32 | |
| `switch` | string | switch instance name |
| `weight` | float | share of the arc's current through this switch; the weights of an arc sum to 1 |

A switch's **pins fed** is the number of arcs for which it has the largest weight.

**`traces.parquet`**: LRP traces, one row per element, sorted by `trace_id` then `seq`.

| Column | Type | Notes |
|---|---|---|
| `trace_id` | uint32 | |
| `instance_id` | uint32 | the traced instance (same on every row of a trace) |
| `pin` | string | the traced pin |
| `source` | string | the pad the trace ends at |
| `seq` | uint16 | 1 at the pin |
| `type` | string | `wire`, `via` or `switch` |
| `layer` | string | routing layer (`wire`) or cut layer (`via`); null for `switch` |
| `net` | string | the element's net |
| `x1_um`, `y1_um` | float | wire start; via or switch location |
| `x2_um`, `y2_um` | float | wire end; null otherwise |
| `width_um` | float | wires; null otherwise |
| `cuts` | uint16 | vias; null otherwise |
| `switch` | string | switch instance name for `switch` elements |
| `r_ohm` | float | element resistance |
| `drop_v` | float | element IR drop in the basis result |
| `current_a`, `cum_r_ohm`, `cum_drop_v` | float, optional | |
| `x_…` | any, optional | further columns, shown as optional table columns |

**`power_groups.parquet`**: `group`, `internal_w`, `switching_w`, `leakage_w`.
**`waveforms.parquet`**: `group` (a power group or `total`), `t_s`, `current_a`, sorted by group and
time.
**`grid_stats.parquet`**: `net`, `layer`, `nodes`, `resistors`, `current_sources`, `pads`,
`worst_drop_v`.

---

<a id="bundle-validation"></a>
## 10.4 Reading a bundle

- **Order of work:** manifest → masters, instances, arcs → design files (the DEF's instances and PG
  shapes as one stage, LEFs) → results in catalog order → supporting tables. Each is a named
  progress stage ([8.4](08-interaction-and-state.md#progress)). Reading the DEF in one pass or in two
  concurrent reads is the implementation's choice; measure load time and peak memory, cold and warm,
  to choose.
- **Atomic publication.** Nothing reaches the session until every stop and refuse check has passed
  ([2.6](02-workspace-layout-and-top-chrome.md#input-files)).
- **Signoff result first.** The verdict and the first frame need only the signoff result. The other
  results may finish loading afterwards; until then they are listed as `loading` in the result
  selector.
- **Memory.** The reader may convert values to 32-bit floats after converting volts to % at load;
  the fail predicate's 10⁻⁶ % tolerance ([3.5](03-data-model-and-signoff-rules.md#evaluation))
  covers the rounding.
- Structural errors (a missing required column, an id out of range, a duplicate result id, an arc
  listed twice in `arcs.parquet`, an item listed twice in one result) stop the load with a message
  naming the file, column and first offending row.

---

<a id="def-lef"></a>
## 10.5 The DEF and LEF the viewer reads

The viewer reads the statements below and skips everything else, warning once per unknown
statement kind. `.def.gz` and `.lef.gz` are read transparently. Coordinates are converted to µm
with the file's `UNITS`.

### Tech LEF

| Statement | Used for |
|---|---|
| `UNITS DATABASE MICRONS` | units |
| `LAYER … TYPE ROUTING` with `DIRECTION`, `WIDTH`, `RESISTANCE RPERSQ` | routing layers. **The order of `LAYER` statements is the stack order**, bottom to top, so a stack with backside layers below the devices is expressed simply by order. |
| `LAYER … TYPE CUT` with `RESISTANCE` (per cut) | cut layers, interleaved with routing layers in stack order |
| `PROPERTY LEF58_TYPE` on a cut layer (declared in `PROPERTYDEFINITIONS`) | `"TYPE PASSIVATION ;"` marks a passivation cut, which is left out of the browsable stack ([5.7](05-map-power-grid-and-layers.md#layers)) |
| `LAYER` of other types (`MASTERSLICE`, `OVERLAP`, …), and cut layers before the first routing layer | ignored: not in the browsable stack |
| `VIA … ` (fixed vias: `LAYER` + `RECT` per layer) | via geometry referenced from DEF |
| `VIARULE … GENERATE` | geometry of DEF vias that name a via rule |
| `SITE` | ignored |

### Cell LEFs

`MACRO` with `CLASS` (which also marks the physical-only cells of the inventory check,
[3.1](03-data-model-and-signoff-rules.md#session)), `SIZE`, `ORIGIN`, and `PIN` blocks (`DIRECTION`, `USE`, and `PORT` with
`LAYER` and `RECT` or `POLYGON`). Only `USE POWER` and `USE GROUND` pin shapes are kept; signal pins
are skipped. `OBS` is skipped.

### DEF

| Statement | Used for |
|---|---|
| `VERSION`, `DIVIDERCHAR`, `BUSBITCHARS`, `DESIGN`, `UNITS DISTANCE MICRONS` | header |
| `DIEAREA` (rectangle or polygon) | the die outline |
| `ROW`, `TRACKS`, `GCELLGRID`, `NONDEFAULTRULES`, `PROPERTYDEFINITIONS`, `BLOCKAGES`, `FILLS` | skipped |
| `VIAS` (fixed and via-rule vias) | via geometry |
| `COMPONENTS`: name, master, `PLACED` / `FIXED` / `COVER` / `UNPLACED`, location, orientation (`N S E W FN FS FE FW`) | instances and their outlines |
| `PINS` with `+ SPECIAL` or `+ USE POWER/GROUND` | PG pins (drawn as grid shapes) |
| `SPECIALNETS`: per net, `+ USE` and `+ VOLTAGE` (checked against the run's supplies, [3.1](03-data-model-and-signoff-rules.md#session)), and wiring (`+ ROUTED`, `+ FIXED`, `+ COVER`, `+ SHIELD`, `NEW`) with layer, width, `+ SHAPE`, points (with `*` repeats), via references, `+ RECT`, `+ POLYGON` | power-grid shapes, their shape class (`STRIPE`, `FOLLOWPIN`, `RING`, `BLOCKRING`, `COREWIRE`, `IOWIRE`, `PADRING`, `DRCFILL` …) and vias. Connection lists (`( * VDD )`) are ignored: arcs come from the run. Shapes and vias on layers outside the browsable stack are skipped and counted. |
| `NETS` | only nets whose names are supply nets of the run (secondary power routes); their wiring is read as for `SPECIALNETS` |
| `REGIONS`, `GROUPS` | skipped; domain regions come from the run |

---

<a id="rules-file"></a>
## 10.6 The rules file

A rules file is JSON. The golden rule set ([3.4](03-data-model-and-signoff-rules.md#golden-rules)):

```json
{
  "format": "gav-rules/1",
  "name": "project",
  "resolution": "first_match",
  "guard_band": 0.9,
  "unknown_policy": "unknown",
  "rules": [
    {"name": "clk_tree", "selector": {"cell": ["CLKBUF*", "CLKINV*"]},
     "applies_to": ["WIN.EFF"], "limit_pct": 6.5},
    {"name": "sram_array", "selector": {"power_net": ["VDD_SRAM"]},
     "applies_to": ["WIN.EFF"], "limit_pct": 4.0},
    {"name": "sram_periphery", "selector": {"cell": ["SRAM*"]},
     "applies_to": ["WIN.EFF"], "limit_pct": 5.0},
    {"name": "vss_core", "selector": {"power_net": ["VDD_CORE"], "include_switched": true},
     "applies_to": ["WIN.GND"], "limit_pct": 4.0},
    {"name": "vss_sram", "selector": {"power_net": ["VDD_SRAM"]},
     "applies_to": ["WIN.GND"], "limit_pct": 3.0},
    {"name": "default", "selector": {}, "applies_to": ["WIN.EFF"], "limit_pct": 8.0}
  ],
  "switch_rules": [
    {"name": "switch_vds", "nets": ["VDD_MATH_SW"], "window": "WIN", "vds_limit_pct": 2.5}
  ]
}
```

| Key | Rules |
|---|---|
| `resolution` | `first_match` (default) or `strictest_match` |
| `guard_band` | `g`, between 0 and 1 (default 0.9) |
| `unknown_policy` | `unknown` (default) or `fail` |
| `rules[]` | in priority order. `name` unique; `enabled` (default `true`); `selector`; `applies_to`: quantities of the signoff result written `WINDOW.METRIC` (`EFF`, `PWR`, `GND` for a static result); `limit_pct` > 0. The last rule must be `default` with `{}` as its selector. |
| `selector` keys | `cell`, `instance`: lists of patterns; `power_net`: list of net names, with `include_switched` (default `false`); `cell_class`, `pin_role`: lists of names; `region_um`: list of `[x0, y0, x1, y1]` (an arc matches when its instance centre is inside one). Keys combine with AND, list entries with OR. `{}` matches every arc. |
| patterns | a string is a glob (whole-name match); `{"regex": "…", "case_insensitive": true}` is a regex. Globs take `"case_insensitive"` the same way when written as `{"glob": "…"}`. |
| `switch_rules[]` | `name`, `nets` (switched nets), `window` (omitted for a static signoff result), `vds_limit_pct` |

A file that breaks these rules is rejected at load with the key and the reason; the viewer then uses
the built-in rule set and says so in the Rules chip and the message log.

---

<a id="session-file"></a>
## 10.7 The session file

A session file (`*.gav.json`) is JSON with `"format": "gav-session/1"` and the contents listed in
[8.6](08-interaction-and-state.md#sessions). Its other keys are the implementation's choice, with
two rules: unknown keys are ignored on load, and a session written by a newer format version opens
with a warning listing what wasn't applied.
