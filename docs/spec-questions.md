# Spec questions and implementation decisions

Per [AGENTS.md §2](AGENTS.md#2): when the implementation needs a decision the spec doesn't make,
or the spec looks wrong, record it here. Then take the simplest option that keeps to the spec's
tenets ([spec/README §2](spec/README.md#design-tenets)).

## Q1 · Implementation language and UI toolkit

**Question:** The spec describes "a native desktop application (Qt Widgets with a Rust core
engine)" (spec/README §1). This repo's implementation is Python + PyQt6 + pyarrow.

**Decision:** Prototype in Python/PyQt6 for iteration speed; the spec is the source of truth for
behaviour and data formats, not implementation language. If a Rust core is later required, the
run-bundle format (spec chapter 10) is the boundary and can be reimplemented without changing the
GUI contract.

**Status:** Implemented. The package imports as `ir_drop_viewer_gui_review`; entry point
`ir_drop_viewer_gui_review.cli:main`.

## Q2 · One arc per instance per view — which arc?

**Question:** Spec §3.6 says the view picks one candidate arc per instance "by normalized severity"
(the arc whose severity is highest). The prototype lacks per-instance arc choice logic.

**Decision:** For the vertical slice, each instance is represented by its first power arc
(`model.Run.arcs_by_instance[instance_id][0]`). This is a placeholder: it is correct only when an
instance has one arc. Normalized-severity arc choice is deferred.

**Risk:** Multi-arc instances (dual-rail SRAMs, level shifters, retention flops) show the wrong
arc's value in the heatmap and Inspector.

## Q3 · Default rule set

**Question:** Spec §3.4: the built-in rule set is "one `default` rule at 10.0% on the first
window's `EFF` (on `EFF` for a static signoff result)".

**Decision:** Prototype uses one `default` rule at 10.0% on `WIN·EFF` for dynamic results and
`EFF` for static results, matching the signoff-result resolution in `core/model.py`.

**Status:** Consistent with spec for dynamic results; static-result mapping follows spec.

## Q4 · Hotspot likely cause

**Question:** Spec §7.2 defines likely cause (`switch-limited`, `grid-limited`, `activity-limited`,
`grid and activity`, none) from Reff / local-power / switch-share percentiles.

**Decision:** Prototype computes clustering, extent, density, peakiness and class, but not likely
cause (it needs `reff` and `power` results the test bundles don't carry).

**Status:** Partially implemented; `Hotspot.likely_cause` is always `None`.

## Q5 · Arc candidate columns

**Question:** Spec chapter 10 stores dynamic IR as `W.pwr_v`, `W.gnd_v`, `W.eff_v` (volts).

**Decision:** `eval.evaluate_arc` reads `f"{window}.{metric.lower()}_v"` for dynamic results and
`f"{metric.lower()}_v"` for static results, converting volts to percent of the arc's nominal.

**Status:** Implemented and tested.

## Q6 · Severity colour ramp

**Question:** Spec chapter 1 defines the Signoff ramp in OKLab with six stops.

**Decision:** Prototype interpolates the six ramp stops in RGB (not OKLab) for `severity` 0 → 2+,
clamped at 2.0. `NA` uses the `na` token.

**Risk:** Colours differ slightly from the spec's OKLab interpolation; `spec/tools/check_tokens.py`
validates the token stops, not the prototype's interpolation. Re-check before using the ramp for
signoff screenshots.
