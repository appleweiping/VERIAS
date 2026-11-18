# Round-7 external baselines

The protocol (EXPERIMENT_PROTOCOL.md, "External baselines") requires every external baseline to run on the same
input, through the same gate (xschem save / reopen / netlist / verify) and the same evaluation as our arms; a
model-in-the-loop baseline also uses the same model and the same accounting. This file records how each baseline is
run on the round-7 harness and what had to be adapted.

## EEschematic on the round-7 harness

EEschematic (Liu & Chitnis, arXiv 2510.17002) is a multimodal-LLM agent with Visual Chain-of-Thought: the model places
the devices as JSON, deterministic code wires them, then the model inspects renders of the placement and of the wiring
and asks for corrections. Our re-implementation from the official MIT code is `src/n2s/baselines/eeschematic.py`
(round 2; its README says what is verbatim and what was adapted). Round 7 adds a connection layer and a runner and
changes nothing in the pipeline itself.

| file | role |
|---|---|
| `src/n2s/baselines/eeschematic.py` | the pipeline (prompts, images, VCoT loops, deterministic wiring); new: `chat_fn=` hook, `cannot_express`, calls per step, `budget_hit` |
| `src/n2s/baselines/eeschematic7.py` | round-7 glue: `ModelChat` (model access), symbols, drawing conversion, flattening, `run` |
| `scripts/r7/run_eesch.py` | runner: pair selection, records, resume, cache, ledger |
| `src/n2s/io/xschem.py` | additive: generated device symbols (`device_symbol`, `register_device_symbol`) |
| `src/n2s/studio/session.py` | additive: `finalize` also copies generated device symbols (`n2s_dev_*.sym`) |
| `tests/round7/test_eeschematic7.py` | offline tests (scripted model clients, real xschem gate) |
| `scripts/r7/eesch_cost_estimate.py` | the cost estimate below |

### Same conditions as our arms

