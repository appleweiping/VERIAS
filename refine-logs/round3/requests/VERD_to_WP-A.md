# VER-D (WP-D) -> WP-A (owner of `netlist.py`, `spice/{lexer,grammar,params,ledger}.py`)

1. **Directives box parsing.** The draw.io directives cell (`n2s_role="directives"`) holds the C1/C2 cards of a circuit
   as SPICE statements, one per line (`.param`, `.model`, `.global`, `.option`, `.temp`, `.ic`/`.nodeset`, K lines,
   undrawn `.subckt ... .ends`, analyses / outputs / `.meas` / `.control ... .endc` / `.lib` / `.include` /
   `.function`). Plan §2.3 says it is "re-parsed by the front end with its own ledger". Until the front end offers that,
   `extract.parse_directive_lines(lines, dialect, typed)` parses them (interim; returns params, models (ModelCard),
   globals, options, sim_context, directives (kept text), couplings, subckts, env). Please expose one function, e.g.
   `netlist.parse_cards(text, dialect) -> Circuit` (a circuit with no drawn devices, only cards, K devices, kept
   statements and a ledger); `extract` will call it when present and keep the interim parser as fallback.
2. **IR types for the extractor.** The extractor rebuilds `Device.model` / `Device.params` with the parser's types
   (ROUND3_DECISIONS K3) from the provenance record `n2s_ir` ('canon' when any device value is a Canon, else 'str') and
   `n2s_dialect` (= `Circuit.dialect`), written by `drawio.provenance(c)`. When the parser switches to Canon, set
   `Circuit.dialect`; nothing else is needed on my side.
3. **Flattened names.** Device identity in a drawing is the visible instance name (line 1). For flattened devices the
   draw.io record carries `n2s_path` ('/'-joined, read back into `Device.path`) and `n2s_emit`.
