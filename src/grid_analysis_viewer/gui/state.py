"""View and selection state for the Grid Analysis Viewer.

Implements the set model of chapter 4: D (all instances) ⊇ F (filter) ⊇ Sel
(select), with the active set A = Sel when select is active else F, minus NA
instances. Everything the GUI displays is computed from A and the current view.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class View:
    result_id: str = "dyn"
    window: Optional[str] = None      # e.g. "WIN" or None for static
    metric: str = "EFF"               # "EFF" | "PWR" | "GND" | a field name

    @classmethod
    def for_signoff(cls, run) -> "View":
        """The view a run opens on: the signoff result's first window, EFF (3.4)."""
        from grid_analysis_viewer.core.eval import signoff_ref
        ref = signoff_ref(run)
        if ref is None:
            return cls()
        return cls(result_id=ref.id, window=ref.windows[0]["name"] if ref.windows else None)
    color_mode: str = "Signoff"       # "Signoff" | "Ramp" | "Bands"
    readout_mv: bool = False          # % (mV) vs %


@dataclass
class SelectionState:
    # The three sets, as instance id sets.
    D: set[int] = field(default_factory=set)
    F: set[int] = field(default_factory=set)
    Sel: set[int] = field(default_factory=set)
    select_active: bool = False       # True when SELECT has chips
    pinned: Optional[int] = None      # pinned instance id, or None

    @property
    def A(self) -> set[int]:
        base = self.Sel if self.select_active else self.F
        return base

    def scoped_label(self) -> str:
        if self.select_active:
            return f"IN SELECTION {len(self.Sel)} of {len(self.F)}"
        if self.F != self.D:
            return f"IN FILTER {len(self.F)} of {len(self.D)}"
        return f"IN DESIGN {len(self.D)}"


@dataclass
class AppState:
    view: View = field(default_factory=lambda: View())
    selection: SelectionState = field(default_factory=SelectionState)
    # Derived, recomputed after evaluation.
    failing: set[int] = field(default_factory=set)
    at_risk: set[int] = field(default_factory=set)
    na: dict[int, str] = field(default_factory=dict)  # instance -> reason
    worst: Optional[int] = None
    worst_severity: Optional[float] = None
