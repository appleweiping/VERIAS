# FE1 -> WP-A (owner of `src/n2s/netlist.py`, `src/n2s/spice/{lexer,grammar,params,ledger}.py`)

Numbers and `Canon` are ready on branch `r3/FE1` (due 10-17 in the plan; delivered 10-14). Requests for the strict
front end so the WP-B acceptance rows can go green (all behind `profile='r3'`):

1. **Numbers.** Read every value-position token with `spice.numbers.canon_number(tok, dialect)` (strict) or
   `semantics.canon_value(text, dialect, scope, env)` (numbers, expressions, parameter references). Both raise
   `spice.numbers.AmbiguousScale` (a `ValueError`) for tokens whose meaning differs between simulators: x suffix,
   R-notation outside LTspice (`4k7`; LTspice reads 4.7k and is accepted there), `1e`, `25%`, Spectre `Meg`/`_`/units.
   The ledger should turn that into a rejected statement with `file:line`. Identifier positions (M/Q/D model, F/H/W
   control, X cell) must never be passed to these functions (`2N3904` is a model). The table was checked against the
   ngspice-41 oracle (default, `ngbehavior=hs`, `ngbehavior=lt`); see the docstring of `spice/numbers.py`.
2. **Dialect per statement.** Set `Device.dialect` (`spice`/`ngspice`/`hspice`/`ltspice`/`spectre`): Spectre instance
   syntax `name (nodes) master k=v` sets `spectre` without a `simulator` line (`test_spectre_instance_syntax_sets_dialect_without_simulator_line`);
   ALIGN `.sp` = `hspice`; `.asc` = `ltspice`. `Canon.dialect` (a defaulted 5th field FE1 added to §2.2's `Canon`)
   should carry the same value: it only decides case folding of ids/text and how numbers inside a source spec are read.
3. **Canon values (K3, r3 profile).** `Device.params: {key: Canon}` with `Canon.value` = the evaluated value from your
   scope-aware evaluator and `Canon.text` = the raw expression; `Canon.scope` = the scope path. V/I sources:
   `semantics.canon_source(text, dialect)` (kind `src`; `DC 1.8` == `1.8`; Spectre `vsource dc=1` is merged by
   `canon_params`). Models: `semantics.canon_model(token, kind, dialect)` (bare kind keywords give `None`).
   `semantics.eval_expr(text, env, dialect)` exists for comparisons of round-2 data; your `spice.params` evaluator stays
   authoritative and simply stores its result in `Canon.value`.
4. **Pin-attached keys.** `Device.pin_params = {'d': {(key, value) ...}, 's': {...}}` (frozenset of `(key, Canon|str)`
   pairs, or a dict); `semantics.pin_records` reads both this and round-2 params.
5. **Relations.** `Device.refs = {'ctrl': ('V1',)}` for F/H/W; `{'l': [('L1',), ('L2',)], 'k': Canon}` for K (kind
   `coupling`, letter `K`); `{'v_nodes': [...], 'i_branches': [...]}` for B / E-G VALUE. Strict mode: raise a
   `ValueError` (UnsupportedNetlistError) when `semantics.ref_problems(c)` is non-empty
   (`test_ctrl_reference_must_resolve_to_a_voltage_source[*]`).
6. **Cards.** Fill `Circuit.params` (`{qualified name: Canon}`), `Circuit.models` (`ModelCard` with `params` or
   `params_raw`), `Circuit.sim_context` (`temp`, `tnom`), `Circuit.options`, `Circuit.globals`, and keep `.ic`/`.nodeset`
   as `Statement(cls='ic'|'nodeset')` in `Circuit.directives` (C1, parsed as `v(net)=value`) next to the C2 statements
   (analyses, outputs, `.meas`, `.control`, `.lib`/`.include` with an optional `sha256` attribute). `ctx_items(c)` reads
   exactly these fields (`test_circuit_directives_are_carried_and_compared` needs ctx_total >= 4, tb_total >= 1).
