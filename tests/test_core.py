"""Tests for the core engine (reader, model, evaluation).

Builds tiny synthetic run bundles in ``tmp_path`` and exercises the evaluation
engine end to end.
"""

from __future__ import annotations

import json
import pathlib
import tempfile

import pytest
import pyarrow as pa
import pyarrow.parquet as pq

from grid_analysis_viewer.core.reader import load_bundle
from grid_analysis_viewer.core.model import Run
from grid_analysis_viewer.core.eval import (
    Rule,
    RuleSet,
    default_rule_set,
    evaluate_view,
    design_verdict,
    cluster_hotspots,
)


def _table(columns: dict[str, list]) -> pa.Table:
    arrays = []
    for name, values in columns.items():
        if name == "pg_pins":
            arrays.append(
                pa.array(
                    values,
                    type=pa.list_(
                        pa.struct(
                            [
                                pa.field("pin", pa.string()),
                                pa.field("use", pa.string()),
                                pa.field("role", pa.string()),
                            ]
                        )
                    ),
                )
            )
        else:
            arrays.append(pa.array(values))
    return pa.table(dict(zip(columns.keys(), arrays)))


def make_bundle(tmp_path, instances, masters, arcs, pads=None,
                switches=None, traces=None, supplies=None, results=None):
    """Write a minimal run bundle and return its directory."""
    bdir = pathlib.Path(tmp_path) / "bundle"
    bdir.mkdir()

    results_spec = results or [
        {"id": "dyn", "kind": "ir_dynamic", "label": "Dynamic IR", "signoff": True,
         "carrier": "arc", "file": "dyn.parquet",
         "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}]},
    ]
    manifest = {
        "format": "gav-run/1",
        "run": {"name": "test_run", "design": "test_design",
                "created": "2026-01-01T00:00:00Z",
                "producer": "test"},
        "design_files": {"def": "design.def", "lef": ["cells.lef"], "tech_lef": "tech.lef"},
        "supplies": supplies or [
            {"net": "VDD_CORE", "kind": "power", "nominal_v": 0.750, "nominal_source": "run.log:1"},
            {"net": "VDD_SRAM", "kind": "power", "nominal_v": 0.850, "nominal_source": "run.log:3"},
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
        "results": results_spec,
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
        "x_um": [i.get("x_um") for i in instances],
        "y_um": [i.get("y_um") for i in instances],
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
    if pads is not None:
        write("pads.parquet", _table({
            "name": [p["name"] for p in pads],
            "net": [p["net"] for p in pads],
            "layer": [p.get("layer", "M1") for p in pads],
            "x_um": [p.get("x_um", 0.0) for p in pads],
            "y_um": [p.get("y_um", 0.0) for p in pads],
        }))
    if switches is not None:
        write("switches.parquet", _table({
            "instance": [s["instance"] for s in switches],
            "switched_net": [s["switched_net"] for s in switches],
            "parent_net": [s["parent_net"] for s in switches],
            "state": [s.get("state", "on") for s in switches],
        }))
    if traces is not None:
        write("traces.parquet", _table({
            "trace_id": [t["trace_id"] for t in traces],
            "instance_id": [t["instance_id"] for t in traces],
            "pin": [t["pin"] for t in traces],
            "source": [t.get("source", "pad") for t in traces],
            "seq": [t["seq"] for t in traces],
            "type": [t["type"] for t in traces],
            "layer": [t.get("layer") for t in traces],
            "net": [t.get("net") for t in traces],
            "x1_um": [t.get("x1_um") for t in traces],
            "y1_um": [t.get("y1_um") for t in traces],
            "x2_um": [t.get("x2_um") for t in traces],
            "y2_um": [t.get("y2_um") for t in traces],
            "width_um": [t.get("width_um") for t in traces],
            "cuts": [t.get("cuts") for t in traces],
        }))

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
            # null_arcs: {arc_id: na_reason or None} writes nulls in every value column.
            null_arcs = {int(k): v for k, v in (res.get("null_arcs") or {}).items()}
            for aid in null_arcs:
                for col in cols:
                    cols[col][aid] = None
            # omit_arcs: arcs that get no row at all.
            omit = {int(a) for a in res.get("omit_arcs") or []}
            keep = [aid for aid in range(len(arcs)) if aid not in omit]
            table = {"arc_id": keep, **{c: [v[aid] for aid in keep] for c, v in cols.items()}}
            if any(r is not None for r in null_arcs.values()):
                table["na_reason"] = [null_arcs.get(aid) for aid in keep]
            out_path = bdir / res["file"]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            write(str(out_path), _table(table))
    return str(bdir)


def load_run(tmp_path, instances, masters, arcs, **kw):
    bdir = make_bundle(tmp_path, instances, masters, arcs, **kw)
    bundle = load_bundle(bdir)
    return Run.from_bundle(bundle)


def test_evaluation_pass_and_fail():
    """Two arcs: one passes, one fails; verdict is FAIL."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        instances = [
            {"instance_id": 0, "name": "top/i0", "master": "INV_X1",
             "x_um": 10.0, "y_um": 10.0},
            {"instance_id": 1, "name": "top/i1", "master": "INV_X1",
             "x_um": 40.0, "y_um": 10.0},
        ]
        masters = [
            {"name": "INV_X1", "classes": ["logic"], "attributes": [],
             "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                         {"pin": "VSS", "use": "ground", "role": None}]},
        ]
        arcs = [
            {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
            {"instance_id": 1, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        ]
        # nominal 0.750 V. i0: 5% drop -> severity 0.83 passes (limit 6%). i1: 9% drop -> 1.5 fails.
        arc_values = {
            0: {"WIN.pwr_v": 0.0375, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0375},   # 5 %
            1: {"WIN.pwr_v": 0.0675, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0675},   # 9 %
        }
        run = load_run(tmp_path, instances, masters, arcs,
                       results=[{"id": "dyn", "kind": "ir_dynamic", "label": "Dyn",
                                 "signoff": True, "carrier": "arc",
                                 "file": "dyn.parquet",
                                 "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
                                 "arc_values": arc_values}])

        rules = RuleSet(rules=[Rule(name="default", applies_to=["WIN·EFF"], limit_pct=6.0)])
        evals = evaluate_view(run, "dyn", "WIN", "EFF", rules, [0, 1])
        assert len(evals) == 2
        assert evals[0].fail is False
        assert evals[1].fail is True
        assert evals[0].severity == pytest.approx(0.05 / 0.06)
        assert evals[1].severity == pytest.approx(0.09 / 0.06)

        verdict = design_verdict(run, "dyn", "WIN", "EFF", [0, 1], evals)
        assert verdict.status == "FAIL"
        assert verdict.failing_instances == 1
        assert verdict.total_instances == 2
        assert verdict.worst_severity == pytest.approx(1.5)


def test_arc_at_limit_passes():
    """An arc exactly at its limit passes (fail needs strictly greater)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        instances = [
            {"instance_id": 0, "name": "top/i0", "master": "INV_X1",
             "x_um": 10.0, "y_um": 10.0},
        ]
        masters = [
            {"name": "INV_X1", "classes": ["logic"], "attributes": [],
             "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                         {"pin": "VSS", "use": "ground", "role": None}]},
        ]
        arcs = [
            {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        ]
        # 8% drop, limit 8% -> exactly at limit -> passes; not at_risk either (s == 1.0 not > g).
        arc_values = {0: {"WIN.pwr_v": 0.06, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.06}}
        run = load_run(tmp_path, instances, masters, arcs,
                       results=[{"id": "dyn", "kind": "ir_dynamic", "label": "Dyn",
                                 "signoff": True, "carrier": "arc",
                                 "file": "dyn.parquet",
                                 "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
                                 "arc_values": arc_values}])

        rules = default_rule_set()
        evals = evaluate_view(run, "dyn", "WIN", "EFF", rules, [0])
        assert evals[0].fail is False
        assert evals[0].at_risk is False  # severity exactly 1.0, not > guard band 0.9


def test_arc_at_risk():
    """An arc with severity strictly between guard band and 1.0 is at risk."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        instances = [
            {"instance_id": 0, "name": "top/i0", "master": "INV_X1",
             "x_um": 10.0, "y_um": 10.0},
        ]
        masters = [
            {"name": "INV_X1", "classes": ["logic"], "attributes": [],
             "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                         {"pin": "VSS", "use": "ground", "role": None}]},
        ]
        arcs = [
            {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        ]
        # 9.5% drop, limit 10% -> severity 0.95 -> at risk.
        arc_values = {0: {"WIN.pwr_v": 0.07125, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.07125}}
        run = load_run(tmp_path, instances, masters, arcs,
                       results=[{"id": "dyn", "kind": "ir_dynamic", "label": "Dyn",
                                 "signoff": True, "carrier": "arc",
                                 "file": "dyn.parquet",
                                 "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
                                 "arc_values": arc_values}])

        rules = default_rule_set()
        evals = evaluate_view(run, "dyn", "WIN", "EFF", rules, [0])
        assert evals[0].fail is False
        assert evals[0].at_risk is True


def test_hotspot_clustering_same_net_only():
    """Failing instances cluster only within the same supply net and radius."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        instances = [
            {"instance_id": 0, "name": "top/a0", "master": "INV_X1", "x_um": 0.0, "y_um": 0.0},
            {"instance_id": 1, "name": "top/a1", "master": "INV_X1", "x_um": 10.0, "y_um": 0.0},
            {"instance_id": 2, "name": "top/a2", "master": "INV_X1", "x_um": 100.0, "y_um": 0.0},
            {"instance_id": 3, "name": "top/b0", "master": "INV_X1", "x_um": 0.0, "y_um": 0.0},
        ]
        masters = [
            {"name": "INV_X1", "classes": ["logic"], "attributes": [],
             "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                         {"pin": "VSS", "use": "ground", "role": None}]},
        ]
        arcs = [
            {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
            {"instance_id": 1, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
            {"instance_id": 2, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
            {"instance_id": 3, "power_pin": "VDD", "power_net": "VDD_SRAM", "ground_pin": "VSS"},
        ]
        # All fail (limit 5%, all at 13.3% on VDD_CORE; b0 on VDD_SRAM at 11.8%).
        full_core = {"WIN.pwr_v": 0.1, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.1}
        full_sram = {"WIN.pwr_v": 0.1, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.1}
        arc_values = {0: dict(full_core), 1: dict(full_core), 2: dict(full_core),
                      3: dict(full_sram)}
        run = load_run(tmp_path, instances, masters, arcs,
                       results=[{"id": "dyn", "kind": "ir_dynamic", "label": "Dyn",
                                 "signoff": True, "carrier": "arc",
                                 "file": "dyn.parquet",
                                 "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
                                 "arc_values": arc_values}])

        rules = RuleSet(rules=[Rule(name="default", applies_to=["WIN·EFF"], limit_pct=5.0)])
        evals = evaluate_view(run, "dyn", "WIN", "EFF", rules, [0, 1, 2, 3])
        hotspots = cluster_hotspots(run, evals, radius_um=20.0, min_members=1)
        assert len(hotspots) == 3
        core = [h for h in hotspots if h.supply_net == "VDD_CORE"]
        sram = [h for h in hotspots if h.supply_net == "VDD_SRAM"]
        assert len(core) == 2
        assert {len(h.members) for h in core} == {2, 1}
        assert len(sram) == 1 and len(sram[0].members) == 1


# --------------------------------------------------------------------------- #
# Evidence and the four verdict states (spec 3.3 and 3.8)
# --------------------------------------------------------------------------- #

from grid_analysis_viewer.core import eval as ev

PASS_RULES = RuleSet(rules=[Rule(name="default", applies_to=["WIN·EFF"], limit_pct=10.0)])
INV = {"name": "INV_X1", "classes": ["logic"], "attributes": [],
       "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                   {"pin": "VSS", "use": "ground", "role": None}]}


def _evidence_run(tmp_path, n=3, arc_nets=None, supplies=None, arc_values=None, **result_kw):
    """n single-arc instances, each at 5 % of a 0.750 V nominal unless arc_values says otherwise."""
    instances = [{"instance_id": i, "name": f"top/i{i}", "master": "INV_X1",
                  "x_um": 10.0 + 30.0 * i, "y_um": 10.0} for i in range(n)]
    nets = arc_nets or ["VDD_CORE"] * n
    arcs = [{"instance_id": i, "power_pin": "VDD", "power_net": nets[i], "ground_pin": "VSS"}
            for i in range(n)]
    values = {i: {"WIN.pwr_v": 0.0375, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0375} for i in range(n)}
    values.update(arc_values or {})
    result = {"id": "dyn", "kind": "ir_dynamic", "label": "Dyn", "signoff": True,
              "carrier": "arc", "file": "dyn.parquet",
              "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
              "arc_values": values, **result_kw}
    return load_run(tmp_path, instances, [INV], arcs, supplies=supplies, results=[result])


def _verdict(run, rules=PASS_RULES):
    arc_ids = list(range(len(run.arcs)))
    evals = evaluate_view(run, "dyn", "WIN", "EFF", rules, arc_ids)
    return evals, design_verdict(run, "dyn", "WIN", "EFF", arc_ids, evals,
                                 unknown_policy=rules.unknown_policy)


def test_complete_evidence_passes(tmp_path):
    _, verdict = _verdict(_evidence_run(tmp_path))
    assert verdict.status == "PASS"
    assert ev.verdict_chip_text(verdict) == "✓ PASS"


def test_na_reasons_come_from_the_run(tmp_path):
    """A missing row and a null without a reason are `no data`; a reason the run gives is kept."""
    run = _evidence_run(tmp_path, n=4, omit_arcs=[1], null_arcs={2: None, 3: "no_activity"})
    evals, _ = _verdict(run)
    assert [e.na_reason for e in evals] == [None, "no data", "no data", "no activity"]


def test_unknown_arcs_make_the_verdict_incomplete(tmp_path):
    _, verdict = _verdict(_evidence_run(tmp_path, omit_arcs=[2]))
    assert verdict.status == "INCOMPLETE"
    assert verdict.unknown_arcs == [2]
    assert ev.verdict_chip_text(verdict) == "⚠ INCOMPLETE · 1 no data"


def test_unknown_policy_fail_counts_unknowns_as_failing(tmp_path):
    rules = RuleSet(rules=PASS_RULES.rules, unknown_policy="fail")
    _, verdict = _verdict(_evidence_run(tmp_path, omit_arcs=[2]), rules)
    assert verdict.status == "FAIL"
    assert verdict.failing_instances == 1
    assert ev.verdict_chip_text(verdict) == "▲ FAIL 1 · 1 no data"


def test_unconnected_arcs_fail_the_run(tmp_path):
    _, verdict = _verdict(_evidence_run(tmp_path, null_arcs={1: "unconnected"}))
    assert verdict.status == "FAIL"
    assert verdict.disconnected_arcs == [1]
    assert verdict.failing_instances == 0
    assert ev.verdict_chip_text(verdict) == "▲ FAIL · 1 disconnected"


def test_off_supply_is_excluded_not_unknown(tmp_path):
    supplies = [
        {"net": "VDD_CORE", "kind": "power", "nominal_v": 0.750, "nominal_source": "run.log:1"},
        {"net": "VDD_SW", "kind": "power", "parent": "VDD_CORE", "state": "off"},
        {"net": "VSS", "kind": "ground", "nominal_source": "run.log:2"},
    ]
    run = _evidence_run(tmp_path, arc_nets=["VDD_CORE", "VDD_CORE", "VDD_SW"],
                        supplies=supplies, omit_arcs=[2])
    evals, verdict = _verdict(run)
    assert evals[2].na_reason == "off"
    assert verdict.status == "PASS"
    assert ev.verdict_chip_text(verdict) == "✓ PASS · VDD_SW off (1 pin not evaluated)"


def test_failing_figure_counts_instances_not_arcs(tmp_path):
    dual = {"name": "DUAL_X1", "classes": ["memory"], "attributes": [],
            "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                        {"pin": "VDDA", "use": "power", "role": "array"},
                        {"pin": "VSS", "use": "ground", "role": None}]}
    instances = [{"instance_id": 0, "name": "top/m0", "master": "DUAL_X1",
                  "x_um": 10.0, "y_um": 10.0}]
    arcs = [
        {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        {"instance_id": 0, "power_pin": "VDDA", "power_net": "VDD_SRAM", "ground_pin": "VSS"},
    ]
    over = {"WIN.pwr_v": 0.2, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.2}   # > 20 % of either nominal
    result = {"id": "dyn", "kind": "ir_dynamic", "label": "Dyn", "signoff": True,
              "carrier": "arc", "file": "dyn.parquet",
              "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
              "arc_values": {0: over, 1: over}}
    run = load_run(tmp_path, instances, [dual], arcs, results=[result])
    _, verdict = _verdict(run)
    assert verdict.status == "FAIL"
    assert verdict.failing_instances == 1
    assert ev.verdict_chip_text(verdict) == "▲ FAIL 1"


def test_run_verdict_covers_every_arc_of_the_inventory(tmp_path):
    """The verdict covers every arc, not only the one a view shows per instance."""
    dual = {"name": "DUAL_X1", "classes": ["memory"], "attributes": [],
            "pg_pins": [{"pin": "VDD", "use": "power", "role": "primary"},
                        {"pin": "VDDA", "use": "power", "role": "array"},
                        {"pin": "VSS", "use": "ground", "role": None}]}
    instances = [{"instance_id": 0, "name": "top/m0", "master": "DUAL_X1",
                  "x_um": 10.0, "y_um": 10.0}]
    arcs = [
        {"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"},
        {"instance_id": 0, "power_pin": "VDDA", "power_net": "VDD_SRAM", "ground_pin": "VSS"},
    ]
    ok = {"WIN.pwr_v": 0.0375, "WIN.gnd_v": 0.0, "WIN.eff_v": 0.0375}
    result = {"id": "dyn", "kind": "ir_dynamic", "label": "Dyn", "signoff": True,
              "carrier": "arc", "file": "dyn.parquet",
              "windows": [{"name": "WIN", "start_s": 1.0e-9, "end_s": 1.1e-9}],
              "arc_values": {0: ok}, "omit_arcs": [1]}
    run = load_run(tmp_path, instances, [dual], arcs, results=[result])
    verdict = ev.run_verdict(run, PASS_RULES)
    assert verdict.status == "INCOMPLETE"
    assert verdict.unknown_arcs == [1]


def test_run_verdict_covers_every_quantity_a_rule_applies_to(tmp_path):
    """A failure in a quantity no view shows still fails the run; nothing about a view enters."""
    run = _evidence_run(tmp_path, arc_values={
        1: {"WIN.pwr_v": 0.0375, "WIN.gnd_v": 0.12, "WIN.eff_v": 0.0375}})   # GND 16 %
    rules = RuleSet(rules=[
        Rule(name="gnd", applies_to=["WIN·GND"], limit_pct=10.0),
        Rule(name="default", applies_to=["WIN·EFF"], limit_pct=10.0),
    ])
    verdict = ev.run_verdict(run, rules)
    assert verdict.status == "FAIL"
    assert verdict.failing_instance_ids == [1]
    assert set(verdict.by_quantity) == {"WIN·GND", "WIN·EFF"}
    assert verdict.by_quantity["WIN·GND"].failing == 1
    assert verdict.by_quantity["WIN·EFF"].failing == 0


def test_default_rule_targets_the_first_window_of_the_signoff_result(tmp_path):
    instances = [{"instance_id": 0, "name": "top/i0", "master": "INV_X1", "x_um": 1.0, "y_um": 1.0}]
    arcs = [{"instance_id": 0, "power_pin": "VDD", "power_net": "VDD_CORE", "ground_pin": "VSS"}]
    result = {"id": "dyn", "kind": "ir_dynamic", "label": "Dyn", "signoff": True,
              "carrier": "arc", "file": "dyn.parquet",
              "windows": [{"name": "W0", "start_s": 0.0, "end_s": 1.0e-9},
                          {"name": "W1", "start_s": 1.0e-9, "end_s": 2.0e-9}]}
    run = load_run(tmp_path, instances, [INV], arcs, results=[result])
    assert default_rule_set(run).rules[-1].applies_to == ["W0·EFF"]
    assert default_rule_set().rules[-1].applies_to == ["WIN·EFF"]
