# Round 4 — Deep read: input front end and circuit IR

Author: Opus 5.5 subagent (round-4 "understand" pass), 2026-10-18. Read-only analysis; no existing file modified.
Scope: `src/n2s/netlist.py` (2383 physical lines), `src/n2s/spice/{lexer,grammar,params,numbers,ledger}.py`,
`src/n2s/design_hierarchy.py`, `src/n2s/datasets.py`, `src/n2s/names.py`, `src/n2s/railspec.py`, `src/n2s/canon.py`,
plus the consumers needed to judge contribution (`scripts/run_align_deepseek.py`, `probe/m3/agent.py`,
`src/n2s/roles.py`, `src/n2s/realize.py`, `src/n2s/wpi/pdk.py`).

Evidence produced for this note (scratchpad scripts, not committed): `fe_audit.py` (all 39 ALIGN decks through the
production loader, the hspice loader and the round-2 loader), `fe_probe.py` (strictness probes), `fe_gold.py`
(ALIGN gold mapping), `fe_hier.py` (explicit-hierarchy views), `fe_ag.py`/`fe_ag2.py` (all 2,950 AnalogGenie
netlists through r2 and strict r3), `fe_title.py` (title-line hole). Local Python 3.14 + networkx 3.6.1; `ortools`
is absent locally so recognize/realize were not executed here.

---------------------------------------------------------------------------------------------------------------------

## 1. Purpose (what the subsystem is for)

Turn a SPICE/Spectre-instance deck into one in-memory `Circuit` that every later stage (roles, recognition,
hierarchy, placement, routing, writers, verifier) consumes, with three round-3 guarantees layered on top of the
round-2 "list of devices with pins" model:

1. **Input accounting** — every physical line is owned by exactly one ledger statement; anything outside the
   supported subset is rejected with `file:line: reason: raw`, never silently dropped (`spice/ledger.py:1-10`).
2. **Parameter-aware semantics** — exact Decimal numbers per dialect, scoped `.param` evaluation, multiplicity,
   model cards; the verifier later compares these (`spice/numbers.py`, `spice/params.py`).
3. **Fixed interface / provenance** — declared ports, rails with provenance, instance paths, hierarchy tree,
   round-2 legacy names for replay, net origin (`netlist.py:43-73`, `:208-230`).

## 2. File map and responsibilities

