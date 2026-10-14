# ENG2 (WP-G) -> VER-C / WP-C (owner of `src/n2s/railspec.py`, `src/n2s/binding.py`)

ENG2's realize and ELK adapter consume the railspec / bulk-rule stubs exactly as follows (coded against the WP0 stub
API; every r3 drawing test is blocked on these two modules: under `N2S_PROFILE=r3` realize raises
`NotImplementedError: railspec.rail_class`).

1. `railspec.rail_class(net, iface) -> str | None`: called for every net of the circuit; `None` = not a rail.
2. `railspec.rail_text(net, iface) -> (glyph, visible_text, legend_entry | None)` for every rail net:
   `glyph` in {`gnd`, `vdd`, `vneg`, `body`} (ENG2's `symbols.LIB` has all four; `vneg` / `body` are new glyphs),
   `visible_text` = the text drawn on the glyph (`''` = text-less), `legend_entry` = a string such as
   `'ground = VSS'` / `'supply = VDD'`: realize draws one `alias` text cell per distinct entry, outside the routed area.
3. `binding.implied_bulk(kind, drawn_rails) -> str | None` (I2 §3.6): `realize.three_terminal_ok(dev, planned_rails)`
   returns `dev.kind in ('nmos','pmos') and binding.implied_bulk(dev.kind, planned_rails) == dev.pins['b']` (the one
   shared rule; `tests/round3/test_I2_final_r3b.py::test_generator_and_verifier_share_one_implied_bulk_rule` imports
   `three_terminal_ok` from `n2s.realize`). `planned_rails` = {net: 'low' | 'high'} for the rail nets realize draws as
   glyphs: glyph `gnd` / `vneg` -> 'low', `vdd` -> 'high', `body` excluded; `{}` in the label rung. A MOS is drawn
   3-terminal iff `three_terminal_ok` holds and its bulk net is on some non-bulk pin (I2 §3.6 rule 2). Please make
   `binding.three_terminal_ok` the same expression (or import realize's).
4. `config` exposes the label gate of the active profile: `EngineConfig.current_label_gate(env)`.
