# 2. Workspace, Top Chrome and Dialogs

The window is organised around the map. Everything that changes constantly is on screen;
everything configured once per session or per project lives in a popover or a dialog.

---

<a id="window"></a>
## 2.1 The window

Default size **1600 × 980 px**; usable down to **1280 × 800 px**; HiDPI-aware up to 4K.

```
+---------------------------------------------------------------------------------------------------------------+
| File  Edit  Select  View  Analysis  Map  Help                                                                 | 24
+---------------------------------------------------------------------------------------------------------------+
| [core_tile_top · dynamic_vec ▾] [Files 3] | [Dynamic IR · WIN · EFF ▾] | [Rules 6+1 ▾] [▲ FAIL 655] [⌕][↶][↷] | 40
+---------------------------------------------------------------------------------------------------------------+
| FILTER rule=clk_tree › WIN·EFF≥2.0%  1,842 of 3,867,571  ✕ ║ SELECT  Box A  318  [Keep] [Exclude]  ✕          | 34
+---------------------------------------------------------------------------------------------------------------+
| IN SELECTION 318 | FAILING 142 (612 in filter) | WORST 1.40× +2.62 % | AT RISK 41 | PEAK 9.12 % | NA 0        | 40
+------------------------+-------------------------------------------------------+------------------------------+
| TRIAGE | VIEWS       ◂ | MAP [Signoff|Ramp|Bands] [Fit] [Nets ▾] [Layers]  ⚙  ⤢| INSPECTOR          ‹ › ⤢ ◂   |
| VERDICT ▲ FAIL 655     |                                          +---------+  | PINNED · Worst #1 · H1     ✕ |
|          EFF PWR GND   |                                          | minimap |  | …/u_clk_spine/u_clk_buf_14   |
|  WIN     655  —   0    |                                          +---------+  | ▲ FAIL 9.12 % +2.62  1.40×   |
|  ELAPSE    —  —   —    |               map canvas                              | WHY (percentile in net)      |
| RULES  project · 6+1   |               926 × 747 px                            |  Reff 76.68 Ω  P97 ██████    |
|  clk_tree  6.5 %  612  |                                                       |  Switching 0.221 mW  P99 ██  |
|  default   8.0 %   43  | +--------+                                            | WHERE THE DROP GOES …        |
| HOTSPOTS 9     [ / ]   | | legend |                                ├─100 µm─┤  +------------------------------+
| ›H1 412 regional ▇▇▇   | +--------+                                            | DISTRIBUTION x[%|×limit] ⚙ ⤢ |
|  H2 158 cluster  ▇▇    |                                                       |  ▁▂▅█▇▅▃▂▁    ┊       ▁      |
|  H3   1 isolated ▇     |                                                       |  [ pass ====== ┊ == fail ]   |
+------------------------+-------------------------------------------------------+------------------------------+
| Instances 1,842 | Hotspots 9 | Cells 21 | Rules 7 | Supplies 4 | Switches 1,248 | Regions 1 | Pads 64 | » [⌃] | 30
+---------------------------------------------------------------------------------------------------------------+
| ▲ 9.12 % (68.4 mV) 1.40× | CLKBUF_X16_ULVT · VDD_MATH_SW arc | M1 followpin | 214.600, 517.800 µm | ⚠ 2       | 24
+---------------------------------------------------------------------------------------------------------------+
        280 px                          ~926 px at 1600 wide                               380 px
```

