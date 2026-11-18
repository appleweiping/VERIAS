# Studio knowledge (round 7)

What the studio tells the model about drawing conventions, and where every number comes from.

| File | What | Produced by |
|---|---|---|
| `house_rules.md` | The professional drawing conventions in our own words (H1 function grouping, H2 orientation, H3 mirror and differential structures, H4 bias branches, H5 signal and feedback paths, H6 labels vs wires, H7 ports and supplies, H8 compactness and text clearance, H9 review checklist). Numeric targets are placeholders `{{pct:path}}`, `{{n:path}}`, `{{num:path}}`, `{{num1:path}}` into `learned_conventions.json`. | hand-written |
| `learned_conventions.json` | Counts and rates measured on the dev official drawings: `rates` (binary conventions, overall, per dataset, and per brief confidence as `name@high` / `@medium` / `@low`), `categorical` (e.g. diff-pair gate style, mirror reference position, sides of differential port pairs), `labels` (P(net drawn as labels \| net class, fan-out)), `port_side` (P(side \| port / marker class)), `distributions` (compactness U / NN / strip, pitch, row and column steps, crossings / bends / labels per device). `meta` records the manifest sha256, the pairs used and any failures. | `scripts/r7/learn_conventions.py` |
| `dev_exemplars.json.gz` | The dev exemplar index for `n2s.topo_sim.exemplars`: per dev pair, the WL signature of its input netlist and the slot grid of its official drawing (device -> row, column, kind, orientation code; label nets; port / marker sides). | `scripts/r7/learn_conventions.py` (omit with `--no-index`) |

`n2s.studio.brief.house_rules()` returns `house_rules.md` with every placeholder filled from
`learned_conventions.json` (one line per rule), so the text the model reads and the statistics never drift apart.
A placeholder that cannot be resolved renders as `n/a`; the tests fail on that.

## Data rules

- Only pairs with `split == "dev"` and `reference == "exact"` in `data/r7_bench/manifest.json` are read. Val and test
  references are never opened by the script (a test asserts this by recording every file the script reads).
- `exemplars()` filters its index against the current manifest's dev split at load time and checks every result
  again, so a val or test pair can never be returned even from a stale index.
- The conventions are calibrated against the structures the brief reports (`n2s.studio.brief.structures`): e.g. a
  differential pair rated *high* is level and mirrored in most dev drawings, one found by topology only much less
  often. That is how the brief's confidence levels are validated.

## Regenerate

```
python scripts/r7/learn_conventions.py            # about 10 s on the full dev split
python scripts/r7/learn_conventions.py --limit 50 --out /tmp/lc.json --no-index   # smoke run
```

Rerun after the benchmark manifest or `brief.structures` changes; commit the JSON together with the code change.

## Sources of the rules

Ideas, not text: analog-canvas `docs/agent/circuit-style-knowledge.md` (AGPL; ideas and rules only, nothing copied)
and our round-6 `knowledge/house_rules.md`; textbook practice. The numbers are ours, from the dev split.
