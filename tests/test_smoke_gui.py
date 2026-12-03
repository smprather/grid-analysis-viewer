"""Headless smoke test: load a synthetic bundle and render the main window."""

from __future__ import annotations

import json
import pathlib
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from PyQt6 import QtGui, QtWidgets
from ir_drop_viewer_gui_review.core.reader import load_bundle
from ir_drop_viewer_gui_review.core.model import Run
from ir_drop_viewer_gui_review.gui.app import MainWindow


def _table(columns: dict[str, list]) -> pa.Table:
    arrays = []
    for name, values in columns.items():
        arrays.append(pa.array(values))
    return pa.table(dict(zip(columns.keys(), arrays)))


def make_bundle(tmp_path, instances, masters, arcs, supplies=None, results=None):
    bdir = pathlib.Path(tmp_path) / "bundle"
    bdir.mkdir()
    results_spec = results or [
        {"id": "dyn", "kind": "ir_dynamic", "label": "Dynamic IR", "signoff": True,
         "carrier": "arc", "file": "dyn.parquet",
         "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}]}
    ]
    manifest = {
        "format": "gav-run/1",
        "run": {"name": "test_run", "design": "test_design",
                "created": "2026-01-01T00:00:00Z", "producer": "test"},
        "design_files": {"def": "d.def", "lef": ["c.lef"], "tech_lef": "t.lef"},
        "supplies": supplies or [
            {"net": "VDD_CORE", "kind": "power", "nominal_v": 0.750},
            {"net": "VSS", "kind": "ground"},
        ],
        "tables": {"instances": "instances.parquet", "masters": "masters.parquet", "arcs": "arcs.parquet"},
        "results": results_spec,
    }
    with open(bdir / "manifest.json", "w") as fh:
        json.dump(manifest, fh)

    def write(name, table):
        pq.write_table(table, bdir / name)

    write("instances.parquet", _table({
        "instance_id": [i["instance_id"] for i in instances],
        "name": [i["name"] for i in instances],
        "master": [i["master"] for i in instances],
        "x_um": [i.get("x_um") for i in instances],
        "y_um": [i.get("y_um") for i in instances],
    }))
    write("masters.parquet", _table({
        "name": [m["name"] for m in masters],
        "classes": [m["classes"] for m in masters],
        "attributes": [m["attributes"] for m in masters],
        "pg_pins": [[] for _ in masters],
    }))
    write("arcs.parquet", _table({
        "instance_id": [a["instance_id"] for a in arcs],
        "power_pin": [a["power_pin"] for a in arcs],
        "power_net": [a["power_net"] for a in arcs],
        "ground_pin": [a["ground_pin"] for a in arcs],
    }))

    rdir = bdir
    for res in results_spec:
        if res["kind"] == "ir_dynamic":
            arc_values = res.get("arc_values") or {}
            cols = {}
            for w in res["windows"]:
                for met in ("pwr", "gnd", "eff"):
                    cols[f"{w['name']}.{met}_v"] = [0.0] * len(arcs)
            for aid, vals in arc_values.items():
                for col, v in vals.items():
                    cols[col][int(aid)] = float(v)
            out = rdir / res["file"]
            out.parent.mkdir(parents=True, exist_ok=True)
            write(str(out), _table({
                "arc_id": list(range(len(arcs))),
                **cols,
            }))
    return str(bdir)
@pytest.fixture(scope="module")
def app():
    from PyQt6 import QtWidgets
    return QtWidgets.QApplication([])


@pytest.mark.gui
def test_headless_render(app):
    with tempfile.TemporaryDirectory() as tmp:
        instances = [
            {"instance_id": 0, "name": "top/i0", "master": "INV_X1", "x_um": 10.0, "y_um": 10.0},
            {"instance_id": 1, "name": "top/i1", "master": "INV_X1", "x_um": 40.0, "y_um": 10.0},
        ]
        masters = [{"name": "INV_X1", "classes": ["logic"], "attributes": [], "pg_pins": []}]
        arcs = [
            {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
            {"instance_id": 1, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        ]
        arc_values = {
            0: {"WIN.pwr_v": 0.0375, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0375},
            1: {"WIN.pwr_v": 0.0675, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0675},
        }
        bdir = make_bundle(tmp, instances, masters, arcs,
                           results=[{"id": "dyn", "kind": "ir_dynamic", "label": "Dyn",
                                     "signoff": True, "carrier": "arc", "file": "dyn.parquet",
                                     "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
                                     "arc_values": arc_values}])

        bundle = load_bundle(bdir)
        run = Run.from_bundle(bundle)

        window = MainWindow(run)
        # Force a paint
        window.canvas.resize(800, 600)
        window.canvas.repaint()
        pix = QtGui.QPixmap(800, 600)
        painter = QtGui.QPainter(pix)
        window.canvas.render(painter)
        painter.end()
        assert not pix.isNull()
        window.close()
