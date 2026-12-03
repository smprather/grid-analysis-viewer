"""Remote control over the IR-drop viewer reference implementation.

:class:`RemoteControl` exposes every operator-visible aspect of the running
viewer -- run loading, view, selection, evaluation, verdict, hotspots, canvas
state, and grabs -- as plain Python methods.  An optional stdlib HTTP server
(:mod:`ir_drop_viewer_gui_review.remote.server`) exposes the same methods over
JSON so AI agents can drive the viewer remotely.

All GUI-touching work is marshalled to the Qt main thread
(:class:`_MainThreadMarshal`) so HTTP worker threads never call Qt directly.
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Any, Callable

from PyQt6 import QtCore

from ir_drop_viewer_gui_review.core.eval import (
    cluster_hotspots,
    default_rule_set,
    design_verdict,
    evaluate_view,
)
from ir_drop_viewer_gui_review.remote.grab import GrabDumper, to_jsonable
from ir_drop_viewer_gui_review.gui.state import AppState, SelectionState, View


class _MainThreadMarshal(QtCore.QObject):
    """Run callables on the Qt main thread, blocking the caller until done."""

    runPending = QtCore.pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._queue: deque = deque()
        self._lock = threading.Lock()
        # Queued so the slot runs on the thread that owns this object (main).
        self.runPending.connect(self._drain, type=QtCore.Qt.ConnectionType.QueuedConnection)

    def post(self, fn: Callable[[], Any]) -> Any:
        """Execute ``fn`` on the main thread and return its result (or raise).

        When called from the Qt main thread (tests, in-process callers) the
        callback runs immediately.  From other threads (HTTP workers) it is
        posted to the main thread's event loop via a queued signal.
        """
        if QtCore.QThread.currentThread() == self.thread():
            return fn()

        box: dict[str, Any] = {"done": threading.Event(), "exc": None, "result": None}

        def call() -> None:
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001 - re-raise on caller thread
                box["exc"] = exc
            finally:
                box["done"].set()

        with self._lock:
            self._queue.append(call)
        self.runPending.emit()
        if not box["done"].wait(timeout=30):
            raise TimeoutError("main thread did not execute callback within 30s")
        if box["exc"] is not None:
            raise box["exc"]
        return box["result"]

    def _drain(self) -> None:
        with self._lock:
            calls = list(self._queue)
            self._queue.clear()
        for call in calls:
            call()


class RemoteControl:
    """Programmatic remote control of a live :class:`MainWindow`.

    Parameters
    ----------
    window:
        A constructed :class:`ir_drop_viewer_gui_review.gui.app.MainWindow`.
    """

    def __init__(self, window) -> None:
        self._window = window
        self._marshal = _MainThreadMarshal()
        self.grab = GrabDumper(self)

    # ------------------------------------------------------------------ #
    # internal
    # ------------------------------------------------------------------ #
    def _on_main(self, fn: Callable[[], Any]) -> Any:
        return self._marshal.post(fn)

    def _require_run(self) -> None:
        if self._window.run is None:
            raise RuntimeError("no run bundle loaded")

    # ------------------------------------------------------------------ #
    # status / run
    # ------------------------------------------------------------------ #
    def get_status(self) -> dict[str, Any]:
        run = self._window.run
        return {
            "run_loaded": run is not None,
            "signoff_result_id": run.signoff_result_id if run else None,
            "results": list(run.results) if run else [],
            "supplies": [s.net for s in run.manifest.supplies] if run else [],
            "view": self.get_view(),
            "selection": self.get_selection(),
        }

    def load_run(self, run_dir: str) -> dict[str, Any]:
        """Load ``run_dir`` as the active run bundle and re-evaluate."""

        def work() -> dict[str, Any]:
            from ir_drop_viewer_gui_review.core.reader import load_bundle
            from ir_drop_viewer_gui_review.core.model import Run

            bundle = load_bundle(run_dir)
            run = Run.from_bundle(bundle)
            self._window.run = run

            st: AppState = self._window.state
            st.view = View()
            all_ids = {inst.instance_id for inst in run.instances}
            st.selection = SelectionState(D=set(all_ids), F=set(all_ids),
                                          Sel=set(all_ids))
            self._window._reevaluate()
            return self.get_run_info()

        return self._on_main(work)

    def get_run_info(self) -> dict[str, Any]:
        self._require_run()
        run = self._window.run
        m = run.manifest
        return {
            "format": m.format,
            "created_at": m.created,
            "design": m.design,
            "producer": m.producer,
            "design_files": m.design_files,
            "instances": len(run.instances),
            "masters": len(run.masters),
            "arcs": len(run.arcs),
            "pads": len(run.pads),
            "switches": len(run.switches),
            "traces": len(run.traces),
            "results": [{"id": r.id, "kind": r.kind} for r in m.results],
            "signoff_result_id": run.signoff_result_id,
            "ground_net": run.ground_net,
            "nominal_by_net": dict(run.nominal_by_net),
        }

    # ------------------------------------------------------------------ #
    # view
    # ------------------------------------------------------------------ #
    def get_view(self) -> dict[str, Any]:
        state = self._window.state
        v = getattr(state, "view", None)
        if v is None:
            return {"result_id": None, "window": None, "metric": None,
                    "color_mode": None, "readout_mv": False}
        return {"result_id": v.result_id, "window": v.window, "metric": v.metric,
                "color_mode": v.color_mode, "readout_mv": v.readout_mv}

    def _get_view(self) -> dict[str, Any]:
        return self.get_view()

    def set_view(self, **fields: Any) -> dict[str, Any]:
        allowed = {"result_id", "window", "metric", "color_mode", "readout_mv"}

        def work() -> dict[str, Any]:
            v: View = self._window.state.view
            unknown = set(fields) - allowed
            if unknown:
                raise ValueError(f"unknown view fields: {sorted(unknown)}")
            for name, value in fields.items():
                setattr(v, name, value)
            self._window._reevaluate()
            return self.get_view()

        return self._on_main(work)

    # ------------------------------------------------------------------ #
    # selection
    # ------------------------------------------------------------------ #
    def get_selection(self) -> dict[str, Any]:
        state = self._window.state
        s = getattr(state, "selection", None)
        if s is None:
            return {"D": [], "F": [], "Sel": [], "select_active": False,
                    "pinned": None, "A": []}
        return {"D": sorted(s.D), "F": sorted(s.F), "Sel": sorted(s.Sel),
                "select_active": s.select_active, "pinned": s.pinned,
                "A": sorted(s.A)}

    def _get_selection(self) -> dict[str, Any]:
        return self.get_selection()

    def set_selection(self, **fields: Any) -> dict[str, Any]:
        allowed = {"D", "F", "Sel", "select_active", "pinned"}

        def work() -> dict[str, Any]:
            s: SelectionState = self._window.state.selection
            unknown = set(fields) - allowed
            if unknown:
                raise ValueError(f"unknown selection fields: {sorted(unknown)}")
            for name, value in fields.items():
                if name in ("D", "F", "Sel"):
                    value = {int(x) for x in value}
                setattr(s, name, value)
            self._window._reevaluate()
            return self.get_selection()

        return self._on_main(work)

    def set_filter(self, instance_ids) -> dict[str, Any]:
        """Set the filter set F (instance ids)."""

        def work() -> dict[str, Any]:
            s: SelectionState = self._window.state.selection
            s.F = {int(x) for x in instance_ids}
            self._window._reevaluate()
            return self.get_selection()

        return self._on_main(work)

    def set_select(self, instance_ids) -> dict[str, Any]:
        """Set the selection Sel and activate SELECT mode."""

        def work() -> dict[str, Any]:
            s: SelectionState = self._window.state.selection
            s.Sel = {int(x) for x in instance_ids}
            s.select_active = True
            self._window._reevaluate()
            return self.get_selection()

        return self._on_main(work)

    def clear_select(self) -> dict[str, Any]:
        """Deactivate SELECT mode (active set reverts to F)."""

        def work() -> dict[str, Any]:
            s: SelectionState = self._window.state.selection
            s.select_active = False
            self._window._reevaluate()
            return self.get_selection()

        return self._on_main(work)

    def pin(self, instance_id: int) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            self._window.state.selection.pinned = int(instance_id)
            self._window._reevaluate()
            return self.get_selection()
        return self._on_main(work)

    def unpin(self) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            self._window.state.selection.pinned = None
            self._window._reevaluate()
            return self.get_selection()
        return self._on_main(work)

    # ------------------------------------------------------------------ #
    # evaluation / verdict / hotspots
    # ------------------------------------------------------------------ #
    def reevaluate(self) -> dict[str, Any]:
        """Force a full re-evaluation of the current view over the active set."""

        def work() -> dict[str, Any]:
            self._window._reevaluate()
            return {"reevaluated": True,
                    "view": self.get_view(),
                    "selection": self.get_selection(),
                    "failing": sorted(self._window.state.failing),
                    "at_risk": sorted(self._window.state.at_risk),
                    "na": dict(self._window.state.na),
                    "worst": self._window.state.worst,
                    "worst_severity": self._window.state.worst_severity,
                    "eval_count": len(self._window.canvas.evals or [])}

        return self._on_main(work)

    def get_evals(self) -> list[dict[str, Any]]:
        self._require_run()

        def work() -> list[dict[str, Any]]:
            self._window._reevaluate()
            evals = self._window.canvas.evals or []
            return to_jsonable(evals)

        return self._on_main(work)

    def get_verdict(self) -> dict[str, Any]:
        self._require_run()

        def work() -> dict[str, Any]:
            run = self._window.run
            v = self._window.state.view
            rules = default_rule_set()
            arc_ids = []
            for inst in run.instances:
                arcs = run.arcs_by_instance.get(inst.instance_id, [])
                if arcs:
                    arc_ids.append(arcs[0])
            evals = evaluate_view(run, v.result_id, v.window, v.metric, rules,
                                  arc_ids)
            verdict = design_verdict(run, v.result_id, v.window, v.metric,
                                     list(self._window.state.selection.D),
                                     evals)
            return to_jsonable(verdict)

        return self._on_main(work)

    def get_hotspots(self, radius_um: float = 20.0,
                     min_members: int = 1) -> list[dict[str, Any]]:
        self._require_run()

        def work() -> list[dict[str, Any]]:
            self._window._reevaluate()
            evals = self._window.canvas.evals or []
            hotspots = cluster_hotspots(self._window.run, evals,
                                        radius_um=radius_um,
                                        min_members=min_members)
            return to_jsonable(hotspots)

        return self._on_main(work)

    # ------------------------------------------------------------------ #
    # canvas
    # ------------------------------------------------------------------ #
    def get_canvas_state(self) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            canvas = self._window.canvas
            return {
                "scale": canvas.scale,
                "offset": [canvas.offset.x(), canvas.offset.y()],
                "die_rect": [canvas.die_rect.x(), canvas.die_rect.y(),
                             canvas.die_rect.width(), canvas.die_rect.height()],
                "eval_count": len(canvas.evals or []),
                "instance_rects": len(canvas._instance_rects),
                "instance_centers": len(canvas._instance_centers),
                "hover_instance": canvas._hover_instance,
            }
        return self._on_main(work)

    def _get_canvas(self) -> dict[str, Any]:
        return self.get_canvas_state()

    def _get_evals(self) -> list[dict[str, Any]]:
        return self.get_evals()

    def _get_verdict(self) -> dict[str, Any]:
        return self.get_verdict()

    def _get_hotspots(self) -> dict[str, Any]:
        return {"hotspots": self.get_hotspots()}

    def _get_run(self) -> dict[str, Any]:
        return self.get_run_info()
