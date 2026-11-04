# Explicit tree-distance heuristic: bounded engineering amendment

Astra design review; same-family / provisional under ARIS. This amendment responds to the existing large filter's long actual routing evaluation. It does not reopen the research direction, change the input circuit, use official-image geometry, or change the designer objective.

## Decision and evidence

Proceed with an explicit opt-in `tree_heuristic='tree_l1'` for a separately identified engineering run. Preserve `bbox` as the default and preserve the in-flight run-08 without changing its process, budget, or records. Root's proposed boundary is appropriate: add the option to `Router` / `route_all`, a default-bbox `ProbeConfig` field, explicit forwarding in drawing only for nondefault mode, evaluator cache-key separation, and an explicit review-runner CLI option. Do not change `EngineConfig` defaults or silently relabel the new run as the old experiment.

The sampled real stack in `/workspace/n2s-cloud/round5/run-08-live-stack.txt` is in `Router.search`, reached through negotiated rip-up/reroute during a normal pitch realization. The configured 900-second search budget is checked between candidate evaluations. It does not interrupt A* or a realization already in progress. The 200,000 expansion cap is per terminal search, not per candidate, per RRR pass, or per case. Therefore a 20-minute single evaluation is possible under the present code and should be reported as a soft-budget overrun, not hidden or reclassified as an on-time completion.

`Router.search` currently sets h to distance from the current cell to the axis-aligned bounding box of the whole routed tree. Every cell inside that rectangle gets h=0 even if the actual tree is far away. In a sparse L-shaped tree this reduces a large interior portion of the search to almost uniform-cost exploration.

A read-only probe copied the actual method in-process, changing only its h lookup and adding expansion counters. It did not edit production files or start another full filter search. The exact distance field was computed by the already installed SciPy `distance_transform_cdt(..., metric='taxicab')`, including construction in elapsed time. Results are saved in `/workspace/n2s-cloud/route-heuristic-probe/synthetic.json`:

| Inclusive grid extent | Source | h | Expansions | Elapsed seconds | Edges / bends / goal |
|---|---|---|---:|---:|---|
| 0..256 in x,y | (100,60), escape R | bbox | 22,137 | 1.532 | 61 / 1 / (101,0) |
| same | same | exact tree L1 | 64 | 0.0077 | same |
| 0..512 in x,y | (200,100), escape R | bbox | 68,537 | 4.768 | 101 / 1 / (201,0) |
| same | same | exact tree L1 | 104 | 0.0224 | same |

The tree is all cells along x=0 or y=0, with no obstacles. Bend cost is 4 and other extra costs are 0. This deliberately exposes the weakness of the bounding-box heuristic. It demonstrates substantial potential and preserves the fixture's routing result; it is not a measured speedup for the full 76-device filter.

## Correctness boundary

For a fixed nonempty tree T, define h(c)=min over t in T of |cx-tx|+|cy-ty|. Every legal grid transition moves one cell horizontally or vertically. If its cost is at least 1, h is an admissible lower bound and is consistent: h(c) <= 1+h(next) <= cost(c,next)+h(next). Ignoring obstacles, direction constraints, invalid junctions, and extra costs can only lower the estimate. Some tree cells cannot be joined from a particular direction; including them remains a safe relaxation. The mandatory first step from the source does not invalidate the bound at the state after that step.

However, the current method returns immediately when it generates a legal tree neighbor; it does not enqueue a goal and wait until that goal is popped with minimum f. It also does not compare all contributions on the final edge in that return branch. The existing implementation consequently lacks a standard A* optimality guarantee. Do not claim this change preserves a proven globally optimal route cost. Keep goal termination unchanged in this bounded amendment. Different legal paths and tie outcomes are expected; strict saved-drawing/native fidelity and actual visual review remain the acceptance criteria.

