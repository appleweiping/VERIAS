# Round 3 — decisions of record (2026-10-14)

This addendum governs `ROUND3_PLAN.md`. Where the two disagree, this file wins.

## 1. User decisions (2026-10-14)

| # | Question | Decision | Consequence for the plan |
|---|---|---|---|
| U1 | Tool and data downloads (plan D-1, D-2) | **All approved:** a private conda env on data2 with xschem 3.4.4, netgen 1.5.272, magic 8.3.465 and ngspice (litex-hub / conda-forge), libavoid-js (npm); the open_pdks sky130a 1.0.471 subset (xschem symbols, netgen setup, device models; rest deleted); IHP-Open-PDK at a pinned tag (needed subset only); local mirrors of about 60 public open-source analog design repositories at pinned commits, for NSX-v1 | WP-I, WP-E and WP-V proceed as planned |
| U2 | Human comprehension study (D-3, D-7) | **Not run. The paper also does not discuss it among the limitations.** | WP-N (people operations), the I4 human study and every designer-annotation task are removed. Reader evidence = the VLM task battery (T1 trace, T2 net membership, T3 signal path, T5 differential pair, T6 locate error; answers computed from the netlist by `comprehension.py`), read-back and preference. Designer agreement comes from existing human drawings: LTspice, NSX xschem drawings, and ALIGN designer constraint files. Gold structures come from the ALIGN `.const.json` symmetry constraints and the NSX designer drawings, not from new annotators. The paper makes **no** human-comprehension claim. |
| U3 | Paper framing / role of the LLM | **The LLM stays in the method and must give the best results. Every component must have a measurable effect: if removing a component leaves the results unchanged or better, the design is wrong and must be fixed.** | The plan's "LLM becomes an analysis result / zero-LLM default" is **rejected**. The method is redesigned (`refine-logs/round3/METHOD_V3.md`) so that the LLM does semantic work that search alone cannot do cheaply. Components without an effect are improved or removed, never kept as decoration. |
| U4 | API budget (D-8) | LLM $75, VLM $350 caps | as planned |

## 2. Integrity rules that follow from U3

"Best" and "every component matters" are **design targets**, reached by iterating on development data only:
- AG-dev, ALIGN (development-exposed);
- the NSX-dev pool (PDK example libraries, disjoint from NSX-v1).

They are confirmed once, on data the method never saw: NSX-v1 (locked), plus AG-test where stated.
- No tuning on confirmatory data.
- The ablation and control results on confirmatory data are reported as they come out.
- A component may be dropped or redesigned only before the method freeze, and only on the basis of development results.

Primary outcomes are fixed before the freeze in `METHOD_V3.md` §metrics:
- crossings X, and X + Lw (a wire-replacing label symbol must not count for less than a crossing in the headline);
- bends;
- designer agreement (τ-b, mirrored-pair F1 against designer drawings and ALIGN constraints);
- verified rate;
- runtime.

The LLM is credited only against the strongest zero-LLM controls (structural rule, congestion rule, greedy, beam and local search under a matched evaluation budget and label space), never against a weak rule.

## 3. Amendments adopted from the completeness review (`plan_review`, 2026-10-14)

1. **Lock integrity.**
   - `v3-io-freeze` (xschem writer, `reverify`, `simcheck`, netgen setup) moves to on or before the evaluation freeze, so it lands before NSX is unsealed.
   - The NSX sample is drawn by beacon only after the method freeze, so nobody, the user included, sees NSX-v1 cells before the freeze. The candidate-list hash is committed and pushed to GitHub before the freeze, which gives it a timestamp. No custodian is needed.
2. **Consistent claims.**
   - The attribution study is "crossing/geometry attribution", not "readability attribution".
   - "LVS-grade" only after netgen agreement is measured.
   - The technical core is stated as one mechanism (`METHOD_V3.md`).
3. **Label decision on disjoint data.** C\* is chosen on development data disjoint from the decision set. Matched-space zero-LLM search (`greedy_all_cap`) and zero-LLM local search at the LLM's budget are primary controls. V_s is demoted to a diagnostic.
4. **Independent verification is real.**
   - Stock xschem symbols are used per device kind wherever they exist, and the generated-symbol share is reported.
   - netgen L1 runs for every method.
   - sky130/sg13g2 devices map to PDK symbols where the PDK provides them.
5. **Multi-supply-domain binding (I2 E6)** gets a locked set, an experiment row and a date.
6. **Integration de-risking.** The r3 profile is flipped and dry-run end to end on AG-dev plus an ALIGN sample by 10-24, with an "integrated green" gate before the freeze.
7. **Scale.**
   - Hierarchy has to earn its place, through block-wise placement and per-block routing (U3).
   - A 45→160-device scale curve is measured.
   - The runtime gap to Weave/ELK is measured and reported.
8. **EDA flow.** Minimal xschem edit round trip (E4b-lite) and a parameter-only ECO, as measured utilities.
9. **Hsu & Lin.** A template-placer comparison cell is kept, or "not compared (patent-only source)" is stated explicitly.
10. **Six pages.** Fidelity, attribution, NSX and the LLM/search results lead; secondary tables go to an anonymized artifact appendix.

## 4. Removed or changed work

- **WP-N removed (U2).** WP-L keeps `comprehension.py`, `stimuli.py`, the VLM task battery, read-back rescoring and the label-weight analysis. The human-study page, OSF study pre-registration and recruitment are dropped.
- **WP-J changed (U3).** It implements `METHOD_V3.md`: the LLM-guided verified search and semantic intent consumed by hierarchy and placement, plus the strong zero-LLM controls as baselines.
