# EDA (WP-E) -> WP-A (owner of `src/n2s/netlist.py`, `src/n2s/spice/*` front end)

`eda/names.py` and `eda/spice_out.py` are ready on branch `r3/EDA`. Three WP-E acceptance tests wait for netlist.py:
`test_I7_output_fidelity.py::test_I7_spice_writer_roundtrip_preserves_models_and_parameters` and
`test_I7_identity_and_names.py::test_I7_spice_writer_round_trip_keeps_instance_identity[*]` (x2). With the two changes
below applied to a throwaway copy of the EDA sandbox (script `r3/wp/EDA/eda_patchcheck.py` on the server, nothing
committed), all three pass (server, 2026-10-15).

1. **`Circuit.to_spice()` = `write_spice`** (I7 §4.5; plan §2.3):
   ```python
   def to_spice(self) -> str:
       from .eda.spice_out import write_spice
       return write_spice(self)
   ```
   Precondition for `profile='r2'` bit-identity: the four prompt sites must already read `netlist.topology_view(c)`
   (`agent.py:88`, `agent.py:247`, `baselines/llm_direct.py:56`, `baselines/eeschematic.py:987`; WP-J), because
   `write_spice` is lossless (models, parameters, `*n2s:` pragmas) and therefore not the round-2 text.
2. **Apply the name-map pragmas in `parse_netlist(..., restore_names=True)`** (I7 §4.3): after parsing,
   ```python
   from .eda.names import parse_pragmas, restore
   restore(c, parse_pragmas(text)[0], "spice")     # idempotent; renames devices, paths, pins, F/H ctrl, K refs, ports
   ```
   and record each `*n2s:` line (`*n2s:version`, `*n2s:src sha256 <hex>`, `*n2s:map inst|net <emitted> <ir>`) as a
   `Statement(cls='pragma', disposition='comment')` with token role `pragma` (they are comment lines to every other
   tool). `names.is_pragma(line)` tells a pragma line. Until this lands, `eda.spice_out.read_spice` does the same.
3. **What `write_spice` reads from the IR** (so the round trip stays attribute-exact when your IR lands):
   `Device.letter` / `spiceprefix` (instance must start with that letter; `names.emit_name` adds it and records the map),
   `params_raw` (authoritative, in source order; key `value` = the positional value; LTspice raw keys `value2`,
   `spiceline`, `spiceline2` are written verbatim), else `params` (Canon or str: the raw `.text` is written),
   `model` (Canon or str; bare kind keywords such as Spectre `resistor` are not written on R/C/L/V/I/E/G/F/H lines),
   `refs['ctrl']` (F/H control token), `refs['l']`/`refs['k']` (K), `expr` (B / E-G VALUE, written verbatim after the
   nodes), `generic`, `blackbox`, `path` (a flattened path becomes `<letter>.<path joined by '.'>` plus a map pragma),
   `Circuit.globals` (minus `0`), `options`, `sim_context` (`temp`, `tnom`), `params` (`.param k=<text>`), `models`
   (`ModelCard.type/level/params_raw`), `subckts` (`SubcktDef.ports/defaults/local_params/body`, or round-2
   `Circuit.ports/devices`), `directives` (`Statement.raw`, in order).
   Request: keep `Statement.raw` of kept-verbatim directives exactly as written (one statement, continuation lines
   joined with their `+`), since that text is what `write_spice` re-emits.
4. **`hierarchical=False` / flattened scopes.** A flattened device whose `params_raw` value is an expression from an
   inner scope is written as raw text today; if your flatten rewrites such expressions to qualified `.param` names
   (`<name>__<scope>`) in `params_raw`, the flat deck stays self-contained. Please tell me which form you store.
