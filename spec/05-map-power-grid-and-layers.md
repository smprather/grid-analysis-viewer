# 5. Map, Power Grid and Layers

The **MAP** is the primary workspace. One composited canvas shows the IR-drop raster, placed
instances and cell labels, the power grid (stripes, followpins, vias), supplies and switches, and
diagnostic overlays. There is no separate "layout" tab: turning the heatmap off leaves a clean
physical and power-grid viewer with the same camera, pin and selection.

---

<a id="anatomy"></a>
## 5.1 Anatomy

```
+-----------------------------------------------------------------------------------------------+
| MAP  [Signoff | Ramp | Bands]  [Fit]  [Nets ▾]  [Layers]                     [⤢] │ LAYERS     |
+-----------------------------------------------------------------------------------------------+
|                                                                     +---------+  │ [x] M9     |
|      +-------------------------------------------------------+      | minimap |  │ [ ] V8     |
|      | die                                                   |      +---------+  │ [x] M8     |
|      |        H1 ┌─────────┐                                 |                   │            |
|      |           │ hotspot │        ⊕ pinned instance        |                   │ ┌◆ M3      |
|      |           └─────────┘                                 |                   │ ●  V2      |
|      |    ======== M7 VDD_CORE (cased) ========              |                   │ └◆ M2      |
|      |                                                       |                   │ [ ] V1     |
|      +-------------------------------------------------------+                   │ [x] M1     |
|  +-------------+                                                                 │            |
|  | legend      |                            ├── 100 µm ──┤                       │            |
|  +-------------+                                                                 │            |
|                                                                                  │            |
+-----------------------------------------------------------------------------------------------+
```