The new h cannot repair impossible geometry, an occluded terminal, an unreachable tree, or a poor placement. It does not guarantee a hard wall deadline. No tests should claim universal speedups, fewer expansions in every possible tie configuration, or unchanged rendered geometry in opt-in mode.

## Minimal implementation specification

1. Add `tree_heuristic='bbox'` as a backward-compatible final keyword to `Router`; pass it through `route_all`'s existing keyword path. Reject unknown modes clearly. Keep the existing bbox h code intact in the default branch.
2. For `tree_l1`, first handle existing immediate-return conditions (empty tree, unavailable first step, immediate legal join) as before. Avoid computing a distance field for a search that cannot start.
3. Create a local uint8 array over the inclusive current router bounds, initialized to one, with current tree cells set to zero. Compute SciPy's exact taxicab distance transform; use an integer array lookup for h. Keep coordinates translated by the bounds origin. Use no obstacle mask and no Euclidean distance transform.
4. Use a deterministic area guard before allocation, for example 2,000,000 cells. At that cap, input plus int32 output is about 10 MB; SciPy may require additional temporary memory. Do not allocate proportionally to unbounded coordinates. For unsupported/malformed bounds, absent in-bounds targets, out-of-bounds tree data, or a guard violation, use the existing bbox branch with an explicit fallback reason. Do not silently clip unknown target geometry to force a convenient array.
5. Require nonnegative bend, crossing, proximity, parallel, history, and region penalties for the lower-bound argument. If an unusual caller supplies negative penalties, record fallback to legacy bbox. This preserves the caller's preexisting behavior without making an admissibility claim for it.
6. The field belongs to one search invocation and one fixed tree. Do not cache it across tree growth, terminal attachment, rip-up, or different routing states. A global tree hash/cache is unnecessary scope for this amendment.
7. Preserve DIRS order, tie counter, path legality checks, all costs, expansion cap, RRR victim selection/order, number of rounds, default behavior, and text/rail/port generation.
8. Add `ProbeConfig.tree_heuristic='bbox'`. Pass the extra route keyword only for nondefault mode, and include the mode in the evaluator's cache key. The runner must record the explicitly requested mode in the run manifest. No two cache entries for different modes may alias.
9. Record requested/effective heuristic, fallback reason/counts, total search calls and expansions/cap hits in compact routing statistics. Per-search huge logs are not necessary. Keep these observations out of the designer score. Record the actual route mode in the final trace so that a guarded fallback cannot masquerade as a successful exact-distance run.

## Meaningful verification and stopping boundary

- Compare the distance field to brute-force Manhattan distance on small varied trees and translated/negative coordinate bounds; include singleton and edge targets.
- Reproduce the L-shaped sparse-tree fixture above. Assert the same legal endpoint semantics and a substantial deterministic expansion reduction; do not use brittle wall-time thresholds.
- Cover immediate joins/blocked first steps without a needless allocation, dense-grid guard, invalid mode, and negative-cost fallback.
- With the default mode, compare the existing relevant router tests and saved fixture output to legacy behavior. A default-only call must not change geometry or source semantics.
- Under opt-in, validate produced paths against the existing collision, edge, pin-escape, and junction rules. On small complete circuit fixtures run the actual saved-drawing and native gates; path difference alone is not failure and structural green alone is not visual success.
- Run the amended large filter once with the same prepared source, seed, candidate target, RRR count, and reported soft budget. Keep run-08 evidence. Record achieved candidates, actual elapsed time, heuristic fallbacks, actual selected realization rung, and emitted labels, then verify the exact saved artifact and inspect its pixels at intended slide scale.
- If the amended run remains slow or unreadable, record that limitation and preserve the structurally validated artifact. Do not start an open-ended sequence of scoring, layout, or reference-driven changes under this performance amendment. A separate hard-deadline design would require explicit abort/status handling and is outside this patch.

This scoped optimization is warranted by measured expansion waste and low algorithmic complexity of the distance field. It is not necessary to promise full-filter speed or a visually accepted result before observing the new run.
