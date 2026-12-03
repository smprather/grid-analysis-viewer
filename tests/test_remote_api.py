"""Tests for the remote-control API (RemoteControl + grab dumper).

Uses a synthetic run bundle and an offscreen QApplication so the GUI can be
constructed headlessly.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json
import pathlib
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from PyQt6 import QtWidgets

from grid_analysis_viewer.core.model import Run
from grid_analysis_viewer.core.reader import load_bundle
from grid_analysis_viewer.gui.app import MainWindow
from grid_analysis_viewer.remote.api import RemoteControl


# --------------------------------------------------------------------------- #
# bundle builder
# --------------------------------------------------------------------------- #

def _table(columns: dict[str, list]) -> pa.Table:
    arrays = []
    for values in columns.values():
        arrays.append(pa.array(values))
    return pa.table(dict(zip(columns.keys(), arrays)))


def make_bundle(tmp_path) -> str:
    """Minimal run bundle: 3 instances, 3 arcs on VDD_CORE, one dyn result."""
    bdir = pathlib.Path(tmp_path) / "bundle"
    bdir.mkdir()

    instances = [
        {"instance_id": 0, "name": "i0", "master": "INV", "x_um": 10.0, "y_um": 10.0},
        {"instance_id": 1, "name": "i1", "master": "INV", "x_um": 40.0, "y_um": 10.0},
        {"instance_id": 2, "name": "i2", "master": "BUF", "x_um": 70.0, "y_um": 10.0},
    ]
    masters = [
        {
            "name": "INV",
            "classes": ["logic"],
            "attributes": ["stdcell"],
            "pg_pins": [
                {"pin": "VDD", "use": "power", "role": "primary"},
                {"pin": "VSS", "use": "ground", "role": None},
            ],
        },
        {
            "name": "BUF",
            "classes": ["logic"],
            "attributes": ["stdcell"],
            "pg_pins": [
                {"pin": "VDD", "use": "power", "role": "primary"},
                {"pin": "VSS", "use": "ground", "role": None},
            ],
        },
    ]
    arcs = [
        {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        {"instance_id": 1, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        {"instance_id": 2, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
    ]

    manifest = {
        "format": "gav-run/1",
        "run": {"name": "remote_test", "design": "remote_design",
                "created": "2026-01-01T00:00:00Z", "producer": "test"},
        "design_files": {"def": "design.def", "lef": ["cells.lef"], "tech_lef": "tech.lef"},
        "supplies": [
            {"net": "VDD_CORE", "kind": "power", "nominal_v": 0.750, "nominal_source": "run.log:1"},
            {"net": "VSS", "kind": "ground", "nominal_source": "run.log:2"},
        ],
        "tables": {
            "instances": "instances.parquet",
            "masters": "masters.parquet",
            "arcs": "arcs.parquet",
            "pads": "pads.parquet",
            "switches": "switches.parquet",
            "traces": "traces.parquet",
        },
        "results": [
            {"id": "dyn", "kind": "ir_dynamic", "label": "Dynamic IR", "signoff": True,
             "carrier": "arc", "file": "dyn.parquet",
             "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}]},
        ],
        "traces": {"basis": "static"},
    }
    with open(bdir / "manifest.json", "w") as fh:
        json.dump(manifest, fh)

    def write(name, table):
        pq.write_table(table, bdir / name)

    write("instances.parquet", _table({
        "instance_id": [i["instance_id"] for i in instances],
        "name": [i["name"] for i in instances],
        "master": [i["master"] for i in instances],
        "x_um": [i["x_um"] for i in instances],
        "y_um": [i["y_um"] for i in instances],
    }))
    write("masters.parquet", _table({
        "name": [m["name"] for m in masters],
        "classes": [m["classes"] for m in masters],
        "attributes": [m["attributes"] for m in masters],
        "pg_pins": [m["pg_pins"] for m in masters],
    }))
    write("arcs.parquet", _table({
        "instance_id": [a["instance_id"] for a in arcs],
        "power_pin": [a["power_pin"] for a in arcs],
        "power_net": [a["power_net"] for a in arcs],
        "ground_pin": [a["ground_pin"] for a in arcs],
    }))
    for empty in ("pads.parquet", "switches.parquet", "traces.parquet"):
        write(empty, _table({}))

    # dyn result: column "eff_v" (static view) and "WIN.eff_v" (WIN window).
    # i0 = 50% severity (fail at 10% limit), i1 = 200% severity, i2 = no data.
    write("dyn.parquet", _table({
        "arc_id": [0, 1, 2],
        "eff_v": [0.375, 1.5, None],
        "WIN.eff_v": [0.375, 1.5, None],
    }))

    return str(bdir)


# --------------------------------------------------------------------------- #
# fixtures
# --------------------------------------------------------------------------- #

@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication([])


@pytest.fixture
def api(app):
    with tempfile.TemporaryDirectory() as tmp:
        bundle_dir = make_bundle(tmp)
        bundle = load_bundle(bundle_dir)
        run = Run.from_bundle(bundle)
        window = MainWindow(run)
        api = RemoteControl(window)
        # Use WIN window so the default rule (10% on WIN·EFF) applies.
        api.set_view(window="WIN")
        yield api
        window.close()


# --------------------------------------------------------------------------- #
# status / run
# --------------------------------------------------------------------------- #

def test_get_status_no_run(app):
    window = MainWindow.__new__(MainWindow)
    window.run = None
    window.state = type("S", (), {"view": None, "selection": None})()
    api = RemoteControl(window)
    status = api.get_status()
    assert status["run_loaded"] is False


def test_get_run_info(api):
    info = api.get_run_info()
    assert info["format"] == "gav-run/1"
    assert info["design"] == "remote_design"
    assert info["producer"] == "test"
    assert info["instances"] == 3
    assert info["arcs"] == 3
    assert info["signoff_result_id"] == "dyn"
    assert info["ground_net"] == "VSS"
    assert info["nominal_by_net"]["VDD_CORE"] == 0.75


def test_get_view_defaults(api):
    view = api.get_view()
    assert view["result_id"] == "dyn"
    assert view["window"] == "WIN"
    assert view["metric"] == "EFF"
    assert view["color_mode"] == "Signoff"
    assert view["readout_mv"] is False


def test_set_view(api):
    out = api.set_view(metric="PWR", color_mode="Ramp")
    assert out["metric"] == "PWR"
    assert out["color_mode"] == "Ramp"
    assert api.get_view()["metric"] == "PWR"

    with pytest.raises(ValueError):
        api.set_view(bogus=1)


# --------------------------------------------------------------------------- #
# selection
# --------------------------------------------------------------------------- #

def test_get_selection_defaults(api):
    sel = api.get_selection()
    assert sel["D"] == [0, 1, 2]
    assert sel["F"] == [0, 1, 2]
    assert sel["Sel"] == []          # Sel starts empty; select_active False
    assert sel["select_active"] is False
    assert sel["pinned"] is None
    assert sel["A"] == [0, 1, 2]     # A = F when not in selection mode


def test_set_selection(api):
    out = api.set_selection(D=[0, 1, 2], F=[0, 1], Sel=[1], select_active=True)
    assert out["Sel"] == [1]
    assert out["select_active"] is True
    assert out["A"] == [1]
    assert out["F"] == [0, 1]


def test_set_filter_and_select(api):
    api.set_filter([0, 2])
    assert api.get_selection()["F"] == [0, 2]

    api.set_select([1])
    sel = api.get_selection()
    assert sel["Sel"] == [1] and sel["select_active"] is True and sel["A"] == [1]

    api.clear_select()
    sel = api.get_selection()
    assert sel["select_active"] is False and sel["A"] == [0, 2]


def test_pin_unpin(api):
    api.pin(2)
    assert api.get_selection()["pinned"] == 2
    api.unpin()
    assert api.get_selection()["pinned"] is None


# --------------------------------------------------------------------------- #
# evaluation / verdict / hotspots
# --------------------------------------------------------------------------- #

def test_reevaluate(api):
    out = api.reevaluate()
    assert out["reevaluated"] is True
    assert out["eval_count"] == 3
    assert out["failing"] == [0, 1]   # both i0 and i1 exceed the 10% limit
    assert out["worst"] == 1          # i1 severity 20 > i0 severity 5
    assert out["worst_severity"] == pytest.approx(20.0)


def test_get_evals(api):
    evals = api.get_evals()
    assert len(evals) == 3
    by_inst = {e["instance_id"]: e for e in evals}
    assert by_inst[0]["fail"] is True
    assert by_inst[0]["severity"] == pytest.approx(5.0)
    assert by_inst[1]["fail"] is True
    assert by_inst[1]["severity"] == pytest.approx(20.0)
    assert by_inst[2]["na_reason"] == "no data"


def test_get_verdict(api):
    verdict = api.get_verdict()
    assert verdict["status"] == "FAIL"
    assert verdict["failing_instances"] == 2
    assert verdict["total_instances"] == 3
    assert verdict["unknown_arcs"] == [2]
    assert verdict["chip"] == "▲ FAIL 2 · 1 no data"   # the header chip's text


def test_get_hotspots(api):
    hotspots = api.get_hotspots(radius_um=50.0, min_members=1)
    assert isinstance(hotspots, list)


def test_get_canvas_state(api):
    canvas = api.get_canvas_state()
    assert "scale" in canvas and "offset" in canvas
    assert "die_rect" in canvas
    assert canvas["eval_count"] == 3


# --------------------------------------------------------------------------- #
# grabs
# --------------------------------------------------------------------------- #

def test_grab_full(tmp_path, api):
    out = api.grab(kind="full", grab_dir=tmp_path)
    assert out["kind"] == "full"
    assert set(out["parts"]) == {
        "view", "selection", "evals", "verdict", "hotspots", "canvas", "run"
    }
    assert os.path.isabs(out["path"])
    assert os.path.exists(out["path"])
    assert out["size_bytes"] > 0
    assert "grab_id" in out and "created_at" in out
    assert set(out["data"].keys()) == {
        "view", "selection", "evals", "verdict", "hotspots", "canvas", "run"
    }


def test_grab_partial(tmp_path, api):
    out = api.grab(kind="partial", parts=("view", "selection"), grab_dir=tmp_path)
    assert out["kind"] == "partial"
    assert out["parts"] == ["view", "selection"]
    assert set(out["data"].keys()) == {"view", "selection"}

    with pytest.raises(ValueError):
        api.grab(kind="partial", parts=())
    with pytest.raises(ValueError):
        api.grab(kind="partial", parts=("bogus",))
    with pytest.raises(ValueError):
        api.grab(kind="weird")


def test_list_and_clear_grabs(api, tmp_path):
    api.grab(kind="full", grab_dir=tmp_path)
    assert len(api.grab.list_grabs()) >= 1
    count = api.grab.clear_grabs()
    assert count >= 1
    assert api.grab.list_grabs() == []


# --------------------------------------------------------------------------- #
# edge cases
# --------------------------------------------------------------------------- #

def test_no_run_queries():
    window = MainWindow.__new__(MainWindow)
    window.run = None
    from grid_analysis_viewer.gui.state import AppState
    window.state = AppState()
    from grid_analysis_viewer.gui.canvas import MapCanvas
    window.canvas = MapCanvas(window.state, window.run)
    no_run_api = RemoteControl(window)
    with pytest.raises(RuntimeError, match="no run bundle loaded"):
        no_run_api.get_run_info()

    with pytest.raises(RuntimeError):
        no_run_api.get_evals()
