# Pre-registered selection of the final ANCHOR configuration (round 2)

Written 2026-10-04, after the round-2 code fixes (tag `freeze-v2`) and **before any stage-1 result was read**.

## Candidates (all with Claude Sonnet 5, matched budget of 4 candidates unless noted)
| tag | LLM calls | pool |
|---|---|---|
| `agent_plan` | 1 | LLM plan + rules-only default (2 candidates; round-1 "plan only") |
| `agent_vis` | 3 | plan + default + 2 visual critique revisions (round-1 configuration) |
| `agent_seeds` | 1 | full plan realized with 3 placement seeds + default |
| `agent_roles` | 1 | role/label/symmetry decisions only (no geometric hints) x 3 seeds + default |
| `agent_labels` | 1 | only the LLM's label nets (rules placement otherwise) x 3 seeds + default |

Controls: `rules` (1 candidate), `rules_bon` (4 seeds), `rules_bonl` (4 seeds, half with name-based heuristic labels).

## Data used for the choice
AnalogGenie development tiers S-L only (`ag_main_sl`, 90 circuits). ALIGN, Circuits-LTSpice, the held-out AnalogGenie
sample (`ag_test`, 90 circuits drawn with a different seed, disjoint from `ag_main`) and both anonymized sets are
**evaluation-only**. XL circuits (17) are not used for the choice (cost).

## Rule
1. Primary criterion: mean selection score (`agent.score`, the method's fixed objective, lower is better) over the
   circuits on which all five candidate configurations are exact.
2. If the best two configurations differ by less than 2% of the best mean score, prefer fewer LLM calls, then fewer
   candidates.
3. The chosen configuration is FINAL for every stage-2 run (held-out AG, XL, LTspice, anonymized, backbones,
   repeats, VLM evaluations). All five configurations remain reported wherever they were run; their ALIGN results are
   labeled exploratory because ALIGN was not held out from development in round 1.

## Default label rule
`validate_intent` admits label nets only with non-generated names (round-1 rule). The variant that also admits nets
the LLM declares as ports (`N2S_ABL=declports`) is a separately reported arm on the anonymized sets only.

## Outcome (applied 2026-10-04 to the stage-1 development runs, `scripts/select_final.py`)
All five configurations were exact on all 90 AG dev S-L circuits. Mean selection score (lower is better):
agent_labels 22.48, agent_roles 23.79, agent_vis 23.98, agent_seeds 25.36, agent_plan 25.54.
The best two differ by 5.8% (> 2%), so **FINAL = `agent_labels`**: the LLM decides only which nets to draw as labels;
placement and routing are the rule-based engine; 1 LLM call, 4 candidates (plan labels x 3 seeds + rules default).
Full output: refine-logs/SELECTION_RESULT.txt.

Post-selection correctness fix (freeze-v2.1): one held-out circuit (ag2897, a bandgap with a BJT whose collector and
emitter are both on VDD) was not drawn exactly by the rules-family methods. The last-resort fallback now draws rail
connections by name; it runs only after every other attempt failed, so no previously exact drawing changes. The three
affected held-out rows were re-run.
