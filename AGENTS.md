# Instructions for implementers

These rules apply to every contributor, human or AI, and to every file, comment, commit message,
test fixture and file name in this repository.

## 1. Tool neutrality is absolute

- Never name a real IR-drop or EM analysis tool, an EDA vendor, or a tool-specific term, commercial
  or open source. Don't imitate any real tool's file formats, report layouts or command names either.
- Describe things generically: "the analysis run", "the run bundle", "least-resistance path (LRP)",
  "effective resistance (Reff)", "a remote desktop".
- Standard formats (DEF, LEF, JSON, Apache Parquet) may be named; the spec uses them.
- Run `python3 scripts/check_neutral_terms.py` before every commit. It must exit 0. If it flags a
  word, rephrase generically; never substitute another product name.
- The plain list of forbidden terms never enters the repository, not even ignored. Maintainers keep
  it outside and rewrite the script's hashes from it with `--refresh LIST`.

## 2. The specification is the source of truth

- `spec/` is the design, and this repository is its only home. Behaviour changes **spec first**:
  change the spec, then the code, in the same commit or an earlier one. Code that disagrees with the
  spec is a bug in one of them; never leave the two quietly apart.
- Keep the spec self-consistent: when a section changes, update every chapter that states the same
  thing (the glossary, the keymap, the anchors, the diagrams) and check the cross-reference links.
  Diagrams keep their column widths.
- When the implementation needs a decision the spec doesn't make, record it in
  [`docs/spec-questions.md`](docs/spec-questions.md). Then take the simplest option that keeps to
  the spec's tenets ([`spec/README.md`](spec/README.md), section 2), or settle it in the spec.
- Section numbers like "3.6" refer to the spec's chapters and sections.

## 3. Synthetic data only

- All data comes from the generator `gav-synth` of
  [spec chapter 11](spec/11-synthetic-data.md), written in the formats of
  [spec chapter 10](spec/10-run-bundle-and-file-formats.md).
- The **golden runs** must reproduce every anchor of spec section 11.5 exactly; the implementation's
  tests assert the same anchors through the viewer's own code. Figures in mockups that aren't
  anchors are illustrative.
- Generated data is written outside the repository (or under `target/` for tests) and never
  committed. Layout-based datasets are built from design files the user supplies locally.
- Keep generators deterministic (seeded), so screenshots and tests are reproducible.
- Build in the order of [spec README section 6](spec/README.md#build-order).

## 4. Rules from the spec that are easy to get wrong

- **Percent of nominal is the unit of record.** Limits are percentages only; mV is a display label
  on single values ([3.3](spec/03-data-model-and-signoff-rules.md#units)).
- **One arc per instance per view**, chosen by normalized severity, drives colour, rank, counts and
  the histogram ([3.6](spec/03-data-model-and-signoff-rules.md#views)).
- **The design verdict never changes with FILTER, SELECT, the net selection, the result on the map
  or the colour mode** ([3.8](spec/03-data-model-and-signoff-rules.md#verdict)). It takes no input
  from a view. Only the signoff result has rules; display results have none
  ([3.1.1](spec/03-data-model-and-signoff-rules.md#results)).
- **A pass needs complete evidence.** Missing values, components missing from the run and unverified
  supplies make the verdict `INCOMPLETE`, never `PASS`; an NA reason comes from the run, never from
  inference ([3.3](spec/03-data-model-and-signoff-rules.md#na)). PASS styling belongs to the design
  verdict alone.
- **LRP traces are rendered as the run provides them**, never computed or rerouted
  ([3.10](spec/03-data-model-and-signoff-rules.md#traces)).
- **Hover readouts show the master cell, never the instance path**
  ([5.9](spec/05-map-power-grid-and-layers.md#hover)).
- **Colours come from the tokens** of [chapter 1](spec/01-visual-system-and-tokens.md);
  `python3 spec/tools/check_tokens.py` must pass.
- **No decoupling-capacitance features**, and never suggest decaps as a dynamic-IR fix
  ([9.1](spec/09-roadmap-and-future.md#horizons)).

## 5. Style

- Indent with spaces, never tabs: 4 spaces in code, 2 in Markdown and YAML.
- Keep the repository's checks passing before every commit
  ([docs/implementation.md](docs/implementation.md#checks-before-every-commit)).
