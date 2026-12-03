"""KPI strip: 40 px row of scope-labelled figures for the active set (chapter 4.6)."""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets


class KPIStrip(QtWidgets.QWidget):
    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.setFixedHeight(40)
        self.setStyleSheet("background: #1B1E24;")

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(16)

        self.scope = QtWidgets.QLabel("IN DESIGN 0")
        self.scope.setStyleSheet("color: #A3A9B5; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.scope)

        self.failing = QtWidgets.QLabel("FAILING 0")
        self.failing.setStyleSheet("color: #A3A9B5; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.failing)

        self.worst = QtWidgets.QLabel("WORST —")
        self.worst.setStyleSheet("color: #E6E8EC; font-size: 11pt; font-weight: 600; font-family: monospace;")
        layout.addWidget(self.worst)

        self.at_risk = QtWidgets.QLabel("AT RISK 0")
        self.at_risk.setStyleSheet("color: #E0A03A; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.at_risk)

        self.stats = QtWidgets.QLabel("P50 —   P99 —   PEAK —")
        self.stats.setStyleSheet("color: #A3A9B5; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.stats)

        self.na = QtWidgets.QLabel("NA 0")
        self.na.setStyleSheet("color: #9AA1AE; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.na)

        layout.addStretch(1)

        self._refresh()

    def _refresh(self):
        s = self.state
        self.scope.setText(s.selection.scoped_label())
        failing = len(s.failing)
        self.failing.setText(f"FAILING {failing}")
        if failing:
            self.failing.setStyleSheet("color: #FF7070; font-size: 9pt; font-weight: 600; font-family: monospace;")
        else:
            self.failing.setStyleSheet("color: #A3A9B5; font-size: 9pt; font-family: monospace;")
        if s.worst_severity is not None:
            self.worst.setText(f"WORST {s.worst_severity:.2f}×  +{(s.worst_severity - 1) * 100:+.2f} %")
        else:
            self.worst.setText("WORST —")
        self.at_risk.setText(f"AT RISK {len(s.at_risk)}")
        self.na.setText(f"NA {len(s.na)}")
