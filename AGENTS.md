# Instructions for implementers

These rules apply to every contributor, human or AI, and to every file, comment, commit message,
test fixture and file name in this repository.

## 1. Tool neutrality is absolute

- Never name a real IR-drop or EM analysis tool, an EDA vendor, or a tool-specific term, commercial
  or open source. Don't imitate any real tool's file formats, report layouts or command names either.
- Describe things generically: "the analysis run", "the run's logs", "least-resistance path (LRP)",
  "effective resistance (Reff)", "a remote desktop".
- Standard design formats (DEF, LEF, Liberty) may be named; the spec uses them.
- Run `python3 scripts/check_neutral_terms.py` before every commit. It must exit 0. If it flags a
  word, rephrase generically; never substitute another product name.

## 2. The specification is the source of truth

- `spec/` is maintained upstream and copied into this repository; **don't edit it**. Local changes
  will be overwritten.
- When the implementation needs a decision the spec doesn't make, or the spec looks wrong, record
  it in `docs/spec-questions.md` (create it if needed). Then take the simplest option that keeps to
  the spec's tenets ([`spec/README.md`](spec/README.md), section 2).
- Section numbers like "3.6" refer to the spec's chapters and sections.

## 3. Synthetic data only

- Generate data from the entities of [spec chapter 3](spec/03-data-model-and-signoff-rules.md):
  runs, supply nets and their topology, arcs and their quantities, rules, pads, switches, cells and
  placement, the layer stack and power-grid shapes.
- Reproduce the **golden runs** of spec section 3.9 exactly, so every number in the spec's examples
  and mockups can be checked against the implementation. Larger random data sets are welcome for
  performance work.
- Keep generators deterministic (seeded), so screenshots and tests are reproducible.

## 4. Rules from the spec that are easy to get wrong

- **Percent of nominal is the unit of record.** Limits are percentages only; mV is a display label
  on single values ([3.3](spec/03-data-model-and-signoff-rules.md#units)).
- **One arc per instance per view**, chosen by normalized severity, drives colour, rank, counts and
  the histogram ([3.6](spec/03-data-model-and-signoff-rules.md#views)).
- **The design verdict never changes with FILTER, SELECT, the net selection or the colour mode**
  ([3.8](spec/03-data-model-and-signoff-rules.md#verdict)).
- **Hover readouts show the master cell, never the instance path**
  ([5.9](spec/05-map-power-grid-and-layers.md#hover)).
- **Colours come from the tokens** of [chapter 1](spec/01-visual-system-and-tokens.md);
  `python3 spec/tools/check_tokens.py` must pass.

## 5. Style

- Indent with spaces, never tabs: 4 spaces in code, 2 in Markdown and YAML.
- Keep the repository's checks passing before every commit.