| Region | Size | Content |
|---|---|---|
| Menu bar | 24 px | [2.5](#menus) |
| Header | 40 px | run, files, result and quantity, rules, design verdict, command palette, undo/redo, help ([2.2](#header)) |
| Scope bar | 34 px | FILTER and SELECT ([4.2](04-filtering-selection-and-kpis.md#scope-bar)) |
| KPI strip | 40 px | scope-labelled figures ([4.6](04-filtering-selection-and-kpis.md#kpi-strip)) |
| Navigator | 280 px, or a 40 px rail | the triage loop ([7.1](07-navigator-inspector-and-tables.md#navigator)) |
| Map | the rest | canvas with legend, minimap and scale bar drawn over it ([5.1](05-map-power-grid-and-layers.md#anatomy)) |
| Layers sidebar | 148 px when open; closed by default | the layer stack and the bracket, docked at the map's right edge ([5.7](05-map-power-grid-and-layers.md#layers)) |
| Right column | 380 px (340 below 1440 px wide), or a 40 px rail | Inspector on top (flexible height), Distribution below (260 px, collapsible) |
| Tables | 30 px strip; opens to its last height (220 px by default) | [7.4](07-navigator-inspector-and-tables.md#tables) |
| Status bar | 24 px | [2.4](#status-bar) |

The fixed chrome totals **138 px**.

### Where the pixels go

Measured map-canvas sizes (Tables collapsed, Layers sidebar closed):

| Window | Both side columns open | Navigator collapsed to its rail | Both side columns collapsed |
|---|---:|---:|---:|
| 1280 × 800 | 646 × 567 (36%) | ≈ 886 × 567 | ≈ 1,186 × 567 |
| 1600 × 980 | **926 × 747 (44%)** | ≈ 1,166 × 747 | ≈ 1,506 × 747 |
| 1920 × 1080 | 1,246 × 785 (50%) | ≈ 1,486 × 785 | ≈ 1,826 × 785 |

Below 1440 px wide the Navigator starts as a rail ([responsive rules](#window)), so the default
canvas at 1280 × 800 is ≈ 886 × 567. The rail columns are computed with the same formula as the
measured ones.

The layer stack is the one control the map lends width to. An overlay strip on the canvas edge
would cost no width, but it covers data, competes with map clicks and duplicates the stack list,
so the stack lives in a docked **Layers sidebar** instead: narrow (148 px, the stack and the
bracket only; the display options are in the map's `⚙` popover), closed by default, and
remembered, so whoever traces with it open keeps it open ([2.8](#modals)). Open, it takes 148 px
from the canvas: 778 × 747 at the default window, ≈ 738 × 567 at 1280 × 800.

### Collapse and maximize

- `◂` collapses the **Navigator** to a 40 px rail of icons (verdict, rules, hotspots, worst). The
  steppers `]` `[` `N` keep working.
- `◂` collapses the **right column** to a rail that still shows the pinned object's verdict badge.
  The **Distribution** collapses to its header on its own.
- `L`, or the map header's `Layers` button, opens and closes the **Layers sidebar**. Bracket steps
  (`PgUp` / `PgDn`) work either way ([5.8](05-map-power-grid-and-layers.md#bracket)).
- `Ctrl+1` … `Ctrl+4` maximize the Map, Distribution, Inspector or Tables, keeping the chrome and
  status bar; the same key, or `Ctrl+0`, restores. A maximized map keeps the Layers sidebar as it
  was.

### Responsive rules

As the window narrows, space is given up in this order:

1. The run chip shrinks to its minimum (middle-elided; full name in its tooltip).
2. The result selector elides the result's label to 10 characters.
3. The Navigator collapses to its rail (below 1440 px wide).
4. The right column narrows to 340 px; the Distribution collapses to its header (below 1280 px
   wide or 760 px tall).
5. Scope-bar chips collapse into `+N ▾`.
6. The command-palette field shrinks to an icon.
7. Status-bar fields drop out whole, lowest priority first.

### No layout jumps

Nothing appears, disappears or resizes because of the data: KPI slots are fixed, table tabs never
hide, header controls are disabled with a reason instead of removed, the histogram's ramp bar is
present in every mode, and hovering never swaps the Inspector's content.

---

<a id="header"></a>
## 2.2 The header (40 px)

```
[core_tile_top · dynamic_vec ▾] [Files 3] | [Dynamic IR · WIN · EFF ▾] | [Rules: project (6+1) ▾] [▲ FAIL 655] | [⌕ Search  Ctrl+K] [↶][↷] [?]
 run chip                        files       result selector              rules chip                verdict chip    command palette     icons
```

The header's minimum width is about 1,160 px (an estimate, to be measured with the bundled fonts),
so it fits at 1280.

- **Run chip:** design and run name, middle-elided. Its popover holds the run's details (bundle
  directory, producer, created, instance and arc counts, the result catalog) and the Supplies table
  ([3.2](03-data-model-and-signoff-rules.md#supplies)). It reserves the slot for a second run when
  multi-run loading arrives ([9.2](09-roadmap-and-future.md#multi-run)).
- **Files:** the number of loaded inputs; opens the Input Files dialog (`Ctrl+I`).
- **Result selector** (`Dynamic IR · WIN · EFF ▾`): which result is on the map and which of its
  quantities, in one control ([3.1.1](03-data-model-and-signoff-rules.md#results)). `Q` opens it;
  `Shift+Q` switches back to the previous result. Its popover:

```
RESULT                                                                 run dynamic_vec
  1 ● Dynamic IR       arc        WIN · ELAPSE × EFF · PWR · GND      signoff · 6+1 rules
  2   Static IR        arc        EFF · PWR · GND                     display
  3   Reff             arc        EFF · PWR · GND  (Ω)                display
  4   LRP resistance   arc        EFF · PWR · GND  (Ω) · 5,946 traces display
  5   Power            instance   total · internal · switching · leakage (mW)    display
  6   Power density    tile 50 µm total (W/mm²)                       display
  WINDOW [ WIN | ELAPSE ]     METRIC [ EFF | PWR | GND ]     FIELD [ total ▾ ]
  VERDICT  ▲ FAIL 655           EFF   PWR   GND
                         WIN    655    —     0
                         ELAPSE   —    —     —
```

  - Digits `1`…`9` pick a result while the popover is open; arrow keys and `Enter` work too.
  - `1` `2` (outside the popover) select the first and second window, and `E` `P` `G` the metric, of
    the result on the map. Controls that don't apply (windows of a static result, metrics of an
    instance result, any of them for a result still loading) are disabled with a reason, never
    removed.
  - Switching results keeps the camera, the pinned object, FILTER, SELECT and the net selection.
    Each result keeps its own colour state ([5.3](05-map-power-grid-and-layers.md#colour-modes)).
- **Rules chip:** the rule set's source and size (`Rules: project (6+1)`: six rules and one switch
  rule); opens the Rules dialog (`T`). In WHAT-IF it shows the `WHAT-IF · 2 changes` badge.
- **Verdict chip:** the design verdict ([3.8](03-data-model-and-signoff-rules.md#verdict)):
  `FAIL`, `INCOMPLETE`, `PASS` or `NO VERDICT`, always visible and never scoped, whichever result
  is on the map. Its popover breaks the verdict down by quantity and by supply, and lists what
  wasn't evaluated, what's unknown and what evidence is missing, each with a `[Select]`.
- **Command palette** (`Ctrl+K`): [8.3](08-interaction-and-state.md#palette).
- **Undo / Redo** as icons whose tooltips name the action (`Undo: Keep selection`); **Help** (`?`,
  `F1`) opens the keyboard and mouse reference.

The readout unit (`%` or `% (mV)`) is not in the header. It changes rarely and is display-only,
so it lives in the View menu, on `U`, and in Preferences.

---

## 2.3 The scope bar and the KPI strip

Both are part of the fixed chrome and are specified with the set model: the scope bar in
[4.2](04-filtering-selection-and-kpis.md#scope-bar), the KPI strip in
[4.6](04-filtering-selection-and-kpis.md#kpi-strip).

---

<a id="status-bar"></a>
## 2.4 The status bar (24 px)

One line of **fixed fields in priority order**. When space runs out, the lowest-priority field drops
out whole instead of the line being cut mid-word.

```
[▲ 9.12 % (68.4 mV)  1.40×] [ CLKBUF_X16_ULVT · VDD_MATH_SW arc ] [ M1 VDD_MATH_SW followpin 0.090 ] [ 214.600, 517.800 µm ] [ 1 px = 0.08 µm ] [ ⚠ 2 ]
 value and severity          master cell and arc                    grid shape or trace element          coordinates             scale              message log
                                                                    (dropped first)
```

- **Map and histogram hover readouts are docked here** by default, so nothing floats over the data
  being inspected. A floating callout is a preference.
- The readout shows the **master cell, never the instance path**
  ([5.9](05-map-power-grid-and-layers.md#hover)).
  Paths can run to hundreds of characters; they appear in the Inspector.
- **Chrome tooltips are ordinary floating tooltips** next to the control. Help text belongs where
  the eye is.
- **Messages:** confirmations (`Exported 1,842 rows`) show in their own slot for a few seconds;
  warnings and errors go to the **message log** (`⚠ 2`), which lists time, severity, text and an
  action. Errors stay until acknowledged.

---

<a id="menus"></a>
## 2.5 Menus

Menus list every command with its shortcut, which is how desktop users discover commands and
learn their keys.

| Menu | Contents |
|---|---|
| **File** | Open run… · Recent runs ▸ · Input files… (`Ctrl+I`) · Open session… (`Ctrl+O`) · Save session (`Ctrl+S`) · Save session as… (`Ctrl+Shift+S`) · Recent sessions ▸ · Export ▸ (current table, screenshot) · Preferences… (`Ctrl+,`) · Quit (`Ctrl+Q`) |
| **Edit** | Undo (`Ctrl+Z`) · Redo (`Ctrl+Shift+Z`) · History… · Copy · Copy view reference (`Ctrl+Shift+C`) · Find… (`Ctrl+F`) · Command palette… (`Ctrl+K`) |
| **Select** | Failing (`Ctrl+Shift+F`) · At risk · By query… (`/`) · Keep (`K`) · Exclude (`X`) · Clear selection (`Ctrl+D`) · Clear filters (`Ctrl+Backspace`) · Sets ▸ · Selection in context / only (`O`) |
| **View** | Fit (`F`) · Centre on pointer (`C`) · Zoom to pinned (`Z`) · Zoom to selection (`Shift+Z`) · Back / Forward (`Alt+←` / `Alt+→`) · Panels ▸ · Maximize ▸ (`Ctrl+1`…`4`, `Ctrl+0`) · Readout unit (`U`) · Minimap · Scale bar · Layers sidebar (`L`) |
| **Analysis** | Result ▸ (`Q`) · Previous result (`Shift+Q`) · Quantity ▸ (`1` `2` `E` `P` `G`) · Rules… (`T`) · Supplies… · Colour mode ▸ · Colours… · Hotspot settings… |
| **Map** | Nets… · Display… · Overlays ▸ (Worst markers `W`, Hotspots `H`, LRP trace `R`, …) · Zoom to trace (`Shift+R`) · Next / previous hotspot (`]` / `[`) · Next / previous worst (`N` / `Shift+N`) · Measure (`M`) · Peek (hold `A`; latch `Shift+A`) · Bracket up / down (`PgUp` / `PgDn`) · Power-grid colours ▸ (by net, by layer) |
| **Help** | Keyboard and mouse (`F1`, `?`) · Glossary · Diagnostics ▸ (performance profile, copy diagnostic info) · About (version, build, Qt version) |

---

<a id="input-files"></a>
## 2.6 The Input Files dialog (`Ctrl+I`)

Every way of loading data (command line, `File → Open run`, drag and drop, the empty-state panel)
goes through this dialog's staging and validation. It is one list, one row per slot, each row in
the state **Empty → Staged → Loaded**.

```
INPUT FILES                                                                                        ✕
Session  core_tile_top · run dynamic_vec · started 09:12                            fingerprint 3f9a…

 SLOT             STATE    SOURCE                                  PARSED                                 CHECK
 Run              Loaded   …/runs/dynamic_vec/  (run bundle)       3,867,571 inst · 3,886,979 arcs ·      ✓
                                                                   4 nets · 6 results · 5,946 traces
 DEF              Loaded   core_tile_top.def.gz  (from the run)    3,867,571 comps ·                      ✓
                                                                   1.32 M PG shapes and vias
 LEF / tech LEF   Loaded   tech.lef + 2 LEF  (from the run)        31 layers · 38 macros                  ✓

 RESULTS      ● Dynamic IR (signoff) ✓   Static IR ✓   Reff ✓   LRP resistance ✓   Power ✓   Power density ✓

 CONSISTENCY  ✓ one ground net (VSS)   ✓ every supply net has a nominal (3 from the run, 1 via the tree)
              ✓ instance names 100.0 % matched (run ↔ DEF)   ✓ every DEF component is in the run
              ✓ supply nets match the DEF (USE and VOLTAGE)   ✓ 5,946 traces consistent
              ⚠ DEF is 2 days newer than the run; its results may not reflect it

 [Reveal in file manager] [Copy paths]                  [Restart with run only…]   [Load staged]
```

- **The run, the DEF and the LEFs are required and load together.** The run names the design files
  it was analyzed with ([10.2](10-run-bundle-and-file-formats.md#manifest)); those paths are
  pre-filled and flagged if the files changed since.
- **The DEF always yields instances and power-grid shapes**, in one load. There is no separate
  power-grid load.
- **Atomic publication.** Opening a run builds the new session beside the current one, which stays
  on screen and usable. The new session replaces it only when every stop and refuse check of
  [3.1](03-data-model-and-signoff-rules.md#session) has passed; a load that stops, is refused or is
  cancelled leaves the current session exactly as it was.
- **PARSED** shows what each file contributed; **CHECK** shows the load checks
  ([3.1](03-data-model-and-signoff-rules.md#session)); **RESULTS** lists the catalog with each
  result's state (`loading`, ✓, or an error); **CONSISTENCY** lists cross-file results.
- **Locking:** a loaded file can't be replaced in the session, so no silent cross-file skew is
  possible.
- **Restart with run only…** keeps the parsed run in memory and resets the other slots, so picking
  the wrong DEF doesn't cost a full re-parse of a multi-million-instance run.
- **Progress:** loading shows named stages (read, parse, index, first render) with elapsed time and
  an estimate. The DEF's instances and its PG shapes belong to one stage: reading them in one pass
  or in two concurrent reads is the implementation's choice, and so is reusing parsed placement
  on a warm load. Display results may finish after the first frame ([10.4](10-run-bundle-and-file-formats.md#bundle-validation)).
  **Cancel** is always available, and the UI stays usable while design files load.

---

<a id="empty-state"></a>
## 2.7 The empty state

Launched with no arguments, the map area shows a centred **"Open an analysis run"** panel:
primary buttons, a list of **recent runs** (with their verdicts, when cached), and a drag-and-drop
target for run directories. Every other panel shows a one-line explanation of what will
appear there once a run is loaded.

---

<a id="modals"></a>
## 2.8 Popovers and configuration dialogs

Controls are placed by how often they change:

| How often | Examples | Where |
|---|---|---|
| Constantly | the map, hover readouts, layer visibility and the bracket | on the canvas: legend, minimap, scale bar; beside it, the Layers sidebar |
| Often | result, quantity and window, net selection, the pinned object, the triage list | result selector, Nets popover, Inspector, Navigator |
| Sometimes | overlays, heatmap opacity, grid colouring and geometry classes, colour mode and range, histogram settings, tables | the map's `⚙` (Display) popover, colour popover, histogram `⚙`, the tables strip |
| Rarely | everything in the dialogs below | dialogs and windows, out of the main window |

| Dialog or window | Holds |
|---|---|
| **Preferences** (`Ctrl+,`) | see below |
| **Rules** (`T`) | rule editing and audit ([4.5](04-filtering-selection-and-kpis.md#rules-editor)) |
| **Advanced colour** | palette editing, perceptual checks, transfer functions, bands table, colour specs ([6.5](06-distribution-and-color.md#advanced-colour)) |
| **Power-grid appearance** | net and layer colours, casing, layer presets |
| **Hotspot settings** | clustering radius, minimum members, class and cause thresholds ([7.2](07-navigator-inspector-and-tables.md#hotspots)) |
| **Input files** (`Ctrl+I`) | [2.6](#input-files) |
| **History** | the undo history ([8.5](08-interaction-and-state.md#undo)) |
| **About** | version, build hash, Qt version |

### Preferences

Every setting previews live. **OK** commits to `~/.config/grid-analysis-viewer/prefs.json`, **Cancel**
or `Esc` rolls everything back to the snapshot taken when the dialog opened, and **Restore
defaults** stays reversible until OK.

| Group | Setting | Options (default in bold) |
|---|---|---|
| Navigation | Wheel zoom | **Anchor under pointer** · Centre on pointer (animated) · View centre |
| | Zoom step per notch | 1.15× · **1.25×** · 1.5× · 2× |
| | Invert wheel zoom | **off** |
| | Pan gesture | **Middle-drag or Space + left-drag (left-drag draws boxes)** · Left-drag pans (Shift + left-drag draws boxes) |
| Hover | Hover readout | **Docked in the status bar** · Floating at the cursor |
| | Inspector hover strip | **off** |
| Readouts | Readout unit | **%** · % (mV) |
| | Number format | **fixed by unit** ([1.2](01-visual-system-and-tokens.md#type)) · scientific · engineering |
| Map and grid | Default grid colouring | **by net** · by layer |
| | Minimum cell-label size | 9–16 pt, **9 pt** (the floor of [1.2](01-visual-system-and-tokens.md#type)) |
| | Layers sidebar at start | **as last left** · open · closed |
| | Bracket exits (dimmed via layers just outside the bracket) | **on** |
| | LRP trace overlay when an instance is pinned | **on** |
| Appearance | UI scale | **follow the system** · 100–200 % |
| | Legend font size | 12–24 px, **12 px** (the 9 pt floor) |
| | Animations | **on** |
| | Remote-display mode ([8.9](08-interaction-and-state.md#remote)) | **suggested automatically** |
| Shortcuts | Shortcut editor | per command, with conflict detection; import and export |
| Startup | Restore last session · Rules file path (otherwise `GAV_RULES`) · Default panel states | |
