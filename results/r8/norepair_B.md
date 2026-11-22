# Candidate B from the unrepaired first draft (round 8, dev, no model call)

Replay: `run_studio.py --arm draft_plan_only --repair 0 --cache-mode read` on the cached first drafts of the probe30
run (Opus 5.5, 83eefe70) and of the backbone pilot (Sonnet 5.5 / Haiku 5.5, 029c670a, 5 pairs). One model call per
pair (the first draft, replayed), no repair: the engine realises the draft's layout intent (plan_from_drawing, pinned)
and the result goes through the xschem gate. Records: runs/r8_probe_83eefe70/norepair_B/.

| backbone | pairs | first draft valid (A, no repair) | A after <=2 repairs | B from the first draft | B DF-X | B DF-X after repair | method (llm_draft_loop) |
|---|---|---|---|---|---|---|---|
| Opus 5.5 | 30 | 23 | 30 | 29 | 0.681 | 0.697 | 0.693 |
| Sonnet 5.5 | 5 | 4 | 5 | 5 | 0.514 | 0.592 | 0.548 |
| Haiku 5.5 | 5 | 2 | 5 | 5 | 0.482 | 0.420 | 0.390 |

- The one Opus failure (ag-2455): the first draft gave no readable drawing (0 of 43 devices placed), so there is no
  intent to realise.
- LLM-direct on the same 30 pairs: 30/30 after its repair rounds, DF-X 0.670 at 1.4 calls.
- Reading: exact realisation makes validity almost independent of the drawing errors of the model's draft; the
  repair rounds matter for A, not for B. On the 5 Haiku pairs B from the first draft is above the repaired pipeline
  (n = 5, not a claim).
