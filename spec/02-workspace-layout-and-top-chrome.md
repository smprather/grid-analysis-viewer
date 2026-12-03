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
| [core_tile_top · dynamic_vec ▾] [Files 3] | [IR · WIN · EFF ▾] | [Rules (6) ▾] [▲ FAIL 655] [⌕] [↶][↷][?]     | 40
+---------------------------------------------------------------------------------------------------------------+
| FILTER rule=clk_tree › WIN·EFF≥2.0%  1,842 of 3,867,571  ✕ ║ SELECT  Box A  318  [Keep] [Exclude]  ✕          | 34
+---------------------------------------------------------------------------------------------------------------+
| IN SELECTION 318 | FAILING 142 (612 in filter) | WORST 1.40× +2.62 % | AT RISK 41 | PEAK 9.1 % | NA 0         | 40
+------------------------+-------------------------------------------------------+------------------------------+
| TRIAGE | VIEWS       ◂ | MAP [Signoff|Ramp|Bands] [Fit] [Nets ▾] │ LAYERS   ⤢  | INSPECTOR          ‹ › ⤢ ◂   |
| VERDICT ▲ FAIL 655     |                                         │ [x] M4      | PINNED · Worst #1 · H1     ✕ |
|          EFF PWR GND   |                                         │ [ ] V3      | …/u_clk_spine/u_clk_buf_14   |
|  WIN     655  —   0    |                                         │ ┌◆ M3       | ▲ FAIL 9.12 % +2.62  1.40×   |
|  ELAPSE    —  —   —    |               map canvas                │ ●  V2       | WHY (percentile in net)      |
| RULES  project · 6     |              926 × 747 px               │ └◆ M2       |  Reff 142.8 Ω   P97 ███████  |
|  clk_tree  6.5 %  612  |                                         │ [ ] V1      |  Psw  0.221 mW  P99 ████████ |
|  default   8.0 %   43  | +--------+                   +---------+│ [x] M1      | WHERE THE DROP GOES …        |
| HOTSPOTS 9     [ / ]   | | legend |    ├─100 µm ─┤    | minimap |│             +------------------------------+
| ›H1 412 regional ▇▇▇   | +--------+                   +---------+│             | DISTRIBUTION x[%|×limit] ⚙ ⤢ |
|  H2 198 cluster  ▇▇    |                                         │             |  ▁▂▅█▇▅▃▂▁    ┊       ▁      |
|  H3   1 isolated ▇     |                                         │             |  [ pass ====== ┊ == fail ]   |
+------------------------+-------------------------------------------------------+------------------------------+
| Instances 1,842 | Hotspots 9 | Cells 412 | Rules 6 | Supplies 4 | Switches 1,248 | Pads 64 | …   [⌃]          | 30
+---------------------------------------------------------------------------------------------------------------+
| ▲ 9.12 % (68.4 mV) 1.40× | CLKBUF_X16_ULVT · VDD_MATH_SW arc | M7 VDD_CORE 0.48 µm | 214.620, 518.105 µm | ⚠ 2| 24
+---------------------------------------------------------------------------------------------------------------+
        280 px                          ~926 px at 1600 wide                               380 px
