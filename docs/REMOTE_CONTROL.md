# Remote control API — IR-drop viewer

Audience: AI agents.  This document is machine-readable by design: every entry
gives the exact method name, positional/keyword arguments, return shape, and
error conditions.  Prefer the Python :class:`RemoteControl` API directly when
running in-process; use the HTTP/JSON server (``--remote``) when driving from
another process or machine.

## Transport

### In-process
```python
from ir_drop_viewer_gui_review.gui.app import MainWindow
from ir_drop_viewer_gui_review.remote.api import RemoteControl

window = MainWindow(run)        # constructed with a loaded Run
api = RemoteControl(window)
api.get_status()
```

All GUI-touching calls are marshalled to the Qt main thread, so it is safe to
call from any thread.

### HTTP/JSON
Launch with ``ir-drop-viewer-gui-review --run <bundle> --remote [--remote-port N]``
(default port 8765, host 127.0.0.1).

Endpoints (all JSON):

| Method | Path | Body |
|--------|------|------|
| GET | `/api` | none → `{"methods": [...]}` |
| GET | `/api/status` | none → get_status result |
| GET | `/api/<method>` | none → call method with no args |
| POST | `/api/<method>` | `{"args": [...], "kwargs": {...}}` |

Response envelope:

```json
{ "ok": true, "result": <method return value> }
```

Error envelope (status reflects the error class):

```json
{ "ok": false, "error": "<class>", "detail": "<message>" }
```

- 400 bad arguments / invalid request (TypeError, ValueError)
- 409 conflict (RuntimeError, e.g. no run loaded)
- 404 method not exposed / unknown path
- 500 unexpected

## Method reference

Every method returns JSON-safe data (ints, floats, strings, bools, lists,
dicts; sets sorted to lists; dataclasses flattened).  Methods whose names
begin with ``get_`` are queries and are safe to call repeatedly.  Methods that
mutate state end the call with ``_reevaluate()`` so the map, inspector,
navigator and KPI panels refresh.

### get_status() → dict
Overall snapshot.  Safe when no run is loaded.

```json
{
  "run_loaded": bool,
  "signoff_result_id": str | null,
  "results": [str, ...],
  "supplies": [str, ...],
  "view": <view dict>,
  "selection": <selection dict>
}
```

### load_run(run_dir: str) → dict
Load a run bundle directory as the active run, reset view/selection to
defaults, re-evaluate, and return `get_run_info()`.  Blocks the caller until
the Qt main thread has finished loading.

### get_run_info() → dict
Requires a loaded run.

```json
{
  "format": str,
  "created_at": str,
  "design": str,
  "technologies": [str, ...],
  "corner": str,
  "instances": int,
  "masters": int,
  "arcs": int,
  "pads": int,
  "switches": int,
  "traces": int,
  "results": [{"id": str, "kind": str}, ...],
  "signoff_result_id": str | null,
  "ground_net": str | null,
  "nominal_by_net": {str: float}
}
```

### get_view() → dict
```json
{
  "result_id": str,      // e.g. "dyn"
  "window": str | null,  // e.g. "WIN" or null (static)
  "metric": str,         // "EFF" | "PWR" | "GND" | field name
  "color_mode": str,     // "Signoff" | "Ramp" | "Bands"
  "readout_mv": bool
}
```

### set_view(**fields) → dict
Set one or more view fields and re-evaluate.

Allowed fields: `result_id`, `window`, `metric`, `color_mode`, `readout_mv`.
Returns the new view dict.  Raises 400 for unknown fields.

### get_selection() → dict
```json
{
  "D": [int, ...],           // all instances (design)
  "F": [int, ...],           // filter set
  "Sel": [int, ...],         // selection set
  "select_active": bool,     // true → active set A = Sel, else A = F
  "pinned": int | null,      // pinned instance id (crosshair/halo)
  "A": [int, ...]            // derived active set
}
```

### set_selection(**fields) → dict
Set selection fields and re-evaluate.

Allowed fields: `D`, `F`, `Sel`, `select_active`, `pinned`.
`D`/`F`/`Sel` values are lists of ints; coerced to sets.
Returns the new selection dict.

### set_filter(instance_ids: list[int]) → dict
Replace `F` with `instance_ids` and re-evaluate.  Returns `get_selection()`.

### set_select(instance_ids: list[int]) → dict
Replace `Sel` with `instance_ids`, activate SELECT mode (`A = Sel`), and
re-evaluate.  Returns `get_selection()`.