- **Header** (28 px): colour mode, `Fit` (`F`, `Home`), the **Nets** popover
  ([5.6](#nets)), the **Layers** button, which shows and hides the Layers sidebar
  ([5.7](#layers)), maximize. Colour range and palette open from the legend
  ([6.4](06-distribution-and-color.md#colour-popover)).
- **Overlays drawn on the canvas, taking no layout width:**
  - the colour **legend**, bottom-left, on a translucent plate;
  - the **minimap**, top-right: die outline, a draggable viewport rectangle, hotspot dots and the
    pinned instance;
  - the **scale bar**, bottom-right, in 1/2/5 × 10ⁿ µm lengths.
- The **Layers sidebar** with the bracket is docked beside the map, not drawn over it
  ([5.7](#layers), [5.8](#bracket)).
- No axis rulers. Coordinates are in the status bar; scale comes from the scale bar, which also
  appears in screenshots.

---

<a id="compositing"></a>
## 5.2 What is drawn, back to front

Frames are rasterized natively at device-pixel resolution; thin vector overlays are drawn on top.

| Order | Layer | Behaviour |
|---|---|---|
| 0 | Canvas and die | The die interior is slightly lighter than the exterior (`#171A20` vs `#101216`). The die boundary is drawn at about 3:1 contrast (`#5A6170`). |
| 1 | Context silhouette | Instances outside F, in `map_context` (`#343A45`, about 1.6:1), so the die never disappears when you filter down to 50 cells. |
| 2 | Heatmap | The current view's value for each instance ([3.6](03-data-model-and-signoff-rules.md#views)), aggregated per pixel ([5.4](#aggregation)). Domains that are off in this run get a flat neutral fill labelled `OFF`. |
| 3 | Instances | Cell outlines. With the heatmap off, slate outlines and fills read like a layout editor; with it on and zoomed in (≥ 6 px cell height), thin outlines separate neighbours. |
| 4 | Cell labels | The **master cell name** inside each cell once it is at least the label size tall and 28 px wide, clipped to the cell and elided. The label size is a preference (6–16 pt, default 8 pt). |
| 5 | Power grid | Stripes, rings, followpins, pins and vias, in physical stack order, with a 1 px dark casing ([5.5](#power-grid)). |
| 6 | Supplies and switches | Domain outlines with label chips; switch glyphs ([5.5](#power-grid)). |
| 7 | Diagnostics and selection | Worst markers, hotspot boxes, pad markers, measurement rulers, SELECT boxes, the drag box, the hovered instance, and the pinned object's crosshair and halo. All are cased. |

**Via level of detail.** A chip-level DEF carries 15–50 M+ via placements. While a cut is under
3 px on screen, each via array draws as one footprint marker. From 3 px, arrays expand within the
viewport to individual cuts. From 7 px, each cut gets the layout-style `×` and its enclosure.

<a id="visual-states"></a>
### Visual-state precedence

| State | Rendering |
|---|---|
| Outside F | context silhouette |
| Unselected (`F \ Sel`), SELECT active | heatmap colour at about 35%, or hidden under *Selection only* |
| Selected | full heatmap colour |
| Sparse highlight (selection, brushed members or failing cells under about 50 k and sub-pixel) | each drawn as a cased dot of at least 3 px |
| Brushed from the histogram | a cased outline or bright halo on brushed members; other states unchanged |
| Pinned | accent crosshair and halo ring, cased |

Brushing *adds* emphasis instead of dimming everything else, so it never overwrites the meaning
of persistent dimming.

---

<a id="colour-modes"></a>
## 5.3 Colour modes

| Mode | Colours | Legend |
|---|---|---|
| **Signoff** (default) | the chosen candidate's severity `s` ([3.5](03-data-model-and-signoff-rules.md#evaluation)): a passing ramp below 1.0 and a fail ramp above it | ×limit, with a neutral mark at 1.0 and an optional mark at the guard band `g` |
| **Ramp** | the chosen candidate's % on a continuous palette | % of own nominal; relabelled in mV only when every arc in view shares one nominal |
| **Bands** | the same % in discrete bands | band edges in % |

- Signoff and Ramp colour the **same candidate**, so switching modes never changes which arc an
  instance represents. Both run through one colour and legend pipeline, which leaves room to
  unify the two modes later ([9.6](09-roadmap-and-future.md#unification)).
- Colour modes never change the verdict or the KPIs.
- A quantity with no rule shows Ramp in Signoff mode, with the legend saying
  *"no limit for WIN·PWR, showing Ramp"*.

---

<a id="aggregation"></a>
## 5.4 Aggregation per pixel

At Fit, a pixel holds several instances: about 7 for the golden run on a 747 px canvas, about 90
for a 50 M-instance design. The legend names the aggregation, and the selector sits in the legend
popover.

| Mode | Shows | Use |
|---|---|---|
| **Max** (default) | the worst instance in the pixel | a single failing cell is never lost to downsampling |
| **Mean** / **Median** | the typical value | regional bowls, weak grid areas |
| **P90** | a robust upper level | bowls without single-cell noise |
| **Failing fraction** | the share of failing instances | dense clusters vs isolated failures |

Max finds outliers but makes one failing cell among 90 look like 90 failing cells. Mean, P90 and
Failing fraction answer *"spike or bowl?"* at full-chip zoom; hotspot classes answer it per
cluster ([7.2](07-navigator-inspector-and-tables.md#hotspots)).

---

<a id="power-grid"></a>
## 5.5 The power grid

**The power grid is always loaded.** Reading the DEF reads instances and PG-net shapes together,
atomically ([3.1](03-data-model-and-signoff-rules.md#session)). There is no "load power grid"
step and no state in which the grid is missing while the instances are present.

### Legibility over the heatmap

Every palette ends in yellow, and the fail ramp runs into warm colours, so a bare rail can reach
about 1.0:1 against some heatmap colour.

- **Casing:** every thin overlay (rails, via markers, outlines, crosshair, markers) has a 1 px dark
  outline. That raises the worst case to at least 3.26:1 for every overlay colour over every bundled
  palette and the Signoff ramp. Casing can be turned off in the Layers sidebar.
- **Heatmap opacity**: a slider in the Layers sidebar, plus a **PDN focus** preset (heatmap at 35%
  and desaturated, rails fully opaque).
- **Peek**: hold `A` to hide the heatmap; release to restore. `Shift+A` latches it.

### Colour by net or by layer

- **By net** (default): colours come from the supply topology. Each always-on net has its own hue;
  a switched net uses its parent's hue at a different lightness, plus a hatch fill once its shapes
  are wide enough to carry one. The family reads at a glance, and the parent and switched meshes
  still separate when zoomed in. The ground net is a neutral light grey, so hue always means a power
  supply. No new warm hues are added.
- **By layer**: a cyclic palette per routing and cut layer, so stack connectivity
  (`M6` → `V67` → `M7`) stands out. It draws each layer's **stored colour** — edited from the
  layer row's swatch ([5.7](#layers)) or in the Power-grid appearance dialog
  ([2.8](02-workspace-layout-and-top-chrome.md#modals)).
- Stored layer colours apply in **By layer** mode only: in **By net** mode the map takes net
  colours, while the stack rows keep showing — and editing — the stored colours ([5.7](#layers)).

### Geometry classes

Followpins and vias can each be hidden (useful when inspecting upper-mesh straps at mid zoom).
Secondary power routes (thin signal-layer feeds to always-on cells inside switched domains) are
drawn in their parent net's colour when zoomed in; they may sit in the DEF's regular nets as well
as its special nets, and both are read.

### Supplies and switches

- **Domain outlines** with a label chip (`VDD_MATH_SW · 0.750 V · on`), on by default when the run
  has switched nets. Two grids meet at a domain boundary, so the heatmap can change abruptly there;
  the outline stops that edge from reading as a grid defect.
- **Switches**: one glyph per power switch, aggregated into switch columns at low zoom, coloured by
  Vds, current or state. Off and never-on switches look distinct (hollow, crossed). Zoomed in, each
  switch's via connections to both meshes are drawn; a switch with no connection to the switched
  mesh is flagged and cross-probes to the never-on check
  ([3.2](03-data-model-and-signoff-rules.md#power-states)).

---

<a id="nets"></a>
## 5.6 Nets: what the heatmap and the grid show

The **Nets** popover (map header) is one list with two checkbox columns, built from the supply
topology tree:

```
NETS                         heat   grid
  VDD_CORE                   [x]    [x]     S
  └ VDD_MATH_SW              [x]    [ ]     S
  VDD_SRAM                   [ ]    [x]     S
  VSS (ground)                —     [x]     S
  heat: all power nets ▸ narrowed (shown in the scope bar)          [All] [None]
```

- **Heat** chooses the power nets whose arcs take part in the current view
  ([3.6](03-data-model-and-signoff-rules.md#views)). With `EFF` it gives the compression of those
  arcs, with `PWR` the drop on those power pins, and with `GND` the ground bounce judged against
  those arcs' GND rules. One net with `PWR` is a single-net view; `GND` is the ground-net view.
- Narrowing **heat** is a scope, like a filter: the map, histogram, tables and KPIs all follow it,
  and the scope bar shows it as `nets: VDD_CORE +1`
  ([4.2](04-filtering-selection-and-kpis.md#scope-bar)). The design verdict doesn't change.
- **Grid** chooses which nets' shapes are drawn. It hides geometry only, so it isn't a scope.
- The ground row has no heat checkbox: with one ground net, the `GND` metric is the ground view.
- **`S`** on a row turns on only that net, in both columns, for tracing one supply. Selecting a
  parent can include its switched children.
- When every arc in view shares one nominal (one net, or one net with its switched children), the
  axes and legend may be labelled in mV.
- Heat defaults to all power nets, and grid to all nets.

---

<a id="layers"></a>
## 5.7 The Layers sidebar

The **one layer surface**: a docked column at the map's right edge, closed by default so the map
keeps its width. `L`, the map header's **Layers** button, or the command palette opens it, and it
stays open — a panel, not a popover — until closed:

```
LAYERS                                                    ◂
[ Filter layers…                                          ]
▾ DATA        [x] Heatmap   opacity ▕█████▏░░ 80%   [x] Instances   preset [PDN focus]
▾ OVERLAYS    [x] Worst markers  N [10]   W      [ ] Hotspots (9)   H      [ ] Pads (28/4/32)
              [x] Domains   [ ] Switches (1,248)   [ ] Violation contour
              [x] Legend    [x] Scale bar    [x] Minimap
▾ GRID        Color [Net | Layer]    [x] Followpins   [x] Vias   [x] Casing
▾ STACK       23 / 39 shown    preset [Upper mesh ▾]       (bracket listed alongside, 5.8)
  [x] ■ RDL                                       S
  [x] ■ V9   cut                                  S
  [x] ■ M9   H     1.2M                           S
  [ ] ▨ V8   cut                                  S
  ...
```

- **The browsable stack.** The stack comes from the tech LEF in declaration order: the first
  `TYPE ROUTING` layer through the last eligible layer, keeping routing and ordinary cut layers,
  including an ordinary terminal cut. Entries that are neither routing nor an ordinary cut are
  excluded, and passivation cuts are excluded by their `LEF58_TYPE "TYPE PASSIVATION ;"` marker —
  never judged by name. A layer stays listed even when it holds no grid shapes, and a DEF that
  references an excluded layer neither re-inserts its row nor draws its geometry
  ([3.1](03-data-model-and-signoff-rules.md#session)).
- The stack is listed in **physical order with vias interleaved** (`M9, V8, M8 …`). Cut layers are
  marked by a `cut` tag and a hatched swatch.
- **Visibility is a checkbox, not an icon.** An empty checkbox means hidden; the row's text stays
  in secondary colour, because it is content that can be turned back on, not a disabled control.
- **Colour is separate from visibility.** A row's swatch opens a live colour picker and always
  shows the layer's stored colour — hidden or not, and whichever mode is colouring the map.
  Picking a colour never toggles the row, and Cancel restores the stored colour. Stored colours
  apply in **By layer** mode only ([5.5](#power-grid)).
- **Presets:** All · Metals only · Vias only · Upper mesh (Mₖ and up) · Lower stack · Custom.
- **Drag down the checkboxes** to toggle a range (paint-to-toggle).
- **Solo** (`S`, shown on row hover) shows only that layer; the context menu adds *Solo with
  adjacent vias*, and a grid shape's context menu adds *Move bracket here* ([5.8](#bracket)).
  `All` restores. Alt-click is never used, because Linux window managers take Alt+mouse.
- Power density is not an overlay: it is its own analysis family in the quantity selector
  ([2.2](02-workspace-layout-and-top-chrome.md#header)), so two rasters never compete on one canvas.

---

<a id="bracket"></a>
## 5.8 The bracket

The **bracket** is a range selector drawn alongside the STACK list in the Layers sidebar
([5.7](#layers)). It is the control you use constantly while tracing: the map and the stack list
move together, and the pointer can stay on the spot being traced.

```
        [ ] M4   V
        [ ] V3   cut
   ┌◆   [x] M3   H      top handle: moves the top end
   ●    [x] V2   cut    middle handle: moves the whole bracket
   └◆   [x] M2   V      bottom handle: moves the bottom end
        [ ] V1   cut
        [ ] M1   H
```

- **Handles.** Dragging the top or bottom handle moves that end. Dragging the middle handle moves
  the whole bracket and keeps its height.
- **Ends snap to metal rows**, so the via layers between them are always included. A two-metal
  bracket is always metal–via–metal.
- **Edge rule.** As the bracket moves, a layer entering at the leading edge turns on (if it was
  off),
  and a layer leaving at the trailing edge turns off. **Layers that never cross an edge are not
  touched.** You can keep M13 on while sweeping the lower layers. Resizing follows the same rule at
  the moved end.
- **The checkboxes stay authoritative between moves.** You can turn off a layer inside the bracket;
  the bracket only acts on layers its edges cross.
- **Keyboard.** `PgUp` / `PgDn` move the bracket one metal, with the vias following, while the map
  or the layer list has focus. The pointer can stay on the spot you're tracing.
- **Exits.** The via layers just outside each end are drawn dimmed, showing where the connection
  continues before you step. This is a preference, on by default
  ([2.8](02-workspace-layout-and-top-chrome.md#modals)).
- The bracket starts on the two lowest metals. Placing it doesn't change visibility; only moving it
  does.

---

<a id="hover"></a>
## 5.9 Hover and picking

### Hover readout

Moving over the map hit-tests instances and the visible grid layers together (under 50 µs) and
writes one line to the status bar ([2.4](02-workspace-layout-and-top-chrome.md#status-bar)), or to
a floating callout if the user prefers that:

```
▲ 9.12 % (68.4 mV)  1.40× · CLKBUF_X16_ULVT · VDD_MATH_SW arc · M7 VDD_CORE stripe w 0.480 + V67 2×4 · 214.620, 518.105 µm
```

- It shows the **master cell name, never the instance path**. Instance paths are long; they appear
  in the Inspector once the instance is pinned.
- It names the arc that set the colour, and the topmost visible grid shape under the cursor
  (`+2 more` when shapes are stacked).
- The histogram's hover probe follows the same value.
- Hovering doesn't change the Inspector ([7.3](07-navigator-inspector-and-tables.md#inspector)).

### Picking

- **Priority** at a point: overlay markers (worst, hotspot, pad, switch) → instance → topmost
  visible grid shape → lower shapes.
- **Click again** within the drag distance to cycle through what's stacked at the point. The status
  bar shows `2 of 4 at point`.
- A click **pins** the picked object in the Inspector, highlights its table row, and draws the
  accent crosshair. Clicking empty space does nothing; `Esc` unpins.
- **Double-click** an instance to pin it and zoom to it, as in the tables.

### Context menus

| Right-click on | Menu |
|---|---|
| Instance | Pin · Zoom to · Show in table · Select same cell · Filter same cell · Select same rule · Copy name · Copy coordinates · Measure from here |
| Grid shape or via | Pin shape · Hide net · Solo layer · Solo layer with adjacent vias · Move bracket here · Select instances fed by the nearest pad · Copy net and layer |
| Switch | Pin switch · Select pins it feeds · Show in Switches table |
| Hotspot box | Pin hotspot · Zoom to · Select members · Next hotspot |
| Empty canvas | Fit · Zoom to selection · Copy coordinates · Go to coordinates… |

---

<a id="navigation"></a>
## 5.10 Navigation

- **Wheel zoom** keeps the world point under the pointer fixed (zoom in and out are inverses). Step
  per notch is a preference (1.15×, **1.25×**, 1.5×, 2×); `Shift+wheel` zooms 2× per notch. *Centre
  on pointer* remains as an option, animated over about 150 ms with a time-based
  lock (wheel idle ≥ 400 ms), and zooming out about the same point.
- **Fit**: `F` or `Home`. **Zoom to pinned**: `Z`. **Zoom to selection**: `Shift+Z`.
- **Back / Forward** (`Alt+←` / `Alt+→`, and the mouse thumb buttons) walk a navigation history of
  camera and pinned object, pushed on every discrete jump (zoom to an object, Fit, `N`, list
  clicks) and at the end of a pan or zoom after one second idle. Camera moves are not undo steps;
  history is how you get back.
- **Pan**: middle-drag, or `Space` + left-drag (buttons never take keyboard focus, so `Space` can't
  press one), or arrow keys while the map has focus. A preference swaps left-drag to pan, with
  `Shift`+left-drag for boxes.
- **Boxes**: drags start after the platform drag distance (10 logical px by default); the modifiers
  are in [4.2](04-filtering-selection-and-kpis.md#scope-bar). `Ctrl`+drag zooms to the box.
- **Measure** (`M`): drag to measure Δx, Δy and distance, snapping to instance edges and to grid
  shape edges and centrelines. Rulers persist until cleared and appear in screenshots.
- **Steppers**: `]` / `[` next and previous hotspot; `N` / `Shift+N` next and previous worst
  instance within the current hotspot ([7.1](07-navigator-inspector-and-tables.md#navigator)).
