"""Scope bar (34 px): FILTER left, SELECT right, split by a draggable divider (chapter 4.2)."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets


class ScopeBar(QtWidgets.QWidget):
    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.setFixedHeight(34)
        self.setStyleSheet("background: #1B1E24; border-bottom: 1px solid #2E333D;")

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(10)

        self.filter_lbl = QtWidgets.QLabel("FILTER")
        self.filter_lbl.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(self.filter_lbl)

        self.filter_chip = QtWidgets.QLineEdit()
        self.filter_chip.setPlaceholderText("rule = clk_tree  ›  WIN·EFF ≥ 2.0 %   1,842 of 3,867,571")
        self.filter_chip.setStyleSheet("background: #101216; color: #E6E8EC; border: 1px solid #5A6170; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.filter_chip, 1)

        div = QtWidgets.QFrame()
        div.setFrameShape(QtWidgets.QFrame.Shape.VLine)
        div.setStyleSheet("color: #2E333D;")
        layout.addWidget(div)

        self.select_lbl = QtWidgets.QLabel("SELECT")
        self.select_lbl.setStyleSheet("color: #A3A9B5; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(self.select_lbl)

        self.select_chip = QtWidgets.QLineEdit()
        self.select_chip.setPlaceholderText("Box A ∪ B   318   [Keep] [Exclude]")
        self.select_chip.setStyleSheet("background: #101216; color: #E6E8EC; border: 1px solid #5A6170; font-size: 9pt; font-family: monospace;")
        layout.addWidget(self.select_chip, 1)
