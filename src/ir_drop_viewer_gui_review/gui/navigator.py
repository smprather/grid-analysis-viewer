"""Navigator panel: verdict, rules, hotspots, worst list (chapter 7.1)."""

from __future__ import annotations

from PyQt6 import QtGui, QtWidgets


class Navigator(QtWidgets.QWidget):
    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.setMinimumWidth(260)
        self.setMaximumWidth(320)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("TRIAGE")
        title.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        bar.addWidget(title)
        bar.addStretch(1)
        layout.addLayout(bar)

        self.verdict = QtWidgets.QLabel("NO VERDICT · display only")
        self.verdict.setStyleSheet("color: #E6E8EC; font-size: 11pt; font-weight: 600;")
        layout.addWidget(self.verdict)

        self.matrix = QtWidgets.QTableWidget(0, 4)
        self.matrix.setHorizontalHeaderLabels(["", "EFF", "PWR", "GND"])
        self.matrix.verticalHeader().setVisible(False)
        self.matrix.setShowGrid(False)
        self.matrix.horizontalHeader().setStretchLastSection(True)
        self.matrix.setMaximumHeight(140)
        layout.addWidget(self.matrix)

        rules_lbl = QtWidgets.QLabel("RULES  project · first match · 6 + 1 switch")
        rules_lbl.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(rules_lbl)
        self.rules = QtWidgets.QTableWidget(0, 4)
        self.rules.setHorizontalHeaderLabels(["Rule", "Qty", "Limit", "Failing"])
        self.rules.verticalHeader().setVisible(False)
        self.rules.setShowGrid(False)
        self.rules.horizontalHeader().setStretchLastSection(True)
        self.rules.setMaximumHeight(160)
        layout.addWidget(self.rules)

        hs_lbl = QtWidgets.QLabel("HOTSPOTS  9")
        hs_lbl.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(hs_lbl)
        self.hotspots = QtWidgets.QListWidget()
        self.hotspots.setMaximumHeight(120)
        layout.addWidget(self.hotspots)

        w_lbl = QtWidgets.QLabel("WORST IN H1")
        w_lbl.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(w_lbl)
        self.worst = QtWidgets.QListWidget()
        self.worst.setMaximumHeight(90)
        layout.addWidget(self.worst)

        layout.addStretch(1)

        self._refresh()

    def _refresh(self):
        self.verdict.setText(f"{len(self.state.selection.D)} instances")

    def set_evals(self, evals):
        self.rules.setRowCount(0)
        failing = [e for e in evals if e.fail]
        for e in evals:
            if e.rule is None:
                continue
            row = self.rules.rowCount()
            self.rules.insertRow(row)
            self.rules.setItem(row, 0, QtWidgets.QTableWidgetItem(e.rule.name))
            qty = e.rule.applies_to[0] if e.rule.applies_to else "—"
            self.rules.setItem(row, 1, QtWidgets.QTableWidgetItem(qty))
            self.rules.setItem(row, 2, QtWidgets.QTableWidgetItem(
                f"{e.limit_pct:.1f} %" if e.limit_pct is not None else "—"))
            self.rules.setItem(row, 3, QtWidgets.QTableWidgetItem(
                str(sum(1 for x in failing if x.rule is e.rule))))

        self.worst.clear()
        worst = sorted(evals, key=lambda e: (e.severity or -1), reverse=True)[:6]
        for e in worst:
            sev = f"{e.severity:.2f}" if e.severity is not None else "NA"
            item = QtWidgets.QListWidgetItem(
                f"{'▲ FAIL' if e.fail else '     '}  {sev}×  inst {e.instance_id}"
            )
            if e.fail:
                item.setForeground(QtGui.QColor("#FF7070"))
            self.worst.addItem(item)
