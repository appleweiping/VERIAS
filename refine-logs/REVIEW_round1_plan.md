# ARIS meta-review: ANCHOR (DAC 2027 research track)

**Paths.** The project root is `E:\DAC\Netlist2Schematic\`. Short names used below:
- **Paper sections:** `abstract.tex`, `intro.tex`, `related.tex`, `method.tex`, `experiments.tex` and `conclusion.tex` are in `E:\DAC\Netlist2Schematic\paper\sections\`.
- **Paper files:** `main_rows.tex` = `E:\DAC\Netlist2Schematic\paper\tables\main_rows.tex`; `refs.bib` = `E:\DAC\Netlist2Schematic\paper\refs.bib`; figure PDFs are in `E:\DAC\Netlist2Schematic\paper\figs\`.
- **Code:** `agent.py`, `extract.py`, `realize.py`, `netlist.py`, `graph.py`, `place.py`, `evals.py`, `render.py`, `datasets.py` and `baselines\weave.py` are in `E:\DAC\Netlist2Schematic\src\n2s\`.
- **Scripts:** `run_bench.py`, `run_evals.py`, `launch_final.sh`, `label_ablation.py` and `make_human_study.py` are in `E:\DAC\Netlist2Schematic\scripts\`.

Line numbers refer to the current files.

I re-checked every number below against these sources:
- per-circuit rows: `E:\DAC\Netlist2Schematic\examples\all_outputs\*\results_rescored.jsonl`
- the `*.intent.json` logs
- `RESULTS.md` and `PAPER_STATS.txt`
- the PDF and the figure PDFs

## 0. Bottom line

The deterministic engine is a real contribution, and its margin over Weave and ELK held up in every check I ran:
- On AnalogGenie (AG), ANCHOR has fewer crossings than Weave on 83 circuits and more on 1, and fewer than ELK on 90 and more on 0.
- On the deduplicated ALIGN core set, the median is 1 crossing for ANCHOR vs. 10 for Weave and 18 for ELK.
- The margin survives even when every ANCHOR label is counted as a crossing.

As submitted, however, the paper has these problems:
- It over-attributes the gain to the LLM.
- It overstates what "exact" means.
- It prints a defective Fig. 1.
- Its anonymized-names result is mostly a verification bug.
- It under-reports LLM time by up to 10×.

Most fixes reuse existing data. Three need new runs:
1. label controls,
2. a re-run after two bug fixes,
3. fair VLM re-judging.

One needs people: a designer study, which should start now. The time left before the deadlines (abstract Nov 11, paper Nov 18) is enough.

## 1. Reviewer scores and decisions

| Reviewer | Novelty | Tech. quality | Evaluation | Clarity | Overall | Decision |
|---|---|---|---|---|---|---|
| analog-CAD | 3 | 3 | 3 | 4 | 3 | borderline |
| LLM-eval | 3 | 3 | 3 | 4 | 3 | borderline |
| kill | 2.5 | 3 | 2.5 | 3.5 | 2.5 | weak reject |

- The mean overall score is 2.83: borderline, leaning reject as submitted.
- **Claim auditor:** 188 claims checked, 20 issues. I confirmed all 20.
- **Compliance checker:** 42 checks, 28 issues. I confirmed all 28. I reproduced two of them:
  - With the current MiKTeX kernel, the build stops at "Misplaced \noalign" (`experiments.tex` l.17), 9 errors in total.
  - Table III is overfull by 3.24 pt.

## 2. Consensus strongest weaknesses (all verified)

1. **The LLM's matched-budget gain comes mainly from drawing nets as labels** (all five reports).
   - On ALIGN, ANCHOR draws 8.6 label symbols per design vs. 2.8 for Rules-BoN.
   - Counting crossings plus labels, ANCHOR has 11.8 vs. 9.2: better on 3 designs, worse on 13 (p=0.03).
   - 10 of ANCHOR's 12 ALIGN wins come with added labels.
2. **"Exact" and "correct by construction" are overstated.**
   - The check ignores all names.
   - The Fig. 1 netlist is mis-parsed (D1 and d1 become two nets).
   - The safe-mode ladder has no guaranteed exact fallback.
3. **There is no human evidence.** The VLM judges are not validated; ties are hidden; the Weave and ELK renderings are handicapped.
4. **The ALIGN headline is unpaired and dominated by one outlier.** The set also contains duplicate and trivial designs.
5. **Every configuration is a single nondeterministic run**, with no variance estimate and no multiple-comparison control.
6. **Runtime and cost are under-reported**: cached calls are counted as 0 s, only medians are given, and evaluation time is included in "wall" time.
7. **The anonymized-names conclusion is wrong** (claim auditor's bug; LLM-eval and kill reviewers' confound).

## 3. Problems found during verification that no report raised

- **Fig. 1 export defects.**
  - The PDF of the Weave panel (`paper\figs\teaser_weave.pdf`) contains no transistor symbols: 525 strokes, all 1.2 pt, and a single fill. The ANCHOR panel has 55 arrow fills and 36 symbol strokes.
  - The same export draws ANCHOR's right-aligned `vbiasp`/`vbiasn` labels over the gate plates of m7, m7s, m8, m8s, m11, m11s, m13, m13s, m14 and m14s.
  - The PNG exports of the same drawings are correct (`examples\al_telescopic_ota_with_bias\weave.png`, `anchor.png`).
- **Port-name loss bug.**
  - `realize.py` l.174–176 skips the port terminal of any port net that is also in `label_nets`.
  - If label placement then rolls back (l.192–211, all-or-nothing), the net is drawn as wire with neither a label nor a terminal, so its name disappears.
  - Named ports missing from the drawing: ANCHOR in 26/106 AG and 6/32 ALIGN drawings; Rules-BoN in 3/106 and 2/32.
  - Example: the SC filter drawing loses `vbiasp1`, `vbiasp2` and `vbiasn`.
  - These drawings still count as "exact".
- **Weave and ELK draw no port names at all** (AG: all 599 port-name instances missing for both). ELK therefore controls symbol artwork, but not annotation.
- **Another duplicate:** `al_inverter_v1` = `al_inverter_v2`, besides the three duplicates the reviewers listed.
- **Under ANCHOR's own selection score**, ANCHOR beats Rules-BoN on ALIGN (19.3 vs. 23.7; better/worse 17/3, p=0.001), ties on AG (42/45, p=0.30) and loses on anonymized netlists (8/29, p<10⁻³). The ALIGN gain is real for the declared objective. What is contested is the price of a label (0.3 crossings).
- **The pool design costs ANCHOR when the LLM loses.** These numbers are conditioned on which candidate was selected:
  - AG circuits where the LLM intent was selected: 8.6 vs. 9.8 crossings (31/9).
  - AG circuits where the rules-only default was selected: 13.5 vs. 12.6 (9/18), because ANCHOR has one rules candidate against Rules-BoN's four.
- **`al_powertrain_binary`:** ANCHOR's 0-crossing drawing has an aspect ratio of 95.7 (Rules-BoN: 21.0).
- **The "names carry more semantics on ALIGN" explanation is unsupported.** AG circuits get the AnalogGenie text description and canonical port names; ALIGN circuits get no description.
- **Weave's "labels" are mostly VDD flags.** Label counts are only comparable across tools for non-rail nets.
- **Page budget:** about 1.3 columns are free if the references move entirely to p.7 (see §6).

## 4. Action list

### MUST

**M1. Re-scope the LLM claim: at matched budget it is mainly a label and island policy.**
Raised by all reviewers, the claim auditor and the compliance checker. Verified.

Evidence from existing data:
- ALIGN label symbols: 8.6 vs. 2.8 per design. Largest wins and their label changes:

  | Design | Crossings (Rules-BoN → ANCHOR) | Label symbols (Rules-BoN → ANCHOR) |
  |---|---|---|
  | `powertrain_binary` | 37 → 0 | 0 → 63 |
  | SC filter | 45 → 10 | 6 → 21 |
  | `unity_gain_buffers` | 8 → 2 | 0 → 34 |
  | `telescopic_ota_with_bias` | 5 → 1 | 0 → 25 |

  - Spearman correlation between label change and crossing change: −0.68.
  - On the 19 designs where ANCHOR adds no labels: 3.2 vs. 3.6 crossings (2/1). This subset is chosen after the fact, so it is not causal evidence.
- At the score's own label price (0.3): ALIGN 8/9, p=0.54; AG 28/50, with ANCHOR worse, p=0.007.
- Selection rates: the LLM intent is selected in 55/107 AG, 21/33 ALIGN and 4/45 anonymized circuits. Critic revisions are accepted in 36/214 AG rounds and 11/66 ALIGN rounds.

Where: `abstract.tex` l.13–14; `intro.tex` l.42–44; `experiments.tex` l.76–82 and l.151–155; `conclusion.tex` l.7–8; Table I (`experiments.tex` l.1–19, `main_rows.tex`); `method.tex` l.95.

Changes:
- **(a) Abstract, last sentence.** Replace with:
  "At a matched candidate budget, the LLM's main lever is which nets become labels: on ALIGN designs it halves crossings (3.2 vs.\ 6.4) while drawing three times as many net labels (8.6 vs.\ 2.8 per design), and on AnalogGenie it gives no significant gain."
- **(b) Sec. V-A paragraph.** Replace with:
  "\textbf{What the LLM adds at matched budget.} The rule-based flow already removes most crossings (Rules); the question is whether the LLM's intent beats drawing more rule candidates. On AG, \sys{} and Rules-BoN do not differ significantly in crossings (11.0 vs.\ 11.2, $p$=0.36); \sys{} has fewer bends (59.7 vs.\ 62.0, $p$=0.027) and 17\% larger drawings ($p<10^{-5}$). On ALIGN it halves crossings (3.2 vs.\ 6.4; 12/2, $p$=0.006) and cuts bends by 22\% ($p<10^{-3}$), mainly by choosing label nets, which also splits the drawing into islands: 8.6 net-label symbols per design vs.\ 2.8, 10 of its 12 wins add labels, and where it adds none crossings are similar (3.2 vs.\ 3.6, $n$=19). Counting each label as a crossing reverses the comparison (11.8 vs.\ 9.2, $p$=0.03); at our selection score's label price (0.3) the difference is not significant. [controls] The LLM intent is selected for 55 of 107 AG and 21 of 33 ALIGN circuits; otherwise \sys{} keeps one rules-only candidate against four for Rules-BoN."
- **(c) Table I.** Add a column L = net-label symbols on non-rail nets per block. Values are in the `RESULTS.md` "lab" columns and in `PAPER_STATS`. Make room by collapsing the per-tier Ex. columns into one Ex. column.
- **(d) Sec. III-F.** Give the score: $X+0.2B+0.001WL+10(1-\text{conv})+5H+0.3L+2{\cdot}10^{-6}A$.
- **(e) Contribution bullet 2.** Add "including how much comes from drawing nets as labels".

New controls:
- **No new LLM calls:**
  - Run `label_ablation.py`, which is already written but never run, on A2_align and A2_ag_main:
    - `nolab_s0`: the same intent without label nets.
    - `rbon_lab`: Rules-BoN given the LLM's label nets.
  - Add a deterministic **Rules-BoN+L** baseline: 4 seeds, the same score, and label every eligible in/bias/clk net with fan-out ≥3, or the eligible nets in the most crossing pairs from `metrics.problem_report`.
- **Preference judges on ALIGN, ANCHOR vs. Rules-BoN:**
  - Use `run_evals.py --set align_main --pairs agent_vis:rules_bon`.
  - 33 designs × 2 orders × 2 judges = 132 calls.
  - This can run now, because both methods use the same renderer.
- **Decision rule:** if Rules-BoN+L matches ANCHOR, lead the title and contributions with the verified engine (see C10).

Effort:
- Code: about 2 h.
- Compute: under 1 h for ALIGN; 2–3 h for AG S–L (ag0113 alone takes 8 h; cap it or exclude XL).
- Writing: about 2 h.

**M2. Exactness: fix the case and port-name bugs, define "exact" honestly, and drop "correct by construction".**
Raised by the analog-CAD, LLM-eval and kill reviewers and the claim auditor; the port-name bug is new. Verified.

Evidence:
- **Case bug.**
  - `netlist.py` `parse_netlist` keeps names verbatim, while `extract.py` l.71 lower-cases label names.
  - In `al_telescopic_ota_with_bias`, D1 drives m4/m5 and d1 drives m12/m15 (d1 is also the subcircuit port). SPICE treats these as one node; the parser makes two.
  - As a result, the m12/m15 mirror gates in Fig. 1 sit on a floating net.
  - This is the only case collision among the 237 netlists.
- **Name-blind check.** `graph.equivalent` labels devices by kind and nets by class only, so swapped `vinp`/`vinn` labels pass.
- **No exact fallback.** `agent._realize_intent` (l.208–214) returns the last ladder rung even if it fails the check.

Changes:
- **(a)** Case-fold net and instance names for SPICE/HSPICE input (not Spectre) and add a regression test. Re-run that one design for all 7 methods (minutes), then update the ALIGN column and Fig. 1.
- **(b)** When labels roll back, place the port terminal instead.
- **(c)** Add a name check: (i) every named port is drawn with its name; (ii) an anchored isomorphism using instance names plus label and port text, case-insensitive. Run it on the released `.drawio` files without regenerating them. Report a separate "ports named" column, since Weave and ELK draw none.
- **(d)** If every ladder rung fails, emit a drawing with all non-rail nets as labels, which is exact by construction of the extractor. Otherwise state that 237/237 is an empirical result.

Text changes:
- **Sec. IV Metrics** (`experiments.tex` l.46–47): "\emph{Exactness}: the circuit extracted from the emitted file (geometry and label text only) is isomorphic to the input as a device–net graph with device types, terminal roles and rail classes (strict, and bulk-agnostic for tools that draw 3-terminal MOS symbols). The check ignores names; we report separately whether every named port appears in the drawing."
- **Contribution bullet 1** (`intro.tex` l.39–41): "...a convention-aware flow whose output is verified on the emitted, editable diagrams.net file: all 237 benchmark netlists (...) are drawn connectivity-exact."
- **Key idea, last sentence** (`intro.tex` l.34–35): "The LLM can change how a circuit is drawn but not what is drawn: every candidate is re-read from the emitted file and checked before it can be selected."
- **Fig. 2:** change the legend "correct by construction" to "rule-based / solver", and the output box to "verified exact".

Effort: about 1 day of code. The ANCHOR re-realization folds into S1.

**M3. Rebuild Fig. 1, which misrepresents both the baseline and the circuit.**
Raised by all reviewers for size, position and caption; the export defects are new (§3).

Further evidence:
- The Weave panel shows the orphan VDD stub and ground flag left by the helper source (present in 101/107 AG Weave drawings).
- The ANCHOR drawing reflects the D1/d1 split.
- It hides the diode connections of m5, m10 and m13 behind labels.
- Device count: 36, not 32.
- Not typical: 119 crossings is the third-highest Weave result on ALIGN (after 2454 and 285).

Change:
- Re-export through the working PNG or SVG path (at least 600 dpi, or SVG→PDF) and check it visually.
- Use `figure*` at the top of p.2, or `[b]`, so it no longer sits above the abstract.
- Crop to the OTA core plus the bias network; use text of at least 6 pt and lines of at least 0.4 pt.
- Remove the helper residue and mark Weave's crossings.
- Regenerate after M2(a).

Caption: "The same ALIGN design (telescopic OTA with bias network, 36 devices) drawn by Weave~\cite{weave} (left, 119 crossings; one of the three ALIGN designs where Weave draws the most crossings) and by \sys{} (right, 1 crossing, 25 net-label symbols; Rules-BoN: 5 crossings, no labels). Both pass the isomorphism check; ELK draws 153 crossings." Update the numbers after the D1/d1 re-run.

Also change "Fig. 1 shows a typical case" (`experiments.tex` l.74) to "a large case".

Effort: 0.5 day. Space: about +0.15 column.

**M4. The anonymized-names experiment measures a verification bug; fix it and re-run.**
Raised by the claim auditor, the LLM-eval reviewer and the kill reviewer. Verified.

Evidence (E2_anon logs):
- 63 of 90 critique revisions scored 1e9, i.e., they failed strict exactness.
- All failures are in circuits with PMOS: 32 of 37 PMOS circuits, 0 of 8 PMOS-free circuits.
- The LLM intent was selected in 4/45 circuits, and 1/90 revisions was accepted.

Mechanism:
1. `realize.choose_symbol` (l.23–29) uses the context-aware `is_supply()`. A PMOS on an LLM-declared supply (e.g., n12) therefore gets a 3-terminal symbol.
2. `extract.py` (l.109–118, 168–172) ties implied bulks only to supply nets recognized by name (`is_supply_by_name`). The bulk becomes a new "VDD" net.
3. Strict isomorphism fails, and `score()` returns 1e9 (`agent.py` l.180–181).

Two further points:
- The fix may reverse the conclusion. Rules cannot recognize a renamed supply, which is exactly what the LLM's rail roles provide. The same bug may also explain the "– rail roles" ablation (−9%).
- `datasets.anonymize` keeps the AnalogGenie captions (l.159), and the paper does not say so.

Change:
- In `extract.py`, treat the net of every vdd/gnd-role symbol as a rail root for implied bulks.
- Add a unit test with a PMOS on a declared rail.
- Re-run E2_anon: 45 circuits × {rules, rules_bon, agent_vis}. Plan calls are cached; about 90 new critic calls; 2–3 h of compute.
- Re-run C2_abl_norails as well.

Interim text (`experiments.tex` l.186–188): "In this run, 63 of 90 critique revisions failed the strict check because PMOS bulks on an LLM-declared supply were extracted as a separate net (fixed in the final version); \sys{} therefore returned its rules-only candidate in 41 of 45 circuits and matches single-candidate Rules (8.3 vs.\ 8.4)."

Also:
- Delete "absent on anonymized netlists" (l.206–207) and, in the conclusion (l.8), "does not replace good rules when names carry no meaning".
- In Setup (`experiments.tex` l.30–33), add: "AG and anonymized circuits keep the AnalogGenie text description; ALIGN and LTspice circuits have none."

**M5. Human evidence: start now (longest lead time).**
Raised by all three reviewers. Verified: there is no human data, but the study tool `E:\DAC\Netlist2Schematic\human_study\study.html` (90 AG pairs) is ready.

Plan:
- Regenerate the study with `make_human_study.py` after the M6 rendering fixes, and add ALIGN pairs.
- About 30 pairs per rater:
  - 15 ANCHOR vs. Rules-BoN, including the label-heavy wins from M1,
  - 10 ANCHOR vs. Weave,
  - 5 ANCHOR vs. ELK.
- At least 5 analog designers.
- Report win/tie/loss with Wilson CIs, Krippendorff's α, and Cohen's κ between each VLM judge and the humans.
- Add a paragraph in Sec. V-B and update the Limitations (l.204–205) and the Conclusion (l.9).

Effort: about 1 day of author time, 1–2 weeks of calendar time.

Fallback, if no designers can be found:
- Validate the judges on Circuits-LTSpice: human drawing vs. ELK, Weave and ANCHOR.
- 52 circuits × 3 pairs × 2 orders × 2 judges = 624 calls, under 1 day.
- State plainly that no designer study was done.

**M6. Make the VLM evidence fair and report it fully.**
Raised by the LLM-eval, kill and analog-CAD reviewers; the ELK annotation point is new.

Ties and win rates:
- `evals.py` l.61–67 merges explicit ties and order-inconsistent votes into a score of 0.5.
- Grok gives 0.5 on 38/90 pairs vs. Weave, 56/90 vs. ELK and 60/90 vs. Rules-BoN.
- Tie-inclusive win rates:

  | Comparison | GPT-6-astra | Grok-4.6 |
  |---|---|---|
  | vs. Weave | 100% | 77.8% |
  | vs. ELK | 99.4% | 65.6% |
  | vs. Rules-BoN | 49.7% | 53.6% |

Rendering differences:
- Weave renderings have no junction dots (`n_dots`=0 in all 107 AG drawings).
- Ambiguous 4-arm junctions without a dot: median 1 per M-tier drawing (22 of 30 M drawings); dot-less T-junctions: median 5.
- 101/107 Weave drawings keep the helper source's stub and ground flag.
- Weave and ELK draw no port names (§3).

Scope:
- All VLM evaluations ran on AG only (`launch_final.sh` l.34–36 and l.52–53).
- Yet `conclusion.tex` l.6–7 says they confirm the gap on "real analog designs".

Change:
- Apply LTspice's junction-dot rule to Weave, delete the helper residue, and add port terminals to the Weave and ELK renderings (or render all methods without port names).
- Re-run visual round-trip: 60 circuits × 4 methods × 2 readers = 480 calls.
- Re-run preference: 90 circuits × 3 pairs × 2 orders × 2 judges = 1,080 calls.
- Run both on ALIGN designs with at most about 40 devices.
- In total about 1 day and roughly $100 at the prices in `llm.py`.

Text:
- **Table II:** add n per column, win/tie/loss, the tie-inclusive rate, and the exact read-back rate for every method (Rules-BoN 42%).
- **Abstract l.12:** report tie-inclusive rates.
- **Conclusion l.6–7:** "on AnalogGenie circuits" unless ALIGN is evaluated.
- If the re-run is not done, state the rendering differences in Sec. IV and remove "141 of 142" from the abstract.

**M7. ALIGN headline: pair it, deduplicate it, and report medians.**
Raised by the analog-CAD, LLM-eval and kill reviewers and the claim auditor. Verified.

Evidence:
- Weave's mean of 99.5 is over its 31 exact designs; ANCHOR's 3.2 is over all 33. On the common 31, ANCHOR's mean is 1.45.
- `powertrain_binary` holds 80% of Weave's ALIGN crossings (2454 of 3086).
- Excluding it (n=30): Weave 21.1, ELK 20.7, ANCHOR 1.5.
- Duplicates:
  - `five_transistor_ota` = `_Bulk`
  - `high_speed_comparator` = `_charge_flow`: identical netlists, yet ANCHOR draws 3 vs. 4 crossings and Rules-BoN 4 vs. 3
  - `telescopic_ota` ≈ `_guard_ring` (0 vs. vss)
  - `inverter_v1` = `inverter_v2`
- 10 designs have at most 5 devices, and 10 designs have 0 crossings for every method.
- Core set: 21 unique designs with at least 6 devices.

  | Comparison on the core set | ANCHOR mean | Baseline mean | ANCHOR median | Baseline median | Better/worse | p |
  |---|---|---|---|---|---|---|
  | vs. Weave (n=19 exact) | 2.2 | 161.5 | 1 | 10 | 15/1 | <10⁻³ |
  | vs. ELK | 4.8 | 324.5 | 1 | 18 | 18/0 | |
  | vs. Rules-BoN | 4.8 | 10.0 | 1 | 3 | 12/1 | 0.005 |

Text:
- **Abstract l.9–11:** "33 ALIGN example designs (21 unique with $\ge$6 devices, up to 156)" and "on ALIGN, from a median of 3 (Weave) and 4 (ELK) to 0 crossings per design".
- **Contribution bullet 4** (`intro.tex` l.49–50): make the same change.
- **Setup** (`experiments.tex` l.27–28): describe the set, the selection rule (at most 500 devices; the 978-device design excluded) and the duplicates.
- **Results** (l.72–74): give paired numbers.
- **Table I:** footnote the ALIGN header.

Effort: 1–2 h, existing data only.

**M8. Correct runtime and cost; the current numbers are wrong.**
Raised by the claim auditor, the LLM-eval, kill and analog-CAD reviewers, and the compliance checker. Verified.

Evidence:
- `agent.py` l.296 counts cached calls as 0 s. On AG, 192/321 calls were cache hits; on ALIGN, 67/99. The logs keep each call's real latency.
- Recomputed values:

  | Tier | LLM time per schematic (reported) | Median wall time incl. LLM (reported) |
  |---|---|---|
  | S | 26.6 s (2.5) | 28.8 s (1.9) |
  | M | 51.9 s (17.8) | 111 s (78) |
  | L | 67.4 s (45.6) | 281 s (264) |
  | XL | 112.1 s (92.4) | 20.3 min |

- The XL mean is 54 min. The maximum is 8.0 h (ag0113, 69 devices); Rules-BoN also takes 8.0 h on it.
- Table IV, LLM seconds (reported): Haiku 30.6 (16.8), Sonnet 48.9 (21.4), DeepSeek 10.5 (4.8), GPT-6-astra 366.0 (153.4). The ≈7.5× ratio still holds.
- Wall time includes `evaluate()`, draw.io writing and PNG rendering for every method (`run_bench.py` l.67–150).
- Weave, ELK and LLM-direct rows were merged from an earlier batch (`launch_final.sh` l.11–29).

Text (`experiments.tex` l.197–201): "\sys{} makes three LLM calls per schematic (4.8k--10k input, 1.5k--5.6k output tokens, S to XL), i.e., 27--112\,s of LLM time on average (from the call log; 60\% of calls were replayed from a response cache). Median wall-clock time including that latency is 29\,s, 111\,s, 281\,s and 20\,min for tiers S to XL (Weave: 0.6\,s to 6.4\,min); the XL mean is 54\,min and the slowest circuit (69 devices) took 8\,h, spent in solving and routing several candidates (all times include evaluation and rendering; [CPU], 6--8 parallel jobs, 2 CP-SAT workers). A log--log fit of crossings$+1$ against device count ($n\ge5$) gives exponents of 1.5 (\sys{}, Rules-BoN) vs.\ 2.4--2.5 (Weave, ELK)."

Also fix Table IV accordingly. Effort: 1 h.

**M9. Factual corrections and overclaims (text only, about 2 h).**
- `abstract.tex` l.9: "3--72" → "2--72".
- `intro.tex` l.25–28 → "Schemato~\cite{schemato} degrades sharply beyond about five components, frontier LLMs drawing end to end are rarely exact beyond the smallest circuits (Sec.~V-A), and EEschematic... To our knowledge, no prior work..."
- `method.tex` l.37–38 and `experiments.tex` l.81: "only externally named nets" → "only nets whose names are not auto-generated (not net/n/node/x$\langle k\rangle$)". Also "4.9 vs.\ 0.7 per M circuit" → "4.9 vs.\ 0.7 net-label symbols per M circuit".
- `method.tex` l.58–59: "$|2x_d-\alpha_g|$" → "$|x_d-\alpha_g|$". Add "$C$ is the number of slot columns".
- `method.tex` l.92–98: "convention violations" → "per-category convention scores". Replace the last two sentences with: "...so refinement never selects a candidate with a higher score or one that fails the check. The pool always contains the rules-only intent, so \sys{} never scores worse than its own rules-only candidate; Rules-BoN receives the same number of candidates."
  - Placement is not deterministic: in 33 of the 52 AG circuits where ANCHOR returned its rules-only candidate, that drawing differs from the separate Rules run.
- `experiments.tex` l.39–40: delete "which also stands in for building-block methods~\cite{hsulin}". l.44: say that the Weave, ELK and LLM-direct rows come from an earlier batch, re-scored with the final extractor.
- `experiments.tex` l.71: "38\% (vs.\ Weave) and 43\% (vs.\ ELK) fewer bends".
- `experiments.tex` l.78 and l.186: "statistically equal" / "equal to" → "no significant difference from".
- `experiments.tex` l.79–80: delete "whose names and structure carry more semantics".
- `experiments.tex` l.152–153: "the critic mostly confirms the plan" → "most critique revisions do not lower the selection score (36 of 214 accepted on AG)".
- Table I caption: say that EEschematic ran on 15 S and 15 M circuits and that means are over each method's exact drawings. Replace the LLM-direct ALIGN "0.0" with "–" and a note "(2 designs)".
- Use one name for the plan-only variant: "ANCHOR (plan only)" in both Table I and Table III, and define it in Sec. IV.
- `conclusion.tex` l.3–10: rewrite around M1, M4 and M6 ("...on AnalogGenie circuits independent VLM readers and judges confirm the gap... at matched budget its contribution is mainly a labeling policy..."). l.15–16: "produced by scripts" is untrue for the hand-typed Tables II–IV (see S8).

**M10. AI disclosure, as required by DAC 2027 policy.**
The section must name the LLMs and the sections they were used for. Replace `conclusion.tex` l.13–16 with:

"[Exact model name and version] drafted and edited the text of Sections I–VI and wrote the experiment code, including the scripts that produce Tables I–IV and Figs.~1 and~3; [model] drew Fig.~2. The authors directed this work and checked all text, numbers and citations. Separately, LLMs are components of the method (Claude Sonnet 5, Claude Haiku 4.5, GPT-6-astra, DeepSeek-Chat; Sec.~III) and of the evaluation (GPT-6-astra, Claude Opus 5.5, Grok-4.6; Sec.~IV)."

Effort: 15 min.

### SHOULD

**S1. Variance and statistics (high priority).**
- CP-SAT runs under a 10 s wall-clock limit with 2 workers (`place.py` solver parameters; `launch_final.sh` l.6), so results are nondeterministic:
  - The rules-only candidate inside ANCHOR differs from the separate Rules run in 33/52 AG and 26/41 anonymized circuits.
  - The duplicate comparator netlists give different crossing counts.
- Do:
  - Use deterministic CP-SAT: 1 worker, a fixed seed and a deterministic time limit.
  - Log the metrics of every candidate, which makes label-weight sensitivity a cheap re-selection.
  - Run 3 repeats (LLM `sample_id` 0–2) of ANCHOR and Rules-BoN on ALIGN and on the 45-circuit subset, using the code with the M2 and M4 fixes.
  - Report mean ± sd, Holm-corrected p-values per family, and Hodges–Lehmann differences with bootstrap CIs. Add tests for the backbone comparison.
- Effort: about 16 job-hours (2–3 h with parallel jobs) plus about 470 LLM calls.

**S2. Pool and control design.**
- Report `agent_bon` (3 plan samples + default = 4 candidates) as the matched control for the critique. Note that "plan only" has 2 candidates, not 4.
- Consider a union pool that gives unused budget to rule seeds (§3 shows where ANCHOR loses).
- State plainly:
  - Removing structure hints (−12%) and rail roles (−9%) both point the favourable way (n.s.).
  - The visual critic shows no measurable benefit (+3%, p=0.64).
  - The text-only DeepSeek critic (5.02 crossings) beats the default Sonnet backbone (6.09); justify the default.

**S3. Disclose parameters** in 3–4 sentences or a small table:
- Eq. (1) weights and C
- CP-SAT limit and number of workers
- rip-up iterations
- `PITCH_LADDER`
- island threshold
- score weights
- the ELK options (direction RIGHT, star-decomposed nets)

**S4. Metrics designers care about (existing drawings).**
- Aspect ratio: AG medians are ANCHOR 1.7, Weave 0.43, ELK 0.41; `powertrain_binary` is 95.7.
- Convention components per method: on ALIGN, conv = Weave 0.38, ELK 0.65, ANCHOR 0.93, which supports the paper's convention claim.
- Hidden diode connections: gate and drain shown only through labels (m5, m10 and m13 in Fig. 1).
- Labels on non-port nets.
- State that device parameters are not drawn.
- Note that the convention score can disagree with visual quality (SC filter: 0.70 vs. 1.00).
- Effort: 0.5 day.

**S5. Positioning.**
- Add commercial netlist-driven schematic generation (Virtuoso, SpiceVision PRO) and the template patents (Cadence US 7,917,877; Mentor US 8,504,953). These are already listed in `E:\DAC\Netlist2Schematic\idea-stage\lit\E_paper_anatomy.md`.
- Cite classic structure recognition and symmetry extraction next to GANA and ALIGN.
- Add one sentence each on the differences from Weave and from Hsu & Lin.
- Cost: 3–4 references, about 0.15 column.

**S6. Separate development from test circuits.** The pilot (`ag_strat --per-tier 8`, seed 0) is the first 8 circuits of each tier of `ag_main` (same shuffle in `datasets.stratified`). Either disclose this, or evaluate on a fresh sample drawn with seed 1 (15 circuits per tier, S–L): about 0.5 day.

**S7. Figs. 2 and 3.**
- Fig. 2: the legend lacks blue (stage 1) and purple (stage 5); box text is 5.7–6.8 pt; "LVS" is never defined.
- Both figures embed Type 3 fonts: NotoSansCJK (circled digits in Fig. 2) and DejaVuSans (Fig. 3).
- Fig. 3: text is 4.2–6.1 pt; the fitted slopes are not drawn; the caption names neither methods nor hardware.
- Fix: all text at least 7 pt, `pdf.fonttype=42`, distinct marker shapes, fit lines, and a full caption.

**S8. Build and table hygiene.**
- Fix the current-kernel build failure: put `\bottomrule` inside `main_rows.tex` or use `\@@input`.
- Table III: `\tabcolsep` 2pt, or shorter row labels.
- `tables\ablation_rows.tex` is stale and differs from the printed Table III. Generate Tables II and IV from scripts.
- Table II: consistent bolding (Rules-BoN has the best reference agreement; the F1 differences are n.s.).
- Table IV: header "LLM time (s)"; define X, B and "–".
- Use one name per tool and model: GPT-6-astra, Claude Opus 5.5, DeepSeek-Chat, draw.io, Circuits-LTSpice.
- Expand VLM, MLLM, ELK, BoN, CP-SAT, LVS, OTA, LDO, VGA and SC at first use.
- Add `\hyphenation{AnalogGenie AnalogCoder AMSnet}`.

**S9. Bibliography.**
- `refs.bib` l.84: "Chia-tung Ho" → "Chia-Tung Ho". It currently prints as "C. tung Ho".
- `refs.bib` l.267: "Giuseppe DiBattista" → "Giuseppe {Di Battista}".
- Normalize venue names; drop locations, publishers, months and redundant arXiv IDs. This also lets the references fit on p.7 (§6).
- Verify the EEschematic (ISCAS 2026) and Schemato (MLCAD 2025) entries; the project's own notes mark both UNVERIFIED.

**S10. Runtime measured in isolation.**
- Time generation only (no evaluation or PNG rendering), one job at a time, on stated hardware, for all methods on 30 circuits.
- Break the time down by stage.
- Add a time-capped mode and a compute-matched Rules-BoN.
- Effort: about 1 day.

**S11. Double-blind hygiene.**
- The PDF CreationDate carries the authors' time zone, and the producer banner reads TeX Live 2019. Add `\pdfinfoomitdate=1` and `\pdfsuppressptexinfo=-1`, or strip the metadata.
- Remove the `/media/lenovo/...` paths before any code release.

**S12. Reference agreement.** State the chance level (0.5; Weave's 0.468 is below chance) and add a mirror-invariant variant.

### COULD

- **C1.** LLM-direct with 2 repair rounds fed with the extractor's diff (3 calls, S and M tiers).
- **C2.** ELK with direction DOWN, and "ELK placement + ANCHOR router" to separate placement gains from routing gains.
- **C3.** Hsu & Lin's block-compliance metric.
- **C4.** An independent symmetry extractor.
- **C5.** Dollars per schematic: about $0.04–0.11 with Sonnet 5 list prices.
- **C6.** A gallery figure with one failure case, if ≥0.35 column remains.
- **C7.** Human transistor-level references from AMSnet 2.0.
- **C8.** An LTspice `.asc` backend; m-factor collapsing for parallel device arrays; a hierarchical example.
- **C9.** Make the text-only critic the default.
- **C10.** Retitle around the verified engine if M1's controls erase the LLM gain.

## 5. Reviewer claims rejected or corrected

1. **Analog-CAD reviewer: "Rules-BoN candidate diversity is likely low."** Rejected. Rules-BoN cuts crossings vs. single-candidate Rules by 21% on AG, 18% on ALIGN and 19% on the 45-circuit subset. Part of that diversity is wall-clock nondeterminism.
2. **Analog-CAD and kill reviewers: "Rules-BoN has no label channel."** Corrected. Rules-BoN places labels through island bridging and the routing fallback (ALIGN 2.76 per design, mostly `test_vga` and the SC filter). What it cannot do is choose label nets. The label-matched subset is selected after the fact.
3. **Analog-CAD and LLM-eval reviewers: "The anonymized collapse is caused by the closed label channel."** Secondary. The main cause is the verification bug (M4).
4. **LLM-eval reviewer: "Label-weight sensitivity by re-selecting among logged candidates."** Not feasible as stated. Only the final candidate's metrics and per-round scores are logged; it needs re-realization or S1-style logging.
5. **LLM-eval and kill reviewers: "ELK uses the same renderer and symbols, so the ANCHOR-vs-ELK judgments are clean."** Rejected in part. ELK draws no port names; it controls artwork but not annotation.
6. **Kill reviewer: "About 26 dot-less junctions in the median M-tier Weave drawing."** The direction is right, but the size depends on the definition:
   - Points where LTspice would draw a dot: median ≈33.
   - Ambiguous 4-arm junctions away from pins: median 1.
   - T-junctions without a dot: median 5.
7. **Analog-CAD reviewer: "The VSUPPLY_0 source is visible in Fig. 1."** Corrected. The source symbol is not drawn; its stub and ground flag remain. The larger defect, missed by everyone, is that the Weave panel lost all of its transistor symbols in the PDF export.
8. **Analog-CAD reviewer: "Every method scores 0 on the 10 designs with ≤5 devices."** Weave has 1 crossing on two of them. The reviewer's duplicate list also misses `inverter_v1` = `inverter_v2`.
9. **Analog-CAD reviewer: "Structure recognition is re-implemented without citation."** Overstated. GANA and ALIGN are cited; adding classic references is still advisable (S5).
10. **LLM-eval reviewer: "Labels account for all of the gain."** Qualified. Under the method's own selection score, ANCHOR still beats Rules-BoN on ALIGN (17/3, p=0.001). The open question is the price of a label, which only judges or designers can settle (M1, M5). The paper's "part of" remains wrong.
11. **LLM-eval reviewer: "The default candidate is essentially the Rules output."** True in design, but because of CP-SAT nondeterminism it differs from the separate Rules run in 33/52 cases.
12. **Kill reviewer K4: "Verification and the safe-mode ladder come from Weave."** The paper already credits Weave for both; this is a framing point, not a defect.

## 6. Page budget (DAC: 6 content pages + 1 references-only page)

- **Current layout.** The body ends 58% of the way down p.6's left column (y≈437 of 719 pt). The references take ≈1.77 columns: 0.41 column on p.6 left, all of p.6 right, and ≈0.36 column on p.7.
- **Space available.** After normalizing the bibliography (S9), the references fit on p.7 alone. That frees about 1.4 columns on p.6. Keep about 5 lines for the camera-ready author block, leaving **≈1.3 columns** usable.
- **Proposed use:**

  | Item | Space (columns) |
  |---|---|
  | Fig. 1 as cropped `figure*` | +0.15 |
  | ALIGN/LLM table: X, B, L, crossings+labels, score, controls, preference | +0.30 |
  | Rewritten Sec. V-A | +0.15 |
  | Human study and VLM validity | +0.30 |
  | Exactness definition and variance | +0.10 |
  | Parameters and score | +0.10 |
  | Related work | +0.10 |
  | **Total** | **≈1.2** |

- **Reserves if needed:** fold Table IV into two sentences (−0.15) and trim Sec. III-A (−0.05). Add the gallery figure (C6) only if at least 0.35 column remains.
- **Table I** keeps its width: collapse the per-tier Ex. columns into one and add an L column per block.

## 7. Suggested order of work

- **Week 1:**
  - Fix M2(a), M2(b), M4 and the M6 renderers.
  - Rebuild the human study and recruit raters (M5).
  - Run the M1 controls, the ALIGN preference run, the E2_anon re-run and the VLM re-judging.
- **Week 2:**
  - S1 repeats on the fixed code, which also re-realizes ANCHOR.
  - Human study in the field.
- **Week 3:** text, tables and figures for M1, M3, M7, M8, M9 and S4.
- **Week 4:** S7–S12, a final audit, and the abstract by Nov 11.

My verification scripts are in `D:\_Organized\Temp-Review\_RootDirs\temp\claude\D--\b76d975c-0b76-4f56-b937-57e431a1ae1a\scratchpad\` (`*.py`). No project file was modified.