### clear_select() → dict
Deactivate SELECT mode (`A = F`) and re-evaluate.  Returns `get_selection()`.

### pin(instance_id: int) → dict / unpin() → dict
Set or clear the pinned instance (canvas crosshair/halo).  Returns
`get_selection()`.

### reevaluate() → dict
Force a full re-evaluation of the current view over the active set.

```json
{
  "reevaluated": true,
  "view": <view dict>,
  "selection": <selection dict>,
  "failing": [int, ...],
  "at_risk": [int, ...],
  "na": {int: str},
  "worst": int | null,
  "worst_severity": float | null,
  "eval_count": int
}
```

### get_evals() → list[dict]
Requires a loaded run.  One entry per evaluated arc (JSON-flattened `ArcEval`):

```json
{
  "arc_id": int,
  "instance_id": int,
  "quantity": str,        // "window·metric"
  "value_pct": float | null,
  "limit_pct": float | null,
  "severity": float | null,   // value/limit; null when NA
  "rule": str | null,
  "na_reason": str | null     // "no nominal" | "no data" | null
}
```

### get_verdict() → dict
Requires a loaded run.  Design verdict for the signoff quantity (never changes
with FILTER/SELECT/net/colour per spec §3.8).

```json
{
  "status": "PASS" | "FAIL" | "NO VERDICT",
  "failing_instances": int,
  "total_instances": int,
  "worst_severity": float | null,
  ...
}
```

### get_hotspots(radius_um: float = 20.0, min_members: int = 1) → list[dict]
Requires a loaded run.  Clusters failing instances on the same supply net
within `radius_um`.  Returns JSON-flattened `Hotspot` entries.

### get_canvas_state() → dict
```json
{
  "scale": float,                  // px per um
  "offset": [float, float],        // viewport px of world (0,0)
  "die_rect": [x, y, w, h],        // um
  "eval_count": int,
  "instance_rects": int,
  "instance_centers": int,
  "hover_instance": int | null
}
```

## Grabs — full/partial state dumps

A *grab* is a point-in-time JSON snapshot of viewer state.  Triggered from the
API, written to a JSON file, and recorded in an in-memory history list.

### grab(kind="full", parts=None, path=None, grab_dir=None) → dict
- `kind`: `"full"` (all parts) or `"partial"` (only `parts`).
- `parts`: tuple of part names, required for `"partial"`.  Valid:
  `view`, `selection`, `evals`, `verdict`, `hotspots`, `canvas`, `run`.
- `path`: explicit output file path.  Defaults to
  `grabs/grab_<id>_<kind>.json` under `grab_dir` (or `./grabs`).
- `grab_dir`: directory for default output paths.

Returns:

```json
{
  "grab_id": str,
  "kind": "full" | "partial",
  "parts": [str, ...],
  "path": "/abs/path/to/file.json",
  "created_at": "ISO-8601 UTC",
  "size_bytes": int,
  "data": { ...full grab contents keyed by part... }
}
```

Each `data[part]` is the JSON form of the corresponding getter
(`_get_view`, `_get_selection`, `_get_evals`, `_get_verdict`,
`_get_hotspots`, `_get_canvas`, `_get_run`).

### list_grabs() → list[dict]
History of grabs taken this session:
`[{grab_id, kind, parts, path, created_at, size_bytes}, ...]`.

### clear_grabs() → int
Clear the in-memory grab history; returns the number cleared.  Does not delete
grab files already written to disk.

### Example: partial grab of view + selection
```python
api.grab(kind="partial", parts=("view", "selection"))
```

## Errors & conventions

- `RuntimeError("no run bundle loaded")` → 409 when a query needs a run and
  none is loaded.  Call `load_run(...)` first.
- `ValueError(...)` → 400 for bad arguments (unknown view/selection fields,
  unknown grab parts, missing parts for partial grab).
- Instance ids are integers keyed to row indices in the run's instances table
  (chapter 10).  Unknown ids are silently ignored by setters; they produce no
  evals/verdict entries.
- The design verdict is stable: FILTER, SELECT, net selection, map result and
  colour mode never change it (§3.8).
- Hover readouts show the master cell, never the instance path (§5.9).

## Neutral terms
No real analysis tool, vendor, or product name appears in this document or the
remote package; run `python3 scripts/check_neutral_terms.py` to confirm.
