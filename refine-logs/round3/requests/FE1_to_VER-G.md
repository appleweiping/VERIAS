# FE1 -> VER-G (WP-B part 2; owner of `src/n2s/graph.py`)

FE1 delivered `spice/numbers.py`, `semantics.py`, `display.py` on branch `r3/FE1`. The attribute parts of the WP-B
acceptance rows turn green only when `graph.py` builds its `full`-mode labels from them. Requested use (all functions
accept round-2 devices with raw string params and round-3 devices with `Canon` params):

| graph.py piece (I1 §4.5) | call |
|---|---|
| device node label, `full` mode | `semantics.signature(dev)` -> `(kind label, Canon model or None, frozenset((key, Canon)))`; `semantics.signature_label(sig)` gives a deterministic string. Named mode: prepend the case-folded instance name. Generic boxes carry their letter (`generic:B`). |
| edge label | `(sorted role labels, semantics.incidence_records(dev).get(net, ()))`; role labels as today (`ds` for MOS d/s, `t` for R/C/L) except `semantics.oriented(dev, c)` keeps `p`/`n` (K member, `ic=` on C/L, branch-current reference). Records are role-agnostic (`area`, `perim`, `nsq`), so a D/S swap carries them; on a d+s collapsed edge the tuple is the multiset of both. |
| pseudo-nets (part R) | for each `rel, val` in `semantics.raw_refs(dev)`: `ctrl` -> node `('C', 'ctrl:<target>')` joined to the F/H (role `ctrl`) and to the target (role `sense`); `l` (K) -> one `('C', 'kref:<L>')` per member, roles `k` / `coupled`; `i_branches` -> the same `ctrl:` node with role `isense`; `v_nodes` -> edge to the net node. K's coefficient is in K's signature (`k`). |
| reference checks at parse time / reverify | `semantics.ref_problems(c)` -> `[(dev, rel, target, 'unresolved'|'wrong_kind')]` (REF_KINDS; Spectre F/H may probe any two-terminal). |
| part A/R/C diagnostics | `semantics.attr_diff(ref, drawn, {'devices': dev_map, 'nets': net_map})` -> `[(part, where, expected, got)]`, parts `A`, `R`, `expr` (expression frozen/changed: `expr_preserved`), `C` (C1 cards), `tb` (C2). `attr_prf(ref, drawn, mapping)` -> `(precision, recall)`. `ctx_items(c)` -> `(C1 Counter, C2 Counter)`. |
| N/A rule | `attr_total(c) + ref_total(c) + ctx_total(c) == 0` -> `exact_attr is None` (all AnalogGenie inputs: bare `nmos`/`pmos` keywords are not attributes). |

Value equality is semantic: `Canon` compares by `Canon.key` (exact Decimal; evaluated expressions rounded to 15
significant digits = relative ~1e-12 with a consistent hash; unresolved expressions by normalized text; ids
case-folded outside Spectre; V/I source specs parsed). So `frozenset` signatures and `==` on labels are enough, no
custom matcher is needed.

**Evidence.** `tests/round3/test_FE1_reference_verdicts.py` contains a 40-line reference verifier (anonymous VF2, labels
only from `semantics`) that gives the verdict required by every attribute case of `test_I1_param_equivalence.py` A,
`test_I1_contract_r3.py` A-C, `test_I1_final_contract.py` B/G/K and `test_I7_identity_and_names.py` section 6
(32 cases green). It is a prototype for the label construction, not a replacement for the name-pinned engine.

**Dialect.** The Spectre cases need `Device.dialect == 'spectre'` (WP-A sets it per statement, see FE1_to_WP-A.md);
round-2-parsed devices have `dialect=None` and are read as SPICE.
