# 7. Navigator, Inspector and Tables

IR review is a loop: *does it pass → under which rules → where → why → next hotspot*. The
**Navigator** (left) holds the loop, the **Inspector** (right) explains whatever is pinned, and the
**Tables** (bottom, collapsed by default) hold the full lists. Navigator and Inspector each
collapse to a 40 px rail ([2.1](02-workspace-layout-and-top-chrome.md#window)).

The Navigator, hotspots and worst lists always describe the **signoff result**
([3.1.1](03-data-model-and-signoff-rules.md#results)), whichever result is on the map.

---

<a id="navigator"></a>
## 7.1 The Navigator

```
TRIAGE | VIEWS                                                  280 px   ◂
VERDICT   ▲ FAIL 655 · dynamic_vec                    by [quantity | supply]
            EFF    PWR    GND
  WIN       655     —      0            click → view that quantity
  ELAPSE      —     —      —            — = no rule applies
  SWITCH Vds  0 of 1,248
RULES  project · first match · 6 + 1 switch                    [Edit]
  clk_tree        EFF   6.5 %     612 / 42,180
  sram_array      EFF   4.0 %       0 / 1,204
  sram_periphery  EFF   5.0 %       0 / 1,204
  vss_core        GND   4.0 %       0 / 3.89 M
  vss_sram        GND   3.0 %       0 / 1,204
  default         EFF   8.0 %      43 / 3.84 M        failing / governs (arcs)
  switch_vds      Vds   2.5 %       0 / 1,248
HOTSPOTS  9                                                     [ / ]
 › H1  412  +2.62 %  regional   VDD_MATH_SW   ▇▇▇▇▇
   H2  158  +1.61 %  cluster    VDD_MATH_SW   ▇▇▇
   H3    1  +1.56 %  isolated   VDD_CORE      ▇
   …
WORST IN H1                                                N / Shift+N
   #1  1.40×  +2.62  u_clk_buf_14
   #2  1.34×  +2.23  u_clk_buf_9
   …
```

- One column answers, top to bottom: does it pass, under which rules, where, and what is worst
  here.
- **Verdict** is the design verdict's matrix ([3.8](03-data-model-and-signoff-rules.md#verdict)).
  `by supply` switches it to one row per supply net. Clicking a cell switches the view (and puts the
  signoff result on the map).
- **Rules** lists the rule set with failing and governed counts and any warnings. A rule's name
  selects its governed arcs; `[Edit]` opens the Rules dialog
  ([4.5](04-filtering-selection-and-kpis.md#rules-editor)).
- **Hotspots** and **Worst** are described next. `]` / `[` step through hotspots (zooming to and
  pinning each); `N` / `Shift+N` step through instances within the current hotspot, or through all
  of A when no hotspot is current. Worst lists use the one ordering of
  [3.7](03-data-model-and-signoff-rules.md#worst).
- Worst-list rows show the **last path element** of the instance name; the full path is in the
  tooltip and the Inspector.
- **Views** tab: saved Sets ([4.4](04-filtering-selection-and-kpis.md#sets)). Bookmarks will join
  them later ([9.9](09-roadmap-and-future.md#bookmarks)).

<a id="hotspots"></a>
## 7.2 Hotspots

A **hotspot** is a spatial cluster of failing instances on one supply net.

- **Input:** the design-level failing instances of the signoff quantity in the current view
  (`WIN·EFF` by default; when a display result is on the map, the last signoff quantity), on every
  net. FILTER, SELECT and the heat net selection don't change the input, so `H3` is still `H3` after
  a filter is added. Scoped counts appear as extra figures (`in filter`, `in selection`).
- **Clustering:** two failing instances are linked when they have the same supply net (the chosen
  arc's power net) and their centres are within the **radius** (default 20 µm). Each connected group
  with at least the **minimum members** (default 1) is a hotspot. A cluster never spans two supply
  nets: neighbours on different nets sit on different grids.
- **Order and names:** by the worst member's severity (highest first), then by failing count, then
  by the worst member's name. The order gives the names `H1`, `H2`, …. Hotspots are recomputed when
  the signoff quantity, the rules or the hotspot settings change, never on scope changes.
- **Measures**, per hotspot:

  | Measure | Definition | Answers |
  |---|---|---|
  | failing count · extent · failing density | members; bounding box of member centres (µm × µm and diagonal); count ÷ box area | size and compactness |
  | peakiness | worst value ÷ the median value of all instances on the same net within 20 µm of the worst member | ≫ 1: isolated spike; ≈ 1: regional bowl |
  | mean Reff percentile | members' Reff (view metric) percentile rank within the net, averaged; needs a `reff` result | grid-limited |
  | mean local-power percentile | members' local power (total power of instances centred within 10 µm) percentile rank within the net, averaged; needs a `power` result | activity-limited |
  | switch share · nearest switch | on switched nets: mean of the members' *switches* part ÷ `PWR` ([7.3](#inspector)); distance from the worst member to the nearest switch | switch-limited |

- **Class:** `isolated` when the failing count is at most 3; otherwise `regional` when the extent's
  diagonal is at least 100 µm; otherwise `cluster`. `secondary-pin spike` replaces the class when
  every member's chosen arc is on a secondary power pin.
- **Likely cause:** `switch-limited` when the switch share is at least 40%; otherwise
  `grid-limited` when the mean Reff percentile is at least 90 and the local-power percentile is
  below 90; `activity-limited` for the reverse; `grid and activity` when both are at least 90;
  otherwise none.
- Radius, minimum members, the class thresholds (3 members, 100 µm) and the cause thresholds (40%,
  P90) live in the Hotspot settings dialog ([2.8](02-workspace-layout-and-top-chrome.md#modals)),
  are saved in the session, and are stamped on exports.

---

<a id="inspector"></a>
## 7.3 The Inspector

The Inspector shows the **pinned** object. Hovering never changes it: hover information lives in
the status bar (and, as a preference, in a fixed one-line strip at the top of the Inspector). With
nothing pinned it shows a short hint and the recently pinned objects.

- **Pin** an object by clicking it on the map or in any list; `Esc` unpins; `Z` zooms to it.
- `‹ ›` in the header walk the navigation history shared with the map
  ([5.10](05-map-power-grid-and-layers.md#navigation)); `⤢` maximizes (`Ctrl+3`); `◂` collapses
  the column to a rail.

| Pinned object | Card |
|---|---|
| Instance | below |
| Hotspot | class, likely cause, failing count, extent and density, peakiness, worst five members, dominant cells, mean Reff and local-power percentiles, nearest pads or switches, `[Select members]` |
| Pad | net, layer, location, current and share of its net, pins fed (by LRP source), their verdict, `[Select fed]` |
| Switch | switched net and parent, cell, Vds (% of nominal), drop at its input, current and share, state, pins fed, connections to both meshes, `[Select fed]` |
| Grid shape or via | net, layer, width and length, cut array, sheet or via resistance; the full stack under the point |
| Rule | selector, applies-to, limit, matched / governs / overlaps / failing, warnings, `[Select governed]` |
| Region box | size, counts, worst, mean, Σ over-limit |

### The instance card

```
INSPECTOR                                                     ‹  ›  ⤢  ◂
PINNED INSTANCE · Worst #1 of 655 · in H1                            ✕
u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_14               [Copy]
CLKBUF_X16_ULVT · rule clk_tree · VDD_MATH_SW 0.750 V (switched ← VDD_CORE)
[▲ FAIL] 9.12 %   +2.62 % over 6.5 %   1.40×   68.4 mV
[Zoom Z] [Show in table] [Select cell] [Filter cell]   [⋯]
WHY                                          vs VDD_MATH_SW · ▕ P50 ┊ P99
  Grid resistance   Reff 76.68 Ω             P97  ███████████▏
  Switching power   0.221 mW                 P99  ████████████  (same cell: P91)
  Local power       within 10 µm: 3.1× median     ██████████
  Fed from          vsrc_VDD_5 · LRP 64.19 Ω · 169 µm away       [Trace]
WHERE THE DROP GOES                    WIN · PWR 5.84 % + GND 3.28 %
  VDD_CORE grid     pads → switch inputs        2.08 %  ████████▍
  switches          4 feeding · P62 in domain   1.84 %  ███████▍
  VDD_MATH_SW grid  switch outputs → pin        1.92 %  ███████▋
  VSS               bounce                      3.28 %  █████████████▏
ALL QUANTITIES · Dynamic IR (signoff)              click to view everywhere
            EFF          PWR          GND
  WIN    ▲ 9.12 %      5.84 %       3.28 %
  ELAPSE   4.10 %      2.65 %       1.45 %         rules apply to WIN·EFF, WIN·GND
OTHER RESULTS · EFF                                click to put on the map
  Static IR         2.31 %                        P96
  Reff              76.68 Ω                       P97
  LRP resistance    91.03 Ω                       P93
  Power             0.418 mW  total               P99
  Power density     2.41 W/mm²  tile              P98
RULES
  WIN·EFF   clk_tree   6.5 %   +2.62 %   1.40×   governs
            default    8.0 %   +1.12 %   1.14×   matched
  WIN·GND   vss_core   4.0 %   −0.72 %   0.82×   governs
PLACEMENT  (214.100, 517.200) – (215.100, 518.400) · 1.000 × 1.200 µm · clock · ulvt
POWER      0.418 mW (int 0.192 · sw 0.221 · leak 0.005) · 1,800 MHz · toggle 2.0
[Copy name]  [Copy row]
```

- **Order by diagnostic value:** identity → verdict → why → where the drop goes → signoff
  quantities → other results → rules → placement and power. Sections whose data the run lacks are
  disabled with a reason, never removed.
- **Every diagnostic has a reference:** a percentile rank ([3.7](03-data-model-and-signoff-rules.md#worst))
  within the instance's supply net (grids differ between nets), or within the same cell master for
  power, with a mini bar. "76.68 Ω" alone says nothing; "P97" says it's the grid. "Local power 3.1×
  median" compares the total power of the instances centred within 10 µm with the median of the same
  figure over the net, which separates the instance's own switching from its neighbourhood's.
- **Why** takes its figures from the first result of each kind: Reff in the view's metric, the
  `power` result's switching power, and the `lrp` result's source and resistance for the pin of the
  view's metric (power pin for `EFF` and `PWR`, ground pin for `GND`). The distance is straight-line,
  from the instance centre to the pad centre. `[Trace]` opens the Trace tab for that pin and turns the
  trace overlay on; it is disabled with a reason when the run has no trace for the pin.
- **Where the drop goes** appears for pins on switched nets. It splits `PWR` into the parent grid
  (pads to switch inputs), the switches, and the switched grid (switch outputs to the pin), with
  ground bounce beside them. The parent-grid and switch parts are the feeding switches' input drop
  and Vds, averaged with their feeder weights; the last part is the remainder, so the three parts
  always sum to `PWR`. The split is exact for one feeding switch and labelled as an estimate
  otherwise. For dynamic results the four rows can add up to more than `EFF`, because the worst drop
  and the worst bounce need not happen together. In the example the largest part is ground bounce
  and the switches are mid-range, so adding switches would be the wrong fix.
- **All quantities** covers the signoff result: fail marks appear only where a rule applies.
  Clicking a cell switches the whole application to that quantity (hover says so:
  `View WIN·PWR everywhere`); it is undoable.
- **Other results** lists every other result of the run: arc results in the view's metric where they
  have it (static IR `EFF`; Reff and LRP `EFF`, the loop through both pins), instance results in
  their default field (power: total), tile results at the tile containing the instance's centre.
  Each row has its percentile rank (tiles: among all tiles). Clicking a row puts that result on the
  map; the row of the result on the map is marked `on map`.
- **Rules** lists every rule matched, per quantity, with the governing rule first. Rules stricter
  than the governing one are marked.
- **Copy row** copies TSV with a header: every quantity of every result, % and mV for IR, the
  nominal, the rule and the placement.

<a id="arcs-card"></a>
### Instances with several arcs

When the pinned instance has more than one arc, an **Arcs** section lists them for the current
view and marks the one chosen ([3.6](03-data-model-and-signoff-rules.md#views)):

```
ARCS                                                     view WIN·EFF
  pin    net        nominal   value               limit    severity
  VDDP   VDD_CORE   0.750 V   3.80 % (28.5 mV)    5.0 %    0.76×
  VDDA   VDD_SRAM   0.850 V   3.59 % (30.5 mV)    4.0 %    0.90×   ← chosen
```

---

<a id="tables"></a>
## 7.4 Tables

The Tables panel sits at the bottom of the window, **collapsed to its 30 px tab strip by default**,
and opens on demand (`Ctrl+4` maximizes it).

- **Tabs never hide.** A tab with nothing to show is disabled with a reason
  (`Switches: this run has no switched nets`), so tabs never move under the hand. At narrow widths
  the strip overflows into a `»` menu.
- **Order:** Instances · Hotspots · Cells · Rules · Supplies · Switches · Regions · Pads · Trace ·
  Grid · Power.
- **Rows show F or Sel**, following *Selection in context / only* (`O`). Find locates rows; it never
  filters them ([4.5](04-filtering-selection-and-kpis.md#find)). The tab label shows the row count
  (`Cells 21`).
- **Column chooser** on every header (context menu). Column sets are saved per tab in preferences.
- **Truncation is disclosed:** `Top 500 of 2,345 by failing count · [Show all]`, for every capped
  list.
- Units are in column headers, numerals are right-aligned and tabular, and rows stay neutral: only
  the status icon and the failing figures carry the fail colour.

| Tab | Rows | Default columns | Click / double-click |
|---|---|---|---|
| **Instances** | one per instance (its chosen arc); *Show arcs* lists one per arc | `#` severity rank (stable under re-sorting) · status · Severity (×limit) · Value (%) · Over limit (%) · Rule · Supply · Cell · Instance, all from the signoff result; when a display result is on the map, a first column with its value. Optional: mV columns, nominal, x/y centre, hotspot, every quantity of every result, toggle, attributes, pin role | pin / pin and zoom |
| **Hotspots** | one per hotspot | ID · class · likely cause · failing · extent · worst (×limit, %) · worst instance · dominant cell · supply · centre | pin / zoom to it |
| **Cells** | one per cell master (optionally per cell and supply) | Cell · instances · failing · fail % · worst (×limit, %) · mean (%) · Σ over-limit | replace the SELECT Cell facet |
| **Rules** | one per rule and switch rule | the audit of [3.4](03-data-model-and-signoff-rules.md#rules) and its warnings. Toggling a rule here enters WHAT-IF. | select governed |
| **Supplies** | one per supply net | the Supplies table of [3.2](03-data-model-and-signoff-rules.md#supplies) | select the net's arcs |
| **Switches** | one per power switch | [7.5](#switches) | select pins fed |
| **Regions** | one per SELECT box | box · operation (∪ / −) · size (µm) · instances · failing · worst · mean (%) · Σ over-limit | pin the region |
| **Pads** | one per pad | pad · net · layer · x · y · current (mA) · share of its net (%) · pins fed (LRP) | replace the Fed-by facet; pan to the pad |
| **Trace** | one per element of the pinned instance's LRP trace | [7.6](#trace-tab) | highlight / zoom to the element |
| **Grid** | one per net and layer | nodes · resistors · current sources · pads · worst drop (% of the net's nominal; mV for the ground net, which has no single % base) | — |
| **Power** | power groups, with a current waveform | power groups (internal, switching, leakage, total, share) beside a current-over-time plot with each window's band marked; the plot can pop out | — |

---

<a id="switches"></a>
## 7.5 The Switches table

```
SWITCHES   VDD_MATH_SW ← VDD_CORE · 1,248 header · on · WIN                    sort Vds ▾
  switch         cell        Vds                  Vin drop   I (mA)   share    pins fed   state
  u_psw_c03_2    HDRSW_X4    2.31 %  (17.3 mV)    1.95 %      3.02    0.21 %      1,610   on
  u_psw_c03_3    HDRSW_X4    2.24 %  (16.8 mV)    1.96 %      2.93    0.20 %      1,588   on
  …
  never on 0 · current max/mean 2.6× · total 1,450.0 mA · worst Vds 2.31 % · limit 2.5 % · 0 over
```

- Values are in the signoff result's current window. Vds and Vin drop are percentages of the
  switched net's nominal.
- **Switch rules** ([3.4](03-data-model-and-signoff-rules.md#rules)) limit Vds. Currents, shares and
  the max/mean imbalance are shown, not limited.
- The footer shows the per-domain figures; the Supplies table repeats them per switched net.

---

<a id="trace-tab"></a>
## 7.6 The Trace tab

The Trace tab lists the **LRP trace** of one pin of the pinned instance, element by element
([3.10](03-data-model-and-signoff-rules.md#traces)), with a staircase plot beside the table. The map
draws the same trace ([5.11](05-map-power-grid-and-layers.md#trace-overlay)).

```
TRACE  u_clk_buf_14 · pin [VDD ▾] · VDD_MATH_SW → vsrc_VDD_5 · basis Static IR · 28 elements    [By layer] [⚙] [⤢]
  #  element              layer  net                    from (µm)          to (µm)           cuts    R (Ω)   drop (%)  drop (mV)  cum R (Ω)  cum drop (%)
  1  wire                 M1     VDD_MATH_SW            214.600, 517.800   212.500, 517.800          3.500     0.044      0.332      3.500      0.044
  2  via                  V1     VDD_MATH_SW            212.500, 517.800                       2     4.000     0.042      0.316      7.500      0.086
  3  via                  V2     VDD_MATH_SW            212.500, 517.800                       2     4.000     0.042      0.316     11.500      0.129
  …
  9  wire                 M1     VDD_MATH_SW            212.500, 513.000   210.000, 513.000          4.167     0.061      0.461     32.627      0.400
 10  switch u_psw_c02_11  —      VDD_MATH_SW→VDD_CORE   210.000, 513.300                            16.000     0.371      2.783     48.627      0.771
  …
 23  wire                 M12    VDD_CORE               200.000, 500.000   200.000, 355.000          0.453     0.153      1.147     64.100      1.329
  …
 28  via                  RV     VDD_CORE               125.000, 360.000                      64     0.002     0.004      0.030     64.186      1.420
 TOTAL 64.19 Ω · 1.420 % (10.650 mV) · switch 24.9 % · vias 60.3 % · wires 14.8 % of R
                                                    ┊  cum R (Ω)                                        [R | drop] [# | µm]
                                                    ┊   64 ┤                         ┌─────────── vsrc_VDD_5
                                                    ┊   48 ┤             ┌───────────┘
                                                    ┊   32 ┤     ┌───────┘ ← u_psw_c02_11
                                                    ┊   16 ┤ ┌───┘
                                                    ┊    0 ┼─┘
                                                    ┊      1    5    10   15   20   25  element
```

- **Header:** the pinned instance (last path element), a **pin selector** listing every traced pin of
  the instance with its net, the source pad, the trace's basis result and the element count. The
  pin follows the view's metric (power pin of the chosen arc for `EFF` and `PWR`, ground pin for
  `GND`) until the user picks one; the choice holds until the pin changes.
- **Columns:** `#` · element (with the switch name for switches) · layer · net · from · to · cuts ·
  R (Ω) · drop (%) · drop (mV) · cum R (Ω) · cum drop (%). Optional: width, length, current, cum drop
  (mV), share of R, and any extra columns the run carries. Rows are in path order from the pin and
  can't be re-sorted, except in *By layer*. Trace tables use **three decimals** for %, mV and Ω,
  because single elements are small ([1.2](01-visual-system-and-tokens.md#type)).
- **Footer:** total resistance, total drop, and the shares of the path resistance in the switch,
  vias and wires.
- **By layer** groups the rows into one per layer (and one for the switch), sorted by resistance,
  with element count, R, share of R and drop. It answers *which layer to fix*. In the example:

```
BY LAYER   layer    elements   R (Ω)    share   drop (%)
           switch       1      16.000   24.9 %   0.371
           V2           3      12.000   18.7 %   0.186
           V3           3      12.000   18.7 %   0.186
           V1           2       8.000   12.5 %   0.093
           M1           2       7.667   11.9 %   0.106
           V4           1       3.000    4.7 %   0.070
           …
```

- **Staircase plot**, right of the table: cumulative resistance (or drop, `[R | drop]`) against
  element number or path length (`[# | µm]`), on one y axis. Switch elements are marked with the
  switch icon, and the source pad is labelled. Hovering a step highlights its row and its element
  on the map; the plot can pop out.
- **Interaction:** hovering a row highlights its element on the map; clicking selects it (accent) and
  pans the map if the element is off screen; double-clicking zooms to it. The context menu offers
  *Move bracket to this layer* ([5.8](05-map-power-grid-and-layers.md#bracket)), *Copy row* and
  *Copy coordinates*. Selecting an element on the map selects its row.
- **Disabled states**, with their reasons: nothing pinned (`Pin an instance to see its LRP trace`);
  the run has no traces; the pinned instance has none (`No LRP trace for u_x/VDD in this run`).
- Exports work as for every table, with the trace's instance, pin, source and basis in the
  provenance.

---

<a id="exports"></a>
## 7.7 Exports

- Choose the **scope** (filtered, selected) and the **columns** (visible, all).
- Every export writes a sidecar `*.meta.json` with the provenance of
  [8.7](08-interaction-and-state.md#provenance), and can add a `#` comment header.
- IR exports always include % and mV columns and the nominal of each arc.
- Large exports show progress, can be cancelled, can be written as `.csv.gz`, and ask for
  confirmation above about 1 M rows with the estimated size.
