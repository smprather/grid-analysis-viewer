"""Header (40 px): run chip, files, result selector, rules chip, verdict chip, command palette, undo/redo, help."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets


class Header(QtWidgets.QWidget):
    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.setFixedHeight(40)
        self.setStyleSheet("background: #1B1E24; border-bottom: 1px solid #2E333D;")

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(12)

        self.run_chip = QtWidgets.QPushButton("core_tile_top · dynamic_vec  ▾")
        self.run_chip.setFlat(True)
        self.run_chip.setStyleSheet("color: #E6E8EC; font-size: 9pt; text-align: left;")
        self.run_chip.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.run_chip)

        self.files = QtWidgets.QPushButton("Files 3")
        self.files.setFlat(True)
        self.files.setStyleSheet("color: #A3A9B5; font-size: 9pt;")
        self.files.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.files)

        self.result = QtWidgets.QPushButton("Dynamic IR · WIN · EFF  ▾")
        self.result.setFlat(True)
        self.result.setStyleSheet("color: #E6E8EC; font-size: 9pt; text-align: left;")
        self.result.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.result)

        self.rules = QtWidgets.QPushButton("Rules: built-in (1)  ▾")
        self.rules.setFlat(True)
        self.rules.setStyleSheet("color: #A3A9B5; font-size: 9pt; text-align: left;")
        self.rules.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.rules)

        self.verdict = QtWidgets.QPushButton("▲ FAIL 655")
        self.verdict.setFlat(True)
        self.verdict.setStyleSheet("color: #FF7070; font-size: 10pt; font-weight: 600; text-align: left;")
        self.verdict.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.verdict)

        layout.addSpacing(12)

        self.cmd_palette = QtWidgets.QPushButton("⌕ Search  Ctrl+K")
        self.cmd_palette.setFlat(True)
        self.cmd_palette.setStyleSheet("color: #A3A9B5; font-size: 9pt;")
        layout.addWidget(self.cmd_palette)

        self.undo = QtWidgets.QPushButton("↶")
        self.undo.setFlat(True)
        self.undo.setToolTip("Undo (Ctrl+Z)")
        self.undo.setStyleSheet("color: #A3A9B5; font-size: 11pt;")
        layout.addWidget(self.undo)
        self.redo = QtWidgets.QPushButton("↷")
        self.redo.setFlat(True)
        self.redo.setToolTip("Redo (Ctrl+Shift+Z)")
        self.redo.setStyleSheet("color: #A3A9B5; font-size: 11pt;")
        layout.addWidget(self.redo)

        self.help = QtWidgets.QPushButton("?")
        self.help.setFlat(True)
        self.help.setToolTip("Keyboard and mouse reference (F1)")
        self.help.setStyleSheet("color: #A3A9B5; font-size: 11pt;")
        layout.addWidget(self.help)

        layout.addStretch(1)

        self._refresh()

    def _refresh(self):
        v = self.state.view
        self.result.setText(f"{v.result_id} · {v.window or '—'} · {v.metric}  ▾")
