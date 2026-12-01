# 7. Navigator, Inspector and Tables

IR review is a loop: *does it pass → under which rules → where → why → next hotspot*. The
**Navigator** (left) holds the loop, the **Inspector** (right) explains whatever is pinned, and the
**Tables** (bottom, collapsed by default) hold the full lists. Navigator and Inspector each
collapse to a 40 px rail ([2.1](02-workspace-layout-and-top-chrome.md#window)).

---

<a id="navigator"></a>
## 7.1 The Navigator

```
TRIAGE | VIEWS                                                  280 px   ◂
VERDICT   ▲ FAIL 655 · dynamic_vec                    by [quantity | supply]
            EFF    PWR    GND
  WIN       655     —      0            click → view that quantity
  ELAPSE      —     —      —            — = no rule applies
RULES  project · first match · 6                               [Edit]
  clk_tree        EFF   6.5 %     612 / 42,180
  sram_array      EFF   4.0 %       0 / 1,204
  sram_periphery  EFF   5.0 %       0 / 1,204
  vss_core        GND   4.0 %       0 / 3.89 M
  vss_sram        GND   3.0 %       0 / 1,204
  default         EFF   8.0 %      43 / 3.84 M        failing / governs (arcs)
HOTSPOTS  9                                                     [ / ]
 › H1  412  +2.62 %  regional   VDD_MATH_SW   ▇▇▇▇▇
   H2  198  +1.61 %  cluster    VDD_MATH_SW   ▇▇▇
   H3    1  +1.31 %  isolated   VDD_CORE      ▇
   …
WORST IN H1                                                N / Shift+N
   #1  1.40×  +2.62  u_clk_buf_14
   #2  1.34×  +2.23  u_clk_buf_9
   …
```

- One column answers, top to bottom: does it pass, under which rules, where, and what is worst
  here.
- **Verdict** is the design verdict's matrix ([3.8](03-data-model-and-signoff-rules.md#verdict)).
  `by supply` switches it to one row per supply net. Clicking a cell switches the view.
- **Rules** lists the rule set with failing and governed counts and any warnings. A rule's name
  selects its governed arcs; `[Edit]` opens the Rules dialog
  ([4.5](04-filtering-selection-and-kpis.md#rules-editor)).
- **Hotspots** and **Worst** are described next. `]` / `[` step through hotspots (zooming to and
  pinning each); `N` / `Shift+N` step through instances within the current hotspot, or through all
  of A when no hotspot is current. Worst lists use the one ordering of
  [3.7](03-data-model-and-signoff-rules.md#worst).
- **Views** tab: saved Sets ([4.4](04-filtering-selection-and-kpis.md#sets)). Bookmarks will join
  them later ([9.3](09-roadmap-and-future.md#bookmarks)).

<a id="hotspots"></a>
## 7.2 Hotspots

- **Stable identity.** Hotspots are computed on the design-level failing set of the current view,
  not on the filtered set, so `H3` is still `H3` after a filter is added. Scoped counts appear as
  extra figures (`in filter`, `in selection`).
- **One supply net each.** A cluster never spans two supply nets: neighbours on different nets sit
  on different grids.
- **Classified**, per cluster:

  | Measure | Answers |
  |---|---|
  | failing count · extent (µm²) · failing density | size and compactness |
  | peakiness = worst value ÷ median value within 20 µm | ≫ 1: isolated spike; ≈ 1: regional bowl |
  | mean Reff percentile · power-density percentile | grid-limited or activity-limited |
  | switch Vds share · distance to the nearest switch (switched nets) | switch-limited |
  | label | `isolated`, `cluster`, `regional`; `secondary-pin spike` for always-on cells fed through secondary power pins |

- **Clustering parameters** (radius, minimum members) and classification thresholds have
  documented defaults and live in the Hotspot settings dialog
  ([2.8](02-workspace-layout-and-top-chrome.md#modals)).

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
| Hotspot | class, failing count, extent and density, peakiness, worst five members, dominant cells, mean Reff and power percentiles, nearest pads or switches, `[Select members]` |
| Pad | net, layer, location, current and share of its net, pins fed, their verdict, `[Select fed]` |
| Switch | switched net and parent, cell, Vds (% of nominal), current and share, state, pins fed, connections to both meshes, `[Select fed]` |
| Grid shape or via | net, layer, width and length, cut array; the full stack under the point |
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
  Grid resistance   Reff 142.8 Ω             P97  ███████████▏
  Switching power   0.221 mW                 P99  ████████████  (same cell: P91)
  Local power       within 10 µm: 3.1× median     ██████████
  Fed from          vsrc_VDD_12 · LRP 64.1 Ω · 412 µm away
WHERE THE DROP GOES                          WIN·EFF 9.12 % (68.4 mV)
  VDD_CORE grid     pads → switch inputs        2.08 %  ████████▍
  switches          4 feeding · P62 in domain   1.84 %  ███████▍
  VDD_MATH_SW grid  switch outputs → pin        1.92 %  ███████▋
  VSS               bounce                      3.28 %  █████████████▏
ALL QUANTITIES                                     click to view everywhere
            EFF          PWR          GND
  WIN    ▲ 9.12 %      5.84 %       3.28 %
  ELAPSE   4.10 %      2.65 %       1.45 %         rules apply to WIN·EFF, WIN·GND
RULES
  WIN·EFF   clk_tree   6.5 %   +2.62 %   1.40×   governs
            default    8.0 %   +1.12 %   1.14×   matched
  WIN·GND   vss_core   4.0 %   −0.72 %   0.82×   governs
PLACEMENT  (214.120, 517.400) – (215.120, 518.810) · 1.000 × 1.410 µm · clock, ulvt
POWER      0.418 mW (int 0.192 · sw 0.221 · leak 0.005) · 1,800 MHz · toggle 2.0
[Copy name]  [Copy row]
```

- **Order by diagnostic value:** identity → verdict → why → where the drop goes → quantities →
  rules → placement and power.
- **Every diagnostic has a reference:** a percentile within the instance's supply net (grids
  differ between nets), or within the same cell master for power, with a mini bar. "142.8 Ω" alone
  says nothing; "P97" says it's the grid. "Local power 3.1× median" separates the instance's own
  switching from its neighbourhood's.
- **Where the drop goes** appears for pins on switched nets. It splits PWR into the parent grid
  (pads to switch inputs), the switches, and the switched grid (switch outputs to the pin), with
  ground bounce beside them. Switch input and output voltages come from the switch report; the
  feeding switches are those on the pin's least-resistance paths, weighted by current; the last
  part is the remainder, so the parts always sum to the total. The split is exact for one feeding
  switch and labelled as an estimate otherwise. In the example the largest part is ground bounce
  and the switches are mid-range, so adding switches would be the wrong fix.
- **All quantities**: fail marks appear only where a rule applies. Clicking a cell switches the
  whole
  application to that quantity (hover says so: `View WIN·PWR everywhere`); it is undoable.
- **Rules** lists every rule matched, per quantity, with the governing rule first. Rules stricter
  than the governing one are marked.
- **Copy row** copies TSV with a header: every quantity in % and mV, the nominal, the rule and the
  placement.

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
- **Order:** Instances · Hotspots · Cells · Rules · Supplies · Switches · Regions · Pads · Grid ·
  Power.
- **Rows show F or Sel**, following *Selection in context / only* (`O`). Find locates rows; it never
  filters them ([4.5](04-filtering-selection-and-kpis.md#find)).
- **Column chooser** on every header (context menu). Column sets are saved per tab in preferences.
- **Truncation is disclosed:** `Top 500 of 2,345 by failing count · [Show all]`, for every capped
  list.
- Units are in column headers, numerals are right-aligned and tabular, and rows stay neutral: only
  the status icon and the failing figures carry the fail colour.

| Tab | Rows | Default columns | Click / double-click |
|---|---|---|---|
| **Instances** | one per instance (its chosen arc); *Show arcs* lists one per arc | `#` severity rank (stable under re-sorting) · status · Severity (×limit) · Value (%) · Over limit (%) · Rule · Supply · Cell · Instance. Optional: mV columns, nominal, x/y centre, hotspot, all six quantities, Reff, power, toggle, attributes, pin role | pin / pin and zoom |
| **Hotspots** | one per hotspot | ID · class · failing · extent · worst (×limit, %) · worst instance · dominant cell · supply · centre | pin / zoom to it |
| **Cells** | one per cell master (optionally per cell and supply) | Cell · instances · failing · fail % · worst (×limit, %) · mean (%) · Σ over-limit | replace the SELECT Cell facet |
| **Rules** | one per rule | the audit of [3.4](03-data-model-and-signoff-rules.md#rules) and its warnings. Toggling a rule here enters WHAT-IF. | select governed |
| **Supplies** | one per supply net | the Supplies table of [3.2](03-data-model-and-signoff-rules.md#supplies) | select the net's arcs |
| **Switches** | one per power switch | see below | select pins fed |
| **Regions** | one per SELECT box | box · operation (∪ / −) · size (µm) · instances · failing · worst · mean (%) · Σ over-limit | pin the region |
| **Pads** | one per pad | pad · net · layer · x · y · current (mA) · share of its net (%) · pins fed (LRP) | replace the Fed-by facet; pan to the pad |
| **Grid** | one per net and layer | nodes · resistors · current sources · pads · worst drop (% of the net's nominal; mV for the ground net, which has no single % base) | — |
| **Power** | power groups, with a current waveform | power groups (internal, switching, leakage, total, share) beside a current-over-time plot with the WIN band marked; the plot can pop out | — |

<a id="switches"></a>
### The Switches table

```
SWITCHES   VDD_MATH_SW ← VDD_CORE · 1,248 header · on                          sort Vds ▾
  switch         cell        Vds                  I (mA)   share    pins fed   state
  u_psw_c03_2    HDRSW_X4    2.31 %  (17.3 mV)     3.02    0.21 %      1,610   on
  u_psw_c03_3    HDRSW_X4    2.24 %  (16.8 mV)     2.93    0.20 %      1,588   on
  …
  never on 0 · current max/mean 2.6× · worst Vds 2.31 % (switch limit 2.5 %) ✓
```

- Switch limits use the rule model ([3.4](03-data-model-and-signoff-rules.md#rules)): Vds as a
  percentage of the switched net's nominal, and peak current and current imbalance per domain.
- The footer shows the per-domain figures; the Supplies table repeats them per switched net.

### Exports

- Choose the **scope** (filtered, selected) and the **columns** (visible, all).
- Every export writes a sidecar `*.meta.json` with the provenance of
  [8.7](08-interaction-and-state.md#provenance), and can add a `#` comment header.
- Exports always include % and mV columns and the nominal of each arc.
- Large exports show progress, can be cancelled, can be written as `.csv.gz`, and ask for
  confirmation above about 1 M rows with the estimated size.
