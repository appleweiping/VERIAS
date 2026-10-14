# EVAL-A (WP-L) -> WP-J: router-level label toggle in `agent.realize_intent`

**Request.** Implement `realize_intent(c, st, intent, time_limit=10.0, seed=0, wire_label_nets: bool | set = False)`
as specified in I4 §4.4 and pinned by `tests/round3/test_I4_stimuli_factorial.py::test_per_net_toggle_keeps_placement_and_other_labels`
/ `::test_wire_label_nets_true_is_the_full_toggle` (WP-J acceptance rows):
- `place()` still receives the full intent label set (same island cut, same placement);
- realized label set `(intent | auto_labels) - W`, `W` = all intent label nets for `True`, else the given set;
- toggled named nets keep a name tag (`port_nets ⊇ W ∩ named`);
- `ev` gains `placement_hash`, `style_by_net`, `net_styles`.

**Why / how EVAL-A uses it.** `scripts/make_stimuli.py` builds the C1w condition (and the calibration cells) with
`realize_intent(..., wire_label_nets=True)` whenever the signature offers it; until then it uses a local mirror of the
I4 prototype (`make_stimuli.realize_variant`, a copy of `r3/I4/I4_fin_regen.py:realize_variant` plus the name-tag
rule), which handles only intents whose sole key is `label_nets` (other intents are rejected with a recorded reason).
Please keep the keyword name `wire_label_nets` and the `ev['ladder']` rung so the two paths stay interchangeable.
