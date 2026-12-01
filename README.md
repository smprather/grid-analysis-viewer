# grid-analysis-viewer

A spec and reference implementation of an IC power grid rail analysis viewer/debugger design.

The **Grid Analysis Viewer** is for IR-drop signoff on large designs: millions of placed cells, tens
of millions of power-grid shapes, several power domains and power-switched rails. It is built around
the loop an engineer actually runs: *does the block pass → where are the violations → why → next
hotspot → share the finding*.

## What's here

| Path | Contents |
|---|---|
| [`spec/`](spec/README.md) | The GUI design specification. Start with [`spec/README.md`](spec/README.md). |
| [`spec/tools/check_tokens.py`](spec/tools/check_tokens.py) | Checks the colour tokens and reproduces every contrast and colour-difference figure quoted in [chapter 1](spec/01-visual-system-and-tokens.md) |
| [`scripts/check_neutral_terms.py`](scripts/check_neutral_terms.py) | Keeps the repository tool-neutral (below) |
| [`AGENTS.md`](AGENTS.md) | Ground rules for anyone, human or AI, implementing the design here |

## Status

The specification is a design draft. The implementation in this repository is exploratory: it runs
on **synthetic data** and exists to try out current and future features of the design.

## Tool neutrality

This repository is deliberately independent of any real analysis tool, commercial or open source.
It describes its inputs generically: an analysis run with per-arc voltages, supply nominals and
the supply topology, plus the design's placement, layer stack and power-grid shapes in standard
design formats. It never names a real IR-drop or EM analysis tool, an EDA vendor, or a
tool-specific term.

`scripts/check_neutral_terms.py` enforces this. It keeps the forbidden terms only as salted
hashes, so the check itself names nothing. Run it before every commit:

```
python3 scripts/check_neutral_terms.py
python3 spec/tools/check_tokens.py
```

## License

MIT; see [LICENSE](LICENSE).
