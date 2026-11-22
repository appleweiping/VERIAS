# Round-7 external baselines

The protocol (EXPERIMENT_PROTOCOL.md, "External baselines") requires every external baseline to run on the same
input, through the same gate (xschem save / reopen / netlist / verify) and the same evaluation as our arms; a
model-in-the-loop baseline also uses the same model and the same accounting. This file records how each baseline is
run on the round-7 harness and what had to be adapted.

## EEschematic on the round-7 harness

EEschematic (Liu & Chitnis, arXiv 2510.17002) is a multimodal-LLM agent with Visual Chain-of-Thought: the model places
the devices as JSON, deterministic code wires them, then the model inspects renders of the placement and of the wiring
and asks for corrections. Our re-implementation from the official MIT code is `src/n2s/baselines/eeschematic.py`
(round 2; its README says what is verbatim and what was adapted). Round 7 adds a connection layer and a runner. In the
pipeline itself it changes only two things: how a model failure is counted (below), and the I-source rule of
`cannot_express`.

| file | role |
|---|---|
| `src/n2s/baselines/eeschematic.py` | the pipeline (prompts, images, VCoT loops, deterministic wiring); round 7: `chat_fn=` hook, `cannot_express`, `ModelFailure`, calls per step, `budget_hit` |
| `src/n2s/baselines/eeschematic7.py` | round-7 glue: `ModelChat` (model access), renderer, symbols, drawing conversion, port guard, flattening, `run` |
| `scripts/r7/run_eesch.py` | runner: pair selection, records, resume, cache, ledger, matched-budget arm |
| `src/n2s/io/xschem.py` | additive: generated device symbols (`device_symbol`, `register_device_symbol`) |
| `src/n2s/engine7.py` | additive: `ensure_ports(..., accept=None)`, a hook for one more stub test |
| `src/n2s/studio/session.py` | additive: `finalize` copies generated device symbols (`n2s_dev_*.sym`); a drawing that instantiates no sub-circuit of the deck is written flat |
| `scripts/r7/analyze7.py` | additive: tables by hierarchy and by device scope, scored-device shares, cost per arm |
| `tests/round7/test_eeschematic7.py` | offline tests (scripted model clients, real xschem gate) |
| `scripts/r7/eesch_cost_estimate.py` | the cost estimate and the coverage figures below |

### Same conditions as our arms, and where the arm differs

