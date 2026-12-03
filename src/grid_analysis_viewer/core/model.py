"""Logical data model for a loaded IR-drop run.

Builds name-based lookups on top of the parquet tables produced by
:mod:`core.reader`. Everything is keyed by run-level stable ids (row indices
within each table), per chapter 10.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .reader import Manifest, RunBundle, Supply


@dataclass
class Instance:
    instance_id: int
    name: str
    master: str
    x_um: float | None = None
    y_um: float | None = None


@dataclass
class MasterPin:
    pin: str
    use: str  # "power" | "ground" | "switched_output"
    role: str | None  # "primary" | "backup" | "secondary" | None (ground pins)


@dataclass
class Master:
    name: str
    classes: list[str]
    attributes: list[str]
    pg_pins: list[MasterPin]


@dataclass
class Arc:
    arc_id: int
    instance_id: int
    power_pin: str
    power_net: str
    ground_pin: str


@dataclass
class Run:
    """A loaded run with derived, query-friendly structure."""

    manifest: Manifest
    bundle: object  # RunBundle

    # Core tables
    instances: list[Instance] = field(default_factory=list)
    masters: dict[str, Master] = field(default_factory=dict)
    arcs: list[Arc] = field(default_factory=list)
    pads: list[dict] = field(default_factory=list)
    switches: list[dict] = field(default_factory=list)
    traces: list[dict] = field(default_factory=list)

    # Derived lookups
    name_to_instance: dict[str, int] = field(default_factory=dict)
    arc_by_instance_pin: dict[tuple[int, str], int] = field(default_factory=dict)
    arcs_by_instance: dict[int, list[int]] = field(default_factory=dict)
    arcs_by_net: dict[str, list[int]] = field(default_factory=dict)
    supply_by_net: dict[str, Supply] = field(default_factory=dict)
    ground_net: str | None = None
    nominal_by_net: dict[str, float] = field(default_factory=dict)
    results: dict[str, object] = field(default_factory=dict)
    signoff_result_id: str | None = None

    # result table -> key-column list -> key-tuple -> row dict
    _row_cache: dict[object, dict[tuple, dict]] = field(default_factory=dict)

    @classmethod
    def from_bundle(cls, bundle: RunBundle) -> "Run":
        m = bundle.manifest

        rows = bundle.instances.to_pylist()
        instances = [
            Instance(
                instance_id=i,
                name=r["name"],
                master=r["master"],
                x_um=r["x_um"],
                y_um=r["y_um"],
            )
            for i, r in enumerate(rows)
        ]

        masters: dict[str, Master] = {}
        for r in bundle.masters.to_pylist():
            pins = [
                MasterPin(pin=p["pin"], use=p["use"], role=p["role"])
                for p in (r["pg_pins"] or [])
            ]
            masters[r["name"]] = Master(
                name=r["name"],
                classes=list(r["classes"] or []),
                attributes=list(r["attributes"] or []),
                pg_pins=pins,
            )

        arcs = []
        for i, r in enumerate(bundle.arcs.to_pylist()):
            arcs.append(
                Arc(
                    arc_id=i,
                    instance_id=int(r["instance_id"]),
                    power_pin=r["power_pin"],
                    power_net=r["power_net"],
                    ground_pin=r["ground_pin"],
                )
            )

        pads = bundle.pads.to_pylist() if bundle.pads is not None else []
        switches = bundle.switches.to_pylist() if bundle.switches is not None else []
        traces = bundle.traces.to_pylist() if bundle.traces is not None else []

        run = cls(
            manifest=m,
            bundle=bundle,
            instances=instances,
            masters=masters,
            arcs=arcs,
            pads=pads,
            switches=switches,
            traces=traces,
            results={r.id: bundle.results[r.id] for r in m.results},
        )

        run._build_lookups()
        return run

    def _build_lookups(self) -> None:
        self.name_to_instance = {inst.name: inst.instance_id for inst in self.instances}

        self.arcs_by_instance = {}
        self.arcs_by_net = {}
        for arc in self.arcs:
            self.arc_by_instance_pin[(arc.instance_id, arc.power_pin)] = arc.arc_id
            self.arcs_by_instance.setdefault(arc.instance_id, []).append(arc.arc_id)
            self.arcs_by_net.setdefault(arc.power_net, []).append(arc.arc_id)

        # Supplies: index by net; derive effective nominals (switched nets inherit).
        self.supply_by_net = {s.net: s for s in self.manifest.supplies}
        self.ground_net = None
        nominal_by_net: dict[str, float] = {}
        power_supplies = [s for s in self.manifest.supplies if s.kind == "power"]
        for s in power_supplies:
            if s.nominal_v is not None:
                nominal_by_net[s.net] = s.nominal_v
        changed = True
        while changed:
            changed = False
            for s in power_supplies:
                if s.net in nominal_by_net:
                    continue
                if s.parent and s.parent in nominal_by_net:
                    nominal_by_net[s.net] = nominal_by_net[s.parent]
                    changed = True
        self.nominal_by_net = nominal_by_net

        for s in self.manifest.supplies:
            if s.kind == "ground":
                self.ground_net = s.net
                break

        # Signoff result: the one marked signoff, else first ir_dynamic, else first ir_static.
        signoff = None
        for r in self.manifest.results:
            if r.signoff and r.kind in ("ir_dynamic", "ir_static"):
                signoff = r.id
                break
        if signoff is None:
            for r in self.manifest.results:
                if r.kind == "ir_dynamic":
                    signoff = r.id
                    break
        if signoff is None:
            for r in self.manifest.results:
                if r.kind == "ir_static":
                    signoff = r.id
                    break
        self.signoff_result_id = signoff

    # ---- value access -------------------------------------------------

    def _key_columns(self, table) -> list[str]:
        names = table.column_names
        if "arc_id" in names:
            return ["arc_id"]
        if "instance_id" in names:
            return ["instance_id"]
        if {"ix", "iy"}.issubset(set(names)):
            return ["ix", "iy"]
        return [names[0]]

    def _row_cache_for(self, table) -> dict[tuple, dict]:
        key = id(table)
        cache = self._row_cache.get(key)
        if cache is None:
            key_cols = self._key_columns(table)
            cache = {tuple(row[c] for c in key_cols): row for row in table.to_pylist()}
            self._row_cache[key] = cache
        return cache

    def result_cell(self, result_id: str, arc_id: int, column: str):
        """Return one raw cell of an arc-carried result table, or None (no table, column or row)."""
        table = self.results.get(result_id)
        if table is None or column not in table.column_names:
            return None
        row = self._row_cache_for(table).get((arc_id,))
        return None if row is None else row.get(column)

    def result_value(self, result_id: str, arc_id: int, column: str) -> float | None:
        """Return a single value cell from an arc-carried result table, or None."""
        v = self.result_cell(result_id, arc_id, column)
        return None if v is None else float(v)

    def result_columns(self, result_id: str) -> list[str]:
        table = self.results.get(result_id)
        return list(table.column_names) if table is not None else []

    def nominal_for_net(self, net: str) -> float | None:
        return self.nominal_by_net.get(net)

    def supply_for_net(self, net: str) -> Supply | None:
        return self.supply_by_net.get(net)
