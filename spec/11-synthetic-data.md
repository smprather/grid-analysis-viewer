# 11. Synthetic Data

The implementation in this repository runs on **synthetic data only**. This chapter specifies the
generator that produces it, `gav-synth`, and the three kinds of dataset it writes:

| Dataset | Built from | Used for |
|---|---|---|
| **Golden** ([11.2](#golden)–[11.5](#anchors)) | a procedural design, fully specified here | every example, test and screenshot in this specification. Its anchors ([11.5](#anchors)) are exact. |
| **Layout-based** ([11.6](#layout)) | a placed-and-routed DEF with its LEFs, supplied by the user | realistic placement, power grids and traces |
| **Scale** ([11.7](#scale)) | the golden recipe on a larger die | performance budgets ([9.17](09-roadmap-and-future.md#validation)) |

Every dataset passes the self-checks of [11.8](#self-checks).

---

<a id="generator"></a>
## 11.1 The generator

- `gav-synth` is a Rust binary in the workspace. It shares the core's DEF/LEF reader and run-bundle
  writer, so the generator and the viewer can't disagree about formats.
- **Deterministic:** the same command and seed produce byte-identical files. All randomness comes
  from one seeded generator (ChaCha8, seed `--seed`, default 1), drawn in the order this chapter
  describes. Timestamps come from the recipe, never from the clock; the generator sets each design
  file's modification time to one hour before the run's `created` time, so loading raises no
  timestamp warning.
- **Output** goes to `--out`, defaulting to `$GAV_DATA_DIR`, then
  `~/.cache/grid-analysis-viewer/datasets/<dataset>/`. It never writes inside the repository, except
  under `target/` for tests.

```
gav-synth golden  [--out DIR] [--seed N]
gav-synth layout  --def FILE --lef FILE... --tech-lef FILE --supply NET=VOLTS... --ground NET
                  [--pin-net PIN=NET...] [--clock-cells GLOB...] [--source-pitch UM]
                  [--tile UM] [--traces N] [--design NAME] [--out DIR] [--seed N]
gav-synth scale   --instances N [--out DIR] [--seed N]
gav-synth check   DIR        # self-checks; for golden datasets, also every anchor
```

A dataset directory holds `design/` (DEF and LEFs), `runs/<run>/` (one run bundle per run) and
`rules.json`.

---

<a id="golden"></a>
## 11.2 The golden design

Design `core_tile_top`. Runs `dynamic_vec` and `idle` ([11.4](#idle)). Coordinates are in µm, with
the origin at the die's lower-left corner.

<a id="g-tech"></a>
### 11.2.1 Technology (`design/tech.lef`)

`UNITS DATABASE MICRONS 1000`. Layers in stack order, bottom to top:
`M1 V1 M2 V2 … M14 V14 M15 RV RDL` (16 routing and 15 cut layers). Odd metals and `RDL` are
horizontal; even metals are vertical. `Vk` joins `Mk` and `Mk+1`; `RV` joins `M15` and `RDL`.

The file also declares three layers that the browsable stack must leave out
([5.7](05-map-power-grid-and-layers.md#layers)): `POLY` (`TYPE MASTERSLICE`) and `CO` (`TYPE CUT`)
before `M1`, and `PASV` after `RDL`, a `TYPE CUT` layer with
`PROPERTY LEF58_TYPE "TYPE PASSIVATION ;"` (declared in `PROPERTYDEFINITIONS`). The browsable
stack is the 31 layers `M1` … `RDL`.

| Routing layers | Sheet resistance (Ω/□) |
|---|---:|
| M1 | 0.150 |
| M2, M3 | 0.120 |
| M4, M5 | 0.080 |
| M6, M7 | 0.060 |
| M8, M9 | 0.040 |
| M10 | 0.030 |
| M11, M12 | 0.020 |
| M13, M14 | 0.015 |
| M15 | 0.010 |
| RDL | 0.005 |

| Cut layers | R per cut (Ω) | Cut size (µm) | PG via array (rows along y × columns along x) |
|---|---:|---:|---|
| V1, V2, V3 | 8.0 | 0.04 | 1 × 2 |
| V4 | 6.0 | 0.08 | 2 × 1 |
| V5, V6, V7 | 4.0 | 0.10 | 2 × 2 |
| V8, V9, V10 | 1.5 | 0.20 | 4 × 2 |
| V11 | 1.0 | 0.30 | 4 × 4 |
| V12, V13, V14 | 0.5 | 0.80 | 8 × 4 |
| RV | 0.1 | 0.50 | 8 × 8 |

Cuts in an array are spaced by their own size. Each PG via is a fixed `VIA` in the tech LEF named
`PG_<cut>_<rows>x<cols>`, with a landing rectangle on each metal equal to the cut array's bounding
box grown by one cut size on every side. A via array's resistance is the per-cut value divided by
its cut count. Every PG via on a cut layer uses that layer's array from the table.

<a id="g-library"></a>
### 11.2.2 Library (`design/cells.lef`, `design/sram.lef`)

Site `core`: 0.050 × 0.600. Single-height cells have `VSS` along the bottom edge and `VDD` along the
top (`M1`, 0.090 tall, full width). Placed in a row whose bottom boundary is a VSS rail they use
orientation `N`; on a VDD-bottom row they use `FS`.

| Masters | Classes (attributes) | Width × height | Power and ground pins | Base power (µW) |
|---|---|---|---|---:|
| `INV_X1`, `BUF_X2`, `NAND2_X1`, `NOR2_X1`, `AOI22_X1`, `XOR2_X1`, `MUX2_X1`, `FA_X1`, `INV_X4` | logic | 0.20, 0.35, 0.30, 0.30, 0.50, 0.60, 0.70, 1.10, 0.40 × 0.60 | VDD (primary), VSS | 0.6, 1.2, 0.8, 0.8, 1.4, 2.0, 2.2, 3.5, 1.6 |
| `DFF_X1` | sequential | 1.00 × 0.60 | VDD (primary), VSS | 4.0 |
| `RDFF_X1` | sequential, retention | 1.40 × 0.60 | VDD (primary), VDDB (backup; `M2` rectangle at x 0.60–0.80, y 0.25–0.35), VSS | 4.5 |
| `CLKBUF_X2_*`, `CLKBUF_X4_*`, `CLKBUF_X8_*` with `*` = `SVT`, `LVT`, `ULVT` | clock (`svt`, `lvt`, `ulvt`) | 0.40, 0.55, 0.80 × 0.60 | VDD (primary), VSS | 20, 40, 80 |
| `CLKINV_X2_*`, `CLKINV_X4_*`, `CLKINV_X8_*` | clock (as above) | 0.30, 0.40, 0.60 × 0.60 | VDD (primary), VSS | 15, 30, 60 |
| `CLKBUF_X16_*` | clock (as above) | 1.00 × 1.20, double height: `VSS` on both outer edges, `VDD` across the middle | VDD (primary), VSS | 160 |
| `FILL_X1`, `FILL_X2`, `FILL_X4`, `FILL_X8` | filler | 0.05, 0.10, 0.20, 0.40 × 0.60 | VDD (primary), VSS | 0.01 |
| `HDRSW_X4` | switch | 2.00 × 0.60 | VDD (primary: the always-on input, `M2` rectangle at x 0.90–1.10, y 0.25–0.35), VDDO (switched output: the `VDD` rail position), VSS | 1.0 |
| `SRAM_DP_2048x64` | memory, macro | 24.00 × 40.00 | VDDP (primary, periphery), VDDA (primary, array), VSS: `M4` strips over the full height at x 2.0–3.0, 10.0–11.0 and 18.0–19.0 | 900 |

`*_ULVT` cells have the attribute `ulvt`, and so on. `HDRSW_X4`'s `VDDO` has `use = switched_output`
in the run's masters table and is not an arc. Base power is the mean total power of one instance
before the activity field ([11.3.6](#g-power)).

<a id="g-floorplan"></a>
### 11.2.3 Floorplan and hierarchy

- **Die** (0, 0)–(2000, 2000). **Rows** of height 0.600 fill x 0–1200 over the full height: row `k`
  spans y `0.6k`–`0.6k + 0.6`, for k = 0…3332. Row boundary `k` (y = `0.6k`) is a **VSS rail when k is
  even and a VDD rail when k is odd**.
- **The switched domain** `VDD_MATH_SW` occupies (100, 300)–(1100, 1300). Inside it, cells and
  power shapes keep to x 101–1099 and y 301–1299, which leaves a 2 µm isolation gap on each side.
  Its rows are k = 502…2164.
- **SRAM region** x 1222–1978, y 54–1946: 1,204 macros `u_core_top/u_sram_<k>`, k = 0…1203, in 28
  columns and 43 rows; macro `k` has its lower-left corner at (1222 + 27·(k mod 28), 54 + 44·⌊k/28⌋).

| Region | Area | Instances |
|---|---|---|
| `u_core_top/u_math_cluster_<c>`, c = 0…3 (all on `VDD_MATH_SW`) | quadrants of the domain: c = 0 upper right (600–1100, 800–1300), 1 upper left (100–600, 800–1300), 2 lower left (100–600, 300–800), 3 lower right (600–1100, 300–800) | 379,809 each: 6,250 clock cells, 4,551 retention flops (`RDFF_X1`), 369,008 others |
| `u_dft` | x 0–1200, y 0–60 | the CORE std-cell population in proportion to area; 1,000 clock cells |
| `u_core_top/u_ctrl` | the rest of x 0–1200 below y 1400 and outside the domain | in proportion to area; 4,180 clock cells; all 6,569 fillers |
| `u_core_top/u_alu_<a>`, a = 0…7 | x `150a`–`150a + 150`, y 1400–2000 | in proportion to area; 1,500 clock cells each |
| `u_psw_c<cc>_<r>` (top level) | in the domain ([11.2.5](#g-switches)) | 1,248 switches |
| `u_core_top/u_sram_<k>` | SRAM region | 1,204 macros |

- **Totals:** 3,867,571 instances = 1,519,236 in the clusters + 2,345,883 CORE std cells + 1,248
  switches + 1,204 SRAMs. The 2,345,883 CORE std cells are 17,180 clock cells, 6,569 fillers and
  2,322,134 others, shared between `u_dft`, `u_ctrl` and the ALUs by area (largest remainder).
- **"Others"** draw masters with these weights: `DFF_X1` 0.12; `INV_X1` 0.14, `BUF_X2` 0.10,
  `NAND2_X1` 0.18, `NOR2_X1` 0.12, `AOI22_X1` 0.10, `XOR2_X1` 0.06, `MUX2_X1` 0.06, `FA_X1` 0.04,
  `INV_X4` 0.08. **Clock cells** are 6% `CLKBUF_X16_*` and otherwise uniform over the 18 other clock
  masters, with flavours uniform. **Fillers** are uniform over the four `FILL_*`.
- **Names** (counters start at 0 per template and run in placement order, skipping names the
  recipe reserves):

| Instances | Template |
|---|---|
| cluster logic / flops | `u_core_top/u_math_cluster_<c>/u_lane_<ll>/U<n>` / `…/u_lane_<ll>/reg_<n>`, lane `ll` = 00…15 by x strip of the cluster |
| cluster retention flops | `u_core_top/u_math_cluster_<c>/u_ret/rreg_<n>` |
| cluster clock cells | `u_core_top/u_math_cluster_<c>/u_clk_spine/u_clk_buf_<n>` (buffers), `…/u_clk_inv_<n>` (inverters) |
| `u_ctrl` | `u_core_top/u_ctrl/U<n>`, `…/reg_<n>`, clock `u_core_top/u_ctrl/u_clk_root/u_clk_drv_<n>` |
| ALUs | `u_core_top/u_alu_<a>/u_mul/U<n>`, `…/u_mul/reg_<n>`, clock `u_core_top/u_alu_<a>/u_clk_buf_<n>` |
| `u_dft` | `u_dft/U<n>`, `u_dft/reg_<n>`, clock `u_dft/u_clk_buf_<n>` |
| fillers | `FILLER_<n>` |

<a id="g-placement"></a>
### 11.2.4 Placement

1. **Switches and SRAMs** at their fixed positions ([11.2.5](#g-switches), [11.2.3](#g-floorplan)).
2. **Named planted cells** at the exact positions of [11.3.2](#g-planted).
3. **Hotspot members** ([11.3.3](#g-hotspots)), each at the free legal location nearest its lattice
   point.
4. **Double-height cells**: each remaining `CLKBUF_X16_*` takes a free slot whose bottom row boundary
   is a VSS rail, in both rows.
5. **Everything else**: each region's cells are spread evenly over its rows (counts per row differ
   by at most one) and, within a row, left to right with equal gaps, snapped to the site grid,
   skipping occupied intervals.

Placement is legal: on rows, site-aligned, inside the region, no overlaps. A region that can't hold
its cells is a generator error (the recipe leaves about half the row length free).

<a id="g-grid"></a>
### 11.2.5 Power grid (`design/core_tile_top.def.gz`)

All shapes are `SPECIALNETS` wiring with the shape class shown. "Split" means that a power shape
crossing the domain becomes `VDD_CORE` outside it and `VDD_MATH_SW` inside it, with the 2 µm gaps of
[11.2.3](#g-floorplan).

| Layer | Shapes | Width | Nets and positions |
|---|---|---:|---|
| M1 | FOLLOWPIN at every row boundary, x 0–1200 | 0.090 | VSS on even boundaries; VDD on odd ones, split at x 99 / 101 and 1099 / 1101 for boundaries with y 301–1299 |
| M4 | STRIPE, full height | 0.400 | for i = 0…119: VDD at x = 10i + 2.5, VSS at x = 10i + 7.5. VDD stripes with x 101–1099 are split at y 299 / 301 and 1299 / 1301. |
| M5 | STRIPE, x 0–1200 | 0.800 | for j = 0…99: VDD at y = 20j + 5, VSS at y = 20j + 15. VDD stripes with y 301–1299 are split like M1. |
| M8 | STRIPE, full height | 1.600 (1.000 in the SRAM region) | x < 1210: for i = 0…29, `VDD_CORE` at x = 40i + 10, VSS at 40i + 30. SRAM region: for each macro column c (x₀ = 1222 + 27c), `VDD_CORE` at x₀ + 2.5, `VDD_SRAM` at x₀ + 10.5, VSS at x₀ + 18.5. |
| M11 | STRIPE | 3.200 | for j = 0…24: `VDD_CORE` at y = 80j + 20 and VSS at 80j + 60, x 0–2000; `VDD_SRAM` at 80j + 40, x 1210–2000 |
| M12 | STRIPE, full height | 6.400 | x < 1210: `VDD_CORE` at x = 160i + 40 (i = 0…7), VSS at 160i + 120 (i = 0…6). SRAM region: `VDD_CORE` at 1290, 1540, 1790; `VDD_SRAM` at 1375, 1625; VSS at 1460, 1710, 1960. |
| M15 | STRIPE, x 0–2000 | 20.000 | for j = 0…7: `VDD_CORE` at y = 250j + 105, VSS at 250j + 145. Under each `VDD_SRAM` pad, a `VDD_SRAM` rectangle 40 × 10 centred on (pad x, pad y). |
| RDL | pads | 40 × 40 | [11.2.6](#g-pads) |

In this table VDD means `VDD_CORE` outside the domain and `VDD_MATH_SW` inside it.

**Nets.** `VDD_CORE`, `VDD_MATH_SW` and `VDD_SRAM` have `+ USE POWER` and `VSS` has `+ USE GROUND`,
with `+ VOLTAGE` 750, 750, 850 and 0 (mV), so every supply verifies against the run
([3.1](03-data-model-and-signoff-rules.md#session)).

**Vias.** A via stack is placed wherever two shapes of the same net cross on the layer pairs below,
with one via per cut layer in between:

| Between | Cut layers |
|---|---|
| M1 followpin × M4 stripe | V1, V2, V3 |
| M4 × M5 | V4 |
| M5 × M8 | V5, V6, V7 |
| M8 × M11 | V8, V9, V10 |
| M11 × M12 | V11 |
| M12 × M15 | V12, V13, V14 |
| M15 × pad | RV, at the centre of the overlap of the pad and the same-net M15 shape |

Shapes of different nets never connect. Inside the domain, `VDD_MATH_SW` reaches `VDD_CORE` only
through the switches.

**Pin connections**, also as `SPECIALNETS` wiring:

- **Switch input:** a V2–V7 stack at the centre of each switch's `VDD` pin, up to the `M8` `VDD_CORE`
  stripe above it.
- **Retention backup pins** (secondary power routes on `VDD_CORE`): from each `VDDB` pin, an `M3`
  wire 0.100 wide runs horizontally to the x of the nearest `M8` `VDD_CORE` stripe, then vertically
  along that x to the nearest y with `y mod 20` in [6.5, 13.5] (clear of every `M5` stripe), where a
  V3–V7 stack rises to the stripe.
- **SRAM pins:** V4–V7 stacks at y = macro y + 5, 15, 25 and 35 on each of the three pin strips, up to
  the `M8` stripe of the same net above it.

<a id="g-switches"></a>
**Switches.** 24 columns × 52 rows: switch `u_psw_c<cc>_<r>` (cc = 00…23, r = 0…51) is an
`HDRSW_X4` centred on x = 130 + 40·cc (under an `M8` `VDD_CORE` stripe), orientation `FS`, in row
`k` = the smallest odd k ≥ 503 + 32r whose input-pin y (`0.6k + 0.3`) has `y mod 20` in
[6.5, 13.5], so its input stack clears every `M5` stripe. For example `u_psw_c02_10` is in row 845
(y 507.0) and `u_psw_c02_11` in row 855 (y 513.0). A switch's `VDDO` is its row's bottom VDD rail,
which is `VDD_MATH_SW`.

<a id="g-pads"></a>
### 11.2.6 Pads

An 8 × 8 array of 40 × 40 pads on `RDL`, centred on (125 + 250i, 125 + 250j), i, j = 0…7. Each pad's
net also has a 36 × 36 `PASV` rectangle centred on the pad: geometry on a layer outside the
browsable stack, which the viewer must skip.

- `VDD_SRAM`: (i, j) = (5, 2), (6, 3), (5, 4), (6, 5).
- Otherwise `VSS` when i + j is even and `VDD_CORE` when it is odd.
- Names number each net's pads in row-major order (j, then i) from 1: `vsrc_VDD_<n>` for `VDD_CORE`
  (28), `vsrc_VDDS_<n>` for `VDD_SRAM` (4), `vsrc_VSS_<n>` for `VSS` (32). So `vsrc_VDD_5` is at
  (125, 375) and `vsrc_VSS_9` at (125, 625).

---

<a id="golden-values"></a>
## 11.3 The golden run `dynamic_vec`

`created` is `2026-11-28T14:05:00Z`; `producer` is `gav-synth <version> golden seed=<seed>`. Supplies
are as in the manifest example of [10.2](10-run-bundle-and-file-formats.md#manifest), with
`nominal_source` `run.log:1842`, `run.log:1843` and `run.log:1844`. Arcs: one per (instance, primary
or backup power pin), 3,886,979 in all. The catalog is `dyn` (signoff), `static`, `reff`, `lrp`,
`power`, `pdens`, plus LRP traces with basis `static`.

### 11.3.1 Order of work

1. Design, placement and grid ([11.2](#golden)).
2. Planted values ([11.3.2](#g-planted), [11.3.3](#g-hotspots)).
3. Background dynamic values and the percentile pins ([11.3.4](#g-background)).
4. Static IR ([11.3.5](#g-static)), power and power density ([11.3.6](#g-power)).
5. Grid graph, LRP, Reff and traces ([11.3.7](#g-lrp)).
6. Switch data and feeders ([11.3.8](#g-switch-data)); pads, power groups, waveforms and grid
   statistics ([11.3.9](#g-other)).
7. Self-checks and anchors ([11.8](#self-checks), [11.5](#anchors)).

Values below are dynamic `WIN·EFF` percentages of the arc's nominal unless stated. The bundle stores
volts: `value_v = value_% / 100 × nominal`.

<a id="g-planted"></a>
### 11.3.2 Planted instances

| Instance | Master, placement (lower-left, orientation) | Values |
|---|---|---|
| `u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_14` | `CLKBUF_X16_ULVT`, (214.100, 517.200), N | WIN: EFF 9.12, PWR 5.84, GND 3.28. ELAPSE: EFF 4.10, PWR 2.65, GND 1.45. Static: PWR 1.42, GND 0.89. Reff PWR 54.27 Ω, GND 22.41 Ω. Power 0.418 mW: internal 0.192, switching 0.221, leakage 0.005; 1.8 GHz; toggle 2.0. Traces of [11.3.7](#g-lrp). Feeders: the four switches of [11.3.8](#g-switch-data), weight 0.25 each. |
| `u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_9` | `CLKBUF_X16_LVT`, (224.500, 524.400), N | WIN·EFF 8.73 |
| `u_core_top/u_alu_3/u_mul/reg_7` | `DFF_X1`, (504.500, 1699.800), FS | WIN·EFF 9.47 (the design's PEAK) |
| `u_core_top/u_ctrl/u_clk_root/u_clk_drv_3` | `CLKBUF_X8_LVT`, (1150.000, 799.800), FS | WIN·EFF 8.06 (H3) |
| `u_core_top/u_sram_17` | `SRAM_DP_2048x64`, (1681.000, 54.000), N | periphery (VDDP): WIN EFF 3.80, PWR 2.00. Array (VDDA): WIN EFF 3.59, PWR 2.00. Ground bounce 13.5 mV (1.80 % of 0.750 V, 1.59 % of 0.850 V). |

<a id="g-hotspots"></a>
### 11.3.3 Planted populations

**Failing instances: nine hotspots.** Members are placed at lattice points in raster order (rows
bottom to top, left to right within a row), each snapped to the nearest legal location of its master;
a named planted instance replaces the lattice point nearest its centre. "clk" members are
single-height clock cells (`clk_tree`); "default" members are `DFF_X1` (`default` rule).

| | Net | Lattice points (a, b counting from 0) | Members | Worst member | Other members' values |
|---|---|---|---|---|---|
| H1 | MATH | (205 + 10a, 435 + 10b). **Inside the scope box:** a = 0…10, first 150 points, of which those with index ≡ 9 (mod 18) are default. **Outside:** a = 11…23, first 262 points, default where index ≡ 9 (mod 30). Indexes count from 0 in raster order within each part. | 412: 395 clk, 17 default | `u_clk_buf_14` 9.12 | inside clk: `u_clk_buf_9` 8.73; the first two unnamed points 8.65 and 8.60; the other 138 in [6.51, 8.55]. Outside clk: 253 in [6.51, 8.55]. Default: 17 in [8.01, 9.10]. |
| H2 | MATH | (705 + 5a, 1005 + 5b), a = 0…11, first 158 points | 158 clk | 8.11 | [6.51, 8.05] |
| H3 | CORE | `u_clk_drv_3` | 1 clk | 8.06 | — |
| H4 | MATH | (305 + 6a, 1105 + 6b), a = 0…3, b = 0…2 | 12 clk | 7.93 | [6.51, 7.90] |
| H5 | CORE | (400 + 5a, 1700.1), a = 0…40; default where a is odd and ≤ 35 | 41: 23 clk, 18 default | `reg_7` 9.47 (a = 21) | clk [6.51, 7.65]; default [8.01, 9.40] |
| H6 | MATH | (905 + 5a, 405 + 5b), a = 0…3, b = 0…1 | 8 default | 9.10 | [8.01, 9.05] |
| H7 | CORE | (20 + 5a, 1500 + 5b), a = 0…4, b = 0…2 | 15 clk | 7.28 | [6.51, 7.25] |
| H8 | CORE | (1150 + 5a, 200), a = 0…6 | 7 clk | 7.02 | [6.51, 7.00] |
| H9 | CORE | (60, 100) | 1 clk | 6.70 | — |

The worst member of a hotspot without a named instance is its first lattice point. The 643 members
whose values are given as ranges get **Σ over-limit = 164.83** between them, so the design total is
182.60: draw `uᵢ` uniform in (0, 1), set `overᵢ = loᵢ + (hiᵢ − loᵢ)·uᵢ^p` (over-limit = value − limit),
and find `p` by bisection until the sum is within 10⁻⁴.

**Clock instances with WIN·EFF ≥ 2.0** (the FILTER of the scope example) are exactly these 1,842:
the 612 failing clk members, 300 at risk and 930 in between. The at-risk and in-between ones are
background clock instances chosen at random, with these values:

| | Inside the scope box (120, 400)–(310, 620) | Elsewhere |
|---|---|---|
| At risk | 41: sorted ascending, 23 in [5.86, 6.11], the 24th exactly 6.12, 17 in [6.13, 6.49] | 259 in [5.86, 6.49] |
| In between | 135 in [2.00, 5.80] | 795 in [2.00, 5.80] |

Together these 1,842 use all 21 clock masters. Every other clock instance's WIN·EFF is in
[0.20, 1.99].

**Other at-risk instances:** 2,018 background `default`-rule instances chosen at random get values in
[7.21, 7.99]. No SRAM arc is at risk.

**Ground and the other metrics of planted instances** (apart from those set in [11.3.2](#g-planted)):
`PWR = 0.62·EFF`, `GND = 0.40·EFF`; ELAPSE is 0.45 × WIN for each metric.

<a id="g-background"></a>
### 11.3.4 Background dynamic values

Every arc not set above gets values in three steps.

1. **Raw score** for each instance, from a smooth field: `0.6·d + c + 0.1·z`, where `d` is the
   distance from the instance centre to the nearest pad of its power net divided by 177 µm (half the
   pad pitch × √2), `c` is 0.30 in the clusters, 0.25 in the ALUs and 0.10 elsewhere, and `z` is
   standard normal.
2. **Fixed populations** take values from the raw score's rank within the population, linearly over
   a range: clock instances [0.20, 1.99]; SRAM array arcs [0.50, 3.20] and periphery arcs
   [0.80, 4.00].
3. **The adjustable population** (every other instance, all governed by `default`; for retention
   flops, the primary arc) sets the design percentiles exactly. With `n` = 3,867,571,
   `r50 = ⌈n/2⌉ = 1,933,786` and `r99 = ⌈0.99n⌉ = 3,828,896`, count the instances already set (planted,
   fixed) below 1.90 and below 4.10, and let `k50` and `k99` be how many adjustable instances must lie
   below each so that exactly `r50 − 1` and `r99 − 1` values in the design do. Sort the adjustable
   instances by raw score (ties by name) and give the `i`-th (from 0):
   - `i < k50`: `0.10 + 1.80·(i/k50)^1.6`;
   - `i = k50`: exactly 1.90;
   - `k50 < i < k99`: `1.90 + 2.20·(i − k50)/(k99 − k50)`;
   - `i = k99`: exactly 4.10;
   - `i > k99`: `4.10 + 1.90·((i − k99)/(m − 1 − k99))^0.5`, where `m` is the population size.

Then each retention backup arc gets 0.6 × its primary arc's values, so the primary arc stays the
chosen one. For every background arc: `PWR = a·EFF`, `GND = (1.02 − a)·EFF` with `a` uniform in
[0.55, 0.70]; for SRAMs the ground bounce is one value per instance, set from the chosen arc. ELAPSE
is 0.45 × WIN for each metric. With these bounds no background arc is failing or at risk on any
rule, and every `GND` stays below 0.85 of its limit.

<a id="g-static"></a>
### 11.3.5 Static IR

For every arc, `static EFF = r·(WIN·EFF)` with `r` uniform in [0.20, 0.30], `PWR = 0.6·EFF`,
`GND = 0.4·EFF` (so `EFF = PWR + GND`); an instance with several arcs gets one ground bounce, in
volts, from its chosen arc. The exception is `u_clk_buf_14` ([11.3.2](#g-planted)). Pin
`u_clk_buf_14`'s static EFF of 2.31 % to **P96** among `VDD_MATH_SW` arcs ([11.3.10](#g-pinning)).

<a id="g-power"></a>
### 11.3.6 Power and power density

- **Instance power:** `total = base × act × e^(0.25z)`, where `base` is the master's base power
  ([11.2.2](#g-library)), `act` is 1.4 in the clusters, 1.2 in the ALUs and 1.0 elsewhere, and `z` is
  standard normal. Split: internal 0.45, switching 0.50, leakage 0.05 of the total. Frequency 1.8 GHz
  for every instance; toggle 2.0 for clock cells, 0.2 for sequential cells, 0.15 for the rest, 0 for
  fillers.
- **Pins** ([11.3.10](#g-pinning)), in this order, repeated until all three hold (at most five
  passes): `u_clk_buf_14`'s switching power to **P99** among `VDD_MATH_SW` instances; to **P91** among
  `CLKBUF_X16_ULVT` instances; and its **local power** (total power of instances centred within
  10 µm of its centre, itself included) to **3.10× ± 0.04** the median local power of `VDD_MATH_SW`
  instances, by scaling the power of its neighbours within 10 µm.
- **Power density** (`pdens`): 40 × 40 tiles of 50 µm. Each tile's value is the total power of the
  instances centred in it, divided by 0.0025 mm².

<a id="g-lrp"></a>
### 11.3.7 LRP, Reff and traces

**Grid graph.** Per net: a node at every via site, wire end, pad and pin tap; a resistor along each
wire between consecutive nodes (`Rs × length ÷ width`); a resistor per via (`R per cut ÷ cuts`); and,
for each switch, a 16.0 Ω resistor between its `VDDO` tap on the `VDD_MATH_SW` rail and the bottom of
its input stack on `VDD_CORE`. An instance's power pin taps its VDD rail at the instance's centre x
(the middle rail for double-height cells); its ground pin taps the VSS rail at its bottom edge. SRAM
pins tap their stacks; retention backup pins tap their secondary route; switch inputs tap their
stacks.

**LRP.** A multi-source Dijkstra from all pads of each always-on net gives every node its least
resistance to a pad, and the pad it reaches; paths into `VDD_MATH_SW` cross a switch. A pin's `lrp`
value is its tap's distance, and its source is that pad.

**Reff.** `Reff = LRP × f`, where `f = k·(0.55 + 0.35·s)` capped at 0.95, `s` is a smooth field in
[0, 1] (the raw-score field of [11.3.4](#g-background) without noise, normalized) and `k` is one
factor for the whole design, found by bisection so that `u_clk_buf_14`'s Reff EFF of 76.68 Ω is at
**P97** among `VDD_MATH_SW` arcs. `u_clk_buf_14` keeps its planted values.

**Traces** are written for both pins of the chosen `WIN·EFF` arc of every failing or at-risk instance
(2,973 instances, 5,946 traces):

- elements follow the Dijkstra path from the pin: consecutive resistors on one layer and net merge
  into one `wire` element; each via is a `via` element; each switch resistor is a `switch` element;
- each trace's static drop (the pin's static `PWR` or `GND`) is shared out in proportion to
  `R_k·(1 + 9·(k − 1)/(N − 1))` over its `N` elements, which puts more current near the pad;
- `cum_r_ohm` and `cum_drop_v` are written; `current_a` is not.

`u_clk_buf_14`'s two traces are **planted** instead, element for element, from the tables below.
Their resistances follow from [11.2.1](#g-tech) (the `M1` element 9 is 4.1667 Ω exactly
`0.150 × 2.5 ÷ 0.090`), and their totals are its `lrp` values: **64.19 Ω** to `vsrc_VDD_5` and
**26.84 Ω** to `vsrc_VSS_9`.

**Power pin (`VDD`), source `vsrc_VDD_5`:**

| # | Type | Layer | Net | From (µm) | To (µm) | Cuts | R (Ω) | Drop (mV) |
|---:|---|---|---|---|---|---:|---:|---:|
| 1 | wire | M1 | VDD_MATH_SW | 214.6, 517.8 | 212.5, 517.8 | | 3.5000 | 0.332 |
| 2 | via | V1 | VDD_MATH_SW | 212.5, 517.8 | | 2 | 4.0000 | 0.316 |
| 3 | via | V2 | VDD_MATH_SW | 212.5, 517.8 | | 2 | 4.0000 | 0.316 |
| 4 | via | V3 | VDD_MATH_SW | 212.5, 517.8 | | 2 | 4.0000 | 0.316 |
| 5 | wire | M4 | VDD_MATH_SW | 212.5, 517.8 | 212.5, 513.0 | | 0.9600 | 0.121 |
| 6 | via | V3 | VDD_MATH_SW | 212.5, 513.0 | | 2 | 4.0000 | 0.380 |
| 7 | via | V2 | VDD_MATH_SW | 212.5, 513.0 | | 2 | 4.0000 | 0.380 |
| 8 | via | V1 | VDD_MATH_SW | 212.5, 513.0 | | 2 | 4.0000 | 0.380 |
| 9 | wire | M1 | VDD_MATH_SW | 212.5, 513.0 | 210.0, 513.0 | | 4.1667 | 0.461 |
| 10 | switch `u_psw_c02_11` | — | VDD_MATH_SW → VDD_CORE | 210.0, 513.3 | | | 16.0000 | 2.783 |
| 11 | via | V2 | VDD_CORE | 210.0, 513.3 | | 2 | 4.0000 | 0.696 |
| 12 | via | V3 | VDD_CORE | 210.0, 513.3 | | 2 | 4.0000 | 0.696 |
| 13 | via | V4 | VDD_CORE | 210.0, 513.3 | | 2 | 3.0000 | 0.522 |
| 14 | via | V5 | VDD_CORE | 210.0, 513.3 | | 4 | 1.0000 | 0.174 |
| 15 | via | V6 | VDD_CORE | 210.0, 513.3 | | 4 | 1.0000 | 0.174 |
| 16 | via | V7 | VDD_CORE | 210.0, 513.3 | | 4 | 1.0000 | 0.174 |
| 17 | wire | M8 | VDD_CORE | 210.0, 513.3 | 210.0, 500.0 | | 0.3325 | 0.126 |
| 18 | via | V8 | VDD_CORE | 210.0, 500.0 | | 8 | 0.1875 | 0.119 |
| 19 | via | V9 | VDD_CORE | 210.0, 500.0 | | 8 | 0.1875 | 0.119 |
| 20 | via | V10 | VDD_CORE | 210.0, 500.0 | | 8 | 0.1875 | 0.119 |
| 21 | wire | M11 | VDD_CORE | 210.0, 500.0 | 200.0, 500.0 | | 0.0625 | 0.059 |
| 22 | via | V11 | VDD_CORE | 200.0, 500.0 | | 16 | 0.0625 | 0.059 |
| 23 | wire | M12 | VDD_CORE | 200.0, 500.0 | 200.0, 355.0 | | 0.4531 | 1.147 |
| 24 | via | V12 | VDD_CORE | 200.0, 355.0 | | 32 | 0.0156 | 0.059 |
| 25 | via | V13 | VDD_CORE | 200.0, 355.0 | | 32 | 0.0156 | 0.059 |
| 26 | via | V14 | VDD_CORE | 200.0, 355.0 | | 32 | 0.0156 | 0.059 |
| 27 | wire | M15 | VDD_CORE | 200.0, 355.0 | 125.0, 355.0 | | 0.0375 | 0.474 |
| 28 | via | RV | VDD_CORE | 125.0, 360.0 | | 64 | 0.0016 | 0.030 |
| | | | | | | **Total** | **64.1857** | **10.650** (1.420 %) |

Wire widths are the shape widths of [11.2.5](#g-grid); the switch element's drop is its static Vds.
Resistances above are rounded for the table; the bundle stores the exact products.

**Ground pin (`VSS`), source `vsrc_VSS_9`:**

| # | Type | Layer | From (µm) | To (µm) | Cuts | R (Ω) | Drop (mV) |
|---:|---|---|---|---|---:|---:|---:|
| 1 | wire | M1 | 214.6, 517.2 | 217.5, 517.2 | | 4.8333 | 0.490 |
| 2–4 | via | V1, V2, V3 | 217.5, 517.2 | | 2 | 4.0000 each | 0.406 each |
| 5 | wire | M4 | 217.5, 517.2 | 217.5, 515.0 | | 0.4400 | 0.067 |
| 6 | via | V4 | 217.5, 515.0 | | 2 | 3.0000 | 0.456 |
| 7 | wire | M5 | 217.5, 515.0 | 230.0, 515.0 | | 1.2500 | 0.338 |
| 8–10 | via | V5, V6, V7 | 230.0, 515.0 | | 4 | 1.0000 each | 0.338 each |
| 11 | wire | M8 | 230.0, 515.0 | 230.0, 540.0 | | 0.6250 | 0.317 |
| 12–14 | via | V8, V9, V10 | 230.0, 540.0 | | 8 | 0.1875 each | 0.158 each |
| 15 | wire | M11 | 230.0, 540.0 | 120.0, 540.0 | | 0.6875 | 0.930 |
| 16 | via | V11 | 120.0, 540.0 | | 16 | 0.0625 | 0.085 |
| 17 | wire | M12 | 120.0, 540.0 | 120.0, 645.0 | | 0.3281 | 0.998 |
| 18–20 | via | V12, V13, V14 | 120.0, 645.0 | | 32 | 0.0156 each | 0.074 each |
| 21 | wire | M15 | 120.0, 645.0 | 125.0, 645.0 | | 0.0025 | 0.034 |
| 22 | via | RV | 125.0, 640.0 | | 64 | 0.0016 | 0.032 |
| | | | | | **Total** | **26.8399** | **6.675** (0.890 %) |

All elements are on `VSS`.

<a id="g-switch-data"></a>
### 11.3.8 Switch data and feeders

| Switch | WIN Vds (%) | WIN Vin drop (%) | WIN current (mA) |
|---|---:|---:|---:|
| `u_psw_c03_2` | 2.3067 (17.3 mV) | 1.95 | 3.02 |
| `u_psw_c03_3` | 2.2400 (16.8 mV) | 1.96 | 2.93 |
| `u_psw_c02_10` | 1.86 | 2.11 | 1.38 |
| `u_psw_c02_11` | 1.79 | 2.05 | 1.40 |
| `u_psw_c03_10` | 1.89 | 2.10 | 1.36 |
| `u_psw_c03_11` | 1.82 | 2.06 | 1.41 |

- The other 1,242 switches: exactly 778 with Vds in [0.90, 1.83] and 464 in [1.85, 2.20], assigned
  by rank of a raw score as in [11.3.4](#g-background); Vin drop in [1.50, 2.40]; currents in
  [1.00, 2.90] mA, scaled so the domain's WIN current is **1,450.0 mA** in total. So 780 switches are
  below 1.84 % and the mean of the four feeders (1.84 %) ranks P62.
- ELAPSE values are 0.45 × WIN. Every switch is `on`.
- **Feeders:** every `VDD_MATH_SW` arc gets the four switches around its tap (the two nearest columns
  × the two nearest rows), weighted by inverse distance and normalized; `u_clk_buf_14`'s four have
  weight 0.25 each.

<a id="g-other"></a>
### 11.3.9 Pads, power groups, waveforms and grid statistics

- **Pad currents:** each net's total current (its instances' total power ÷ nominal) shared over its
  pads in proportion to `1 + 0.2z`, normalized.
- **Power groups:** `clock`, `sequential`, `logic`, `memory`, `switch`, `filler`, summed from instance
  power by class (the first matching class in that order).
- **Waveforms:** for each group and for `total`, 2,001 samples over 0–2 ns: the group's mean current
  × `(1 + 0.3·sin(2π·1.8 GHz·t))`, plus, for `clock` and `logic`, a Gaussian pulse of 2.5× the mean
  centred at 1.100 ns with σ = 20 ps (inside `WIN`).
- **Grid statistics:** per net and layer, counted from the grid graph: nodes, resistors, current
  sources (pin taps), pads; `worst_drop_v` is the largest drop from the source to any element of a
  trace on that net and layer.

<a id="g-pinning"></a>
### 11.3.10 Pinning a percentile

To put a planted value `v` at percentile rank `Pq` within a group, multiply the group's other
(background) values by one factor `k` and find `k` by bisection until `v`'s rank
([3.7](03-data-model-and-signoff-rules.md#worst)) is in [q + 0.3, q + 0.7]. Keep every bound the
recipe sets (clamp after scaling); a pin that can't be met is a generator error.

---

<a id="idle"></a>
## 11.4 The golden run `idle`

`created` `2026-11-28T16:40:00Z`. Same design, arcs and masters. `VDD_MATH_SW` has `state: off`. The
catalog is one result, `dyn` (signoff), with the same windows. Every arc not on `VDD_MATH_SW` gets
0.35 × its `dynamic_vec` values in every window and metric; `VDD_MATH_SW` arcs have no rows. Every
switch is `off` with zero Vds and current. No traces, feeders or other results.

<a id="fixtures"></a>
### 11.4.1 Conformance fixtures

`gav-synth golden` also writes four variants of `idle`, each a run directory of its own with the
same design files and rules. Each changes a few rows, so the evidence rules of
[3.8](03-data-model-and-signoff-rules.md#verdict) are tested item by item.

| Run | Change from `idle` | Expected |
|---|---|---|
| `idle_gap` | the `dyn` rows of the array arcs (`VDDA`) of `u_core_top/u_sram_0` … `u_sram_11` are left out | `⚠ INCOMPLETE · 12 no data`; exactly those 12 arcs listed, NA `no data`; nothing else changes |
| `idle_unlisted` | instance `u_dft/U3` is left out of the run (its instance, arc and result rows) but stays in the DEF | `⚠ INCOMPLETE · 1 instance not in the run`, naming it; one inventory error in the message log |
| `idle_open` | the `dyn` rows of the arcs of `u_dft/U0`, `u_dft/U1` and `u_dft/U2` have null values with `na_reason = unconnected` | `▲ FAIL · 3 disconnected`; exactly those 3 arcs listed |
| `idle_dup` | the `dyn` row of `u_dft/U0`'s arc appears twice | the load stops, naming `results/dyn.parquet` and that arc; a session already open is unchanged |

---

<a id="anchors"></a>
## 11.5 Anchors

`gav-synth check` verifies every anchor on the generated golden dataset. The implementation's tests
load the same dataset with the rules of [10.6](10-run-bundle-and-file-formats.md#rules-file) and
assert the same figures through the viewer's own code. Percentages are WIN·EFF unless stated; a
figure shown with fewer decimals must match after rounding.

| # | Figure | Value |
|---|---|---|
| A1 | instances · arcs · masters | 3,867,571 · 3,886,979 · 38 |
| A2 | instances under `u_core_top/u_math_cluster_*` · retention flops · switches · SRAMs · fillers | 1,519,236 · 18,204 · 1,248 · 1,204 · 6,569 |
| A3 | pads `VDD_CORE` / `VDD_SRAM` / `VSS` | 28 / 4 / 32 |
| A4 | verdict | FAIL; WIN·EFF 655 failing; WIN·GND 0; switch Vds 0 |
| A5 | failing by rule · by supply | `clk_tree` 612, `default` 43 · `VDD_MATH_SW` 590, `VDD_CORE` 65, `VDD_SRAM` 0 |
| A6 | governed arcs | `clk_tree` 42,180 · `sram_array` 1,204 · `sram_periphery` 1,204 · `vss_core` 3,885,775 · `vss_sram` 1,204 · `default` 3,842,391 |
| A7 | worst per supply | `VDD_CORE` 1.24× · `VDD_MATH_SW` 1.40× · `VDD_SRAM` 0.90× |
| A8 | worst instance | `u_clk_buf_14`: 9.12 %, 1.40×, +2.62 %, 68.4 mV; WIN PWR 5.84 %, GND 3.28 % (0.82× `vss_core`); ELAPSE 4.10 / 2.65 / 1.45 % |
| A9 | second worst · peak | `u_clk_buf_9` 8.73 %, 1.34×, +2.23 % · `reg_7` 9.47 % (71.0 mV), 1.18× |
| A10 | `u_sram_17` | the four rows of [3.6](03-data-model-and-signoff-rules.md#views); array arc chosen in both views |
| A11 | design statistics | P50 1.90 % · P99 4.10 % · PEAK 9.47 % · AT RISK 2,318 · Σ over-limit 182.60 %·inst · mean 0.28 % |
| A12 | FILTER `rule = clk_tree` · then `WIN·EFF ≥ 2.0 %` | 42,180 · 1,842 instances, 612 failing |
| A13 | SELECT box (120, 400)–(310, 620) µm inside that FILTER | 318 instances, 142 failing, 41 at risk; P50 6.12 % · P99 8.60 % · PEAK 9.12 %; 21 cell masters |
| A14 | FILTER `NOT cell ~ ^FILL` alone | 3,861,002 |
| A15 | hotspots (default settings, [7.2](07-navigator-inspector-and-tables.md#hotspots)) | 9, in this order: H1 412 regional MATH +2.62 % · H2 158 cluster MATH +1.61 % · H3 1 isolated CORE +1.56 % · H4 12 cluster MATH +1.43 % · H5 41 regional CORE +1.47 % · H6 8 cluster MATH +1.10 % · H7 15 cluster CORE +0.78 % · H8 7 cluster CORE +0.52 % · H9 1 isolated CORE +0.20 % |
| A16 | switches | worst Vds `u_psw_c03_2` 2.31 % (17.3 mV), 3.02 mA; second `u_psw_c03_3` 2.24 %; max/mean current 2.6×; never-on 0 |
| A17 | where the drop goes, `u_clk_buf_14` | `VDD_CORE` grid 2.08 % · switches 1.84 % (13.8 mV, P62 in the domain, 4 feeding) · `VDD_MATH_SW` grid 1.92 % · VSS 3.28 % |
| A18 | `u_clk_buf_14`, other results | static EFF 2.31 % (P96), PWR 1.42 %, GND 0.89 % · Reff EFF 76.68 Ω (P97), PWR 54.27 Ω, GND 22.41 Ω · LRP PWR 64.19 Ω → `vsrc_VDD_5`, 169 µm · LRP GND 26.84 Ω → `vsrc_VSS_9` · power 0.418 mW, switching 0.221 mW (P99 in net, P91 in master), local power 3.1× |
| A19 | `u_clk_buf_14` power-pin trace | the 28 elements of [11.3.7](#g-lrp); cumulative 64.19 Ω and 1.420 % (10.650 mV) at element 28; 0.771 % (5.785 mV) after the switch |
| A20 | run `idle` | `✓ PASS · VDD_MATH_SW off (1,519,236 pins not evaluated)`; 18,204 backup arcs evaluated |
| A21 | golden load | no errors and no warnings in the message log; one Info message: 64 shapes on `PASV` skipped |
| A22 | browsable stack | 31 layers, `RDL` … `M1` top first; `POLY`, `CO` and `PASV` left out |
| A23 | `idle_gap` | `⚠ INCOMPLETE · 12 no data`; the 12 `VDDA` arcs of `u_sram_0` … `u_sram_11` |
| A24 | `idle_unlisted` | `⚠ INCOMPLETE · 1 instance not in the run`: `u_dft/U3` |
| A25 | `idle_open` | `▲ FAIL · 3 disconnected`: the arcs of `u_dft/U0`, `U1`, `U2` |
| A26 | `idle_dup` | load stopped at `results/dyn.parquet`, the arc of `u_dft/U0`; an open session unchanged |

---

<a id="layout"></a>
## 11.6 Layout-based datasets

`gav-synth layout` lays synthetic results over a real placed-and-routed design that the user
supplies. Nothing about that design is committed to the repository. It has one run, `dynamic`, and
no anchors.

- **Supplies:** `--supply NET=VOLTS` for each power net and `--ground NET`. No switched nets.
- **Arcs:** every component whose LEF macro has power and ground pins gets one arc per power pin.
  Pins map to nets through `--pin-net PIN=NET`, or else through the DEF's `SPECIALNETS` connection
  lists (`( * VDD )`). Components without power pins are skipped and counted in the report.
- **Masters:** class `clock` for masters matching `--clock-cells`, `filler` for macros of LEF class
  `CORE SPACER`, `macro` for class `BLOCK`, `logic` otherwise.
- **Pads:** points every `--source-pitch` µm (default 200) along each special PG pin of the DEF on
  the topmost layer it uses, named `vsrc_<net>_<n>`. With no PG pins, the crossings of the top two
  layers' same-net shapes, thinned to the same pitch.
- **Grid graph** from the DEF's special wiring and vias as in [11.3.7](#g-lrp), with the tech LEF's
  sheet and cut resistances (a missing value defaults to 0.1 Ω/□ or 2 Ω per cut, with a warning).
  Shapes that don't connect to any pad are reported, and their pins get `na_reason = unconnected`.
- **Values:**
  - power: `total = 0.5 µW × area in µm² × act × e^(0.3z)`, with `act` a smooth field in [0.5, 2.0],
    ×10 for clock cells; split as in [11.3.6](#g-power);
  - LRP and Reff as in [11.3.7](#g-lrp), with `k = 1`;
  - static drop of a pin: `LRP × (current of the instances within 20 µm)`, scaled so that the
    design's P99 static `EFF` is 2.0 %; `EFF = PWR + GND`;
  - dynamic: WIN = static × `(2 + 3·b)` per metric, with `b` a smooth burst field in [0, 1], and
    `EFF = max(PWR, GND) + 0.8·min(PWR, GND)`; then scaled so that the largest WIN·EFF is 10.4 % (1.3×
    the default limit); ELAPSE = 0.45 × WIN;
  - power density on `--tile` µm tiles (default 20).
- **Traces** for both pins of the `--traces` worst instances (default 500), as in
  [11.3.7](#g-lrp).
- **Rules:** `clk_tree` 6.5 % (only with `--clock-cells`), a ground rule at 4.0 % on every power net,
  and `default` 8.0 %, all on WIN.
- The dataset's README records the inputs' paths and content hashes, not their contents.

---

<a id="scale"></a>
## 11.7 Scale datasets

`gav-synth scale --instances N` runs the golden recipe on a larger die, for the performance budgets
of [9.17](09-roadmap-and-future.md#validation) (50 M instances and up):

- the die side, every region and every lattice origin scale by `√(N ÷ 3,867,571)`; populations scale
  by `N ÷ 3,867,571`, rounded; cell sizes, row height and grid pitches don't change;
- the pad array grows to keep the 250 µm pitch, and the switch array to keep its pitch;
- planted hotspots repeat once per original die area, with their names suffixed `_<copy>`.

Anchors don't apply; the self-checks do.

---

<a id="self-checks"></a>
## 11.8 Self-checks for every dataset

`gav-synth check` runs these on any dataset, and the generator runs them before it finishes:

1. The design files read back through the viewer's reader without errors.
2. Placement is legal ([11.2.4](#g-placement)); every instance's power and ground pins have arcs.
3. No two shapes of different nets overlap on one layer; every via joins shapes (or pins) of its own
   net on both of its layers.
4. Every power pin reaches a pad of its net (through a switch for switched nets), unless it is
   reported as unconnected.
5. The bundle passes every load check of [3.1](03-data-model-and-signoff-rules.md#session) without
   errors. The conformance fixtures ([11.4.1](#fixtures)) break this on purpose; their anchors say
   what they must do instead.
6. Every trace: elements chain end to end; each `wire` lies on a DEF shape of its layer and net and
   each `via` on a via of its cut layer; resistances sum to the `lrp` value; drops sum to the basis
   result's value within 0.1%; nets change only at a switch, from the switched net to its parent.
7. `Reff ≤ LRP` for every pin with both.
8. For golden datasets, every anchor of [11.5](#anchors).