| condition | our model arms | EEschematic arm |
|---|---|---|
| input | `data/external/r7_bench/<pair>/input.sp` | the same deck, flattened, then normalised by the round-2 port (below); the model never sees the deck text |
| model | `claude-code-opus` (the protocol's model through Claude Code, subscription) | the same profile, through `n2s.model.get_client` |
| budget | at most 5 answered calls per pair (protocol, Budget) | **exempt**: the published call structure needs about 50 calls per dev pair; guard 150 answered calls; a matched-budget row at 5 calls (Budget, below) |
| replay cache | `runs/r7/llm_cache` (`$N2S_CACHE_DIR`) | the same directory; identical requests replay |
| ledger | one line per call, token and turn usage | `<out-root>/<split>/<arm>_ledger.jsonl`, meta `{baseline: 'eeschematic', step, call}` |
| infrastructure failures | retried (`INFRA_RETRIES` 3, backoff 30 / 120 / 300 s); record `infra_error`; re-run on `--resume`; left out of every table | the same functions; the pipeline stops at the failed call. A failed VCoT render counts too (`render: ...`). Claude Code's `error_max_turns` is the model's failure here, not infrastructure (below) |
| gate | `Session` stage: xschem save x2, reopen, xschem netlist, name-bound + isomorphism, drawcheck gate | `Session.from_drawing`, then `finalize` when deliverable |
| symbols | house symbols | EEschematic's own pin geometry through generated symbols (a deviation for the extension devices, below) |
| ports | drawn by the arm (drafts) or by `ensure_ports` (ELK) | always by our heuristic (`ensure_ports` with a connectivity guard), never by EEschematic |
| evaluation | DF-X (`fidelity.score`, identity map) on the delivered drawing read back from its saved file; `best_score`; compactness | the same; a pair with nothing deliverable is scored on its staged version (as `run_direct.py`) and counts 0 in DF_X_all. Hierarchical decks are scored on their top-level devices only (below) |
| provenance | `code_version` (dirty tree refused without `--allow-dirty`), `claude_version`, harness | the same; harness `run_eesch`, arm `eeschematic` (`eeschematic+calls<N>` at another call guard) |
| resume | skip a pair only when its last record has this code version and no `infra_error` | the same rule |

**What the model is shown.** `eeschematic.normalize` rewrites the flattened deck to the conventions the original code
hard-codes (its generated netlists followed them). For ag-52 the model sees:

    MXM2 vout1 vb1 n1 0 NMOS
    MXM1 n1 vin1 0 0 NMOS
    MXM3 vout1 vb2 vdd vdd PMOS
    vdd vdd 0 1.8

- Device names get their element letter when it is missing (`XM2` -> `MXM2`, `X1.L1` -> `LX1L1`) and lose every
  non-alphanumeric character.
- Nets are lower-cased alphanumeric; the first ground net becomes `0`, the first supply `vdd`.
- A helper supply source `vdd vdd 0 1.8` is added when the deck has a supply net but no source for it. It is not in
  the deck; the source column skips it, and it is dropped from the output. Other V sources are renamed `V<+node>`.
- The `.subckt` line (the cell's port list) is gone. MOSFET models become `NMOS` / `PMOS` and BJT models `NPN` /
  `PNP`, with no parameters (w, l, nf, m); diode models are dropped. R / C / L values and V source values are kept.
- No K card (below).

All names are mapped back for the drawing. This is the round-2 port's normalisation (eeschematic.py README).

### Model access

`eeschematic._EE` makes one `chat(model, messages, temperature, max_tokens, sample_id, tag)` call per model call:
one user message, images first (data URLs), then the prompt text. `eeschematic7.ModelChat` has exactly that signature
and return shape, so the call structure, prompts, images, temperatures and max_tokens of the original are unchanged.
The round-6 path (`llm.chat`) stays the default, and `tests/test_eeschematic_offline.py` is unchanged and green.

- **Request.** `model.request_from_chat` turns the message into one `ModelRequest`. The images are bytes in ordered
  parts before the prompt text. The Claude Code client copies them into its private work directory and names each
  one where it stands, for its Read tool: `[Image: <file> - open it with the Read tool before answering]`. Only
  `Read` is enabled, with max turns >= images + 2. The request itself carries no path and no clock; its fingerprint
  hashes the image bytes.
- **System text.** `CLIENT_SYSTEM` = "You are a helpful assistant.". The original sends none (its prompts carry their
  own "system:" text), but `claude -p` without `--system-prompt` would answer as the Claude Code agent. This is round
  6b's choice.
- **Output format.** `json_output` is off, so EEschematic's own parsers read the reply, as in the original.
- **Temperature and max_tokens.** 0.5 / 16000 for text calls, 1.0 / 8000 for image calls, as in the ota1 notebook.
  They are hashed in the request. The Claude Code CLI cannot set them; this holds for every model arm.
- **Sample identity.** `sample = H(pair) * 1000 + call index + 1`.
  - Repeated identical prompts inside a run are distinct samples (the original's calls were stochastic).
  - A re-run of the pair replays them from the cache.
  - Two pairs never share a reply. The circuit-independent calls (`verify_examples`, `wire_examples[_gd]`: fixed
    text plus the released example images) are fresh for every circuit, as in a run of the original (round 6b's
    fix).
- **Infrastructure failures.** A provider error (timeout, usage or rate limit, a CLI process that failed, a read-only
  cache miss) is retried with the drivers' policy. After the retries, `ModelChat.infra_error` names the step and the
  error. Every later call raises without being sent, so the pipeline stops, and the record carries `infra_error`.
- **Model failures are not infrastructure.** Claude Code's `error_max_turns` (`MODEL_OUTCOME_ERRORS`) means the model
  spent its turns (one `Read` per image plus 2) without answering; the wiring calls carry up to 7 images. It is the
  model's outcome:
  - the call counts as answered (`model_error` in its call record); it counts against the call guard and takes its
    sample index (`eeschematic.ModelFailure`);
  - it is not retried, and its step fails as on any failed call. The pipeline goes on with its own error handling: a
    failed `verify` ends the placement loop, a failed `wire_identify` ends the wiring loop;
  - the replay cache does not store it, so a re-run of the pair sends that call again.
  - Our arms' drivers still count `error_max_turns` as infrastructure (`drivers.MODEL_ERRORS`). Round 6b's ledger has
    no such error in 5,543 calls, and the round-7 dev ledgers have none either, so the difference has not mattered so
    far. Aligning the drivers is a one-line change, left to the lead (open issue).
- **Renders.** The VCoT pictures come from `eeschematic7.render_png`: `render.to_svg` -> cairosvg, which is
  `render.to_png`'s primary path without its draw.io fallback, so every picture comes from one renderer.
  - `run_eesch.py` refuses to start when the renderer does not run (`render_check`).
  - A render that fails during a pair stops its pipeline like an infrastructure failure (`infra_error`
    `render: ...`). The loops would otherwise go on without a picture of the current drawing, which is no longer
    EEschematic.

### Drawing conversion (no repair)

The pipeline goes:

    EEschematic JSON -> eeschematic.to_schematic -> eeschematic7.to_drawing -> eeschematic7.place_ports
                     -> Session.from_drawing -> finalize

Nothing of our engine touches EEschematic's placement or wires, and nothing repairs what it drew.

- **Symbols.** EEschematic's pin model does not fit the house symbols, and no uniform scale maps one onto the other.
  - EEschematic: FET gate 5 grid left of the drain / source column, drain and source 10 grid apart; two-terminal parts
    and sources have pins 8 grid apart.
  - House: FET gate 4 grid left, drain and source 6 grid apart; two-terminal parts 6 grid.
  - So the devices are written with generated xschem symbols of EEschematic's own geometry and art
    (`n2s_dev_ee_<class>.sym`; `xschem.device_symbol`, `register_device_symbol`). A generated symbol is offered only
    to a device whose own symbol names it, so every other arm is unaffected. The review checked that all ten
    generated symbols netlist correctly through xschem 3.4.4.
  - Every pin stays exactly where EEschematic put it, and xschem judges EEschematic's own geometry. A test checks the
    read-back pins against EEschematic's own terminal table (x10, y flipped).
  - VDD / GND / port glyphs become the house supply / ground / net-label markers at the same connection point.
  - **Deviation for the extension devices.** The review condition is "the same house symbols where the original has
    none". The release has symbols only for MOSFETs and V sources. R / C / L / D / BJT use the round-2 extension's
    geometry, which is ours: pins 8 grid apart for two-terminal parts (house: 6), and BJTs in FET geometry without a
    bulk pin.
    - Connectivity is unaffected.
    - DF-X is pitch-normalised, so the effect on it should be small. Utilisation and compactness are not normalised;
      for these devices they come out larger than with house symbols.
    - We keep the extension geometry because EEschematic's wiring (its "extended" points 2 grid outside each pin) is
      computed from it; changing it would change the pipeline's wires.
- **Wire nets.** EEschematic's `netName` is the hub terminal of a wire (`D_M2`, `VDD`), not a net name.
  - Each wire gets the net its geometry reaches (`label_wires`: `drawcheck.resolve_nets`, the pins and markers its
    wire group touches). A group touching several nets (an EEschematic short) or none gets no name.
  - xschem reads a wire's `lab=` as display only, so this changes no connectivity. It does mean that two pieces of a
    net EEschematic left apart carry the same name (hence the port guard).
- **Ports: our heuristic, not EEschematic's.** EEschematic draws a port only for a net driven by a V source
  (`place_port`, 15 grid left of the gate of the first transistor on the node). The round-7 decks are cells with
  declared ports and usually no source, so every port marker of this arm comes from `engine7.ensure_ports`, as for
  the ELK arm:
  - a name-joined pin when the net already shows a name;
  - else a stub from one of its pins that crosses no other net;
  - **connectivity guard** (`place_ports`, `port_guard`; review finding 1): a stub may touch only objects of its own
    pin's connected group (wires, pins and labels as xschem joins them; `Groups`). Without it, a stub could run from
    one piece of a split net onto the other piece, since both carry the net's label, and turn a failed drawing into
    a deliverable one. With no such stub the port is name-joined and the gate reports the split.
  - So DF-X's `port_side` and `label_f1` terms measure our heuristic for this arm. The record also carries
    `df_x_without_port_terms`, DF-X without these two terms.
  - Not adopted: passing the declared ports to EEschematic as helper V sources, so that its own `place_port` places
    them. That would change the netlist the model is shown (extra sources it is told to ignore), and it would give a
    port only to nets that touch a transistor.
- **Device attributes.** Model and parameters come from the deck by device name, as in the round-2 port.
  EEschematic's free-text `value` field is not parsed.
- **Device type.** A deck device drawn with another class (an nFET glyph for a PMOS, a FET glyph for a resistor) is
  written as EEschematic drew it: the class's kind and no deck attributes.
  - The gate then reports the wrong device type on a staged file (`ee.kind_mismatches`; `failure` says "another
    device type").
  - Before the fix the writer refused the file (`GeometryMismatch`), and the pair failed as "gate error" with no
    drawing to audit.
- **Duplicate glyphs.** Two or more glyphs that map to one deck device stay separate devices. Examples: the same name
  twice, a case variant, `MXM3` and `XM3`, or a V source that the model placed and the source column placed again.
  - The last glyph keeps the deck name, because EEschematic's terminal table and wires use the last one.
  - Every earlier glyph is drawn as `<name>~ee<k>` with its class's kind and no attributes. The gate then reports the
    extra device (`ee.duplicate_devices`, `failure`).
  - Before the fix the drawing kept one glyph per name and could pass the gate.
- **Invented devices** keep their class's kind and have no attributes; the gate reports them.
- **Unresolvable wires.** A wire whose start terminal names no glyph cannot be drawn: it is left out and counted
  (`ee.unresolved_wires`). Leaving a wire out can only remove a connection, so it can hide a short; the count is in
  every record for the audit.
- **Version.** EEschematic delivers one drawing, so there is one staged version per pair (`v0`). It has no repair
  round and no selection.

### Hierarchical decks

The original reads one flat netlist of transistors and sources, so EEschematic gets the deck flattened
(`bench7.load_design(flatten=True)`) and draws every device of every instance on one sheet.

- **Change from round 6b.** Round 6b's harness (commit 088c9f21) ran the pipeline cell by cell through
  `run_design`. Round 7 runs it once per deck on the flattened netlist. The ELK arm keeps each instance as a block.
- **Gate.** The gate compares the drawing with the deck: `verify` compares both sides flattened.
  - A drawing that instantiates no sub-circuit of the deck is written flat (`Session.stage`). So no engine-drawn cell
    schematic is written beside it, copied to `final/`, or able to fail the pair.
  - Engine-drawn flat versions of ag-591, i2n-2188, ag-1103 and ag-3030 through the arm's tail are deliverable (the
    first is a test).
- **Names.** A card inside an instance is drawn as `<inst>.<card>`:
  - an X card keeps its name (`X1.XM10`, a PDK transistor);
  - any other card gets its element letter in front (`LX1.LP` for the inductor `LP` of `X1`). Without it, xschem would
    netlist `X1.LP` as a sub-circuit call. `verify` matches a name with the element letter added.
- **Hierarchy metrics.** No cell is kept (`hierarchy.cells_kept` = 0; the record's `cells` is None).
- **Scoring: top-level devices only.** DF-X's name-bound map covers the devices whose names the drawing and the
  official drawing share.
  - The official drawing shows each instance as one block (`X1`), which has no counterpart in the flat drawing, and
    the flattened devices have none in the official one. The candidate pitch comes from all drawn devices.
  - The record marks such pairs `hierarchical_flat` and gives `df_scope`: `n_common` of the `n_ref` reference devices
    and of the `n_cand` drawn devices. `df_best` (isomorphism-based) is unmatched for them.
  - On the 12 expressible hierarchical dev_confirm90 pairs (the 4 marked p are in the probe):

    | pair | reference devices | scored | share of reference | drawn (flat) | share of drawing |
    |---|---|---|---|---|---|
    | ag-1103 | 40 | 36 | 0.90 | 75 | 0.48 |
    | ag-1444 | 17 | 16 | 0.94 | 25 | 0.64 |
    | ag-1446 (p) | 8 | 7 | 0.88 | 27 | 0.26 |
    | ag-1474 (p) | 14 | 13 | 0.93 | 28 | 0.46 |
    | ag-1525 | 6 | 5 | 0.83 | 23 | 0.22 |
    | ag-1758 (p) | 11 | 10 | 0.91 | 28 | 0.36 |
    | ag-2533 (p) | 30 | 29 | 0.97 | 42 | 0.69 |
    | ag-3030 | 5 | 4 | 0.80 | 23 | 0.17 |
    | ag-3036 | 5 | 4 | 0.80 | 15 | 0.27 |
    | ag-591 | 17 | 16 | 0.94 | 18 | 0.89 |
    | ar-5011 | 4 | 3 | 0.75 | 9 | 0.33 |
    | i2n-2188 | 26 | 24 | 0.92 | 28 | 0.86 |

  - The share of the reference looks high (0.75-0.97), but much of what EEschematic drew is not scored (as little as
    0.17 of the drawing).
  - **Report these pairs apart.** analyze7 now splits every table hierarchical vs flat. The protocol requires this
    for every table, and analyze7 did not do it before. It also reports the scored shares per arm ("Scored devices").
    Recommended reading for this arm: the flat row is the comparable one, and the hierarchical row goes with its
    shares.
  - Not adopted: collapsing an instance's flattened devices into a pseudo-block `X1` before scoring. That would need a
    position, pins and an orientation for a block EEschematic never drew, which is a new metric design.
- **Not expressible.** Some decks cannot be expressed: sub-circuits that stay opaque after flattening (behavioural or
  empty definitions), kinds without an EEschematic device model (E/G/F/H controlled sources, switches, JFETs), and I
  sources (next section). Such a pair is the baseline's failure, without a model call (`unsupported`, `failure`). It
  stays in every denominator (DF_X_all 0).

### Devices: the release, our extension, I sources

- **The release** models MOSFETs, V sources, VDD / GND and ports only. R / C / L / D / BJT are drawn through the
  round-2 port's extension, which is ours; the record lists them under `ee.extended_devices`.
- **Most of the benchmark needs the extension.**
  - Release kinds only: 4 of the 22 expressible dev_probe30 pairs (ag-1077, ag-972, ar-2052, ar-2393) and 9 of the 58
    expressible dev_confirm90 pairs. All other expressible pairs need the extension.
  - Across the 58 expressible dev_confirm90 pairs the extension draws 197 R, 126 C, 60 L, 11 D and 117 BJT (88 npn,
    29 pnp). In the probe it draws 68 R, 28 C, 3 L, 4 D and 30 BJT.
  - So on this benchmark the arm is mostly "EEschematic plus our device extension".
  - Every record carries `device_scope`: `release` (MOSFETs and V sources only) or `extension`. analyze7 tabulates
    every arm by it ("By EEschematic device scope"), so results on published behaviour can be told apart from results
    that depend on the extension.
- **I sources are not expressible** (a pre-registered rule; review finding 6).
  - Why: the release has no I-source model, the verbatim placement prompt tells the model to "ignore the supply
    sources such as V1, Vdd, I1...", and the source column draws only V sources.
  - Evidence: in round 6b, with the same model, EEschematic placed none of the 4 I sources in the 4 decks that had
    one (cdb_lfa_five_transistor_ota_stacked_single_ended, cdb_lfa_five_transistor_ota_v2, i2n_119, i2n_126).
  - So such a pair would fail after spending the full call budget. Round 7 counts it as the baseline's failure
    without a model call (`cannot_express`, reason "not drawn by EEschematic").
  - Considered and not adopted: drawing I sources in the source column like V sources. The original's source column
    ties a source's negative node to GND and joins its positive node by a port label that `place_port` must have
    drawn. An I source between two circuit nodes fits neither, so this would be a new pipeline step of ours.

### K cards

- EEschematic's input netlist carries no K card. It has no coupling model, and its netlist parser would read
  `K1 L1 L2 0.9` as a component on the nets L1, L2 and 0.9.
- The gate's writer completes every K card of the drawn top as a connectivity-neutral annotation, as for every arm.
- K cards inside flattened sub-circuits are completed the same way, before the gate (`couplings_flattened`), since
  the flat drawing is their only scope. Example: ag-591's `X1.K1` couples `LX1.LP` and `LX1.LS`.
- `couplings_added`, which analyze7's "Coupling completions" table reads, is the gate's top-level completions plus
  `couplings_flattened`. Before the fix it held completions inside the unused engine-drawn cells and missed the
  flattened cards. The raw gate list is in `couplings_gate`.

### Budget

- **Exempt from the protocol's 5-call cap.** The protocol (Budget) gives every model-in-the-loop arm at most 5
  answered calls per pair. EEschematic's published call structure needs many more: up to 4 calls per placement
  round and 2 per wire it corrects. Capped at 5, it would no longer be EEschematic.
  - It runs with the paper's own caps and our call guard.
  - Its calls, tokens and model time are reported next to its DF-X. analyze7's "Cost" table gives calls, answered
    calls, tokens, model latency, pairs with `budget_hit`, infrastructure exclusions and re-runs.
  - The protocol's Budget section now says the same.
- **Paper caps, fixed.** At most 10 placement VCoT rounds, and at most 20 wiring rounds run as 4 restarts of a 5-round
  loop (`MAX_PLACE_ITERS`, `MAX_WIRE_ITERS`, `WIRE_CHUNK`). The other ota1 settings are kept: port offset 15, segment
  threshold 4, history 3.
- **Call guard.** `--max-calls` (default 150, round 6b's value) stops the pipeline after that many answered calls. The
  drawing then goes on as it stands. Each record stores `config.max_calls` and `budget_hit`.
  - The guard is ours, not the published stopping rule.
  - It can bind on the large flattened decks: 9 of the 22 expressible probe pairs and 15 of the 58 expressible
    dev_confirm90 pairs have more than 30 flattened devices. Round 6b's largest runs already reached 102-112 calls;
    they stopped at a 3600 s guard that round 7 drops.
  - A pair with `budget_hit` is counted in analyze7's "Cost" table.
- **Matched-budget row.** `--max-calls 5` runs the arm stopped after 5 answered calls, as its own arm
  `eeschematic+calls5`.
  - Run after the full run, it replays its calls from the cache at no model cost: its five requests are the full
    run's first five (place, optimise_query, optimise, verify_examples, verify).
  - Its drawing is the optimised placement with EEschematic's deterministic wiring and no VCoT correction.
  - This is EEschematic cut off at our budget, not a method designed for 5 calls.
- **No wall-clock guard.** Round 6b had 3600 s per cell. A time cut would make a replayed run differ from the live one.

### Records

`<out-root>/<split>/<arm>.jsonl`, one line per pair, and `record.json` in the job directory.

- **The keys analyze7 reads:** `pair`, `arm`, `split`, `harness`, `code_version`, `deliverable`, `xs_named_ok`,
  `xs_iso`, `stable`, `xs_named_diffs`, `gate_error`, `df_named`, `df_best`, `compact`, `calls`, `calls_answered`,
  `calls_cached`, `out_tokens`, `in_tokens`, `model_latency_s`, `time`, `cost_usd_notional`, `infra_error`, `steps`,
  `couplings_added`, `budget_hit`, `device_scope`.
- **Further fields:**
  - `failure`: why a pair is not deliverable, including EEschematic's duplicate glyphs and wrong device types;
  - `ee`: the pipeline's own figures (VCoT rounds, its own check verdicts, JSON fallbacks, undrawn devices, wire
    conflicts, `duplicate_devices`, `kind_mismatches`, `unresolved_wires`, `ports_by_name`, `ports_stubbed`,
    `render_errors`);
  - `hierarchy`, `hierarchical_flat`, `df_scope`, `df_x_without_port_terms`, `unsupported`, `ports_added`,
    `couplings_flattened`, `couplings_gate`, `renamed`, `config`, `pipeline_s`.
- The record carries no `mechanics_sha`: EEschematic is not shown our symbol table or house rules, so analyze7's
  drafting-mechanics check does not apply to it.

### Offline verification (no model call)

`tests/round7/test_eeschematic7.py`: 24 tests, about 20 s. `tests/round7` (528 passed and 1 expected failure, these
included) and `tests/test_eeschematic_offline.py` (11) pass.

1. **Notebook replay.** The notebook OTA replay through `ModelChat` (a `ScriptedClient` answering the notebook's
   replies by step) gives the same final schema, wires and call counts as the round-2 chat path.
   - Every request is one user message with the images as bytes before the prompt, the step's temperature and
     max_tokens, `json_output` off, the neutral system line, and the sample and meta above.
   - No request text contains a path.
2. **Images to Claude Code.** With the CLI process replaced, the Claude Code client receives the two images as
   `img_01.png` and `img_02.png` in its work directory, named in the prompt before the text, with `--tools Read`. No
   JSON instruction is appended.
3. **Runner through the real gate.** A scripted EEschematic model runs on two dev decks:
   - the decks: ag-52 (a cascode stage: 2 nFET, 1 pFET) and ag-217 (a source-degenerated stage: nFET plus two
     resistors through the extension);
   - result: both deliverable, 7 calls each, all required keys present, `final/` holds the generated symbols, and the
     ledger meta is as specified;
   - a second run makes 0 new calls (14 of 14 replayed) and gives the same DF-X;
   - `--jobs 2` gives the same records as `--jobs 1`;
   - every read-back pin of the delivered files is at EEschematic's own terminal (x10, y flipped).
4. **Infrastructure and model failures.**
   - A scripted timeout on ag-217's `verify` call is tried 4 times (no sleep in the test), the pipeline stops, and
     the record carries `infra_error`. `--resume` re-runs only ag-217: 4 calls replayed, 3 live, deliverable.
   - A scripted `error_max_turns` on `verify` is asked once. The record has no `infra_error` and 7 answered calls,
     and the pipeline goes on to the wiring loop.
   - A failing renderer stops the pipeline after the three text calls, with `infra_error` `render: ...`.
5. **Guards and conversion details.**
   - ar-10 (a VCCS) fails without a model call; I sources are not expressible.
   - `--max-calls 3` stops at 3 calls with `budget_hit`. `--max-calls 5` after a full run is the arm
     `eeschematic+calls5` and replays all its calls from the cache.
   - A run without a pair selection is refused.
   - Flattened names and scoped K cards behave as described.
   - Generated symbols are offered only to devices that name them.
6. **Hierarchical deck.** ag-591 (a transformer sub-circuit `X1` with a K card) runs through the gate without an
   error:
   - `X1` is flattened; `X1.LP` / `X1.LS` are drawn as `LX1.LP` / `LX1.LS`;
   - `X1.K1` is completed and counted in `couplings_added`, and no cell schematic is written;
   - DF-X's name map covers the 16 top-level devices (`df_scope`: 16 of 17 reference devices, 16 of 18 drawn).
   - The engine's correct flat drawing of ag-591 through the arm's tail is deliverable: name-bound with the renamed
     inductors and the `X1.K1` annotation, isomorphic and stable.
7. **No repair (review regressions).**
   - The split-net case: deck `R1 A OUT`, `R2 OUT B`, and an OUT wire from R2 that stops 2 or 3 grid short of R1.
     `ensure_ports` alone joins the pieces with a stub; `place_ports` does not, and the gate reports the split. When
     the wire does reach R1, the drawing stays deliverable.
   - A duplicate pFET glyph (`MXM3` twice, or `MXM3` and `XM3`) gives the extra device `XM3~ee1` and a failed gate.
   - A PMOS typed as nFET is staged and reported as `XM3: kind pmos drawn as nmos`.
8. **analyze7** on the arm's records: the hierarchy, device-scope, scored-device and cost tables (with 2 re-runs).

Scripted smoke on further dev decks (scratch output, deleted):

- ag-591 (hierarchical, K card in `X1`) and ag-1446 (hierarchical, 27 flat devices) stage without a gate error.
  ag-591 completes `X1.K1` and renames `X1.LP` / `X1.LS`.
- ar-10 and i2n-687 stop as not expressible.
- amsnet-162 (with a V source and its source column) is deliverable.
- Session, pipeline (with its own renders) and gate take 1-4 s per pair; the model calls dominate the cost.

### Coverage on dev (decks read, dev only; `eesch_cost_estimate.py`)

| subset | pairs | expressible | release kinds only | needs the extension | not expressible |
|---|---|---|---|---|---|
| dev_probe30 | 30 | 22 | 4 | 18 | 8: 6 with I sources (amsnet-642, ar-3529, ar-4369, ar-6206, ct-013, i2n-1733); ar-3941, ar-510 (VCVS) |
| dev_confirm90 | 90 | 58 | 9 | 49 | 32 (below) |

The 32 dev_confirm90 pairs that are not expressible:

- 16 with I sources and nothing else outside the models: ag-1054, ag-648, ag-711, amsnet-226, amsnet-642, ar-3529,
  ar-3657, ar-384, ar-4369, ar-4478, ar-6206, ct-013, i2n-1187, i2n-1733, i2n-805,
  lt_RLC_step_response_resonance_frequency_se.
- 9 hierarchical pairs whose sub-circuit is a macro-model:
  - VCVS: ag-748 (also an I source), ag-787, ar-510;
  - behavioural or empty definitions: ag-923 and ar-1876 (both also with an I source), ar-2010, ar-4508, ar-5191,
    i2n-687.
- 4 with switches: ag-1157, i2n-1880, i2n-2032, i2n-810.
- 2 small-signal models with controlled sources: ar-10, ar-3941.
- 1 with JFETs: i2n-647.

12 of the 21 hierarchical dev_confirm90 pairs are expressible after flattening (table above). Before the I-source
rule, 28 probe pairs and 74 dev_confirm90 pairs counted as expressible.

### Cost estimate (`scripts/r7/eesch_cost_estimate.py --r6b runs/r6b_final --jobs 2`)

**Basis.** Round 6b ran the same pipeline with the same model and CLI (`runs/r6b_final/ledger.jsonl`, meta.baseline
`eeschematic`).

- The ledger has 82 pairs and 137 pipeline runs. 25 runs ended at the subscription's 5-hour usage limit (78 failed
  calls); 23 pairs have no complete run at all.
- Over all pairs, counting every attempt, there were 24 live calls per pair (median 15, max 112) and 628 s of model
  latency per pair.
- The estimate uses each pair's last run with no failed call: 57 pairs, mean 32.7 answered calls (median 25, max 112).
  - 27.4 s of model latency per live call;
  - 2,131 output tokens per call;
  - USD 0.18 notional cost per call.
- Calls grow with the size of the netlist EEschematic sees:

  | netlist lines | pairs | mean calls | median calls | max calls |
  |---|---|---|---|---|
  | <= 8 | 18 | 22.4 | 15 | 49 |
  | 9-16 | 20 | 28.4 | 26 | 61 |
  | > 16 | 14 | 58.9 | 50 | 112 |

  The > 16 bin is a lower bound. Three of its runs (ag_1008, i2n_087, cdb_lfa_telescopic_ota_stacked_single_ended:
  102-112 calls) stopped at round 6b's 3600 s guard, which round 7 does not have.

**Prediction.**

- Calls per expressible pair = the bin mean of its size, capped at 150.
- Latency = calls x 27.4 s; plus 15 s per pair for session, gate and evaluation (measured 1-4 s, kept generous).
- Pairs that are not expressible, I-source pairs included, cost no call.
- The dev decks are larger than round 6b's: the median expressible deck has 28.5 netlist lines in the probe and 24 in
  dev_confirm90.
- Test: manifest metadata only (top-cell kinds, `n_dev_flat`). A hierarchical pair counts as expressible with the dev
  rate 0.571. No test deck or reference is read.

| set | pairs | expressible | calls | model hours | wall hours at 2 jobs | output tokens | notional USD |
|---|---|---|---|---|---|---|---|
| dev_probe30 | 30 | 22 | ~1,110 | ~8.5 | ~4.3 | ~2.4 M | ~200 |
| dev_confirm90 | 90 | 58 | ~2,790 | ~21 | ~11 | ~6.0 M | ~510 |
| test_ablation (150, test_llm stratified) | 150 | ~98 | ~4,770 | ~36 | ~18 | ~10.2 M | ~870 |

The matched-budget row (`--max-calls 5`) adds no model call when it runs after the full run.

**Reading.**

- **Per pair.** About 50 calls and about 23 min of model time on the dev decks; at most 150 calls (about 69 min) for a
  pair that keeps asking for corrections.
  - LLM-direct: 1.4 calls and about 212 s per pair.
  - Our draft arms: 3-4 calls (protocol, "Samples and scale"); every one of our model arms is capped at 5.
  - The baseline's cost is its design: up to 4 calls per placement round and 2 per wire it corrects. This is why it
    is exempt from the 5-call cap (Budget, above).
- **Upper bound.** Every expressible pair at the 150-call cap would be about 3,300 calls / 25 model hours for the
  probe and 8,700 calls / 66 model hours for dev_confirm90.
- **Usage limits.** At 2 jobs the arm makes about 260 calls per hour. Round 6b hit the subscription's 5-hour limit
  while running EEschematic next to the other arms; such calls are infrastructure failures. The pair is re-run on
  `--resume`, and the answered calls replay from the cache - with one caveat until the merge review's fix
  (finding 3, below).
- **Hash seed (merge review, finding 3).** Up to and including the code the live dev run is pinned at (21070f13),
  `check_segment_device_overlap` wrote a Python set into the wire_correct prompt ("overlap device {'MXMc1',
  'MXMc2'}"). Its order follows `PYTHONHASHSEED`, which is random per process, so a re-run replayed from the cache
  only up to the first wire_correct prompt whose wire overlaps two or more devices. ag-1077 (115 live calls)
  replays all 115 under seed 4 and misses at call 7 under seeds 0, 1, 2 and 5 (call 9 under seed 3).
  - Fixed at 3b3a2af0 (merge review): the set is written sorted (`eeschematic._set_text`). An offline audit fed
    the live replies by call index and compared the prompts: under seeds 0-4 all 115 prompts of ag-1077 are
    identical, and under seeds 0-1 all 150 of ag-1211 (tests/round7/test_eeschematic7.py checks a scripted run
    under three seeds).
  - The sorted text differs from what the pinned run sent wherever the set had two or more devices in hash order:
    5 of ag-1077's 115 prompts and 9 of ag-1211's 150, all wire_correct. So the pairs already run do not replay
    in full at the fixed commit either; from the first such call on, a re-run there makes live calls.
  - The pinned live run keeps the old behaviour: a `--resume` from its worktree replays an infra-failed pair only
    as far as its seed allows, so run it with a fixed `PYTHONHASHSEED`. The pairs it has run are a sample under
    random seeds. Records made from the fix on carry `python_hash_seed`.
  - This arm makes most of the calls, so it will cause most of the `infra_error` exclusions, and analyze7 drops such
    a pair from every arm's table.
  - analyze7's "Cost" table therefore counts, per arm, the pairs left out for infrastructure reasons and the re-runs
    in its file.

### Live commands (from the repository root at the committed tree)

    # 2-pair smoke (two small release-only dev_probe30 pairs; scratch out-root, shared replay cache)
    python3 scripts/r7/run_eesch.py --split dev --ids ar-2052,ag-972 --jobs 2 --out-root /tmp/ee_smoke
    # dev_probe30 (records: runs/r7/dev/eeschematic.jsonl; re-run the same line until no infra_error remains)
    setsid nohup python3 scripts/r7/run_eesch.py --split dev --subset dev_probe30 --jobs 2 --resume \
        > runs/r7/dev/eeschematic.log 2>&1 < /dev/null &
    # matched budget, after the full run (replays from the cache): runs/r7/dev/eeschematic+calls5.jsonl
    python3 scripts/r7/run_eesch.py --split dev --subset dev_probe30 --jobs 2 --max-calls 5 --resume
    # the table (merge review, finding 12): analyze7 --dfx 2 (the default) refuses version-1 records, and arms of
    # different commits. The EEschematic run is pinned at 21070f13 (DF-X version 1); LLM-direct's dev90 records are
    # of 70299bc6+dirty (version 1). Either (a) re-score every arm of the table into one root and tabulate it across
    # commits, naming the mismatch (a decision for the lead):
    python3 scripts/r7/rescore_dfx.py --split dev --src runs/r7 --out runs/r7_dfx2 \
        --arms llm_direct,eeschematic,eeschematic+calls5 --jobs 2
    python3 scripts/r7/analyze7.py --split dev --root runs/r7_dfx2 --allow-cross-version \
        --arms llm_direct,eeschematic,eeschematic+calls5 --family externals=eeschematic,eeschematic+calls5 \
        --out results/r7/dev_eesch.md
    # or (b) the protocol's "one commit per table": re-run LLM-direct and EEschematic at the draft arms' commit
    # (EEschematic replays from the cache up to its first changed wire_correct prompt; see "Hash seed" above)
    # and tabulate them with the draft arms without --allow-cross-version.

The live runs have not been made yet. No model call was made for this work.

### Review of the port (2026-11-18): findings and what was done

The review reported 21 items. Several were reported twice (FET polarity, coupling accounting, I sources,
infrastructure exposure), so they are merged here into 17 findings. Each was reproduced offline, or confirmed by
reading the code, before anything was changed.

| # | finding | verdict | done |
|---|---|---|---|
| 1 | a port stub closes a net EEschematic left open (both pieces carry the net's label) | reproduced: deck `R1 A OUT`, `R2 OUT B`, OUT wire stopping at x 110 or 100; deliverable with `ensure_ports` | `ensure_ports(accept=)` + `port_guard`; test with 3 cases |
| 2 | duplicate glyphs of one device are silently dropped | reproduced on ag-52 (`MXM3` twice: deliverable) and on lt_RC_lowpass_step_response (the model's `Vn1` and the source column's `vn1` became one V1) | extra glyphs drawn as `<name>~ee<k>`; `ee.duplicate_devices`; tests |
| 3 | a wrong FET polarity fails as "gate error" with no drawing; the test's grid model types every PMOS as nFET | reproduced on ag-52 (`GeometryMismatch`) | device written as drawn, and the gate reports the type; the grid model reads `PMOS`; tests |
| 4 | `error_max_turns`, like every other provider error, counts as infrastructure | reproduced: 4 attempts, record `infra_error` | `MODEL_OUTCOME_ERRORS`, `ModelFailure`; test. Drivers unchanged (open issue) |
| 5 | budget about 10-30x the protocol's cap, not called a deviation; the guard can bind on large decks | confirmed (protocol line 65, drivers `MAX_MODEL_CALLS` 5) | exemption stated here and in the protocol; analyze7 cost table with `budget_hit`; matched-budget arm `eeschematic+calls5` |
| 6 | I-source pairs counted as expressible but never drawn | confirmed: 6 of 28 probe and 16 of 74 dev_confirm90 expressible pairs; round 6b placed 0 of 4 I sources | I sources not expressible (`cannot_express`); coverage and cost updated |
| 7 | most pairs depend on our device extension, and no numbers say so | confirmed (now 4 of 22 and 9 of 58 pairs are release-only) | numbers above; `device_scope` in every record; analyze7 table by device scope |
| 8 | hierarchical pairs scored on a different device set; no hierarchical split in analyze7; the change from round 6b undocumented | confirmed (table above) | `hierarchical_flat`, `df_scope`; analyze7 by hierarchy, with scored-device shares; documented |
| 9 | ports come from our heuristic | confirmed | documented; `df_x_without_port_terms` |
| 10 | "same input" overstates what the model sees | confirmed | input row and "What the model is shown" |
| 11 | extension devices do not get house symbols | confirmed (connectivity fine) | named as a deviation (Symbols) |
| 12 | `couplings_added` holds unused-cell completions and misses the flattened K cards | reproduced (ag-591: `xfmr/K1` recorded, `X1.K1` missed) | `couplings_added` = top-level + flattened; `couplings_gate` raw; test |
| 13 | for a flat drawing the gate still draws every cell with our engine, and a cell failure fails the pair | confirmed by reading `write_design` | `Session.stage` writes a drawing with no deck instance flat; tests |
| 14 | failed renders are not guarded | confirmed by reading (`_EE.render` swallows the error) | `render_png` without the draw.io fallback, `render_check` at start-up, and a failed render stops the pair as infrastructure; test |
| 15 | infrastructure exposure far larger than for our arms | confirmed (by design) | analyze7's cost table counts infrastructure exclusions and re-runs per arm; finding 4 |
| 16 | no selection runs the whole split (2,681 dev pairs) | confirmed | a selection is required; test |
| 17 | untested claims (a flat hierarchical pass, the open-net join, duplicates, polarity, pins, `--jobs 2`) | confirmed | a test for each |

No finding was refuted.

## AMSchem (round 8; re-implemented from arXiv:2611.12333, no released code)
- **Code.**
  - Module: `src/n2s/baselines/amschem7.py`. Runner: `scripts/r8/run_amschem.py`. Tests:
    `tests/round8/test_amschem7.py`.
  - Arms:
    - `amschem`: the three stages;
    - `amschem_direct`: the paper's Direct-IR, one grounding call;
    - `amschem_direct_fewshot`: Direct-IR + Few-shot, with k = 2 family-disjoint dev exemplars.
- **Stages, as published.**
  - DrawingIntent:
    - the 18-block library of Table I, matched structurally;
    - an LLM plan;
    - an L1 refine pass.
  - SchematicIR:
    - LLM grounding;
    - a deterministic validator (E_net / E_short / E_overlap / E_rule);
    - bounded repair until clean; the IR with the fewest issues is kept.
  - Visual feedback:
    - risk regions R_highdeg / R_BBL / R_patch;
    - a critic on the region crops;
    - bounded refinement, re-validated.
- **Deviations (each record's config):**
  - the backbone is ours (Claude Opus 5.5);
  - the IR is on our house symbols in xschem coordinates, so the output goes through the common xschem gate;
  - bounds the paper does not state are fixed: repair 3, visual 2, regions 6, a device in at most 2 blocks;
  - hierarchy (the paper's future work): a sub-circuit instance is drawn as its block symbol, as in LLM-direct and our
    method, and the IR is validated against that circuit;
  - model calls are stateless, so the repair and refinement prompts restate the netlist, the symbol table and the
    current IR;
  - acceptance is the common gate, as for every arm: the validator steers repair and is recorded, but does not veto an
    output xschem netlists exactly; a visual refinement is kept when it passes the gate and adds no validator issue;
  - ports the IR leaves out are completed by our heuristic, as for EEschematic;
  - the critic sees crops of our IR renderer (AMSchem renders its own IR);
  - few-shot examples are the official arrangement re-drawn on our symbols with the placement pinned: no official
    drawing fits our symbols exactly.
- **Budget.** At most 10 answered calls per pair:
  - plan 1, refine 1, grounding 1;
  - repairs up to 3;
  - critic + refinement 2 x 2.

  AMSchem reports a mean of 153k tokens per case. Like EEschematic, it is exempt from the protocol's 5-call cap, and
  its calls, tokens and time are reported beside its scores.
- **Faults found and fixed (2026-11-22, 1ae03573).** The first probe30 run (83eefe70) was valid on 19/30. All 11
  failures came from the re-implementation, not from AMSchem:
  - hierarchy, 5 pairs: the IR was validated against the flattened circuit while the symbol table offered the block,
    so the block was "not a netlist device" and every device inside it "not placed";
  - repair, 4 pairs: the repair prompt carried the issue list only; the model had no IR to correct and returned IRs
    with no instances (issues 2 -> 43 on ag-2456);
  - acceptance, 2 pairs: the geometric validator vetoed outputs that the xschem compare accepts.

  The pre-fix records are kept as `amschem*.prefix.jsonl` in runs/r8_probe_83eefe70/dev and in the backbone pilot.
  Only the re-run counts.
- **Re-run on probe30 (1ae03573; results/r8/probe30_head2head_fixed.md).**

  | arm | valid | DF-X (failures 0) |
  |---|---|---|
  | AMSchem 3-stage, before the fix | 19/30 | 0.397 |
  | AMSchem 3-stage, re-run | 30/30 | 0.630 |
  | Direct-IR, before the fix | 22/30 | 0.350 |
  | Direct-IR, re-run | 27/30 | 0.437 |
  | Direct-IR + Few-shot, re-run | 29/30 | 0.564 |

  - The 3-stage pipeline uses 6.8 calls and 41.9k output tokens per pair.
  - Ours − AMSchem: −0.063 [−0.123, −0.007], 11 W / 18 L for AMSchem. Wilcoxon Holm p 0.12 on 30 pairs; the 90-pair
    run is lane J.
- **dev90 at C2 (results/r8/dev90_c2_full.md; replays of the 1ae03573 drafts, 14 few-shot pairs re-run live because
  their exemplar drawings changed with the K2 label fix):** 3-stage 0.625 (valid 89/90, 6.9 calls), Direct-IR 0.490,
  few-shot 0.572. Ours − 3-stage +0.068 [+0.036, +0.101], Holm p 0.0003; on AMSchem's metrics ours is higher on Valid,
  S_cross, S_bend, S_rel and S_orient.
- **Reported numbers.** AMSchem's own numbers on its Core40 benchmark are quoted in results/r8/amschem_reported.md.
  Our runs on Core40 score every arm with the same metrics (n2s.amschem_metrics).

## Weave (round 8, official CLI)
- **Code.** github.com/senolgulgonul/weave at commit 31532c9, cloned to /home/user/tools/weave (`$N2S_WEAVE_DIR`
  overrides; THIRD_PARTY.md). Run with the user's permission (2026-11-22).
- **Arm.** `scripts/r7/run7.py --arm weave` (deterministic, no model).
  - The netlist goes to Weave as LTspice expects it (n2s.baselines.weave, round 2's adapter); its .asc is converted
    to our IR.
- **Validity basis.** Weave's own round-trip verification (MATCH) plus the geometric check of its drawing: every
  netlist net joined and no short, with wire nets taken from the pins they touch.
  - Its output is an LTspice file. It cannot pass our xschem gate, and redrawing it on our symbols (the
    exact-geometry transfer) creates collisions that are not Weave's.
  - AMSchem also judges Weave on its own geometry.
- **Scoring.** DF-X and AMSchem's metrics on that drawing.
