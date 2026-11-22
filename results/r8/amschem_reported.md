# AMSchem's reported results on its Core40 benchmark (quoted, not re-measured)

Sources: AMSchem (arXiv:2611.12333v1, Table II) and the project page https://www.amschem.com/page; table read
2026-11-22. The benchmark is AMSchem Core40: https://www.amschem.com/benchmark/core40/AMSchem-core40-dataset.zip,
sha256 0e16518dbdf9ea88907c149290b5f534a7e6ed67a51cc473a14c00195c50cc17.
- **Cases.** 40 cases: 13 Easy (≤ 9 devices), 20 Medium (10–19), 7 Hard (≥ 20).
- **Families.** Bandgap 7, Comparator 8, DIDO 7, DISO 7, LDO 8, SISO 3.
- **Files per case.** netlist.scs, reference.png, ground_truth.geometry.ir.json.

**Metric definitions** (paper Eq. 14–16):
- Valid (%) is a binary result over six checks:
  - connectivity is preserved;
  - the output conforms to the SchematicIR schema;
  - symbol and terminal references are legal;
  - the wiring rules hold;
  - the schematic renders;
  - no wire crosses an unrelated device body.
- S_x = 1 − |x(S) − x(S*)| / max{1, x(S), x(S*)}, where x is the number of non-connective wire crossings (S_cross) or
  of Manhattan bends (S_bend).
- S_rel is the share of comparable matched instance pairs whose left / right / above / below relation equals the
  reference's.
- S_orient is the share of matched instances whose rotation and mirroring equal the reference's.
- Instances are matched by their netlist instance ids. Invalid outputs score 0 on all four S metrics.
- MOS: 15 engineers, blinded, 1–5 scale, the 40 cases.

**Results.** E / M / H = Easy / Medium / Hard; MOS is pooled over all tiers.

| Backbone | Method | Valid E | Valid M | Valid H | S_cross E | S_cross M | S_cross H | S_bend E | S_bend M | S_bend H | S_rel E | S_rel M | S_rel H | S_orient E | S_orient M | S_orient H | MOS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| – | Weave | 69.2 | 60.0 | 28.6 | 0.3333 | 0.3007 | 0.1905 | 0.2200 | 0.1248 | 0.0347 | 0.2374 | 0.1741 | 0.0611 | 0.3370 | 0.2237 | 0.0986 | 1.150 |
| gpt-5.5 | Direct-IR | 84.6 | 10.0 | 0.0 | 0.2051 | 0.0800 | 0.0000 | 0.3968 | 0.0597 | 0.0000 | 0.5067 | 0.0667 | 0.0000 | 0.6316 | 0.0700 | 0.0000 | – |
| gpt-5.5 | Direct-IR + Few-shot | 69.2 | 5.0 | 0.0 | 0.2308 | 0.0200 | 0.0000 | 0.3475 | 0.0087 | 0.0000 | 0.4106 | 0.0282 | 0.0000 | 0.4974 | 0.0273 | 0.0000 | – |
| gpt-5.5 | AMSchem | 92.3 | 95.0 | 42.9 | 0.4308 | 0.3732 | 0.1111 | 0.3721 | 0.3476 | 0.1911 | 0.6557 | 0.6112 | 0.3031 | 0.7496 | 0.6557 | 0.3070 | 3.075 |
| gemini-3.1-pro | Direct-IR | 61.5 | 30.0 | 14.3 | 0.1538 | 0.1875 | 0.0094 | 0.4016 | 0.1876 | 0.0248 | 0.4553 | 0.2186 | 0.0348 | 0.4872 | 0.2207 | 0.0929 | – |
| gemini-3.1-pro | Direct-IR + Few-shot | 69.2 | 35.0 | 0.0 | 0.3333 | 0.2306 | 0.0000 | 0.4073 | 0.1651 | 0.0000 | 0.4453 | 0.2517 | 0.0000 | 0.5171 | 0.2536 | 0.0000 | – |
| gemini-3.1-pro | AMSchem | 100.0 | 90.0 | 71.4 | 0.3654 | 0.4414 | 0.3616 | 0.6129 | 0.4658 | 0.2689 | 0.7162 | 0.6152 | 0.5000 | 0.8521 | 0.6582 | 0.5025 | 4.128 |
| claude-opus-4-8 | Direct-IR | 53.8 | 5.0 | 0.0 | 0.2308 | 0.0500 | 0.0000 | 0.3210 | 0.0368 | 0.0000 | 0.3154 | 0.0389 | 0.0000 | 0.4205 | 0.0200 | 0.0000 | – |
| claude-opus-4-8 | Direct-IR + Few-shot | 53.8 | 15.0 | 0.0 | 0.1538 | 0.0392 | 0.0000 | 0.3068 | 0.0831 | 0.0000 | 0.3725 | 0.1142 | 0.0000 | 0.4538 | 0.1093 | 0.0000 | – |
| claude-opus-4-8 | AMSchem | 76.9 | 30.0 | 14.3 | 0.2949 | 0.1268 | 0.0435 | 0.3586 | 0.1269 | 0.0476 | 0.4545 | 0.1723 | 0.0444 | 0.5825 | 0.2138 | 0.1143 | 3.432 |

**Stage ablation** (Table III; the backbone is not stated, the numbers match gpt-5.5). Valid %:

| Configuration | Valid % |
|---|---|
| Direct | 32.5 |
| + DrawingIntent | 32.5 |
| + SchematicIR | 80.0 |
| + visual feedback | 85.0 |

R_overlap goes 1.763 (+DrawingIntent) → 0.900 (+SchematicIR) → 0.475 (+visual feedback).