| file | lines | role |
|---|---|---|
| `netlist.py` | 2383 | IR dataclasses; rail name lists; round-2 parser (verbatim); round-3 deck assembly `_Deck`; scoped flatten `_flatten_r3`; `parse_netlist`/`parse_top`/`parse_deck`; `to_canon`; `topology_view`; interim writer; AnalogGenie loader |
| `spice/lexer.py` | 410 | physical lines → statements (comments, `+`/`\` continuations, `.control` blocks, after-`.end`, `simulator lang=`), tokenizer, dialect detection |
| `spice/grammar.py` | 1029 | statement classification (directive whitelist), per-letter element grammar with token roles, MOS/BJT kind resolution, PDK registry hook, Spectre instance syntax |
| `spice/params.py` | 582 | safe recursive-descent expression evaluator (Decimal, 50 digits), Scope chain, global-first vs local-first precedence, collision qualification |
| `spice/numbers.py` | 223 | per-dialect scale tables (ngspice-41 oracle-checked), ambiguity rejection, exact engineering display |
| `spice/ledger.py` | 133 | Token/Statement/Ledger records, `UnsupportedNetlistError`, `TitleAmbiguityError` |
| `design_hierarchy.py` | 332 | explicit source hierarchy (definitions, instances, scope pages, controlled expansion) independent of inferred blocks |
| `datasets.py` | ~1010 | benchmark loaders (AnalogGenie, ALIGN, Circuits-LTSpice, NSX dev/locked, handmade), evaluation conditions (raw/anon/desc/title/hier), ALIGN gold (`.const.json`) |
| `names.py` | 124 | name codec (dialect case rules, html label decode, hierarchical join) |
| `railspec.py` | 226 | single rail table: class → glyph/xschem/LTspice spelling, reader inverse |
| `canon.py` | 179 | name-free WL colours, canonical device order, signature hashes |

## 3. The circuit IR

### 3.1 Device (`netlist.py:178-205`)
Round-2 core: `name`, `kind` (keys of `PIN_ROLES` `:151-166` — nmos/pmos d g s b; npn/pnp c b e [s]; res/cap/ind/
vsrc/isrc p n; diode a k; vcvs/vccs p n cp cn; cccs/ccvs p n; plus round-3 kinds `subckt`, `blackbox`, `coupling`,
`generic`), `pins` (role → net, insertion ordered), `model`, `params`.
Round-3 additions: `path` (instance path incl. device name — the identity), `letter`, `spiceprefix` (X-called PDK
MOS), `pin_names`, `params_raw` (verbatim text), `param_scope` (`expr@inst_path` provenance), `specialized_params`
(keys whose value differs from what deck globals give, so a flat deck must emit the literal), `pin_params` (MOS
ad/pd/nrd and as/ps/nrs attached to d/s), `mult` (effective m), `refs` (typed relations: ctrl source, K inductors,
V()/I() refs), `expr`, `oriented` (R/C/L whose terminal order matters: `ic=`, K member, referenced branch),
`kind_source` (`model_card|keyword|registry|part_table|heuristic|drawing`), `dialect`, `src` (ledger id),
`blackbox`, `generic`.

### 3.2 Circuit (`netlist.py:208-277`)
`name, devices, ports, subckts` (round 2) + `title` ("never enters a prompt"), `interface` (always present),
`net_origin` (net → user|hier|generated), `models` (ModelCard), `params` (qualified `.param` → Canon),
`globals` (`{'0'}` ∪ `.global` ∪ `!`-names for hspice/spectre), `options` (only `parhier` is applied),
`sim_context` (temp/tnom), `directives` (kept-verbatim statements), `hierarchy` (`PathDict` path tuple → `HInst`,
string keys `'X1/X2'` accepted, `:130-147`), `ledger`, `dialect`, `name_map` (writer pragmas), `legacy_names`
(round-2 `_`-joined spellings), `requires` (`{'K'}`, `{'func'}`), `meta` (source, pin_dirs, declared_top, opaque
ids, …). `SubcktCell(Circuit)` (`:279-289`) carries `defaults`, `local_params`, `drawn`.
`HInst` (`:103-127`): `path, cell, portmap, params_inst, env_resolved, m, children, devices` with dict-style access.

### 3.3 Interface, ports, rails (`netlist.py:44-73`, `:1717-1745`)
* `PortDecl(name, index, direction in|out|inout|None, role signal|supply|ground|negsupply|bias|clock, source)`.
  Directions come **only** from xschem `*.ipin/*.opin/*.iopin` comments (`_PINDIR_RE`, `:752`, `:1099-1101`).
  The role is computed by the **name rule** `rail_kind(p)` (`:1740-1742`) but the record says `source='declared'`.
* `RailDecl(net, kind ground|supply|negsupply|body, source node0|global|declared|i2_spec|name_list|R0|R1|R3, domain)`.
  `_fill_rails` (`:1717-1733`): node 0 → `node0`; `.global` nets with a name-rule kind → `global`; every other net
  matching a name list → `name_list`.
* Name lists (`:170-175`, `:349-373`): `GROUND_NAMES` = 15 exact names (0, gnd, gnd!, vss, vss!, avss, dvss, vgnd,
  agnd, dgnd, vssa, gnda, vee, vneg, vnb); `NEG_SUPPLY` = vee/vneg/vnb; supplies = 15 exact names **plus regexes**
  `(a|d)?vdd[a-z0-9_]*!?` and `vcc[a-z0-9_]*`. Asymmetry: `vdd_core`, `vccx`, `avdd2` are supplies by regex, but
  `vss_core`, `vss1`, `vssx` are not grounds (exact list only). Verified by `fe_probe.py`.
* Dialect ground aliases (`_GROUND_ALIASES`, `:754`): spice/ngspice `gnd`, hspice `gnd`, `gnd!`, `ground` are merged
  into node `0` in `_canon_nets` (`:1397-1431`) and recorded in `Interface.aliases`.
* `railspec.rail_class` (`railspec.py:111-134`) is the single writer/reader table: node0 > declared global
  ground/supply alias > declared `RailDecl` > name rule; `rail_text` gives glyph/visible text/alias legend.

### 3.4 Value types and profiles (`netlist.py:1-25`, `:642-682`)
* `profile=None` (library default): strict round-3 front end; `Device.model: str`, `params: {key: str}` (bound
  values formatted text; raw text in `params_raw`).
* `profile='r3'`: same front end, then `to_canon` (`:2137-2191`) converts `model → Canon('id')|None` (bare kind
  keywords → None) and `params → {key: Canon}` (`Canon(kind num|expr|src|id|text, text, value Decimal, scope,
  dialect)`, equality on a semantic key, `semantics.py:275-309`).
* `profile='r2'`: the round-2 regex parser (`:392-617`) verbatim; refuses any round-3 keyword (`:665-672`). It
  drops lines it cannot read (`_parse_device_line` returns None on IndexError), skips all dot-directives, joins
  continuations without comment ownership, `_uniquify_names` silently renames duplicates.
* `flatten_circuit` dispatches on `_is_r2_circuit` (no ledger and no statement dialect, `:620-633`).

## 4. How the strict front end really works (`_Deck.build`, `netlist.py:762-956`)

1. **Dialect** (`lexer.detect_dialect`, `lexer.py:375-394`): explicit hint; else a first-line `simulator
   lang=spectre`; else `spectre_inst` when *every* element line matches `name (nodes) master …` and there is no
   dot directive (AnalogGenie); else `spice` (generic). ALIGN decks are detected as generic `spice` by the production
   loader (it passes no dialect), but `datasets.align()` passes `dialect='hspice'` — two loaders, two dialects.
2. **Lexing** (`lexer.py:99-250`): each physical line split into code/comment before joining (full-line `* // ; $`;
   inline `;` anywhere, `$`/`//` after whitespace, outside quotes/braces); `+` and trailing `\` continuations join
   code only; `.control…​.endc` one statement; everything after `.end` one `after_end` statement; `simulator lang=`
   switches per statement. Tokenizer keeps `{…}`, quotes and balanced `(…)` as single tokens and merges `k = v`.
   `.include/.lib` are resolved recursively against the file dir, `base_dir`, `search_path` with a cycle guard and
   sha256 recorded (`netlist.py:791-862`).
3. **Pass 1** (`:874-905`): classify each statement (`grammar.classify_statement`, `grammar.py:326-368`); collect
   `.subckt` names/ports/defaults (ports after `params:`/k=v rejected), `.model` cards (type → kind via
   `MODEL_TYPE_KIND`), `.param` names per scope into `DeckInfo` so the element grammar can tell a parameter from a
   model name. Spectre keywords outside instance syntax are rejected, and a rejected Spectre `subckt` rejects its
   whole body.
4. **Pass 2** (`:1026-1120`): elements via `grammar.parse_element` (every token must get a role; leftovers raise
   `GrammarError`), `.param` (duplicate in scope / ambiguous number → reject), `.option` (`scale/scalm/shrink`
   rejected; unknown keys rejected; `parhier/temp/tnom` applied; ~70 accuracy/output keys kept verbatim),
   `.temp` (sweeps rejected), `.global`, includes, title, pragmas (`*n2s:map`), xschem pin comments, `.alter/.if/
   .data` rejected, unknown directives rejected, `.func` only for LTspice.
5. **Deck checks**: unclosed `.subckt` (`:926-929`); duplicate instance names per scope (reject, or `rename` for
   AnalogGenie, `:1258-1292`); typed references (F/H controller must be a V source in the same scope, K members
   must be distinct inductors, `I(Vx)`, `V(n)` must exist, `:1294-1338`); unresolved includes accepted as
   `external_ref` only if the path looks like a PDK library **and** no device depends on an unknown definition or a
   heuristic MOS/BJT kind (`:1340-1364`); title policy `auto` (`:1366-1394`).
6. **Assembly** (`:934-949`): devices per scope; case canonicalization per scope (first spelling wins, ports first;
   Spectre case-sensitive); cards/params evaluated (`_fill_cards` `:1433-1486`, `.param` collisions across scopes
   renamed `name__scope`); interface (`_fill_interface` `:1488-1502`, ports only from an xschem `**.subckt` comment
   or pin-direction comments); ledger with per-character token coverage (`_ledger` `:1505-1543`, `_coverage`
   `:1692-1714`); name pragmas; `oriented` flags.
7. **Strict raise** (`:950-955`): one `UnsupportedNetlistError` listing every rejected statement; with
   `strict=False` the circuit is returned without the rejected devices and `ledger.complete=False`.

### 4.1 Element grammar highlights (`spice/grammar.py`)
* Letters: typed `R C L K D Q M V I E F H X`; generic opaque boxes `B S W J Z T` and E/G `VALUE/TABLE/LAPLACE`;
  rejected `A N O U P Y` (XSPICE, OSDI, lossy lines), `POLY(n)`.
* R/C/L (`:457-501`): value may be absent (AnalogGenie topology form); a third token must be a number/expression,
  a known `.param`, a defined `.model`, a kind keyword, or a model next to an explicit value parameter.
* M (`:626-682`): exactly 4 nodes unless a known VDMOS (3) or SOI model with level 10/57/58/70 (5-7). Polarity
  order: `.model` card → PDK registry → keyword table (nmos/pmos/nch/pch/nfet/pfet…) → **name heuristic**
  (`kind_source='heuristic'`, accepted in strict mode).
* Q: `.model` → registry → BJT part table (2N3904 …) → keyword → heuristic (`'pnp' in name`).
* X (`:801-848`): an explicitly defined subckt wins; otherwise `registry_lookup` may turn an X-call into a PDK
  primitive (`kind_source='registry'`). The registry is `wpi/pdk.lookup` searched over **all** PDKs when no PDK is
  given, and the sky130 rules have an optional `sky130_fd_pr__` prefix, so bare `nfet*`, `pfet*`, `diode*`,
  `npn*`, `pnp*`, `ind*` match (`wpi/pdk.py:38-58`). Consequences verified: `X1 d g s b nfet_custom` with no
  definition becomes an nmos; `X1 a k diode_esd` becomes a diode — instead of "undefined subckt".
  ALIGN's `M… nfet` devices (VGA, CTLE) are classified via the sky130 rule (`registry`), polarity correct.
* Spectre instance syntax (`:942-1007`): master = declared subckt, kind keyword, model card, registry, else subckt.

### 4.2 Numbers and parameters
* `numbers.classify` (`numbers.py:118-150`) per dialect: SPICE family case-insensitive `t g meg k mil m u n p f a`,
  unit letters ignored; `x` suffix, `1e`, `25%`, R-notation `4k7` rejected as **ambiguous** (except `4k7` in
  LTspice); Spectre case-sensitive one letter (M = mega, `Meg` rejected). Table claims ngspice-41 oracle checks.
* `params.py`: whitelisted evaluator (no `eval`), functions sqrt/exp/log/…/if/sgn, ternary, Decimal 50 digits.
  `resolve` (`:423-445`) walks instance overrides (evaluated in the parent) → [global if global-first] → subckt
  local `.param` → `.subckt` defaults → parent. `evaluate_both` (`:501-537`) evaluates under both orders and
  **rejects** a disagreement unless the dialect (hspice → global-first; ngspice/spectre/ltspice → local-first) or
  `.option parhier` decides. Generic `spice` decides nothing.
* Multiplicity (`netlist.py:1836-1956`): hspice/spectre multiply m along the path; ngspice-41 uses the outermost
  instance m (oracle-measured); generic spice **rejects** a deck where the two differ (verified by probe).
* Semantic choice not independently verified: an instance override beats a subckt-body `.param` of the same name
  (`resolve` checks `s.instance` before `s.local`). This matches ALIGN's intent (`nfet2x` has `.param p1=2`
  overridden by `p1=nfpf_dp`), but the docs only claim oracle checks for numbers and `m`.

### 4.3 Flatten (`_flatten_r3`, `netlist.py:1842-2133`) and `parse_top` (`:694-717`)
* Leaf names are `'/'`-joined paths (`xI0/MN0`); local nets prefixed (`xI0/n1`, `net_origin='hier'`); `.global`,
  `0` and (hspice/spectre) `!`-nets stay global; rail-named local nets are **not** global (round-2 made them
  global) but their legacy spelling keeps them (`legacy_net_of`, `:1887-1892`).
* Each leaf binds params in its scope (`bind_params` `:1897-1956`): numbers kept, expressions evaluated and
  formatted (`_fmt_value`), provenance in `param_scope`, `_pvalues` cached, `specialized_params` when the value
  differs from the global-scope evaluation.
* Undefined subckt → problem (strict raise) or black box (`allow_blackbox`); empty-bodied subckt → black box
  (ALIGN `fixed_height`); recursion guard; arity check.
* `hierarchy` = `PathDict` of `HInst` with resolved env; `legacy_names` = `_`-joined round-2 names.
* `parse_top`: if the deck has top-level devices, flatten the deck; else choose the subckt that no other subckt
  instantiates, preferring the one named like the file, else the last defined (`_choose_top` `:720-731`), flatten
  it through a holder, and set `interface = _declared_interface(cell.ports, …)` — so for ALIGN the `.subckt` port
  list becomes the declared interface, in order, roles by name rule, direction `None`.
* Provenance nit: devices of a selected top cell get `param_scope 'expr@<top>'` although the scope is the cell
  (`where = … else "<top>"`, `:1906`) — e.g. CTLE `MN9 nf: nfpf_sw@<top>`.

### 4.4 Other front-end outputs
* `topology_view` (`:2195-2221`) — the frozen round-2 prompt text (legacy names, no K/generic/blackbox).
* `Circuit.to_spice` (`:262-272`) → `eda.spice_out.write_spice` (implemented), so `_write_spice_interim`
  (`:2244-2295`) is dead code now.
* `rail_context` (`:316-346`) — ambient ContextVar shim still used by the round-2 agent (`agent.py:194-197`).
* `parse_deck` (`:685-691`) defaults to `title='auto'`; it is unused in `src/` and `scripts/` — and would reject
  32/39 ALIGN decks (first line `.subckt` parses as a statement → `TitleAmbiguityError`; measured).

## 5. Explicit hierarchy (`design_hierarchy.py`)

`HierarchicalDesign(deck, top)` keeps `Definition`s (ordered ports, devices, defaults, local params, local/global
nets) and an `Instance` tree with port/net maps, raw overrides, effective params (evaluated with `evaluate_both`)
and multiplicity (`:61-163`). `view(path, depth|expanded_paths)` builds a page: leaf devices copied from a cached
strict flatten with their effective params, child instances either expanded or kept **opaque** as `X` devices
whose parameter list binds "every effective parameter that differs from its global value" (`:233-253`);
`verify_view` compares controlled vs direct expansion via `graph.verify`. Used by `hierarchy_render` (VCO 27-page
result), **excluded** from the frozen pilot's engine hash (`run_align_deepseek.py:58-66`).

Measured smells (`fe_hier.py`):
* Opaque pages leak the whole scope chain as instance overrides: in `linear_equalizer`, each `xI* nfet2x` gets
  `csw, nfpf_cm, nfpf_dp, nfpf_sw, p1, rl, rsw`, although `nfet2x` declares only `p1`. A real HSPICE/ngspice deck
  with these instance lines would warn/error on undeclared subckt parameters.
* Multiplicity policy diverges from `_flatten_r3`: `_instantiate` multiplies for every non-ngspice dialect
  including generic `spice` (`:134-139`) while `_flatten_r3` rejects that case; the design builds, then `flatten()`
  raises (verified with `X1 … cell m=3` / `R1 … m=2`).

## 6. names.py, railspec.py, canon.py

* `names.canon` (`names.py:25-29`): case-fold unless Spectre; `hier_join` refuses `/` inside components; label
  html decoding for the draw.io reader. Consistent with `_canon_nets` (only `spectre` case-sensitive;
  `spectre_inst` reads numbers Spectre-style but names case-insensitively).
* `railspec` (see §3.3) is coherent and is the only place where rail glyph policy lives; it inherits the name-list
  asymmetry through `is_ground_by_name`/`is_supply_by_name`.
* `canon.canonical_order` (`canon.py:107-121`) sorts devices by **WL hash string** first, then kind, then hop
  distance to typed ports, then name. Deterministic and name-free, but the primary key is a hash, so the
  "canonical" order is semantically arbitrary (an input pair is not ordered before bias devices by any design
  rule). WL edge labels keep MOS d/s roles, so colours change if a netlist writes source and drain swapped.
  `signature_hash` = WL colour histogram.

## 7. Datasets (`datasets.py`)

* **AnalogGenie** (`:95-104`, loader `netlist.py:2367-2382`): default **r2 parser**; r3 path uses
  `dialect='spectre_inst', title=False, duplicates='rename'`. `declare_ag_ground` makes `VSS` the declared global
  ground. Measured: 2,950/2,950 parse strictly under r3 with identical device kinds/counts to r2, but **1,909/2,950
  netlists (65%) contain duplicate instance names** (11,806 renames) — the strict default `duplicates='reject'`
  would refuse them. All 63,126 devices have `kind_source='keyword'` (Spectre masters).
* **ALIGN** (`:151-178`): files sorted, ids `al_<stem>`, opaque `al<NNN>`; profile r3 only under
  `N2S_PROFILE=r3` (then `dialect='hspice'`), else **r2**. Rejects: parse error, no devices, unresolved subckts.
* **Circuits-LTSpice** (`:273-335`): 131 local `.asc` files; human drawing doubles as `ref_schematic`; readers
  `r2 | weave_fixed | read_asc`; K and `.function` flagged in `requires`.
* **NSX** (`:742-889`): human xschem cells (dev pools P0/B; locked NSX-v1 behind freeze tags, refused before
  freezes); converted by `pdk.to_primitive_spice`, then `load_spice_top`; `nsx_reference` accepts designer drawings
  and extracts designer-mirrored pairs from pin geometry. Not available locally (no `data/nsx`).
* **Conditions** (`make_condition` `:606-701`): C-raw (opaque `top`, cells `cell_k`, shuffled device order,
  auto-numbered names renumbered within letter class, semantic names and **all net names kept**), C-anon (non-rail
  nets → `n<k>`, rails → `vdd/vss/…` by class, devices `<letter><k>`), desc, title, hier, anon_keepdesc. Minor
  inconsistency: `_rail_class` (`:568-574`) maps `vnb` to ground while `railspec` maps it to negsupply.
* **ALIGN gold** (`:893-985`): reads the mirrored ALIGN `.const.json` layout constraints. `align_gold_pairs`
  maps pair names by exact lower-case match only; its docstring promises unique-leaf matching for flattened
  `<inst>_<dev>` names, which the code does not do (r3 names are `/`-joined anyway).

## 8. ALIGN examples and the fixed 12-circuit sample

### 8.1 What is loaded and how
`data/raw/align_examples/` holds 39 `.sp` decks (ALIGN-public commit `8d3cc2e9…`, per the pilot manifest). The
production loader is `run_align_deepseek.load_item` (`scripts/run_align_deepseek.py:79-88`):
`parse_top(text, stem, profile='r3', title=False, file, base_dir)` — no dialect (→ generic `spice`), then
`c.name = 'cell_' + sha256(stem)[:8]`. No condition transform: device order, device names and net names stay
as written. The LLM prompt (`probe/m3/agent.py:88-138`) shows flat `write_spice(hierarchical=False)` lines
shuffled by a cid-seeded RNG, "Declared ports" (`name:unspecified`), **"Rails (computed)"**, pre-computed stages,
pair candidates and hard pairs.

Audit (`fe_audit.py`): **39/39 accepted** by the production loader and by the hspice loader; ledger complete and
0 coverage errors for all 12 sample decks; **0/39 decks carry any port direction**; rails found: 32 `name_list`
grounds, 32 `name_list` supplies, 2 `node0`. Round-2 parser on the same files: identical for 34; mangled for 5
(`fixed_height` 0 devices vs 5 black boxes; the `\`-continued VCO family 10/24/17/8 devices vs 144/158/158/32 —
the r2 parser reads `\` as a subckt name). Notes recorded (not rejections): `.ends ota` closing
`.subckt telescopic_ota` (+2 variants).

### 8.2 The 12 (SAMPLE, `run_align_deepseek.py:28-43`)
Stated rule: "selected for circuit-family/size coverage, before looking at any pilot outcomes; near-duplicate
bulk/guard-ring/charge-flow variants deliberately not repeated". Dev subset DEV4 = 5T OTA, CTLE, ring oscillator,
telescopic+bias (`:45`).

| circuit (reason in code) | dev | nets | hier depth | kinds | kind_source | ports (dir all None) | rails from IR |
|---|---|---|---|---|---|---|---|
| five_transistor_ota (small diff amp) | 5 | 8 | 1 | 3n 2p | heuristic 5 | vbias vss vdd von vin vip | vdd, vss |
| telescopic_ota (cascode amp) | 10 | 15 | 1 | 6n 4p | heuristic | …, id, vdd, **0** | 0 (node0), vdd |
| current_mirror_ota | 12 | 12 | 1 | 6n 6p | heuristic | id vinn vinp vss vdd voutp vbiasnd | vdd, vss |
| cascode_current_mirror_ota | 20 | 20 | 1 | 10n 10p | heuristic | 9 ports | vdd, vss |
| double_tail_sense_amplifier | 14 | 12 | 1 | 8n 6p | heuristic | CLK CLK_B DIN DIP VDD … | VDD, VSS |
| high_speed_comparator | 15 | 12 | 1 | 7n 8p | heuristic | clk vcc vin vip von vop vss | vcc, vss |
| linear_equalizer (CTLE) | 18 | 20 | 2 (5× nfet2x) | 12n 4R 2C | registry 12, keyword 6 | …, **vps**, vgnd | **vgnd only** |
| variable_gain_amplifier | 19 | 19 | 1 | 17n 2R | registry 17, keyword 2 | …, **vps**, vgnd | **vgnd only** |
| switched_capacitor_filter | 32 | 26 | 2 (1× telescopic_ota) | 18n 4p 10C | heuristic 22, keyword 10 | voutn voutp vinp vinn id agnd vss vdd | agnd, vss, vdd |
| telescopic_ota_with_bias | 36 | 35 | 1 | 20n 16p | heuristic | d1 vdd vinn vinp vss vout | vdd, vss |
| ring_oscillator | 10 | 8 | 2 (5× stage) | 5n 5p | heuristic | vctl vo vccx **vssx** | **vccx only** |
| sc_dc_dc_converter | 9 | 9 | 1 | 7n 2C | heuristic 7, keyword 2 | phi1 phi2 vout vin vss | vss only |

Totals: 200 devices (119 nmos, 61 pmos, 6 R, 14 C; no sources, BJTs, diodes, inductors, controlled sources);
kind_source heuristic 151, registry 29, keyword 20; 9/12 flat, 3/12 two-level. Only `switched_capacitor_filter`
exercises options (`.OPTION … PARHIER=LOCAL` applied + kept, `.TEMP 25`) — the case PROJECT_STATUS says failed in
every frozen arm because the verifier mishandled preserved OPTION cards. Parameter scoping is exercised only by
CTLE/VGA (`specialized` 18/18 and 19/19 devices) and the unused `.param no_of_fin` in telescopic_ota.

Inferred (not documented per file) exclusions: trivial ≤4-device decks (inverter_v1/v2/v3, common_source, buffer,
powertrain, vga_stage, block_spacing_bug), black-box/digital (fixed_height, adder), large (mimo_bulk 978,
test_vga 156, VCO family 144-158, powertrain_binary 63, unity_gain_buffers 50, VCO_type2_65 32, comparator1 22 at
depth 4), near-duplicates (five_transistor_ota_Bulk/_high_frequency, telescopic_ota_guard_ring/_multi_connection,
high_speed_comparator_charge_flow), plus inverter_current_starved, single_to_differential_converter,
powertrain_thermo.

### 8.3 What ALIGN "gold" actually is (`fe_gold.py`)
40 `.const.json` cells. For the 12: **only high_speed_comparator has device-level symmetry gold** (7 pairs +
`mn0` self-symmetric). The rest contain PowerPorts/GroundPorts, ClockPorts (SC filter: PHI1, PHI2), GroupCaps,
AspectRatio, DoNotUseLib — layout-flow constraints, not schematics. Notably the designers declare
`PowerPorts: VPS` (CTLE, VGA) and `VCCX/VSSX` (ring oscillator), which the IR does not know: `datasets.align_gold`
parses `power/ground/clock` (`:948-950`) but **nothing wires them into `Interface.rails` or `PortDecl.role`**
(grep: only analysis scripts/tests call `align_gold`). `phi1/phi2` are not even ports of the SC filter (internal
gate-only nets).

## 9. Strictness and rejection policy (code vs docs)

Probes (`fe_probe.py`), strict default unless noted:

| input | outcome |
|---|---|
| `R1 a b 4k7` (spice) / (ltspice) | rejected ambiguous R-notation / accepted 4.7k |
| `R1 a b 1x` | rejected (x suffix ambiguous) |
| `.option scale=1e-6`, `.option foo=1`, `.foo` | rejected |
| `A1 …` with `strict=False` | returned, rejections in ledger, `complete=False` |
| `R1 a gnd`, `R2 a GND` | both merged into node `0`, aliases recorded |
| `M1 d g s nmos` (3 nodes) | rejected (only VDMOS) |
| `M… nch_lvt_mac / lvtpfet / xyz` without `.model` | **accepted**, nmos/pmos/nmos, `kind_source='heuristic'` |
| duplicate `R1` | rejected; with `duplicates='rename'` → `R1_1` + ledger note |
| `X1 a b foo` undefined: parse / flatten / flatten+allow_blackbox | accepted as subckt / rejected / blackbox |
| `.include models.lib` unresolved | rejected; `.lib /pdk/sky130… tt` + sky130 X device → accepted `external_ref` |
| `X1 d g s b nfet_custom` undefined | **accepted as nmos via sky130 registry** |
| param precedence conflict, generic dialect | rejected with both values named |
| nested m conflict, generic / hspice | rejected / product |
| title line "Comparator with hysteresis" with default `title=None` | **accepted as a valueless capacitor `Comparator` between nets `with`, `hysteresis`** (also "Low dropout regulator" → inductor); `title='auto'` catches it |

So strictness is real for syntax, numbers, directives, references and scoping (a genuine improvement over the r2
parser, which silently mangled 5 ALIGN decks), but three acceptance paths are lenient by design or by accident:
(1) heuristic MOS/BJT polarity from model names (151/200 sample devices) — surfaced only via `kind_source` and a
display legend (`display.py:137`); (2) registry over-matching of X-calls; (3) valueless R/C/L + default
`title=None` lets a 3-token title become a device, contradicting the grammar docstring (`grammar.py:9-12`). No
production loader is affected by (3) (ALIGN uses `title=False`, AG `title=False`, handmade starts with `*`).

## 10. What the front end actually contributes

* Real: lossless input accounting (39/39 ALIGN, 2,950/2,950 AG with explicit renames), correct handling of
  hierarchy/continuations that round 2 broke (VCO 144 vs 10 devices), exact numbers and scoped parameter binding
  that the attribute verifier depends on, declared port order from `.subckt`, provenance (`src`, `param_scope`,
  `kind_source`), explicit hierarchy for multi-page output. This is the foundation of the `verified` certificate.
* Not provided: any port **direction** for ALIGN (all None), any rail beyond name lists/node 0/`.global`, any use
  of designer-declared power/clock ports, any functional annotation. Everything "semantic" downstream (port
  classes `in/out/bias/clk`, rails, signal flow) is re-derived from **names** (`recognize._classify_port_r3`,
  `realize.py:288-302` falls back to `classify_port(name)` when direction is None) and topology (`roles.py` R0-R3).

## 11. Bugs and design smells (ranked)

1. **Rail name rule asymmetry and no use of declared power ports.** `vssx` (ring oscillator) is not a ground,
   `vps` (CTLE, VGA) is not a supply, while `vccx` is a supply. Topology inference later recovers `vssx` (R3: tied
   NMOS source+bulk) but not `vps` (only resistor loads), so two of twelve sample circuits are drawn with their
   positive supply as an ordinary signal net, although ALIGN's own `.const.json` declares `VPS` a PowerPort.
   By the same R3 rule, `vctl` (ring oscillator PMOS sources) becomes a supply — plausible for a starved inverter,
   but it is a declared port whose role was never asked.
2. **PortDecl provenance mislabel**: role from the name rule but `source='declared'`; `roles.declare` in
   `name_free` mode admits ports with source `declared` (`roles.py:217-224`), so "name-free" runs still get
   name-derived rails through the interface.
3. **Registry over-match** (bare `nfet*/pfet*/diode*/npn*/pnp*/ind*` under all-PDK search) converts undefined
   X-calls into primitives and labels ALIGN FinFET `nfet` as sky130 `registry`.
4. **Heuristic polarity accepted in strict mode** for 151/200 sample devices (correct here, but unchecked).
5. **Title-line hole** with the library default `title=None` (see §9), contradicting the grammar docstring.
6. **design_hierarchy opaque-instance parameter leak** and multiplicity policy divergence (§5).
7. **Two ALIGN loaders with different dialects** (`datasets.align` → hspice when r3; pilot → generic spice) and three
   opaque-naming schemes (`al<NNN>`, `cell_<sha(stem)>`, `cell_<sha('m3-opaque|'+cid)>`).
8. `parse_deck` default `title='auto'` rejects 32/39 ALIGN decks; unused.
9. Provenance nit `@<top>` for selected-top scopes; `vnb` class mismatch between `datasets._rail_class` and
   `railspec`; `align_gold_pairs` docstring/code mismatch; dead `_write_spice_interim`; `for d in top.devices:
   pass` (`netlist.py:1539-1540`); `self.unclosed` loop (`:904-905`).
10. `canonical_order` primary key is a WL hash (arbitrary but deterministic) — fine as a tie-break, misleading as
    "canonical".

## 12. Relevance to (a) LLM-free ≈ LLM-intent

* Both arms consume **byte-identical IR**: same parse, same ports, same rails, same roles, same stages, same
  canonical rank. In the r3 pilot the LLM sees rails as "(computed)" fixed context and cannot declare rails, port
  directions, clocks or hierarchy (the round-2 `agent.validate_intent` rails path, `agent.py:98-107`, is not the
  r3 path). The IR-level decisions that most change a schematic's look (what is a rail glyph vs a wire, which side
  a port goes) are therefore outside the LLM's reach.
* C-raw keeps highly semantic names (`vinp/voutn/vbiasn/clk/CLK_B`, `MTAIL_P_1`, `REGEN_SOURCE`,
  `PRE_AMP_SOURCE`); deterministic regex classifiers already extract input/output/bias/clock from them. The
  marginal information an LLM can add on these 12 textbook-scale, mostly flat, MOS-only decks (5-36 devices) is
  small, and the front end offers no channel for the information it could add (rails like `vps`, clock ports,
  directions).
* Where the LLM could plausibly help (fixing `vps`, declaring `phi1/phi2` as clocks, giving directions), a
  deterministic source already exists and is unused: ALIGN's `.const.json` PowerPorts/GroundPorts/ClockPorts.
  A fair ablation would wire these as `RailDecl(source='declared')`/`PortDecl.role` and measure, before crediting
  or blaming the LLM.

## 13. Relevance to (b) metrics vs designer quality

* ALIGN provides **no human schematic**; its "gold" is layout constraints, and only 1/12 sample circuits has
  device-symmetry gold. Every ALIGN metric is therefore reference-free (verification + geometry proxies) or
  circular (rails/ports scored against the same name-derived IR that produced the drawing — a `vps` drawn as a
  wire is "correct" relative to the IR).
* The front end's `verified` contract is a correctness floor that both arms meet by construction (all 12 decks
  parse completely), producing a ceiling effect, not a quality signal.
* Human references exist elsewhere in the loaders: 131 Circuits-LTSpice drawings (`ref_schematic`), NSX xschem
  designer cells with `nsx_reference`/`designer_pairs` (not present locally; NSX-v1 locked). These, not ALIGN, are
  the only route to reference-based designer-quality metrics within the current code.
