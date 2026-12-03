# 8. Keyboard, Mouse, Undo, Sessions and Provenance

---

<a id="keyboard"></a>
## 8.1 Keyboard

### The focus guard

Single-key shortcuts make triage fast, provided they never fire while typing. A single-key shortcut
is suppressed when focus is in any editable field (line edits, text edits, spin boxes, editable
combo boxes), when a popup or modal is open, or when focus is in a **table or list**. Item views
have their keyboard type-ahead disabled, so letters never jump rows; `Ctrl+F` finds instead.
Popovers may define their own keys while open (the result selector's digits).

Text-editing chords belong to text fields: `Ctrl+Backspace` deletes a word, and on X11 `Ctrl+D`
deletes forward. *Clear filters* and *Clear selection* use those chords only when focus is outside
a text field.

### Keymap

| Keys | Where | Action |
|---|---|---|
| `Ctrl+I` | global | Input files |
| `Ctrl+O` · `Ctrl+S` · `Ctrl+Shift+S` | global | Open session · Save session · Save session as |
| `Ctrl+,` · `Ctrl+Q` | global | Preferences · Quit |
| `Ctrl+Z` · `Ctrl+Shift+Z` / `Ctrl+Y` | global | Undo · Redo |
| `Ctrl+F` · `Ctrl+K` | global | Find · Command palette |
| `Ctrl+Shift+F` | global | Toggle the Failing facet |
| `Ctrl+D` · `Ctrl+Backspace` | outside text fields | Clear selection · Clear filters |
| `Ctrl+1` … `Ctrl+4` · `Ctrl+0` | global | Maximize Map, Distribution, Inspector, Tables · Restore all |
| `Ctrl+Shift+C` | global | Copy view reference |
| `F1`, `?` | global / outside text | Keyboard and mouse reference |
| `Q` · `Shift+Q` | outside text | Result selector · Previous result |
| `1` `2` · `E` `P` `G` | outside text | First / second window · Metric EFF / PWR / GND, of the result on the map |
| `U` | outside text | Readout unit `%` / `% (mV)` |
| `T` | outside text | Rules dialog |
| `/` | outside text | Quick filter |
| `O` | outside text | Selection in context / only |
| `K` · `X` | outside text | Keep · Exclude |
| `]` · `[` | outside text | Next / previous hotspot |
| `N` · `Shift+N` | outside text | Next / previous worst instance (within the current hotspot) |
| `F`, `Home` | outside text | Fit |
| `C` | map | Centre the view on the point under the pointer |
| `Z` · `Shift+Z` | outside text | Zoom to pinned · Zoom to selection |
| `W` · `H` | outside text | Worst markers · Hotspots overlay |
| `R` · `Shift+R` | outside text | LRP trace overlay · Zoom to trace |
| `M` | outside text | Measure |
| `L` | outside text | Layers sidebar: open / close |
| hold `A` · `Shift+A` | outside text | Peek (hide the heatmap while held) · latch |
| `PgUp` · `PgDn` | map or Layers sidebar | Move the layer bracket up / down one metal, with the sidebar open or closed |
| arrows · `+` `=` / `-` | map | Pan by 10% of the view · Zoom about the view centre |
| `Delete` | map | Delete the active SELECT box |
| `Esc` | everywhere | the cascade below |

**`Esc` cascade**, first applicable step only: close a popover or the palette → cancel an
in-progress drag or measurement → release a box's edit handle → deselect a trace element → unpin →
restore a maximized panel. `Esc` never clears SELECT.

Every binding can be changed in the Preferences shortcut editor, which detects conflicts and
imports and exports key maps. That matters on keyboard layouts where `?`, `/`, `[` and `]` need
modifiers.

---

<a id="mouse"></a>
## 8.2 Mouse

No mouse gesture anywhere uses `Alt`: many Linux window managers take Alt+drag to move windows.
Drags start after the platform drag distance (10 logical px by default).

**These tables are the design, not defaults.** An implementation may add supplementary bindings
only where they take nothing from the tables, and lists them in the Help reference and the
shortcut editor. On the map that rules out three tempting variants:

- **Right-drag box zoom.** The right button opens the context menu on press, so right-drag is not
  a map gesture. Box zoom is `Ctrl`+drag.
- **`Ctrl`+drag to subtract a box.** `Ctrl`+drag is box zoom; subtracting is `Ctrl+Shift`+drag.
- **`Shift`+wheel to pan.** `Shift`+wheel zooms 2× per notch. Wheel panning, where wanted, uses
  the modifiers the table leaves free (below).

### Map

| Gesture | Action |
|---|---|
| Move | hover readout in the status bar; histogram probe. The Inspector doesn't change. |
| Click | pin the object under the pointer; click again to cycle through stacked objects. A trace element is selected, not pinned. |
| Double-click an instance | pin and zoom to it |
| Drag | replace the SELECT Box facet |
| `Shift` + drag · `Ctrl+Shift` + drag | add a box · subtract a box |
| `Ctrl` + drag | zoom to the box (SELECT untouched) |
| Middle-drag, or `Space` + left-drag | pan. Toolbar controls never take keyboard focus, so `Space` can't press one. |
| Wheel · `Shift` + wheel | zoom about the pointer · zoom 2× per notch |
| `Ctrl` + wheel · `Ctrl+Shift` + wheel, or a horizontal wheel | pan vertically · pan horizontally |
| Right-click | context menu ([5.9](05-map-power-grid-and-layers.md#hover)) |
| Thumb buttons | Back / Forward |
| Click the legend | colour popover |

### Distribution

| Gesture | Action |
|---|---|
| Hover a bar (150 ms) | brush its members on the map |
| Drag across the plot | replace the SELECT value facet |
| Wheel over the plot · `Ctrl` + wheel | zoom the x axis · zoom the colour range |
| Ramp bar: drag a handle · `Shift` + drag | move that end of the range · without snapping |
| Ramp bar: drag between the handles · wheel · double-click | slide the range · zoom the range · automatic range |

### The Layers sidebar and lists

Click a row's checkbox to toggle it and its swatch to edit its colour; drag down the checkboxes to
paint a range; drag the bracket's handles ([5.8](05-map-power-grid-and-layers.md#bracket)); `S` on
hover solos a row.

### Numeric fields

Numeric fields respond to the wheel **only while they have keyboard focus**, so scrolling past a
field can't change it. `Shift` + wheel takes coarse steps. A run of wheel steps is one undo step
(350 ms idle closes it).

---

<a id="palette"></a>
## 8.3 The command palette

`Ctrl+K` (or the header's search field) opens a fuzzy palette over **commands**, each shown with its
shortcut, and over **objects**: instances, cells, nets, layers, results, hotspots, pads, switches,
rules and sets. Typing `clk_buf_14` and `Enter` pins and zooms to it; typing `reff` and `Enter` puts
the Reff result on the map.

---

<a id="progress"></a>
## 8.4 Long operations

Anything expected to take more than about 300 ms shows determinate progress with named stages,
elapsed time and an estimate, offers **Cancel**, and leaves the rest of the UI usable. That covers
loading (the DEF's instances and PG shapes as one stage, display results after the signoff
result), hotspot clustering, regex filters over tens of millions of names, and full-table
sorts. Progress is shown in the window, never only on stdout.

---

<a id="undo"></a>
## 8.5 Undo

Undo works on snapshots of the analytical state, and it is trustworthy enough to experiment with:

| Undoable | Not undoable |
|---|---|
| Result on the map, quantity and readout unit | Camera moves (navigation history covers them, [5.10](05-map-power-grid-and-layers.md#navigation)) |
| The heat net selection | Grid-net and layer visibility, layer colours and bracket moves |
| Rule edits (all in WHAT-IF) | Hover, scroll positions, panel sizes |
| FILTER and SELECT: add, edit, toggle, negate, remove, clear, Keep, Exclude | Loading inputs |
| The colour specification and exploration limits | Pinning, the trace pin choice and trace element selection |

- **Gestures coalesce:** a drag of a ramp handle, a colour-wheel drag or a run of wheel steps pushes
  one snapshot when it starts, updates live, and closes on release or after 350 ms idle. `Esc`
  during a gesture rolls it back.
- **Quantity and result flips coalesce:** `E P G E` or `Q 3 Q 1` within about 2 s is one step, so
  exploring doesn't bury the rule edit you want to undo.
- **Edit → History** lists the labelled steps (`Rule clk_tree 6.5 → 6.0 %`, `Keep selection`,
  `Result → Reff`). Click a step to jump to it; the current position is highlighted.

---

<a id="sessions"></a>
## 8.6 Sessions and preferences

| | Session (`*.gav.json`, [10.7](10-run-bundle-and-file-formats.md#session-file)) | Preferences (`~/.config/grid-analysis-viewer/prefs.json`) |
|---|---|---|
| Purpose | reproduce a view for a colleague, or resume a review tomorrow | personal ergonomics across all runs |
| Contents | the run list (one run today) with the run source and a **fingerprint per input file**; the result on the map and its quantity; per result, the colour state and exploration limit; the heat net selection; rules source, hash and WHAT-IF diff; hotspot settings; FILTER, SELECT and Sets; the pinned object (any type) and the trace pin choice; **camera**; overlay and grid-net visibility; the hidden layers and the bracket's ends, by layer name; histogram settings; the current table tab; the app version | everything in the Preferences dialog ([2.8](02-workspace-layout-and-top-chrome.md#modals)), the Layers sidebar's open state, and layer colours per tech LEF |
| Never | personal ergonomics | anything that changes a verdict or a count |

- **Fingerprints** record each input's path, size, modification time and a content hash (of the
  header and a sample). A run bundle's fingerprint covers its manifest and every table.
- **Opening a session checks it first.** If the loaded data differs from its fingerprints, a
  preflight shows what will and won't apply (`instances matched 98.2 % · 2 boxes outside the die ·
  rules file changed · result power missing`) and offers *Apply anyway*, *Open its data in a new
  window*, or *Cancel*.
- **Document behaviour:** the window title shows design, run and session name, with a dirty
  marker; quitting with unsaved changes prompts; recent sessions are listed; autosave runs
  periodically, with crash recovery.
- **Copy view reference** (`Ctrl+Shift+C`) copies a command line that reproduces the current view,
  for tickets and chat ([8.8](#headless)):

```
grid-analysis-viewer --run /proj/runs/core_tile_top/dynamic_vec --result dyn --quantity WIN.EFF \
  --pin u_core_top/u_math_cluster_2/u_clk_spine/u_clk_buf_14 --view 210.0,515.0,220.0,522.0 \
  --rules /proj/signoff/ir_rules.json
```

---

<a id="provenance"></a>
## 8.7 Provenance on everything the viewer emits

A screenshot of an IR map is a claim about signoff, so it carries its context.

- **Screenshots** (GUI and headless) get a footer strip, on by default:
  `core_tile_top · dynamic_vec · Dynamic IR WIN·EFF · nets: all · Rules: project ir_rules.json
  (WHAT-IF: 1 change) · scope: FILTER rule=clk_tree › WIN·EFF≥2.0% · Signoff, max per pixel · run
  bundle, gav-synth 0.1 · viewer <version> · 2026-12-01 · fp 3f9a`.
  The same fields are embedded as PNG text chunks for tools. The scale bar is included.
- **Exports** write a sidecar `*.meta.json` with the same fields.
- **Sessions** carry input fingerprints (above).
- **About** shows the version, build hash and Qt version, for bug reports and for the stamps.

---

<a id="headless"></a>
## 8.8 Command line and headless use

```
grid-analysis-viewer [--run DIR] [--def FILE] [--lef FILE]... [--tech-lef FILE]
                     [--rules FILE] [--session FILE]
                     [--result ID] [--quantity WINDOW.METRIC | METRIC | FIELD]
                     [--pin INSTANCE] [--view X0,Y0,X1,Y1]
                     [--screenshot OUT.png [--size WxH]]
```

- `--run` opens a run through the run-bundle reader ([10.1](10-run-bundle-and-file-formats.md#run-sources));
  a bare directory argument means the same. `--def`, `--lef` and `--tech-lef` override the design
  files the run names.
- `--rules` overrides `GAV_RULES` and the Preferences path; `--session` applies a session after the
  run loads.
- `--result`, `--quantity`, `--pin` and `--view` set the view, in µm for the view box.
- With an offscreen platform (`QT_QPA_PLATFORM=offscreen`), `--screenshot` renders the full GUI at
  `--size` (default 1600×980) after loading, then exits, for regression dashboards and reports on
  compute nodes. Headless screenshots carry the provenance footer. JSON reports and a non-zero exit
  on `FAIL` or `INCOMPLETE` are planned ([9.10](09-roadmap-and-future.md#ci)).
- Exit status: 0 on success, 2 for bad arguments, 3 when the run or a design file fails to load.

---

<a id="remote"></a>
## 8.9 Remote-display mode

Signoff GUIs commonly run on compute farms and are viewed over remote-desktop software or X11
forwarding, where every full-canvas repaint crosses the network and subtle gradients compress badly.
**Remote-display mode**, suggested automatically when the display looks remote:

- histogram brushing on click instead of hover;
- no animations;
- hover updates capped at about 20 Hz;
- stronger control outlines and flat chrome fills.

---

<a id="partial-states"></a>
## 8.10 Partial and degraded states

| State | Behaviour |
|---|---|
| No run loaded | the empty state ([2.7](02-workspace-layout-and-top-chrome.md#empty-state)) |
| Incomplete evidence | `⚠ INCOMPLETE` with what is missing ([3.8](03-data-model-and-signoff-rules.md#verdict)); everything else works, and the missing arcs count as NA (`no data`) |
| A load that stops, is refused or is cancelled | the current session is untouched ([2.6](02-workspace-layout-and-top-chrome.md#input-files)) |
| No IR result in the run | `NO VERDICT · display only`; rules, Signoff mode, hotspots and worst lists disabled with that reason ([3.8](03-data-model-and-signoff-rules.md#verdict)) |
| Static signoff result | no window dimension; no waveforms |
| A display result still loading | listed as `loading` in the result selector and the Input Files dialog; selecting it is disabled until it is ready |
| Switched nets but no switch data | the *ideal switches* warning ([3.2](03-data-model-and-signoff-rules.md#power-states)); the Switches table and *Where the drop goes* are disabled with a reason |
| No feeders table | *Where the drop goes* uses the switches of the pin's LRP trace when there is one, otherwise it is disabled with a reason |
| No `reff`, `lrp` or `power` result | the matching *Why* rows and hotspot measures are disabled with a reason |
| No LRP traces, or none for the pinned pin | the Trace tab and the trace overlay are disabled with a reason; `[Trace]` in the Inspector is disabled |
| No power groups or waveforms; no grid statistics | the Power tab; the Grid tab: disabled with a reason |
| A supply net without a nominal | its arcs are NA (`no nominal`) and the net is named in an error |
