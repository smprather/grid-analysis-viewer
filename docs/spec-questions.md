# Spec questions and implementation decisions

Per [AGENTS.md section 2](../AGENTS.md#2-the-specification-is-the-source-of-truth): when the
implementation needs a decision the spec doesn't make, record it here. Then take the simplest option
that keeps to the spec's tenets ([spec README section 2](../spec/README.md#2-design-tenets)), or
settle it in the spec.

## Q1 · Implementation language and UI toolkit

**Question:** The spec describes "a native desktop application (Qt Widgets with a Rust core
engine)" (spec/README §1). This repo's implementation is Python + PyQt6 + pyarrow.

**Decision:** Prototype in Python/PyQt6 for iteration speed; the spec is the source of truth for
behaviour and data formats, not implementation language. If a Rust core is later required, the
run-bundle format (spec chapter 10) is the boundary and can be reimplemented without changing the
GUI contract.

**Status:** Implemented. The package imports as `grid_analysis_viewer`; entry point
`grid_analysis_viewer.cli:main`.

## Q2 · One arc per instance per view — which arc?

**Question:** Spec §3.6 says the view picks one candidate arc per instance "by normalized severity"
(the arc whose severity is highest). The prototype lacks per-instance arc choice logic.

**Decision:** For the vertical slice, each instance is represented by its first power arc
(`model.Run.arcs_by_instance[instance_id][0]`). This is a placeholder: it is correct only when an
instance has one arc. Normalized-severity arc choice is deferred.

**Risk:** Multi-arc instances (dual-rail SRAMs, level shifters, retention flops) show the wrong
arc's value in the heatmap and Inspector. The design verdict is not affected: `run_verdict`
evaluates every arc.

## Q3 · Default rule set

**Question:** Spec §3.4: the built-in rule set is "one `default` rule at 10.0% on the first
window's `EFF` (on `EFF` for a static signoff result)".

**Decision:** `default_rule_set(run)` gives one `default` rule at 10.0% on the signoff result's
first window's `EFF`, or on `EFF` for a static signoff result.

**Status:** Implemented and tested.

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

## Q7 · The status word on the instance card

**Question:** Spec 3.8 reserves PASS styling for the design verdict and shows a subset with zero
failures as neutral, but doesn't name the word the Inspector's instance card uses for one instance.

**Decision:** `▲ FAIL` in `fail` for a failing instance; `NA · <reason>` in `na` for an unknown or
excluded one; otherwise `within limit` in `text_primary`.

**Status:** Implemented and tested.

## Q8 · An inventory arc the caller didn't evaluate

**Question:** `design_verdict` takes the inventory and the evaluations separately. What if an arc of
the inventory has no evaluation?

**Decision:** It counts as unknown (reason `not evaluated`), so a caller that evaluates too little
gets `INCOMPLETE`, never a false `PASS`.

**Status:** Implemented and tested.

## Settled in the spec

The decisions from issue #1 are now in the spec itself:

| Topic | Where |
|---|---|
| Layer browsing: the Layers sidebar, the browsable stack, layer colours, the Display popover | [5.7](../spec/05-map-power-grid-and-layers.md#layers), [5.8](../spec/05-map-power-grid-and-layers.md#bracket) |
| Evidence: the inventory, NA reasons from the run, supply identity, the `INCOMPLETE` verdict, atomic loads, conformance fixtures | [3.1](../spec/03-data-model-and-signoff-rules.md#session), [3.3](../spec/03-data-model-and-signoff-rules.md#na), [3.8](../spec/03-data-model-and-signoff-rules.md#verdict), [11.4.1](../spec/11-synthetic-data.md#fixtures) |
| Mouse and keyboard bindings are the design, not defaults; `C` centres on the pointer | [8.1](../spec/08-interaction-and-state.md#keyboard), [8.2](../spec/08-interaction-and-state.md#mouse) |
| The performance gate is one reference workload, measured locally and over a real remote desktop | [9.17](../spec/09-roadmap-and-future.md#validation) |
| Grid EM is in scope | [9.11](../spec/09-roadmap-and-future.md#grid-data) |
