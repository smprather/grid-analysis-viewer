"""Inspector panel: the pinned object's card (chapter 7.3)."""

from __future__ import annotations

from PyQt6 import QtGui, QtWidgets


class Inspector(QtWidgets.QWidget):
    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.evals: list = []

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("INSPECTOR")
        title.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        unpin = QtWidgets.QToolButton()
        unpin.setText("✕")
        unpin.setToolTip("Unpin (Esc)")
        unpin.clicked.connect(self._unpin)
        bar.addWidget(title)
        bar.addStretch(1)
        bar.addWidget(unpin)
        layout.addLayout(bar)

        self.name = QtWidgets.QLabel("Click an instance on the map or in a table to pin it.")
        self.name.setStyleSheet("color: #E6E8EC; font-size: 9pt; font-family: monospace;")
        self.name.setWordWrap(True)
        layout.addWidget(self.name)

        self.master = QtWidgets.QLabel("")
        self.master.setStyleSheet("color: #A3A9B5; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.master)

        self.verdict = QtWidgets.QLabel("")
        self.verdict.setStyleSheet("color: #E6E8EC; font-size: 11pt; font-weight: 600;")
        layout.addWidget(self.verdict)

        self.severity = QtWidgets.QLabel("")
        self.severity.setStyleSheet("color: #A3A9B5; font-size: 10pt; font-family: monospace;")
        layout.addWidget(self.severity)

        self.details = QtWidgets.QLabel("")
        self.details.setStyleSheet("color: #A3A9B5; font-size: 9pt;")
        self.details.setWordWrap(True)
        layout.addWidget(self.details)

        self.copy = QtWidgets.QPushButton("Copy row")
        self.copy.setMaximumWidth(90)
        self.copy.clicked.connect(self._copy_row)
        layout.addWidget(self.copy)

        layout.addStretch(1)

        self._refresh()

    def _unpin(self):
        self.state.selection.pinned = None
        self._refresh()

    def _copy_row(self):
        pass

    def _refresh(self):
        iid = self.state.selection.pinned
        if iid is None:
            self.name.setText("Click an instance on the map or in a table to pin it.")
            self.master.setText("")
            self.verdict.setText("")
            self.severity.setText("")
            self.details.setText("")
            self.copy.setEnabled(False)
            return

        inst = self.run.instances[iid] if 0 <= iid < len(self.run.instances) else None
        if inst is None:
            return
        self.name.setText(inst.name)
        self.master.setText(inst.master)
        self.copy.setEnabled(True)

        # Find this instance's eval in the current view
        evals = self.evals
        e = next((x for x in evals if x.instance_id == iid), None)
        if e is None:
            self.verdict.setText("no value in view")
            self.severity.setText("")
            self.details.setText("")
            return
        # PASS styling belongs to the design verdict alone (3.8): an instance within its limit is
        # neutral, and an unknown one is NA, never a pass.
        if e.fail:
            self.verdict.setText("▲ FAIL")
            self.verdict.setStyleSheet("color: #FF7070; font-size: 11pt; font-weight: 600;")
        elif e.na_reason is not None:
            self.verdict.setText(f"NA · {e.na_reason}")
            self.verdict.setStyleSheet("color: #9AA1AE; font-size: 11pt; font-weight: 600;")
        else:
            self.verdict.setText("within limit")
            self.verdict.setStyleSheet("color: #E6E8EC; font-size: 11pt; font-weight: 600;")
        if e.severity is not None:
            self.severity.setText(f"{e.severity:.2f}×  {e.value_pct:.2f}%  over  {e.limit_pct:.2f}%  ({e.over_limit_pct:+.2f}%)")
        else:
            self.severity.setText(f"NA · {e.na_reason}")
        self.details.setText(
            f"net {self.run.arcs[e.arc_id].power_net}  ·  pin {self.run.arcs[e.arc_id].power_pin}"
        )
