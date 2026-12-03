"""Main window: Navigator | Map | Inspector with KPI strip, header and status bar."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from grid_analysis_viewer.core.eval import (
    default_rule_set, evaluate_view, run_verdict, verdict_chip_text,
)

# Verdict chip colours by state (tokens fail, warn, ok and text_primary of chapter 1).
VERDICT_COLOURS = {"FAIL": "#FF7070", "INCOMPLETE": "#E0A03A", "PASS": "#7FB2E5",
                   "NO VERDICT": "#E6E8EC"}
from grid_analysis_viewer.core.model import Run
from grid_analysis_viewer.gui.canvas import MapCanvas
from grid_analysis_viewer.gui.header import Header
from grid_analysis_viewer.gui.inspector import Inspector
from grid_analysis_viewer.gui.kpi import KPIStrip
from grid_analysis_viewer.gui.navigator import Navigator
from grid_analysis_viewer.gui.scopebar import ScopeBar
from grid_analysis_viewer.gui.state import AppState, View


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, run: Run):
        super().__init__()
        self.run = run
        self.state = AppState()
        self.state.view = View.for_signoff(run)

        # Selection: start with all instances in D and F.
        self.state.selection.D = {i.instance_id for i in run.instances}
        self.state.selection.F = set(self.state.selection.D)

        self.setWindowTitle("Grid Analysis Viewer")
        self.resize(1600, 980)

        # Central splitter: Navigator | Map | Right column
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.navigator = Navigator(self.state, run)
        root.addWidget(self.navigator)

        self.canvas = MapCanvas(self.state, run)
        root.addWidget(self.canvas, 1)

        # Right column: Inspector over Distribution (placeholder)
        right = QtWidgets.QWidget()
        right.setMinimumWidth(340)
        right.setMaximumWidth(420)
        right_layout = QtWidgets.QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        self.inspector = Inspector(self.state, run)
        right_layout.addWidget(self.inspector)
        dist = QtWidgets.QWidget()
        dist.setMinimumHeight(260)
        dist.setStyleSheet("background: #1B1E24;")
        dist_lbl = QtWidgets.QLabel("DISTRIBUTION (placeholder)")
        dist_lbl.setStyleSheet("color: #666D7A; font-size: 8pt;")
        dist_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        dl = QtWidgets.QVBoxLayout(dist)
        dl.addWidget(dist_lbl)
        right_layout.addWidget(dist, 1)
        root.addWidget(right)

        # --- chrome across the top ---
        chrome = QtWidgets.QWidget()
        chrome.setFixedHeight(24 + 34 + 40)
        cl = QtWidgets.QVBoxLayout(chrome)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        self.header = Header(self.state, run)
        cl.addWidget(self.header)
        self.scopebar = ScopeBar(self.state, run)
        cl.addWidget(self.scopebar)
        self.kpi = KPIStrip(self.state, run)
        cl.addWidget(self.kpi)

        # Put chrome above the central widget
        outer = QtWidgets.QWidget()
        ol = QtWidgets.QVBoxLayout(outer)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(0)
        ol.addWidget(chrome)
        ol.addWidget(central, 1)
        self.setCentralWidget(outer)

        self.statusBar().setStyleSheet("background: #14161A; color: #A3A9B5; font-size: 8pt; font-family: monospace;")
        self.statusBar().showMessage("Ready")

        # Evaluate on startup and refresh UI
        self._reevaluate()

    # ---- evaluation + UI refresh -------------------------------------

    def _reevaluate(self):
        """Evaluate the current view over the active set and refresh all panels."""
        run = self.run
        state = self.state
        v = state.view

        # Signoff rules (default rule set for now).
        rules = default_rule_set(run)

        # Candidate arcs: one per instance (its first power arc).
        arc_ids = []
        for inst in run.instances:
            arcs = run.arcs_by_instance.get(inst.instance_id, [])
            if arcs:
                arc_ids.append(arcs[0])

        evals = evaluate_view(run, v.result_id, v.window, v.metric, rules, arc_ids)

        # Map instance -> its chosen arc eval
        inst_eval = {}
        for e in evals:
            inst_eval[e.instance_id] = e

        # Active set scoping: failing / at_risk / na over A.
        failing = set()
        at_risk = set()
        na = {}
        for iid in state.selection.A:
            e = inst_eval.get(iid)
            if e is None:
                na[iid] = "no data"
                continue
            if e.fail:
                failing.add(iid)
            if e.at_risk:
                at_risk.add(iid)
            if e.na_reason:
                na[iid] = e.na_reason

        worst = None
        worst_sev = None
        for e in evals:
            if e.severity is not None and (worst_sev is None or e.severity > worst_sev):
                worst_sev = e.severity
                worst = e.instance_id

        state.failing = failing
        state.at_risk = at_risk
        state.na = na
        state.worst = worst
        state.worst_severity = worst_sev

        # The design verdict covers the run's whole inventory, whatever the view shows (3.8).
        verdict = run_verdict(run, rules)
        self.header.verdict.setText(verdict_chip_text(verdict))
        self.header.verdict.setStyleSheet(
            f"color: {VERDICT_COLOURS[verdict.status]}; font-size: 10pt; font-weight: 600;"
        )

        self.canvas.evals = evals
        self.inspector.evals = evals
        self.navigator.set_evals(evals)

        self.kpi._refresh()

        # Recompute instance geometry & repaint canvas
        self.canvas._recompute_instance_geometry()
        self.canvas.update()

        msg = (f"Verdict: {verdict_chip_text(verdict)} · {verdict.failing_instances}/{verdict.total_instances} failing · "
               f"worst {worst_sev:.2f}×") if worst_sev is not None else "Verdict: no data"
        self.statusBar().showMessage(msg)

    # ---- canvas interaction: update KPI when selection changes -----

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key.Key_Escape:
            self.state.selection.pinned = None
            self.inspector._refresh()
            self.canvas.update()
        super().keyPressEvent(event)
