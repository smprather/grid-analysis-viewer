"""Run-bundle reader for the Grid Analysis Viewer.

Implements the run-source contract of chapter 10: read ``manifest.json`` and
the Apache Parquet tables of a run bundle, delivering the logical tables the
core engine consumes. Nothing here knows about the GUI.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Optional

import pyarrow.parquet as pq


FORMAT = "gav-run/1"


class RunBundleError(Exception):
    """Raised when a run bundle cannot be read or fails load checks."""


@dataclass
class Supply:
    net: str
    kind: str  # "power" or "ground"
    nominal_v: Optional[float] = None
    nominal_source: Optional[str] = None
    parent: Optional[str] = None
    state: str = "on"
    switch_type: Optional[str] = None
    regions_um: list[list[float]] = field(default_factory=list)


@dataclass
class ResultRef:
    id: str
    kind: str
    label: str
    carrier: str  # "arc" | "instance" | "tile"
    file: str
    signoff: bool = False
    windows: list[dict] = field(default_factory=list)
    tiles: Optional[dict] = None
    fields: list[dict] = field(default_factory=list)


@dataclass
class Manifest:
    format: str
    run_name: str
    design: str
    created: str
    producer: str
    design_files: dict
    supplies: list[Supply]
    tables: dict[str, str]
    results: list[ResultRef]
    traces_basis: Optional[str] = None


@dataclass
class RunBundle:
    """A loaded run bundle: the manifest plus every parquet table."""

    manifest: Manifest
    directory: str
    instances: object  # pyarrow Table
    masters: object
    arcs: object
    pads: object
    switches: object
    feeders: object
    traces: object
    power_groups: object
    waveforms: object
    grid_stats: object
    results: dict[str, object]  # result id -> pyarrow Table


def _read_table(directory: str, name: str, path: str, required: bool):
    full = path if os.path.isabs(path) else os.path.join(directory, path)
    if not os.path.exists(full):
        if required:
            raise RunBundleError(f"missing required table {name}: {full}")
        return None
    return pq.read_table(full)


def load_bundle(directory: str) -> RunBundle:
    """Load a run bundle from ``directory``.

    Raises :class:`RunBundleError` on any structural problem the viewer can
    detect from the manifest and table headers.
    """
    manifest_path = os.path.join(directory, "manifest.json")
    if not os.path.exists(manifest_path):
        raise RunBundleError(f"no manifest.json in {directory}")

    with open(manifest_path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)

    if raw.get("format") != FORMAT:
        raise RunBundleError(f"unsupported bundle format {raw.get('format')!r}")

    run = raw.get("run", {})
    design_files = raw.get("design_files", {})
    supplies_raw = raw.get("supplies", [])
    supplies = [
        Supply(
            net=s["net"],
            kind=s["kind"],
            nominal_v=s.get("nominal_v"),
            nominal_source=s.get("nominal_source"),
            parent=s.get("parent"),
            state=s.get("state", "on"),
            switch_type=s.get("switch_type"),
            regions_um=s.get("regions_um", []) or [],
        )
        for s in supplies_raw
    ]

    results_raw = raw.get("results", [])
    results = []
    for r in results_raw:
        results.append(
            ResultRef(
                id=r["id"],
                kind=r["kind"],
                label=r.get("label", r["id"]),
                carrier=r["carrier"],
                file=r["file"],
                signoff=bool(r.get("signoff")),
                windows=r.get("windows", []),
                tiles=r.get("tiles"),
                fields=r.get("fields", []),
            )
        )

    tables = raw.get("tables", {})

    instances = _read_table(directory, "instances", tables["instances"], True)
    masters = _read_table(directory, "masters", tables["masters"], True)
    arcs = _read_table(directory, "arcs", tables["arcs"], True)
    pads = _read_table(directory, "pads", tables.get("pads", "pads.parquet"), False)
    switches = _read_table(directory, "switches", tables.get("switches", "switches.parquet"), False)
    feeders = _read_table(directory, "feeders", tables.get("feeders", "feeders.parquet"), False)
    traces = _read_table(directory, "traces", tables.get("traces", "traces.parquet"), False)
    power_groups = _read_table(directory, "power_groups", tables.get("power_groups", "power_groups.parquet"), False)
    waveforms = _read_table(directory, "waveforms", tables.get("waveforms", "waveforms.parquet"), False)
    grid_stats = _read_table(directory, "grid_stats", tables.get("grid_stats", "grid_stats.parquet"), False)

    result_tables: dict[str, object] = {}
    for r in results:
        result_tables[r.id] = _read_table(directory, f"result {r.id}", r.file, True)

    manifest = Manifest(
        format=raw["format"],
        run_name=run["name"],
        design=run["design"],
        created=run.get("created", ""),
        producer=run.get("producer", ""),
        design_files=design_files,
        supplies=supplies,
        tables=tables,
        results=results,
        traces_basis=raw.get("traces", {}).get("basis") if raw.get("traces") else None,
    )

    return RunBundle(
        manifest=manifest,
        directory=directory,
        instances=instances,
        masters=masters,
        arcs=arcs,
        pads=pads,
        switches=switches,
        feeders=feeders,
        traces=traces,
        power_groups=power_groups,
        waveforms=waveforms,
        grid_stats=grid_stats,
        results=result_tables,
    )