```

| Region | Size | Content |
|---|---|---|
| Menu bar | 24 px | [2.5](#menus) |
| Header | 40 px | run, files, quantity, rules, design verdict, command palette, undo/redo, help ([2.2](#header)) |
| Scope bar | 34 px | FILTER and SELECT ([4.2](04-filtering-selection-and-kpis.md#scope-bar)) |
| KPI strip | 40 px | scope-labelled figures ([4.6](04-filtering-selection-and-kpis.md#kpi-strip)) |
| Navigator | 280 px, or a 40 px rail | the triage loop ([7.1](07-navigator-inspector-and-tables.md#navigator)) |
| Map | the rest | canvas with legend, minimap and scale bar drawn over it; the Layers sidebar docks beside the map ([5.1](05-map-power-grid-and-layers.md#anatomy), [5.7](05-map-power-grid-and-layers.md#layers)) |
| Right column | 380 px (340 below 1440 px wide), or a 40 px rail | Inspector on top (flexible height), Distribution below (260 px, collapsible) |
| Tables | 30 px strip; opens to its last height (220 px by default) | [7.4](07-navigator-inspector-and-tables.md#tables) |
| Status bar | 24 px | [2.4](#status-bar) |

The fixed chrome totals **138 px**.

### Where the pixels go

Measured map-canvas sizes (Tables collapsed):

| Window | Default | Navigator collapsed to its rail | Both side columns collapsed |
|---|---:|---:|---:|
| 1280 × 800 | 646 × 567 (36%) | ≈ 886 × 567 | ≈ 1,186 × 567 |
| 1600 × 980 | **926 × 747 (44%)** | ≈ 1,166 × 747 | ≈ 1,506 × 747 |
| 1920 × 1080 | 1,246 × 785 (50%) | ≈ 1,486 × 785 | ≈ 1,826 × 785 |

The layer controls are the one surface the map lends width to: the Layers sidebar
([5.7](05-map-power-grid-and-layers.md#layers)) docks beside the map, about 230 px while open and
closed by default, so the measured map sizes above hold. The rail columns are computed with the
same formula as the measured ones.

### Collapse and maximize

- `◂` collapses the **Navigator** to a 40 px rail of icons (verdict, rules, hotspots, worst). The
  steppers `]` `[` `N` keep working.
- `◂` collapses the **right column** to a rail that still shows the pinned object's verdict badge.
  The **Distribution** collapses to its header on its own.
- `Ctrl+1` … `Ctrl+4` maximize the Map, Distribution, Inspector or Tables, keeping the chrome and
  status bar; the same key, or `Ctrl+0`, restores.

### Responsive rules

As the window narrows, space is given up in this order:

1. The run chip shrinks to its minimum (middle-elided; full name in its tooltip).
2. The Navigator collapses to its rail (below 1440 px wide).
3. The right column narrows to 340 px; the Distribution collapses to its header (below 1280 px
   wide or 760 px tall).
4. Scope-bar chips collapse into `+N ▾`.
5. The command-palette field shrinks to an icon.
6. Status-bar fields drop out whole, lowest priority first.

### No layout jumps

Nothing appears, disappears or resizes because of the data: KPI slots are fixed, table tabs never
hide, header controls are disabled with a reason instead of removed, the histogram's ramp bar is
present in every mode, and hovering never swaps the Inspector's content.

---

<a id="header"></a>
## 2.2 The header (40 px)

```
[core_tile_top · dynamic_vec ▾] [Files 3] | [IR · WIN · EFF ▾] | [Rules: project (6) ▾] [▲ FAIL 655] | [⌕ Search  Ctrl+K] [↶][↷] [?]
 run chip                        files       quantity selector    rules chip              verdict chip    command palette     icons
```

Measured minimum width about 1,060 px, so the header fits at 1280 with room left for the run name.

- **Run chip:** design and run name, middle-elided. Its popover holds the run's details (run
  directory, analysis type, instance count, date) and the Supplies table
  ([3.2](03-data-model-and-signoff-rules.md#supplies)). It reserves the slot for a second run when
  multi-run loading arrives ([9.1](09-roadmap-and-future.md#multi-run)).
- **Files:** the number of loaded inputs; opens the Input Files dialog (`Ctrl+I`).
- **Quantity selector** (`IR · WIN · EFF ▾`): analysis family, window and metric in one control. Its
  popover shows the verdict matrix and the family list (IR drop, Reff, LRP, current and power, power
  density). `1` `2` select the window and `E` `P` `G` the metric. Options that don't apply
  (windows in a static run, IR controls in a non-IR family) are disabled with a reason, never
  removed.
- **Rules chip:** the rule set's source and size (`Rules: project (6)`); opens the Rules dialog
  (`T`). In WHAT-IF it shows the `WHAT-IF · 2 changes` badge.
- **Verdict chip:** the design verdict ([3.8](03-data-model-and-signoff-rules.md#verdict)),
  always visible and never scoped — or, when the evidence is incomplete or the session is
  report-only, the **report check**, named as a check and never PASS-styled. Its popover breaks the
  result down by quantity and by supply, and lists what wasn't evaluated, what's unknown, and what
  is missing.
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
[▲ 9.12 % (68.4 mV)  1.40×] [ CLKBUF_X16_ULVT · VDD_MATH_SW arc ] [ M7 VDD_CORE stripe 0.48 µm · V67 2×4 ] [ 214.620, 518.105 µm ] [ 1 px = 0.08 µm ] [ ⚠ 2 ]
 value and severity          master cell and arc                    grid shape (dropped first)                coordinates             scale              message log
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
| **File** | Open run… · Recent runs ▸ · Input files… (`Ctrl+I`) · Open session… (`Ctrl+O`) · Save session (`Ctrl+S`) · Save session as… (`Ctrl+Shift+S`) · Recent sessions ▸ · Export ▸ (current table, screenshot, report) · Preferences… (`Ctrl+,`) · Quit (`Ctrl+Q`) |
| **Edit** | Undo (`Ctrl+Z`) · Redo (`Ctrl+Shift+Z`) · History… · Copy · Copy view reference (`Ctrl+Shift+C`) · Find… (`Ctrl+F`) · Command palette… (`Ctrl+K`) |
| **Select** | Failing (`Ctrl+Shift+F`) · At risk · By query… (`/`) · Keep (`K`) · Exclude (`X`) · Clear selection (`Ctrl+D`) · Clear filters (`Ctrl+Backspace`) · Sets ▸ · Selection in context / only (`O`) |
| **View** | Fit (`F`) · Zoom to pinned (`Z`) · Zoom to selection (`Shift+Z`) · Back / Forward (`Alt+←` / `Alt+→`) · Panels ▸ · Maximize ▸ (`Ctrl+1`…`4`, `Ctrl+0`) · Readout unit (`U`) · Minimap · Scale bar · Layers sidebar (`L`) |
| **Analysis** | Quantity ▸ (`1` `2` `E` `P` `G`) · Family ▸ · Rules… (`T`) · Supplies… · Colour mode ▸ · Colours… · Hotspot settings… |
| **Map** | Nets… · Overlays ▸ (Worst markers `W`, Hotspots `H`, …) · Next / previous hotspot (`]` / `[`) · Next / previous worst (`N` / `Shift+N`) · Measure (`M`) · Peek (hold `A`; latch `Shift+A`) · Bracket up / down (`PgUp` / `PgDn`) · Power-grid colours ▸ (by net, by layer) |
| **Help** | Keyboard and mouse (`F1`, `?`) · Glossary · Diagnostics ▸ (performance profile, copy diagnostic info) · About (version, build, Qt version) |

---

<a id="input-files"></a>
## 2.6 The Input Files dialog (`Ctrl+I`)

Every way of loading data (command line, `File → Open run`, drag and drop, the empty-state panel)
goes through this dialog's staging and validation. It is one list, one row per slot, each row in
the state **Empty → Staged → Loaded** (→ *Unloaded* for secondary collateral).

```
INPUT FILES                                                                                      ✕
Session  core_tile_top · run dynamic_vec · started 09:12                          fingerprint 3f9a…

 SLOT              STATE    FILE(S)                                   PARSED                     CHECK Analysis run      Loaded   …/ir_r12/  (dynamic)                      3,867,571 inst · 4 nets    ✓
 DEF               Loaded   core_tile_top.def.gz  (from run log)      3,867,571 comps            ✓
                                                                      19.16 M PG shapes and vias
 LEF / tech LEF    Loaded   tech.tlef + 12 LEF  (from run log)        39 layers                  ✓
 Liberty           Staged   3 files                        [Clear]    —                          —
 Timing windows    Empty    [Add files…]            enables: not yet specified Auxiliary data    Empty    [Browse…]               enables: not yet specified

 CONSISTENCY  ✓ one ground net (VSS)   ✓ every supply net has a nominal (3 from the log, 1 via the tree)
              ✓ instance names 100.0 % matched (run ↔ DEF)   ✓ PG nets match
              ⚠ DEF is 2 days newer than the run results; they may not reflect it

 [Reveal in file manager] [Copy paths]                [Restart with run only…]   [Load staged]
```

- **The run, the DEF and the LEFs are required and load together.** When the run's logs record the
  DEF and LEF files
  the analysis read, those paths are pre-filled and flagged if the files changed since.
- **Atomic publication.** A load replaces the current run only when it passes all the checks; a
  failed or cancelled load leaves the session exactly as it was.
- **The DEF always yields instances and power-grid shapes** in one atomic load. There is no
  separate power-grid load. A voltage report can also be opened alone, as a **report-only**
  session ([3.1](03-data-model-and-signoff-rules.md#report-only)).
- **PARSED** shows what each file contributed; **CHECK** shows the load checks
  ([3.1](03-data-model-and-signoff-rules.md#session)); **CONSISTENCY** lists cross-file results.
- **Locking:** a loaded file can't be replaced in the session, so no silent cross-file skew is
  possible. Liberty, timing windows and auxiliary data can be unloaded; the unload is recorded in
  the
  provenance (`Liberty unloaded 14:02`).
- **Restart with run only…** keeps the parsed run in memory and resets the other slots, so picking
  the wrong DEF doesn't cost a full re-parse of a multi-million-instance run.
- **Progress:** loading shows named stages (read, parse, index, first render) with elapsed time and
  an estimate. Reading the DEF's instances and its PG shapes in one pass or in two concurrent
  reads is an implementation option; both belong to one staged load. **Cancel** is always
  available, and the UI stays usable while collateral loads.

---

<a id="empty-state"></a>
## 2.7 The empty state

Launched with no arguments, the map area shows a centred **"Open an analysis run directory"** panel:
primary buttons, a list of **recent runs** (with their verdicts, when cached), and a drag-and-drop
target for directories and files. Every other panel shows a one-line explanation of what will
appear there once a run is loaded.

---

<a id="modals"></a>
## 2.8 Popovers and configuration dialogs

Controls are placed by how often they change:

| How often | Examples | Where |
|---|---|---|
| Constantly | the map, hover readouts, layer visibility and the bracket | on the canvas: legend, minimap, scale bar; the Layers sidebar while tracing |
| Often | quantity and window, net selection, the pinned object, the triage list | header selector, Nets popover, Inspector, Navigator |
| Sometimes | colour mode and range, histogram settings, tables | colour popover, histogram `⚙`, the tables strip |
| Rarely | everything in the dialogs below | dialogs and windows, out of the main window |

| Dialog or window | Holds |
|---|---|
| **Preferences** (`Ctrl+,`) | see below |
| **Rules** (`T`) | rule editing and audit ([4.5](04-filtering-selection-and-kpis.md#rules-editor)) |
| **Advanced colour** | palette editing, perceptual checks, transfer functions, bands table, colour specs ([6.5](06-distribution-and-color.md#advanced-colour)) |
| **Power-grid appearance** | net and layer colours, casing, layer presets |
| **Hotspot settings** | clustering radius, minimum members, classification thresholds |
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
| | Number format | **automatic by unit** · fixed · scientific · engineering |
| Map and grid | Default grid colouring | **by net** · by layer |
| | Minimum cell-label size | 6–16 pt, **8 pt** |
| | Bracket exits (dimmed via layers just outside the bracket) | **on** |
| Appearance | UI scale | **follow the system** · 100–200 % |
| | Legend font size | 12–24 px, **12 px** (the 9 pt floor) |
| | Animations | **on** |
| | Remote-display mode ([8.9](08-interaction-and-state.md#remote)) | **suggested automatically** |
| | Export theme | **dark** · light |
| Shortcuts | Shortcut editor | per command, with conflict detection; import and export |
| Startup | Restore last session · Project rules path · Default panel states | |
