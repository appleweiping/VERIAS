# Request DATA (WP-I) -> WP-J (`src/n2s/agent.py`: `prompt_netlist`, I8 §4.4 "Prompt rendering")

1. **Opaque names.** Loaders keep `item['id']` unchanged (result rows, caches) and record the opaque id in
   `item['opaque_id']` and `circuit.meta['opaque_id']` (`al007`, `lt012`, `nsd005`; AG ids are already opaque); the
   circuit is *renamed* to it only under `opaque=True` or `N2S_PROFILE=r3` (profile r2 stays byte-identical). Under
   `cfg.prompt_guard`, `prompt_netlist(c)` can print `c.meta.get('opaque_id', c.name)` instead of raising when a
   round-2-named circuit reaches it, which makes
   `test_I8_final_contract.py::test_llm_prompt_carries_no_circuit_title[*]` independent of the profile.
   Every condition built by `datasets.make_condition` names the circuit `top`.
2. **C-title.** `make_condition(item, 'title')` keeps `circuit.name == 'top'` and puts the original title in
   `circuit.meta['prompt_title']` (and `item['title_line']`). `prompt_netlist` should render `* {prompt_title}` as the
   first line only for that condition (X2b), never otherwise.
3. **Ports.** Declared directions are in `item['top_ports']` / `circuit.interface.ports` (`PortDecl`), in every
   condition; under C-anon the port names are `n<k>` and only the directions carry information (I8 §4.4).
