# grid-analysis-viewer

A specification and an exploratory implementation of an engineering GUI for reviewing and debugging
IC power grids: IR drop first, and grid electromigration (EM) next.

The **Grid Analysis Viewer** is for signoff on large designs: millions of placed cells, tens of
millions of power-grid shapes, several power domains and power-switched rails. It is built around
the loop an engineer actually runs: *does the block pass → where are the violations → why → next
hotspot → share the finding*. Its verdict is honest by construction: it never passes a block on
missing evidence.

## What's here

| Path | Contents |
|---|---|
| [`spec/`](spec/README.md) | The design specification, the source of truth. Start with [`spec/README.md`](spec/README.md). |
| [`spec/tools/check_tokens.py`](spec/tools/check_tokens.py) | Checks the colour tokens and reproduces every contrast and colour-difference figure quoted in [chapter 1](spec/01-visual-system-and-tokens.md) |
| [`src/grid_analysis_viewer/`](src/grid_analysis_viewer) | The exploratory implementation: run-bundle reader, evaluation engine, Qt GUI and a remote-control API |
| [`tests/`](tests) | Unit tests and headless GUI tests |
| [`docs/`](docs) | [Implementation notes](docs/implementation.md), [spec questions](docs/spec-questions.md) and the [remote-control API](docs/REMOTE_CONTROL.md) |
| [`scripts/check_neutral_terms.py`](scripts/check_neutral_terms.py) | Keeps the repository tool-neutral (below) |
| [`AGENTS.md`](AGENTS.md) | Ground rules for anyone, human or AI, working here |

## Status

The specification is a design draft, and this repository is its only home: the spec, the code and
the docs change together. The implementation is exploratory: it runs on **synthetic data** and exists
to try out current and future features of the design. What it covers, and how to run it, is in
[docs/implementation.md](docs/implementation.md).

## Tool neutrality

This repository is deliberately independent of any real analysis tool, commercial or open source.
It describes its inputs generically: an analysis run with per-arc voltages, supply nominals and
the supply topology, plus the design's placement, layer stack and power-grid shapes in standard
design formats. It never names a real IR-drop or EM analysis tool, an EDA vendor, or a
tool-specific term.

`scripts/check_neutral_terms.py` enforces this. It keeps the forbidden terms only as salted
hashes, so the check itself names nothing; the plain term list lives outside the repository, and
`--refresh LIST` rewrites the hashes from it. The check runs with the others before every commit
([docs/implementation.md](docs/implementation.md#checks-before-every-commit)).

## License

MIT; see [LICENSE](LICENSE).