| condition | our model arms | EEschematic arm |
|---|---|---|
| input | `data/external/r7_bench/<pair>/input.sp` | the same deck, flattened (the original reads one flat netlist; see hierarchy below) |
| model | `claude-code-opus` (the protocol's model through Claude Code, subscription) | the same profile, through `n2s.model.get_client` |
| replay cache | `runs/r7/llm_cache` (`$N2S_CACHE_DIR`) | the same directory; identical requests replay |
| ledger | one line per call, token and turn usage | `<out-root>/<split>/eeschematic_ledger.jsonl`, meta `{baseline: 'eeschematic', step, call}` |
| infrastructure failures | retried (`INFRA_RETRIES` 3, backoff 30 / 120 / 300 s); record `infra_error`; re-run on `--resume`; left out of every table | the same functions (`studio.drivers.infra_error`, `INFRA_RETRIES`, `INFRA_BACKOFF_S`); the pipeline stops at the failed call |
| gate | `Session` stage: xschem save x2, reopen, xschem netlist, name-bound + isomorphism, drawcheck gate | `Session.from_drawing`, then `finalize` when deliverable |
| evaluation | DF-X (`fidelity.score`, identity map) on the delivered drawing read back from its saved file; `best_score`; compactness | the same; a pair with nothing deliverable is scored on its staged version (as `run_direct.py`) and counts 0 in DF_X_all |
| provenance | `code_version` (dirty tree refused without `--allow-dirty`), `claude_version`, harness | the same; harness `run_eesch`, arm `eeschematic` |
| resume | skip a pair only when its last record has this code version and no `infra_error` | the same rule |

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
- **Infrastructure failures.** Any provider error is infrastructure: with `json_output` off there is no model-format
  error. After the retries, `ModelChat.infra_error` names the step and the error. Every later call raises without
  being sent, so the pipeline stops, and the record carries `infra_error`.

### Drawing conversion (no repair)

The pipeline goes:

    EEschematic JSON -> eeschematic.to_schematic -> drawing.from_schematic -> engine7.ensure_ports
                     -> Session.from_drawing -> finalize

Nothing of our engine touches EEschematic's placement or wires.

- **Symbols.** EEschematic's pin model does not fit the house symbols, and no uniform scale maps one onto the other.
  - EEschematic: FET gate 5 grid left of the drain / source column, drain and source 10 grid apart; two-terminal parts
    and sources have pins 8 grid apart.
  - House: FET gate 4 grid left, drain and source 6 grid apart; two-terminal parts 6 grid.
  - So the devices are written with generated xschem symbols of EEschematic's own geometry and art
    (`n2s_dev_ee_<class>.sym`; `xschem.device_symbol`, `register_device_symbol`). A generated symbol is offered only
    to a device whose own symbol names it, so every other arm is unaffected.
  - Every pin stays exactly where EEschematic put it, and xschem judges EEschematic's own geometry.
  - VDD / GND / port glyphs become the house supply / ground / net-label markers at the same connection point.
- **Wire nets.** EEschematic's `netName` is the hub terminal of a wire (`D_M2`, `VDD`), not a net name.
  - Each wire gets the net its geometry reaches (`drawcheck.resolve_nets`: the pins and markers its wire group
    touches). A group touching several nets (an EEschematic short) or none gets no name.
  - xschem reads a wire's `lab=` as display only, so this changes no connectivity. It lets `ensure_ports` see which
    wires belong to another net.
- **Ports.** EEschematic draws a port only for a net driven by a V source; the round-7 decks are cells with ports and
  usually no source. `ensure_ports` adds every declared cell port, as `run7.py`'s ELK arm does:
  - a name-joined pin when the net already shows a name;
  - else a stub from one of its pins that crosses no other net.
  This annotates the interface; it never joins two pieces of a net.
- **Device attributes.** Model and parameters come from the deck by device name, as in the round-2 port.
  EEschematic's free-text `value` field is not parsed.
- **Version.** EEschematic delivers one drawing, so there is one staged version per pair (`v0`). It has no repair
  round and no selection.

### Hierarchical decks

The original reads one flat netlist of transistors and sources, so EEschematic gets the deck flattened
(`bench7.load_design(flatten=True)`) and draws every device of every instance on one sheet.

- **Gate.** The gate compares it with the deck: `verify` compares both sides flattened, and a flat drawing keeps no
  definition. A flat drawing of a hierarchical deck can therefore be deliverable. This was checked with an engine
  drawing of the flattened ag-1446 and ag-591: deliverable.
- **Names.** A card inside an instance is drawn as `<inst>.<card>`:
  - an X card keeps its name (`X1.XM10`, a PDK transistor);
  - any other card gets its element letter in front (`LX1.LP` for the inductor `LP` of `X1`). Without it, xschem would
    netlist `X1.LP` as a sub-circuit call. `verify` matches a name with the element letter added.
- **Hierarchy metrics.** No cell is kept (`hierarchy.cells_kept` = 0).
  - The version's `cells` lists every definition as `unused`. The gate's hierarchical writer still emits an
    engine-drawn cell schematic beside the top; EEschematic's top never instantiates it, it is not evaluated, and
    `finalize` copies it to `final/`.
  - DF-X's name-bound map covers only the top-level devices. The official drawing shows the instance as one block
    (`X1`), which has no counterpart in the flat drawing, and the flattened devices have none in the official one.
  - `df_best` (isomorphism-based) is unmatched (`DF_X` None) for such pairs, because the drawings are not isomorphic.
  - Report hierarchical pairs apart (the protocol's hierarchical-vs-flat split).
- **Not expressible.** Sub-circuits that stay opaque after flattening (behavioural or empty definitions), and kinds
  without an EEschematic device model (E/G/F/H controlled sources, switches, JFETs), cannot be expressed. The pair is
  the baseline's failure, without a model call (`unsupported`, `failure`).
  - R/C/L/D/I/BJT are drawn through the round-2 port's extension: the release models only MOSFETs, V sources,
    VDD / GND and ports. The record lists them under `ee.extended_devices`.

### K cards

- EEschematic's input netlist carries no K card. It has no coupling model, and its netlist parser would read
  `K1 L1 L2 0.9` as a component on the nets L1, L2 and 0.9.
- The gate's writer completes every K card of the drawn top as a connectivity-neutral annotation, as for every arm
  (`couplings_added`).
- K cards inside flattened sub-circuits are completed the same way (`couplings_flattened`), since the flat drawing is
  their only scope. Example: ag-591's `X1.K1` couples `LX1.LP` and `LX1.LS`.

### Budget

- **Paper caps, fixed.** At most 10 placement VCoT rounds, and at most 20 wiring rounds run as 4 restarts of a 5-round
  loop (`MAX_PLACE_ITERS`, `MAX_WIRE_ITERS`, `WIRE_CHUNK`). The other ota1 settings are kept: port offset 15, segment
  threshold 4, history 3.
- **Call guard.** `--max-calls` (default 150, round 6b's value) stops the pipeline after that many answered calls. The
  drawing then goes on as it stands. Each record stores `config.max_calls` and `budget_hit`.
- **No wall-clock guard.** Round 6b had 3600 s per cell. A time cut would make a replayed run differ from the live one.

### Records

`<out-root>/<split>/eeschematic.jsonl`, one line per pair, and `record.json` in the job directory.

- **The keys analyze7 reads:** `pair`, `arm`, `split`, `harness`, `code_version`, `deliverable`, `xs_named_ok`,
  `xs_iso`, `stable`, `xs_named_diffs`, `gate_error`, `df_named`, `df_best`, `compact`, `calls`, `calls_cached`,
  `out_tokens`, `in_tokens`, `model_latency_s`, `time`, `cost_usd_notional`, `infra_error`, `steps`.
- **Further fields:**
  - `failure`: why a pair is not deliverable;
  - `ee`: the pipeline's own figures (VCoT rounds, its own check verdicts, JSON fallbacks, undrawn devices, wire
    conflicts);
  - `hierarchy`, `unsupported`, `ports_added`, `couplings_flattened`, `renamed`, `config`, `pipeline_s`.
- The record carries no `mechanics_sha`: EEschematic is not shown our symbol table or house rules, so analyze7's
  drafting-mechanics check does not apply to it.

### Offline verification (no model call)

`tests/round7/test_eeschematic7.py`: 9 tests, about 5 s. `tests/round7` (513 passed and 1 expected failure,
including these 9) and `tests/test_eeschematic_offline.py` (11) pass.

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
   - a second run makes 0 new calls (14 of 14 replayed) and gives the same DF-X.
4. **Infrastructure error and resume.** A scripted timeout on ag-217's `verify` call:
   - the call is tried 4 times (no sleep in the test), the pipeline stops, and the record carries `infra_error`;
   - `--resume` re-runs only ag-217: 4 calls replayed from the cache, 3 live, deliverable.
5. **Guards and conversion details.**
   - ar-10 (a VCCS) fails without a model call;
   - `--max-calls 3` stops at 3 calls with `budget_hit`;
   - flattened names and scoped K cards behave as described;
   - generated symbols are offered only to devices that name them.
6. **Hierarchical deck.** ag-591 (a transformer sub-circuit `X1` with a K card) runs through the gate without an
   error: `X1` is flattened, `X1.LP` / `X1.LS` are drawn as `LX1.LP` / `LX1.LS`, `X1.K1` is completed, the gate's
   cell `xfmr` is marked unused, and DF-X's name map covers the 16 top-level devices.

Scripted smoke on further dev decks (scratch output, deleted):

- ag-591 (hierarchical, K card in `X1`) and ag-1446 (hierarchical, 27 flat devices) stage without a gate error.
  ag-591 completes `X1.K1` and renames `X1.LP` / `X1.LS`.
- ar-10 and i2n-687 stop as not expressible.
- amsnet-162 (with a V source and its source column) is deliverable.
- Session, pipeline (with its own renders) and gate take 1-4 s per pair; the model calls dominate the cost.

### Coverage on dev (decks read, dev only)

| subset | pairs | expressible | not expressible |
|---|---|---|---|
| dev_probe30 | 30 | 28 | ar-3941 (VCVS), ar-510 (op-amp macro-model: VCVS) |
| dev_confirm90 | 90 | 74 | 16 (below) |

The 16 dev_confirm90 pairs that are not expressible:

- 9 hierarchical pairs whose sub-circuit is a macro-model:
  - VCVS: ag-748, ag-787, ar-510;
  - behavioural or empty definitions: ag-923, ar-1876, ar-2010, ar-4508, ar-5191, i2n-687.
- 4 with switches: ag-1157, i2n-1880, i2n-2032, i2n-810.
- 2 small-signal models with controlled sources: ar-10, ar-3941.
- 1 with JFETs: i2n-647.

12 of the 21 hierarchical dev_confirm90 pairs are expressible after flattening.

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
- Pairs that are not expressible cost no call.
- The dev decks are larger than round 6b's: median 22 netlist lines; 19 of the 28 expressible probe pairs (46 of
  74 in dev_confirm90) are in the top bin.
- Test: manifest metadata only (top-cell kinds, `n_dev_flat`). A hierarchical pair counts as expressible with the dev
  rate 0.571. No test deck or reference is read.

| set | pairs | expressible | calls | model hours | wall hours at 2 jobs | output tokens | notional USD |
|---|---|---|---|---|---|---|---|
| dev_probe30 | 30 | 28 | ~1,330 | ~10.2 | ~5.1 | ~2.8 M | ~240 |
| dev_confirm90 | 90 | 74 | ~3,440 | ~26.3 | ~13.3 | ~7.3 M | ~630 |
| test_ablation (150, test_llm stratified) | 150 | ~119 | ~5,540 | ~42 | ~21 | ~11.8 M | ~1,010 |

**Reading.**

- **Per pair.** About 47 calls and about 22 min of model time on the dev decks; at most 150 calls (about 69 min) for a
  pair that keeps asking for corrections.
  - LLM-direct: 1.4 calls and about 212 s per pair.
  - Our draft arms: 3-4 calls (protocol, "Samples and scale").
  - The baseline's cost is its design: up to 4 calls per placement round and 2 per wire it corrects.
- **Upper bound.** Every expressible pair at the 150-call cap would be about 4,200 calls / 32 model hours for the
  probe and 11,100 calls / 85 model hours for dev_confirm90.
- **Usage limits.** At 2 jobs the arm makes about 260 calls per hour. Round 6b hit the subscription's 5-hour limit
  while running EEschematic next to the other arms; such calls are infrastructure failures. The pair is re-run on
  `--resume`, and the answered calls replay from the cache.

### Live commands (from the repository root at the committed tree)

    # 2-pair smoke (two small dev_probe30 pairs; scratch out-root, shared replay cache)
    python3 scripts/r7/run_eesch.py --split dev --ids ar-2052,ag-972 --jobs 2 --out-root /tmp/ee_smoke
    # dev_probe30 (records: runs/r7/dev/eeschematic.jsonl; re-run the same line until no infra_error remains)
    setsid nohup python3 scripts/r7/run_eesch.py --split dev --subset dev_probe30 --jobs 2 --resume \
        > runs/r7/dev/eeschematic.log 2>&1 < /dev/null &
    python3 scripts/r7/analyze7.py --split dev --arms llm_direct,eeschematic --out results/r7/dev_eesch.md

The live runs have not been made yet. No model call was made for this work.
