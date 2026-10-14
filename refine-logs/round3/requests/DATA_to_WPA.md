# Request DATA (WP-I) -> WP-A (`src/n2s/netlist.py`, `src/n2s/spice/*`)

## 1. PDK registry hook (I7 §4.2, I8 §4.2; `test_I8_final_contract.py::test_xschem_sim_mode_primitives_are_typed_devices[*]`)

`n2s.pdk.lookup(model, pdk=None) -> (kind, pin_roles) | None` is implemented (sky130, sg13g2, gf180 rules; pin orders
checked against the pinned `.sym` files, `tests/round3/test_DATA_pdk_nsx.py::test_rule_pin_orders_match_the_pinned_pdk_symbols`).
For an `X` card whose last positional token is a model with a rule:
- kind = `rule.prim`, `kind_source = 'registry'`, `letter = 'X'`, `spiceprefix = 'X'`;
- pins: the first `len(nets)` roles of `rule.pins` (resistor/capacitor/diode bodies `b`, BJT substrate `s` and IHP
  `t` are real terminals: keep them as pins; `rule.min_pins` gives the minimum count);
- quoted values with spaces (`ad='int((nf+1)/2) * W/nf * 0.29'`) are one token (`n2s.pdk.tokenize_line` does this, if
  you want to reuse it);
- bus instance names `XM1[3]` are names, not syntax.
The three test lines give `(nmos, d[3] g s vss)`, `(res, a b vss)`, `(npn, c b e sub!)` with `pdk.lookup`.
`pdk.detect_pdk(models)` gives the deck's PDK for `Circuit.meta['pdk']`.

## 2. K couplings in the parsed IR

`test_I1_contract_r3.py::test_k_coupling_is_part_of_the_circuit` (listed under WP-I) needs `parse_netlist` to keep
`K1 L1 L2 0.99` as a `coupling` device / typed relation (plan §2.2 `refs={'l': [...], 'k': Canon}`) and WP-B's graph
to compare it. The LTspice benchmark loader already keeps K lines in `Circuit.directives` and flags
`requires={'K'}`; once the parser keeps K, `datasets` will hand the K text through the parser instead.

## 3. `Circuit.interface.ports` from xschem pin comments

`datasets.spice_ports(text)` reads `*.ipin/*.opin/*.iopin`, `*.PININFO` and the `**.subckt` / `.subckt` port lists into
`PortDecl(direction, role, source='declared')`. If the r3 parser fills `Circuit.interface.ports` itself, datasets uses
that first (no change needed on your side).
