"""Signoff evaluation for a loaded IR-drop run.

Implements chapter 3: severity ``s = value / limit`` (both in %), the single
fail predicate ``value > limit + 1e-6``, AT RISK (``g < s <= 1``), over-limit
amounts, the rule set with first-match/strictest resolution, the design verdict
matrix, and hotspot clustering.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

EPS = 1e-6  # percent; an arc exactly at its limit passes


# --------------------------------------------------------------------------- #
# Rules
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Rule:
    name: str
    cell: Optional[list[str]] = None           # glob patterns (ORed)
    instance_path: Optional[list[str]] = None
    power_net: Optional[list[str]] = None      # net names; children included
    cell_class: Optional[list[str]] = None
    pin_role: Optional[list[str]] = None
    applies_to: list[str] = field(default_factory=list)  # e.g. ["WIN·EFF"]
    limit_pct: float = 0.0
    enabled: bool = True


@dataclass
class RuleSet:
    rules: list[Rule]
    resolution: str = "first match"   # "first match" | "strictest match"
    guard_band: float = 0.9
    unknown_policy: str = "na"        # how arcs without a limit are treated


def default_rule_set() -> RuleSet:
    """Built-in rule set: one ``default`` rule at 10% on WIN·EFF."""
    return RuleSet(
        rules=[Rule(name="default", applies_to=["WIN·EFF"], limit_pct=10.0)],
        resolution="first match",
        guard_band=0.9,
    )


def _glob_regex(pat: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(pat):
        c = pat[i]
        if c == "*":
            out.append(".*")
        elif c == "?":
            out.append(".")
        elif c == "[":
            j = pat.find("]", i + 1)
            out.append(pat[i : j + 1] if j != -1 else r"\[")
            i = j
        else:
            import re as _re
            out.append(_re.escape(c))
        i += 1
    return "(?:" + "".join(out) + ")"


def matches_selector(rule: Rule, cell: Optional[str], instance_path: Optional[str],
                     power_net: Optional[str], cell_class: Optional[str],
                     pin_role: Optional[str]) -> bool:
    """True when the rule's selector matches the arc's attributes."""
    import re

    def any_match(patterns: Optional[list[str]], value: Optional[str]) -> bool:
        if patterns is None or value is None:
            return True
        return any(re.fullmatch(_glob_regex(p), value) for p in patterns)

    if not rule.enabled:
        return False
    if not any_match(rule.cell, cell):
        return False
    if not any_match(rule.instance_path, instance_path):
        return False
    if not any_match(rule.power_net, power_net):
        return False
    if not any_match(rule.cell_class, cell_class):
        return False
    return any_match(rule.pin_role, pin_role)


# --------------------------------------------------------------------------- #
# Per-arc evaluation
# --------------------------------------------------------------------------- #

@dataclass
class ArcEval:
    arc_id: int
    instance_id: int
    value_pct: Optional[float] = None        # None means NA
    limit_pct: Optional[float] = None
    rule: Optional[Rule] = None
    severity: Optional[float] = None         # value / limit
    fail: bool = False
    at_risk: bool = False
    over_limit_pct: Optional[float] = None   # value - limit (signed)
    na_reason: Optional[str] = None          # "no nominal" | "no data" | None


def evaluate_arc(run, result_id: str, window: Optional[str], metric: str,
                 arc_id: int, rules: RuleSet,
                 master_lookup=None, cell_lookup=None,
                 path_lookup=None, net_lookup=None) -> ArcEval:
    """Evaluate one arc for one quantity (window·metric)."""

    column = f"{window}.{metric.lower()}_v" if window else f"{metric.lower()}_v"
    volts = run.result_value(result_id, arc_id, column)
    arc = run.arcs[arc_id]
    nominal = run.nominal_for_net(arc.power_net)
    na_reason: Optional[str] = None
    value_pct: Optional[float] = None
    if volts is None:
        na_reason = "no data"
    elif nominal is None:
        na_reason = "no nominal"
    else:
        value_pct = volts / nominal * 100.0

    # Rule resolution: per arc and per quantity.
    limit_pct: Optional[float] = None
    rule: Optional[Rule] = None
    quantity = f"{window}·{metric}" if window else metric

    cell = cell_lookup(arc.instance_id) if cell_lookup else None
    instance_path = path_lookup(arc.instance_id) if path_lookup else None
    cell_class: Optional[str] = None
    if master_lookup:
        master = master_lookup(run.instances[arc.instance_id].master)
        cell_class = master.classes[0] if master and master.classes else None
    pin_role = net_lookup(arc.power_pin) if net_lookup else None

    if value_pct is not None:
        candidates = [
            r for r in rules.rules
            if quantity in r.applies_to
            and matches_selector(r, cell, instance_path, arc.power_net, cell_class, pin_role)
        ]
        if candidates:
            if rules.resolution == "strictest match":
                rule = min(candidates, key=lambda r: r.limit_pct)
            else:
                rule = candidates[0]
            limit_pct = rule.limit_pct

    if limit_pct is None:
        severity = None
        fail = False
        at_risk = False
        over_limit_pct = None
    else:
        severity = value_pct / limit_pct
        fail = value_pct > limit_pct + EPS
        at_risk = (not fail) and severity > rules.guard_band
        over_limit_pct = value_pct - limit_pct

    return ArcEval(
        arc_id=arc_id,
        instance_id=arc.instance_id,
        value_pct=value_pct,
        limit_pct=limit_pct,
        rule=rule,
        severity=severity,
        fail=fail,
        at_risk=at_risk,
        over_limit_pct=over_limit_pct,
        na_reason=na_reason,
    )


def evaluate_view(run, result_id: str, window: Optional[str], metric: str,
                  rules: RuleSet, arc_ids: list[int],
                  master_lookup=None, cell_lookup=None,
                  path_lookup=None, net_lookup=None) -> list[ArcEval]:
    """Evaluate every arc of the view, returning one ArcEval per arc."""
    return [
        evaluate_arc(run, result_id, window, metric, aid, rules,
                     master_lookup, cell_lookup, path_lookup, net_lookup)
        for aid in arc_ids
    ]


# --------------------------------------------------------------------------- #
# Verdict
# --------------------------------------------------------------------------- #

@dataclass
class VerdictRow:
    quantity: str
    failing: int
    total: int
    worst_severity: Optional[float] = None


@dataclass
class DesignVerdict:
    status: str          # "PASS" | "FAIL" | "NO VERDICT"
    failing_instances: int
    total_instances: int
    worst_severity: Optional[float]
    by_quantity: dict[str, VerdictRow]
    not_evaluated: list[str]
    unknown: list[str]


def design_verdict(run, result_id: str, window: Optional[str], metric: str,
                   all_arc_ids: list[int],
                   evals: list[ArcEval]) -> DesignVerdict:
    """Compute the design verdict for one quantity of the signoff result."""
    failing = sum(1 for e in evals if e.fail)
    total = len(all_arc_ids)
    worst = max((e.severity for e in evals if e.severity is not None), default=None)

    quantity = f"{window}·{metric}" if window else metric
    row = VerdictRow(
        quantity=quantity,
        failing=failing,
        total=total,
        worst_severity=worst,
    )

    status = "NO VERDICT" if result_id != run.signoff_result_id else \
        ("FAIL" if failing > 0 else "PASS")

    return DesignVerdict(
        status=status,
        failing_instances=failing,
        total_instances=total,
        worst_severity=worst,
        by_quantity={quantity: row},
        not_evaluated=[],
        unknown=[],
    )


# --------------------------------------------------------------------------- #
# Hotspots
# --------------------------------------------------------------------------- #

@dataclass
class Hotspot:
    id: str
    members: list[int]          # instance ids
    failing_count: int
    extent_um: tuple[float, float, float]  # width, height, diagonal
    failing_density: float      # count / box area
    peakiness: Optional[float]
    class_name: str             # isolated | cluster | regional | secondary-pin spike
    likely_cause: Optional[str]
    supply_net: str
    worst_member: Optional[int]
    worst_severity: Optional[float]


def cluster_hotspots(run, evals: list[ArcEval], radius_um: float = 20.0,
                     min_members: int = 1) -> list[Hotspot]:
    """Cluster failing instances on the same supply net within radius_um.

    Connected components over the graph: edge when same chosen power net and
    centre distance <= radius_um.
    """
    import math

    failing = [e for e in evals if e.fail]
    if not failing:
        return []

    # Map instance -> position and net.
    inst_pos: dict[int, tuple[float, float, str]] = {}
    for e in failing:
        inst = run.instances[e.instance_id]
        if inst.x_um is None or inst.y_um is None:
            continue
        inst_pos[e.instance_id] = (inst.x_um, inst.y_um,
                                   run.arcs[e.arc_id].power_net)

    # Union-find over failing instances.
    parent = {iid: iid for iid in inst_pos}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    ids = list(inst_pos)
    r2 = radius_um * radius_um
    for i in range(len(ids)):
        xi, yi, ni = inst_pos[ids[i]]
        for j in range(i + 1, len(ids)):
            xj, yj, nj = inst_pos[ids[j]]
            if ni != nj:
                continue
            dx = xi - xj
            dy = yi - yj
            if dx * dx + dy * dy <= r2:
                union(ids[i], ids[j])

    groups: dict[int, list[int]] = {}
    for iid in ids:
        groups.setdefault(find(iid), []).append(iid)

    eval_by_instance = {e.instance_id: e for e in evals}

    hotspots = []
    for idx, (root, members) in enumerate(groups.items(), start=1):
        if len(members) < min_members:
            continue
        net = inst_pos[members[0]][2]
        xs = [inst_pos[m][0] for m in members]
        ys = [inst_pos[m][1] for m in members]
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        diag = math.hypot(w, h)
        area = max(w * h, 1e-9)
        failing_count = sum(1 for m in members if eval_by_instance[m].fail)
        worst = max(
            ((eval_by_instance[m].severity, m) for m in members
             if eval_by_instance[m].severity is not None),
            default=(None, None))
        worst_sev, worst_member = worst
        density = failing_count / area

        if failing_count <= 3:
            cls = "isolated"
        elif diag >= 100.0:
            cls = "regional"
        else:
            cls = "cluster"

        if worst_sev is not None:
            median_sev = sorted(
                eval_by_instance[m].severity for m in members
                if eval_by_instance[m].severity is not None
            )
            if median_sev:
                med = median_sev[len(median_sev) // 2]
                if med > 0:
                    peakiness = worst_sev / med

        hotspots.append(Hotspot(
            id=f"H{idx}",
            members=members,
            failing_count=failing_count,
            extent_um=(w, h, diag),
            failing_density=density,
            peakiness=peakiness,
            class_name=cls,
            likely_cause=None,
            supply_net=net,
            worst_member=worst_member,
            worst_severity=worst_sev,
        ))

    hotspots.sort(key=lambda h: (-(h.worst_severity or 0), -h.failing_count, h.id))
    return hotspots
