# ANCHOR — Integrated Round-3 Plan (lead architect)

Date: 2026-10-14. Inputs: the eight final issue designs `refine-logs/round3/I1_design.md` … `I8_design.md` (all read in
full) and their finalized summaries. Deadlines: DAC 2027 abstract **2026-11-11 (Wed)**, full paper **2026-11-18 (Wed)**.
Repository HEAD 6ca9248 (= server `dev/`). Nothing tracked was modified to write this plan.

Positioning (decided): ANCHOR is a netlist-to-schematic **framework**. Its output keeps the whole circuit (models,
parameters, multiplicity, controlled-source and coupling relations, circuit cards, fixed port bindings) and can be
continued in EDA flows. It is not a topology visualizer.

Contents: §0 summary · §1 contribution and storyline · §2 data model and verification contract · §3 work packages ·
§4 experiment matrix and pre-registration · §5 timeline, budgets, MVP, cut list · §6 decisions and risks · Appendix
source map.

---------------------------------------------------------------------------------------------------------------------

## 0. Executive summary

1. **What the eight analyses established** (all measured on the server, no live LLM/VLM calls):
   - The round-2 "exact" check is anonymous kind+role isomorphism. It accepts 1,463/1,463 attribute mutants per method
     on ALIGN (I1), every class-preserving name fault (lemma; 748/751 port swaps, I2), and 69/807 of ANCHOR's own
     drawings that imply a bulk rail drawn nowhere (I2). The parser silently drops B/S/W/K and 11 element letters, and
     invents phantom devices from titles and `.control` blocks (I7).
   - The closest prior generator (Weave), fed true ALIGN netlists, draws **234/567 transistors with the wrong polarity**
     (16/32 of the circuits its own verifier calls MATCH are affected), drops MOS sizing on every transistor and names
     0/182 port nets; its verifier detects 0/97 value, 0/79 model and 0/66 kind edits (I5, I1).
   - Readability gains come mostly from **routing**: in a decomposed log-gap, crossing-aware negotiated routing is
     43%/79% (AnalogGenie, vs ELK/Weave) and 51%/65% (ALIGN); analog placement conventions are 11–12% on AnalogGenie
     (not significant vs a reduced-convention CP-SAT) but 31–64% on ALIGN (I5).
   - The LLM label decision is one of the two rules written in its own prompt: Sonnet's set equals the "bias, clock"
     rule on 66/90 held-out circuits; inside the structural convention space ANCHOR's set equals a zero-LLM structural
     rule on 80/90 (d = +0.01 crossings). ANCHOR's remaining 0.37 [0.05, 0.68] crossing advantage is bought with ~2
     extra label symbols per circuit, on signal/feedback nets in 34/90 drawings (I3). Its exchange rate λ\* =
     0.25 [0.14, 0.36] crossings per label symbol has CIs that all contain the published weight 0.3 (I4).
   - Round-2 ALIGN/LTspice runs were not description-free (the circuit title reached the LLM; it echoed title words in
     30/33 and 48/54 plans), and the anonymized arms silenced the LLM through the name gate (87/90 cells proposed
     labels, 0 kept) (I8).
2. **Sharpened contribution** (§1): (C1) a design-preserving framework whose every readability rewrite is checked on the
   emitted, editable file under one name-bound, attribute-exact, visible-only contract, with an independent netlister
   (xschem) and an external LVS oracle (netgen); (C2) the first generator-level fidelity measurement of prior
   generators; (C3) the first controlled, budget-matched factorial attribution of netlist-to-schematic readability;
   (C4) a locked, beacon-sampled new-source test set (NSX-v1) with designer-drawing agreement metrics that have exact
   chance level 0. The LLM becomes an analysis result, not a method contribution, unless the pre-registered label
   decision returns outcome S. "LLM Semantic Intent" leaves the title.
3. **One IR and one contract** (§2) reconcile I1/I2/I6/I7/I8: identity by instance path, typed relations as pseudo-nets,
   opaque-but-exact elements, cards, hierarchy, `Interface` with fixed port bindings; levels `exact_topo` → `exact_bound`
   (sound) → `interface_complete` → `exact_attr` → `verified` → `visible_full` → `verified_sch` (independent).
4. **16 work packages** (§3) with exclusive file ownership; a 1.5-day skeleton (WP0) freezes shared dataclasses and API
   stubs on 10-16 so the other packages run in parallel. Critical path: WP0 → numbers/Canon → strict front end →
   loaders → method freeze **10-28**. Needs 8–10 concurrent implementation agents plus one integrator.
5. **Experiments** (§4): verification/fidelity (V1–V7), readability attribution (R1–R3), LLM labels (L1–L4),
   generalization on NSX-v1 with a no-description condition (G1–G4), structure (S1–S3), readers (H1–H3), runtime (T1);
   NSX pre-registration text in §4.6.
6. **Schedule** (§5): freezes 10-27 (renderer), 10-28 (method), 10-30 (evaluation + C\* fixed + unseal), 11-02 (I/O);
   label decision 11-03; abstract fixed 11-08 without depending on NSX or the human study. Compute ≈ 300
   worker-hours; API ≈ $60 LLM (cap $75) and ≈ $300 VLM (cap $350).
7. **Blocking user decisions by 10-16** (§6.1): toolchain install bundle, data mirroring, ethics filing and the
   human-study go/no-go, freeze dates and custodian, pre-registration venue, method changes (rule L1, `g_free`,
   canonical order, schema), people and API budgets.

---------------------------------------------------------------------------------------------------------------------

## 1. Research contribution and paper storyline after the fixes

### 1.1 Facts that force the reframe

| Fact (source) | Consequence for the paper |
|---|---|
| Round-2 check accepts 100% attribute mutants, all class-preserving name swaps, and the user's vinp/vinn swap (I1 §1.3, I2 E0/E1) | Every round-2 "exact" becomes **"topology-exact"**; "verified" is re-defined by the round-3 contract (§2.5) |
| 69/807 ANCHOR drawings imply an undrawn bulk rail; Weave has none (I2 E2) | "ANCHOR soundness 100%" is retracted; the generator is fixed and E2-after is reported |
| Parser drops B/S/K and 11 letters, invents phantom devices, loses 449 LTspice values, 9 K lines, 4 CCCS controls (I7 §1.2, I1 F9) | Round-2 LTspice and "electrically identical" statements are withdrawn; input accounting becomes part of `verified` |
| Weave: 234/567 wrong polarity, 16/32 MATCH circuits silently wrong, MOS sizing dropped, 0/182 ports; its verifier is name-aware for instances (100/102) and flags (65/65) but compares no attributes (I5 §2.4 C/F) | The delta to Weave is **fidelity of attributes and interface**, not "verification" (Weave has a name-aware partition check) |
| ELK's router is contact-clean on its own layering but makes different-net contacts in 26/29 (AG) and 13/13 (ALIGN) failing drawings when made to honour ANCHOR's placement (I5 §2.4 B) | "Routing a given analog placement under schematic contact semantics" is a measured difficulty, stated only for engines measured |
| Factorial: routing 43–79% of the gap; placement conventions dataset-dependent; orientation 3.5–5.5% (AG), negative on ALIGN; best-of-4 crossing gain 1.14 → 1.07 n.s. when crossings leave the score (I5) | Drop "analog semantics drive the gains" and "84%/91% fewer crossings"; report a controlled attribution |
| LLM label set = a prompt rule (R3 66/90; GPT/DeepSeek = R_prompt 34/45); inside the convention = structural rule 80/90; advantage bought outside it (I3 §5) | Drop "16% more crossings than a name-based policy"; LLM leaves the contribution unless outcome S |
| λ\* CIs contain 0.3 on every set; VLM read-back n.s.; judge "ties" half position-biased (I4 §2.1) | No readability/comprehension claim without a passed human study; the abstract carries none |
| Title leak 30/33 ALIGN, 48/54 LTspice; anonymized arms disabled the LLM (I8 §2.3 A/B) | Round-2 ALIGN/LTspice were "caption-free, title-present"; no-description claims need C-raw/C-anon re-runs |
| Recognizer conflicts silently drop hard symmetry in 15% of AG-dev (34% predicted on AG L tier); 360/408 conflicts are VIN1-type supply inputs (I6) | Conflict-free recognition and feasible-by-construction symmetry; claims about symmetry/hierarchy only as measured |
| `ref_agree` chance 0.36–0.44 per method; label F1 leaks through names (0.340 for "label every named net") (I8 §2.3 C/D) | Designer agreement via Kendall τ-b (exact chance 0), label-style F1 only on C-anon |

### 1.2 Thesis and contributions

**Thesis.** A schematic generator for analog design must hand the designer the *same circuit* as an editable EDA
artifact. Every readability rewrite — a net drawn as labels, a rail drawn as local glyphs, an implied MOS bulk, a port
terminal, a block folded into a container — changes how connectivity is *shown* and is exactly where name-agnostic
checks and prior generators fail. ANCHOR certifies each rewrite on the emitted file, and then measures, with controlled
experiments, where readability actually comes from.

| # | Contribution | Genuinely new vs prior work | Evidence (experiment) |
|---|---|---|---|
| **C1** | **Design-preserving framework with an LVS-grade, visible-only read-back contract.** One IR keeps identity, models, sizes, multiplicity, controlled-source/coupling relations, cards and port bindings; a strict front end accounts for every input line and token; the emitted draw.io/xschem/SPICE artifacts are re-read and checked by a name-bound, attribute-exact contract that uses only visible content (hidden data is cross-checked, never trusted), with one rail/glyph table shared by generator, verifier and EDA writers; the check runs inside generation (selection gate, pitch ladder) and after edits (`n2s reverify`). | **Weave** checks an instance-keyed pin partition with names only on flagged nets; it compares no values, models or kinds and names no ports. **Hsu & Lin 2022** export EDIF with no check described (patent). **Schemato** reports compile rate/GED; **EEschematic** has no check. **LVS tools** (netgen, Calibre) compare netlists, not readability-rewritten drawings. The novelty is the *integration and the visible-only discipline on an editable drawing*, not name-bound comparison itself (standard LVS practice, stated). | V1 input accounting; V2 re-verification of 3,693 published drawings; V3 mutation/edit suite with netgen agreement; V5 xschem re-netlisting and ngspice simulation agreement |
| **C2** | **Generator-level fidelity measurement.** First measurement that netlist-to-schematic generators silently change the design while their own checks pass, and a diagnosed routing difficulty (ELK contacts on a given analog placement). | No prior work measures silent corruption at generator level. | V4 (silent-corruption rate = own check MATCH ∧ netgen fail), R1 contact audit |
| **C3** | **Controlled, budget-matched attribution of readability** under the certificate: placement × orientation × router (incl. an external router) × representation × labels × search, with Shapley shares and held-out selection. | Prior systems (incl. round 2) compare whole systems only. | R1–R3 (confirmatory primary family on NSX-v1) |
| **C4** | **Honest evaluation protocol.** Locked new-source set from human-drawn open-PDK xschem cells (beacon-sampled, manifest sealed before the method freeze), no-title/no-description conditions, designer-drawing agreement with exact chance 0 and human–human ceilings, strong zero-LLM label controls in a structural space. | Round-2 and prior evaluations use i.i.d. splits of one captioned source and self-referential convention scores. | G1–G4, L1–L4 |
| (engine) | Conflict-free building-block recognition with recorded alternatives; hard symmetry feasible by construction (lemma; witness OPTIMAL 47/47); explicit topological roles; verifiable functional hierarchy (one owner per device, overlay, boundary-port containers, two-level check). | Recognition/partitioning exist (Hsu & Lin, ALIGN/GANA, Eick et al.); only the *schematic-specific* parts are claimed, as engineering that removes silent relaxation. | S1–S3, R2 |

**The LLM.** By default the paper reports it as an analysis ("what an LLM contributes when drawing schematics": it
executes the convention written in its prompt; backbones choose different prompt rules; inside the convention a
zero-LLM structural rule chooses the same nets). The default configuration keeps the frozen LLM unless outcome N; the
zero-LLM control C\* appears next to ANCHOR in every headline table. Only outcome S (I3 §7.4) restores a narrowed
"LLM-assisted net labelling" claim.

### 1.3 Claims dropped, relabelled, or forbidden

**Withdrawn (round-2 text):** "every ANCHOR drawing is exact" (→ topology-exact); "verified to be electrically
identical" (README:7); "84%/91% fewer crossings than Weave/ELK" as the headline; "convention-aware placement drives the
gains"; "16% more crossings removed than a name-based label policy at equal budget"; "VLM judges rate the trade as
neutral"; "below ~8 label symbols the engine without the LLM wins" and the w ≥ 1.5 reversal (pool artifacts); "0.3
lies between the break-evens"; "the LLM recovers roles from structure and the description"; "removing the description
costs 0.7 crossings (p = 0.03)"; "backbones stay within 0.4 (backbone-independent)"; "ANCHOR soundness stays 100%";
"partition round trips miss label swaps" (about Weave); "native EDA output is new"; "LLM Semantic Intent" in the
title; the round-2 symmetry ablation as "symmetry on vs off" (15% fallback circuits inside the "on" arm); "ALIGN up to
500 devices".

**New mandatory statements:** round-2 numbers are topology-exact; round-2 LTspice IRs lacked 449 values, 9 K lines,
4 CCCS controls, 7 `.param`, 4 `.function`; round-2 Weave inputs used placeholders and a fabricated `V1` control for 4
CCCS devices, and merged distinct grounds (2 of its 3 non-exact ALIGN results); round-2 ALIGN/LTspice prompts carried
the circuit title; the anonymized arms disabled the LLM channel; AnalogGenie carries no attributes (attribute claims
rest on ALIGN 33 and LTspice core 46, plus NSX).

**Forbidden in any branch:** comprehension or readability benefit without a passed, gated human study (and then only
for the tested tasks, population and static medium); "certified"/"agrees with Netgen" before the 11-01 go; "independently
verified" for the draw.io path; novelty of read-back verification, LVS-style comparison, block-aware placement,
EDA-native export, A\*/PathFinder/CP-SAT; runtime parity with Weave/ELK; any result above 45 devices without
hierarchical routing; generalization to industrial PDKs or proprietary netlists; equivalence from non-significant
results; convention-score numbers as readability evidence (the score stays in `agent.score` with weight 10, stated).

### 1.4 Storyline, floats and title branches

**Section plan (6 pages + refs).**
1. *Introduction* — schematics as EDA artifacts; silent corruption measured (Fig. 1 teaser: Weave's wrong-polarity
   transistor and unnamed ports vs ANCHOR's deliverable with values, legend and verdict); contributions C1–C4.
2. *Related work* — the delta table (I5 §5.2) with a source per cell (Weave verify.js/core.js read; Hsu & Lin via
   USPTO 12,475,291; Schemato; EEschematic; ELK; Virtuoso Spice In and SpiceVision documentation-only; asg).
3. *Framework* — IR and ledger; the contract and its levels (Fig. 2: pipeline + contract diagram); roles, conflict-free
   structures and hierarchy; placement (lemma); realization and routing under contact semantics; readability rewrites;
   in-loop gate and ladder; outputs (draw.io, xschem, SPICE) and `reverify`.
4. *Setup* — benchmarks with an exposure table; conditions (C-raw, C-anon, C-desc, C-title); baselines with budget
   matching and fair inputs; metrics (certificate outcomes, geometry, designer agreement); statistics; pre-registration.
5. *Results* — (a) fidelity: Table I (V2–V5, per method: topology-exact, sound, complete native/annotated,
   attribute-exact, visibly verified, independently verified, silent corruption, mutation false accepts/alarms);
   (b) attribution: Fig. 3 waterfall + factorial GMRs (R1) for AG, ALIGN and NSX; (c) LLM labels: Table III (Family P
   and N, C\*, X/Lw/V_s, decision outcome, backbones, label-weight sweep); (d) NSX-v1: Table IV (ingest coverage,
   verified, X+Lw vs C\*/Weave/ELK, τ-b vs ceiling, label-style F1 on C-anon); (e) runtime per tier; (f) human pilot or
   study (pre-written branch).
6. *Limitations and conclusion.*

**Title branches** (decided 11-03 with the I3 outcome and the 11-01 certificate go/no-go):

| Condition | Title |
|---|---|
| default (outcomes N/T/T′/I; xschem path lands) | "ANCHOR: Design-Preserving Analog Schematic Generation from SPICE Netlists with Name-Bound Read-Back Checking" |
| + netgen go on 11-01 | may add "LVS-Grade" / "certified (agrees with Netgen on N mutants, κ = …)" in the abstract |
| `exact_full` and V3 land | the word "Verified" may stay (I1 decision 9) |
| outcome S | "… with LLM-Assisted Net Labelling" (narrowed, measured difference only) |
| xschem path cut (floor) | drop "EDA flows"; "editable, visibly faithful drawing with explicit input accounting" |

**Abstract skeleton** (two prepared variants, I8 G6; numbers in brackets filled on 11-08):

> Schematic generators for analog netlists are judged by how their drawings look, yet a drawing is useful in a design
> flow only if it is the same circuit. Given real PDK netlists, the closest prior generator draws [41%] of transistors
> with the wrong polarity, drops their sizing and names no ports, while its own check reports a match. ANCHOR converts
> SPICE netlists into editable schematics (draw.io, xschem) that keep device identity, models, sizes, multiplicity,
> controlled-source and coupling relations, circuit cards and fixed port bindings. Every readability rewrite — net
> labels, local rail symbols, implied bulks, port terminals, block containers — is checked on the emitted file against
> the complete parsed input by a name-bound, attribute-exact contract that reads only visible content; xschem's own
> netlister re-netlists the native output [and the check agrees with Netgen on N mutants]. Within this guarantee a
> budget-matched factorial attribution shows that crossing-aware routing under schematic contact semantics is the
> largest source of readability ([43–79]% of the gap to layered layout), while analog placement conventions matter on
> real designs ([31–64]%) but not on synthetic topologies. An LLM choosing which nets to draw as labels lowers
> crossings only by labelling [~2] more nets per circuit, mostly outside the bias/clock convention; inside it a
> zero-LLM structural rule chooses the same nets. [Variant A: On 56 locked, human-drawn open-PDK cells sampled after
> the method freeze, ANCHOR ingests a%, independently verifies x%, and …] [Variant B: A locked open-PDK test set is
> reported descriptively.]

---------------------------------------------------------------------------------------------------------------------

## 2. Core data model and verification contract

### 2.1 Principles (binding for every package)

1. **One IR** (`netlist.py`) shared by I1/I2/I6/I7/I8. Identity is the instance **path**; spellings per format go
   through one `emit_name` + `NameMap`; round-2 spellings live in `legacy_names` for intent replay.
2. **Nothing is dropped silently.** Every physical line, statement, character and token has exactly one owner/role in
   the ledger; unsupported input is rejected with `file:line`; opaque elements are kept exactly.
3. **Authority rule.** Stored attributes (D) are the record; visible text (S) is rendered from D. Verification requires
   S = render(D); any mismatch is an error with explicit repair (`relabel`, `adopt-visible`).
4. **Visible-only anchoring.** The verdict is computed from what the file shows (typed cells, glyph conventions in one
   registry, visible names). Hidden attributes are cross-checked, never anchors.
5. **One railspec** (`railspec.py`) is the single source for the verifier's resolver, the generator's rail text and
   the draw.io/xschem/LTspice writers.
6. **Roles are explicit.** A `RoleMap` (declared / name_free / gold) is passed as an argument everywhere; no ambient
   context variable.
7. **Engine profiles.** `EngineConfig(profile='r2')` reproduces round 2 bit-for-bit (regression); `profile='r3'`
   switches on the round-3 method changes. Every behavioural change is a config field, so packages merge without
   breaking each other.

### 2.2 The IR (dataclasses; skeleton by WP0, behaviour by owners)

```python
# ---- values (n2s/semantics.py, n2s/spice/numbers.py; WP-B) -------------------------------------------------
@dataclass(frozen=True)
class Canon:                       # canonical value; never a float
    kind: str                      # 'num' | 'expr' | 'src' | 'id' | 'text'
    text: str                      # raw text as written (expression kept)
    value: Decimal | None          # evaluated value (per-dialect scale table; Spectre M = mega)
    scope: str | None              # evaluation scope path ('<top>', 'X1/')

# ---- ledger (n2s/spice/ledger.py; WP-A) ---------------------------------------------------------------------
@dataclass
class Token:     text: str; line: int; col: int; end: int; role: str        # role ∈ ROLES, never None
@dataclass
class Statement: id: str; file: str; lines: tuple; raw: str; dialect: str
                 cls: str          # element|model|param|subckt|ends|include|lib|global|option|temp|func|analysis|
                                   # output|measure|ic|control|title|comment|blank|after_end|pragma|unknown
                 disposition: str  # device|blackbox|generic|applied|kept_verbatim|external_ref|comment|title|rejected
                 tokens: list[Token]; ref: str | None; reason: str | None
class Ledger:    statements; line_owner; title_policy; dialect; complete: bool    # complete ⇔ no rejected, exact coverage

# ---- references ------------------------------------------------------------------------------------------
DevRef = tuple[str, ...]           # device path
NetRef = str                       # canonical net name ('/'-joined for flattened local nets)

# ---- devices (n2s/netlist.py) ------------------------------------------------------------------------------
@dataclass
class Device:
    path: tuple[str, ...]          # identity; .name = '/'.join(path)
    kind: str                      # nmos pmos npn pnp diode res cap ind vsrc isrc vcvs vccs cccs ccvs
                                   # coupling (K) | subckt | blackbox | generic (B S W J Z T, E/G VALUE)
    letter: str; spiceprefix: str  # exact re-emission (e.g. X-called PDK MOS)
    pins: dict[str, NetRef]        # role → net (MOS d g s b; BJT c b e [s]; two-terminals p n; E/G p n cp cn)
    pin_names: tuple | None        # subckt / blackbox port names, in order
    model: Canon | None            # identifier, never parsed as a number (2N3904)
    params_raw: dict[str, str]     # verbatim; authoritative for emission
    params: dict[str, Canon]       # evaluated canonical values (expression kept in Canon.text)
    param_scope: dict[str, str]    # provenance '<expr>@<inst_path>' for flattened scopes
    pin_params: dict[str, frozenset]   # ad/pd/nrd on d; as/ps/nrs on s (multiset on a shared net)
    mult: Decimal                  # effective multiplicity: m × X-level m along the path (nf ≠ m, mult ≠ m)
    refs: dict                     # typed relations: {'ctrl': DevRef}            F/H/W
                                   #                  {'l': [DevRef,...], 'k': Canon}   K
                                   #                  {'v_nodes': [NetRef], 'i_branches': [DevRef]}  B, E/G VALUE
    expr: str | None               # B / VALUE expression (opaque; references extracted)
    oriented: bool                 # derived: K member, ic=, branch-current reference → p/n order is semantic
    kind_source: str               # model_card | keyword | registry | part_table | heuristic | drawing
    dialect: str; src: str         # statement dialect; ledger statement id
    blackbox: bool; generic: bool  # opaque-but-exact elements

# ---- interface and rails (I2 + I6 body role) ---------------------------------------------------------------
@dataclass(frozen=True)
class PortDecl: name: str; index: int; direction: str | None   # in | out | inout | None
                role: str          # signal | supply | ground | negsupply | bias | clock
                source: str        # declared | cli | inferred
@dataclass(frozen=True)
class RailDecl: net: str; kind: str        # ground | supply | negsupply | body
                source: str                # node0 | global | declared | i2_spec | name_list | R0 | R1 | R3
                domain: str | None         # supply domain name (inferred supplies keep their own name)
@dataclass
class Interface: ports: list[PortDecl]; rails: dict[str, RailDecl]; ground: str = "0"
                 aliases: dict[str, str]           # parser-applied (dialect ground aliases, .connect)
                 ground_alias: str | None; supply_alias: str | None   # declared global rails shown by 'alias' cells
                 dialect: str; source: str         # declared | inferred | mixed

# ---- cards, hierarchy, circuit -----------------------------------------------------------------------------
@dataclass
class ModelCard: name: str; type: str; level: str | None; params_raw: dict; params: dict[str, Canon]
@dataclass
class SubcktDef: name: str; ports: tuple; defaults: dict[str, Canon]; local_params: dict[str, Canon]
                 body: list[Device]; drawn: bool    # undrawn definitions are compared as C1 cards
@dataclass
class HInst:     path: tuple; cell: str; portmap: dict; params_inst: dict; env_resolved: dict; m: Decimal; children

@dataclass
class Circuit:
    name: str                      # OPAQUE id (al007, lt012, ag0851, nsx017, top); guarded at prompt time
    title: str | None              # human title; never enters a prompt
    devices: list[Device]
    interface: Interface           # always present; top_ports ≡ interface.ports
    net_origin: dict[str, str]     # user | hier | generated
    models: dict[str, ModelCard]   # C1
    params: dict[str, Canon]       # C1 .param, qualified names '<name>__<scope>' on scope collisions
    globals: set[str]              # {'0'} ∪ .global ∪ dialect globals ('!')
    options: dict; sim_context: dict          # applied: parhier; temp/tnom
    directives: list[Statement]    # C2 kept_verbatim, in order: analyses, outputs, .meas, .control, .lib/.include,
                                   # LTspice .function (opaque text)
    subckts: dict[str, SubcktDef]  # kept after flatten (black boxes, hierarchy)
    hierarchy: dict[tuple, HInst]  # instance tree with per-instance parameter binding
    ledger: Ledger; dialect: str
    name_map: "NameMap"            # emitted spellings per format (pragmas / sidecars)
    legacy_names: dict             # round-2 spellings for saved-intent replay
    requires: set[str]             # flags, e.g. {'func'} (LTspice .function), {'K'} until K drawing lands
    meta: dict                     # source, pdk, pdk_version, condition
```

**Opaque elements** (kept, never dropped, never evaluated): generic boxes (B S W J Z T, E/G `VALUE/TABLE/LAPLACE`; exact
pins, letter, model, parameters and expression with extracted references; re-emitted character-for-character; drawn as
labelled N-pin boxes); black boxes (empty/external subckts with port names); `external_ref` PDK libraries resolved via
the PDK registry; kept-verbatim testbench text (with parsed node/instance references); LTspice `.function` (C2 text;
circuits whose expressions call a user function carry `requires={'func'}` and leave the attribute-claim core).
**Rejected in the MVP** (with `file:line`): letters A N O U P Y, POLY, `.alter`, `.option scale`, `.if/.else`,
`.func` outside LTspice, Spectre beyond instance syntax, unknown directives/options, unresolved includes.

**Derived analysis objects** (not stored in the IR; keyed by circuit hash and `RoleMap.key`):
`RoleMap` / `NetRole` (I6 §4.2: supply | ground | body | bias | signal_in | control_in | signal_out | internal, with
rule, margin, alternatives, domain); `Structures` (accepted pairs with the one-partner invariant, composites incl.
multi_pair/latch/bank/extras, axis_groups, candidates with margins and reasons); `Hierarchy` (HNode one owner per
device, HRelation overlay for compensation/bias distribution/feedback, SignalFlow with back edges, boundary nets).
Inferred stages are exported as groups/annotations, never as new `.subckt` cells; genuine `.subckt` hierarchy maps to
hierarchical sheets/instances (I7) and is verified per I1 §4.6 / I8 C-hier.

### 2.3 Drawing and file model

**Schematic IR** (`schematic.py`): `Inst.attrs` (the device record), typed text cells, wires (with naming-only
`n2s_net`), labels/ports/rails, `Container`/`HPort` (I6), legend cell, directives cell, `meta` (annotations,
free_text, issues, name map).

**Typed cells** (shared by I1/I2/I6/I7; untyped text is never a name and never connects):

| `n2s_role` | Visible content | Anchor? | Connects? |
|---|---|---|---|
| `device` | line 1 = instance name; lines 2+ = parameter tokens ("distinguish + legend") | line 1 | via pins |
| `port` | net name + direction glyph | yes | its pin |
| `netlabel` | net name (`html=0`) | yes | its anchor pin |
| `gnd` / `vdd` / `vneg` / `body` | net name; text-less only under railspec rules | yes | yes |
| `alias` | `ground = G` / `supply = S` | declares, checked vs `Interface` | no |
| `legend` | `<model> (<kind>): k=v …` per (kind, model) group | no (I1 V-check) | no |
| `directives` | SPICE statements (cards C1/C2), re-parsed by the front end | no | no |
| `container` / `hport` | role word / boundary net name (I6) | hport name bound | hport = junction |
| `header` | provenance (on the root cell, invisible) | no | no |
| `annot` / untyped | free text | **no** (warning `FreeTextNearWire`) | **no** |

**Stored attribute layer** (draw.io `<object>` per electrical cell; survives draw.io re-save and Edit Data):
`n2s_name`, `n2s_emit`, `n2s_kind`, `n2s_letter`, `n2s_model`; `n2s_p_<k>` raw expression (authoritative);
`n2s_v_<k>` evaluated value (**checked cache**: recomputed on read; mismatch = `StaleValue`); `n2s_x_<k>` scope
provenance; `n2s_ref_ctrl`, `n2s_ref_1..k`, `n2s_expr`; `n2s_bulk` (always written, cross-checked only); `n2s_src`;
`placeholders="1"`. Wires: `n2s_net` for **naming and identity recovery only** (never connectivity, never an anchor;
`NetNameConflict`/`NetNameSplit` lint errors; disagreement with a visible name = `HiddenVisibleMismatch`).

**Railspec** (one table; verifier resolver = inverse of the writer function `rail_text(net, iface)`):

| Net | draw.io | xschem | LTspice `.asc` |
|---|---|---|---|
| node `0` (and parser-resolved dialect aliases) | text-less `gnd` glyph | `gnd.sym` | `FLAG 0` |
| declared global ground G ≠ 0 (AnalogGenie VSS under decision D1(b)) | text-less `gnd` + visible `alias` cell `ground = G`, else named glyph | ground symbol with name G | `FLAG G` |
| other ground-class net | `gnd` glyph **with** name | `lab_pin`/`gnd.sym` named | `FLAG name` |
| negative supply | `vneg` glyph with name (never the ground glyph) | `lab_pin` named | `FLAG name` |
| declared global supply S | text-less `vdd` only with visible `alias` cell, else named | `vdd.sym lab=S` | `FLAG S` |
| other supply / inferred supply domain (VIN1) | `vdd` glyph with name | `vdd.sym` named | `FLAG name` |
| **body net** (bulk-only, I6 R0) | `body` glyph with visible name; its MOS are 4-terminal; not a supply domain | `lab_pin` named | `FLAG name` |

A 3-terminal MOS symbol is legal only where the shared `binding.implied_bulk(kind, drawn_rails)` resolves it to a
named, drawn rail (`three_terminal_ok` in the generator, `ImpliedBulkUnresolved` in the verifier; LTspice `*_lt3`
shapes keep their registered bulk = source semantics).

**EDA bundle** (xschem): `<cell>.sch`, generated `.sym` where stock geometry/format does not fit (incl.
`n2s_ind_dot.sym` for oriented windings), `<cell>.n2s.json` sidecar (name map, source sha256), `xschemrc`;
`code_shown` blocks carry cards, K lines and testbench text. SPICE: `write_spice(c)` with `*n2s:map` pragmas, property
`parse(write_spice(c)) ≅ c` (attribute-exact, identical names).

### 2.4 The verification contract

**Parts** (a file F is checked against the complete parsed input N; reading F gives stored data D, visible text S,
geometry → extracted circuit X):

| Part | Holds iff | Module (owner) |
|---|---|---|
| **I** input | `ledger.complete` (no rejected statement; exact line/char/token coverage) | `spice/ledger.py` (WP-A) |
| **T** topology | X ≅ N: same kinds and terminal incidences under a bijection of devices and of nets; MOS d/s and non-oriented R/C/L ends interchangeable; bulk strict | `graph.py` (WP-B) |
| **B** binding (sound) | the device bijection is by visible instance name; every visible net/port/rail name denotes the same-named net; glyph conventions per railspec; implied bulks resolved; typed cells only; hidden data cross-checked | `binding.py` (WP-C) on `graph.py` |
| **P** interface | every declared (else inferred) port and every rail domain is visible by name and bound to its net; direction matches when both declare | `binding.py` (WP-C) |
| **A** attributes | per bound pair: same canonical model identifier and parameter set (exact decimals per dialect; evaluated expressions at rel. 1e-12, expression text kept as `expr_preserved`); pin-attached multiset; defaults removed | `semantics.py` + `graph.py` (WP-B) |
| **R** relations | same typed references (F/H/W ctrl → V source; K members + k; B/VALUE nets and branch currents) as **pseudo-net nodes** (`ctrl:`, `kref:`, role `isense`) so the graph stays bipartite; allowed kinds per `REF_KINDS` | WP-B |
| **C** cards | C1 parsed and compared by value (`.param` qualified, `.model`, undrawn `.subckt` recursively, `.global`, semantic `.option`/`.temp`, `.ic`/`.nodeset`); C2 normalized text multiset (analyses, outputs, `.meas`, `.control`, `.lib`/`.include` + content sha256, `.function`) | WP-B (+ directives box, WP-D) |
| **S≡D** | visible text parses to exactly render(D); value cache equals re-evaluation | `display.py` (WP-B) + reader (WP-D) |
| **V** visibility (geometric) | every attribute line passes G1 not hidden (style, layer, ancestors) · G2 legible (≥ 6 px, contrast ≥ 3:1) · G3 text box (calibrated vs draw.io SVG export) · G4 owned (≤ 40 px, margin ≥ 4 px) · G5 collision-free · G6 on page | `display.py` (WP-B) |
| **L** lint | no `UnrecognizedElectricalCell`, `UnattachedPin`, `DanglingWireEnd`, `LabelConflict`, `NetNameConflict/Split`, `DuplicateInstance`, `KindSymbolMismatch`, `ParamUnparseable`, extra electrical pages | `extract.py`/`reverify.py` |
| **Q** quotient (containers) | block-level quotient of the drawing (containers + hports) ≅ netlist contracted by the hierarchy, fixed hport bindings, no unported crossing/transit, membership = ownership | `containers.py` (WP-H) |

**Equivalence policy (stated in the paper; it is attributed structural equivalence, not LVS):** no series/parallel
reduction (`m=2` ≠ two devices; `nf` ≠ `m`; `mult` and `m` separate, product compared); literals compared as exact
decimals after per-dialect scale normalization (SPICE `1M` = milli, Spectre `M` = mega; HSPICE `x` and LTspice `4k7`
rejected until oracle-confirmed); model names are identifiers (+ `.model` contents via C1), device physics is not
compared; absent key = per-kind SPICE default; oriented passives keep p/n order; hierarchical F vs flat N is verified
after flattening and reported as `full_flat`. The LVS-style **electrical** level (parallel merging, netgen
`property parallel enable`) exists only as the netgen comparison semantics in V3/V4.

**Levels and schema-3 result fields** (one registry in `schema.py`; every table prints "undecided counts as not
verified"):

| Field | Definition | N/A rule |
|---|---|---|
| `schema` | 3 | |
| `exact_topo`, `exact_topo_nobulk` | round-2 anonymous kind+role isomorphism, **unchanged semantics** (WL-pruned VF2, identical verdicts); printed "topology-exact" | `None` on timeout |
| `input_complete` | part I | |
| `exact_bound` | **sound**: T ∧ B, no soundness error | |
| `interface_complete`, `interface_complete_native` | part P (native = without shared baseline annotation cells) | |
| `exact_attr` | A ∧ R ∧ C ∧ S≡D | `None` iff `attr_total + ref_total + ctx_total == 0` (all AnalogGenie) |
| `lint_clean` | part L | |
| `verify_undecided` | correspondence search hit its limit (30 s default) | |
| **`verified`** | `input_complete ∧ exact_bound ∧ interface_complete ∧ exact_attr ≠ False ∧ lint_clean ∧ ¬verify_undecided` | |
| `exact_full` | `verified` if `exact_attr is not None` else `None` (I1's name, kept) | |
| `visible_full` | `exact_full ∧ V` | `None` as `exact_full` |
| `verify_level` | `full` (exact_full) > `bound` (verified) > `topo` (exact_topo) > `fail`; without instance names at most `topo` | |
| `quotient_ok`, `view_ok` | part Q; `view_check` fails on designer-collapsed containers | `None` without containers |
| `verified_sch` | the same contract evaluated on **xschem's own netlist** of the `.sch` ("independently verified") | `None` without native target |
| `netgen_agree_L1/L2` | agreement with netgen LVS (L1 via xschem netlist; L2 via our extraction); reported, never part of the verdict | |
| counters / diagnostics | `attr_total/preserved/shown/visible`, `ref_*`, `ctx_*`, `tb_*`, `expr_*`, `attr_mismatches`, `attr_precision/recall`, `ports_source/total/bound/native/missing/misbound/shown`, `rails_*`, `devices_bound`, `exact_bound_nets_only`, `issues`, `hidden_mismatch`, `typed_by_rule`, `orbit_size/capped`, `conv_*` (min over orbit; computed only on sound drawings) + `convention_score_max`, `text_collisions`, `own_violations`, `hidden_text`, `verify_path`, `verify_ms`, `identity_kept_*`, `renetlist_exact_*`, `refs_resolved`, `visible_consistent` | |

`exact_strict`, `exact_nobulk` and `ports_named` are **not emitted** in schema 3 (I2 D2; recommended, decision D-9):
the user's critique quoted `exact_strict=True` on a value-losing drawing, so the name disappears. `schema.normalize_row`
maps schema-2 rows (`exact_strict` → `exact_topo`, `ports_named` → `ports_shown`) so round-2 analyses stay reproducible.

**Vocabulary in the paper:** *topology-exact* (`exact_topo`); *sound* (`exact_bound`); *complete*
(`interface_complete`); *attribute-exact* (`exact_attr`); *checked on the editable file* (`verified`, draw.io path —
self-consistency of our reader/writer pair, stated); *visibly verified* (`visible_full`); *independently verified*
(`verified_sch`, xschem netlister; plus netgen agreement); *LVS-grade (agrees with Netgen)* only after the 11-01 go.
Never "electrically identical".

### 2.5 Reconciliation decisions (where the issue designs disagreed)

| # | Conflict | Resolution |
|---|---|---|
| 1 | Result keys: I1 keeps `exact_strict` with round-2 meaning; I2 drops it (and `test_I2_final_r3b.py:335` asserts absence; `test_I1_final_contract.py` lists it in `need`) | Drop (I2), shim for schema-2 rows; the `exact_strict` entries of I1's final tests are read as `exact_topo` (superseded assertion, §3.5). `exact_full` and `verify_level ∈ {full, bound, topo, fail}` follow I1 |
| 2 | `verified` composition differs (I1, I2, I7) | Union in §2.4 (input completeness, soundness, completeness, attributes, lint, not undecided); I7's `identity_kept/refs_resolved/visible_consistent` are components/diagnostics |
| 3 | LTspice `.function`: I7 "applied opaque" vs I1 rev 2 "rejected" | Kept verbatim as a C2 card (never evaluated); circuits using it carry `requires={'func'}` and are reported as the flagged subset; core = 46 |
| 4 | Parameter storage: I7 "resolved literal + provenance", I1 "raw authoritative + checked cache", I8 "params_raw + params + provenance" | `n2s_p_<k>` raw (authoritative), `n2s_v_<k>` checked value cache, `n2s_x_<k>` scope provenance; IR `params_raw` / `params` (Canon keeps the expression) / `param_scope` |
| 5 | Wire net names: I7 amendment A2 vs I2 "no hidden wire net" | Naming/identity only, never anchor or connectivity; conflicts are lint errors; mismatch with a visible name is `HiddenVisibleMismatch` |
| 6 | Bulk-only nets: I2 "bulk-only rail, always drawn" vs I6 R0 "body role, not a supply" | Railspec row `body`: drawn with a visible name, MOS 4-terminal, not a supply domain, bound by name |
| 7 | Symmetry fallback: I5 interim (soften step) vs I6 lemma + witness | I6: hard symmetry never softened in the rule path; UNKNOWN → retry 4× with hint → return witness (`CONSTRUCTIVE`); INFEASIBLE = bug; softening only for soft sources (plan/LLM pairs, `softsym` ablation) with `proven_necessary`/`budget_limited` + core. I5's record fields are kept (`symmetry_enforced/softened/dropped`, `fallbacks`) |
| 8 | Islands | Removed by rule L1 (labels affect routing only); I5 drops the islands factor; I3 placement key = seed |
| 9 | Label gate | `g_free` frozen in the method (I8 D4 / I3); `g_name` only as a continuity analysis |
| 10 | Human-study C3: I3 says C\* (fixed 10-30); I4 needs C3 by 10-23 for stimuli on 10-27 | Block C uses **R3** (a-priori prompt-example rule, Family N) through ANCHOR's pool at symbol budget ≤ Lw(C1); C\* is the geometric headline control everywhere else |
| 11 | Freeze dates (I3 mentions 11-01 for L1) | Single method freeze 10-28 (I6's final design puts L1 in Tier 1); evaluation freeze ≤ 10-30; I/O freeze 11-02 for serializers/verifier that do not change geometry |
| 12 | Weave inputs (I1 polarity-adapted relabel; I5 true vs polarity-safe) | True netlist for fidelity (V4); polarity-safe netlist for readability tables; native drawings in the appendix; no post-hoc relabel |
| 13 | VF2 cost (I1/I2 name-pinned, I6 WL-pruned) | Name-pinned engine for every bound/attribute verdict; WL-pruned anonymous VF2 for `exact_topo`; one mapping per evaluation |
| 14 | Margins (I3 δ_X 0.269 / δ_L 0.213; I6 E3 +0.5; I8 X+Lw +0.5, τ-b ±0.10) | Each margin belongs to its pre-registered question (§4.5); no margin is reused for another question |
| 15 | Prompt recognizer | `recognize_legacy.py` (verbatim round-2) feeds prompt hints so cached intents replay; the r3 recognizer drives the engine |
| 16 | Convention scores | Only against designer gold / ALIGN constraints / NSX annotations; `convention_score_internal` in an appendix with the human value |
| 17 | Annotation demands of I4, I6, I8 | One annotation campaign and schema (§3.2 WP-N) |
| 18 | Human studies (I4 study, I8 pilot, I6 E5) | I4's protocol is the only study before the deadline; I8 contributes the redraw ceiling task; I6 E5 (containers 2×2) is full-study only |
| 19 | Module name clash `xschem.py` (I7 writer vs I8 reader) | `n2s/eda/xschem.py` (writer, renetlist; WP-E) and `n2s/eda/xschem_read.py` (reference reader; WP-I) |
| 20 | Test imports from `n2s.metrics` for functions owned elsewhere (`contact_audit`, `order_agreement`, …) | Implemented in `contacts.py` (WP-F) and `designer_metrics.py` (WP-I); `metrics.py` (WP-K) re-exports |
| 21 | AnalogGenie ground (I2 D1) | (b) declared global ground + visible `ground = VSS` legend for all methods' AG files in paper tables (geometry unchanged); (a) named ground glyphs as the default for new inputs and EDA export |
| 22 | LLM-direct / EEschematic re-runs after the title fix | Not re-run (weak baselines, API cost); reported as round-2 replays labelled "title present", read in `foreign` mode |

---------------------------------------------------------------------------------------------------------------------

## 3. Implementation work packages

### 3.1 Integration rules

- **Branching.** One branch per WP from tag `r3-skeleton` (WP0, 10-16). The integrator merges daily in dependency
  order (A/B before C, C before G/J/K, H before P before G). Each file has exactly **one** owner WP (§3.3); other
  packages request changes through the owner or deliver code in their own new modules.
- **Flags, not forks.** Every behaviour change is an `EngineConfig` field defaulting to `profile='r2'` until the WP's
  acceptance tests pass; the integrator flips `profile='r3'` defaults at the 10-27 freeze candidate.
- **Regression gates** (run nightly on the server by WP-K, logs under the server workspace):
  - R-1 `exact_topo` reproduces every round-2 `exact_strict`/`exact_nobulk` verdict on all saved drawings (I1 X9).
  - R-2 production `binding.verify_file` reproduces I2's v3 prototype on all 3,693 drawings field by field (`sound`,
    `cause`, `complete`, `orbit_size`) (I2 MVV 8).
  - R-3 `profile='r2'` reproduces round-2 crossings on `ag_abl` in ≥ 95% of circuits (noise band 171/180) and AG
    renders byte-identically under the topology text policy (I5 §5.4.1, I1 X9).
  - R-4 prompt guard: AG-test planner prompts hit the response cache 90/90 (I3 GUARD C1).
  - R-5 solver environment pinned (`N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1`); determinism guard (I4).
- **Freeze tags:** `r3-skeleton` 10-16 · `v3-render-freeze` 10-27 · `v3-method-freeze` 10-28 · `v3-eval-freeze` ≤ 10-30 ·
  `v3-io-freeze` 11-02. After `v3-method-freeze`, any change is a labelled re-run, never a replacement.

### 3.2 Work packages

Effort in agent-days (person-day equivalents). "Window" = calendar window. Issues in brackets.

| WP | Name | Scope (what it builds) | Effort | Window |
|---|---|---|---|---|
| **WP0** | Skeleton & integration [all] | IR dataclass fields (§2.2) with round-2-compatible defaults; `schematic.py` fields (`Inst.attrs`, `Container`, `HPort`); new `verdict.py` (`Issue`, issue-code registry = union of I1/I2/I7 codes, `VerifyPolicy`, `Verdict`); new `schema.py` (field registry, `compose_verified`, `normalize_row`); new `config.py` dataclasses + profiles + `from_env` mapping of `N2S_ABL` flags; API **stubs** (signatures raising `NotImplementedError`) in every new module of §3.3; acceptance manifest of node ids per WP + superseded assertions | 1.5 | 10-15 → 10-16 |
| **WP-A** | Strict front end & IR behaviour [I7 F1–F3, I1 A3, I2 parser, I8 §4.2] | `spice/lexer` (physical-line comments, `+`/`\`, `.control`, `.end`, title policy), `grammar` (subset table, token roles, Q/M arity, generic boxes, rejections), `params` (whitelisted evaluator, two-order precedence, collisions), `ledger`; `netlist.py`: delegation, `parse_deck`, flatten (instance params, `m`, `.global`, local-rail fix, black boxes, `/` paths, qualified `.param` names, `legacy_names`), `topology_view` (frozen, byte-identical), `TRUE_GROUND`/`NEG_SUPPLY` split, `Interface` filling, `rail_context` shim, PDK registry hook, xschem sim-mode cases (buses, quoted expressions, 3-terminal resistors, HBTs) | 7.5 | 10-16 → 10-26 |
| **WP-B** | Semantics & verification engine [I1 A1/A2/A4-display, I6 WL-VF2] | `spice/numbers.py` (dialect tables, exact display), `semantics.py` (`Canon`, aliases, defaults, `signature`, pin records, `REF_KINDS`, C1/C2 `ctx_items`, `attr_diff`), `display.py` (distinguish + legend, `shown_keys`, `check_visible` G1–G6, text-box estimator), `graph.py` (modes `topo`/`topo_nobulk`/`full`, pseudo-nets, name+signature labels, oriented roles, name-pinned VF2 + checked fast-path witness, solution enumeration/orbit, timeout → undecided, WL-pruned anonymous VF2 with one shared mapping, `topo_equivalent`, `equivalent(mode, binding)`) | 6.5 | 10-15 → 10-24 (Canon/numbers by **10-17**; engine API by **10-22**) |
| **WP-C** | Name-bound binding contract [I2] | `names.py` (codec, `canon`, `html=0`, tuple keys), `railspec.py`, `binding.py` (anchors, cell typing rules incl. foreign-file rule, alias cells, `implied_bulk`/`three_terminal_ok`, device bijection, completeness native/annotated, port directions, hidden cross-check, `verify_file`, `required_names`, orbit metrics); `baselines/annotate.py` (`required_names`, bound label check, `fair_render` on `exact_bound`); regression R-2 | 5.0 | 10-16 → 10-23 (API freeze **10-22**) |
| **WP-D** | File layer: draw.io & extraction [I7 O2, I1 stored layer, I2 typing/decoding, I6 reader, I5/I6 extraction] | `drawio.py`: `<object>` writer (typed cells, attribute layer, legend, directives box with stored statements, root provenance, containers/hports, K dots); reader (`<object>`/`<UserObject>`, compressed, pages, parent chain for vertices and edge points, layers/visibility attributes, `cell_index/label_of`, HTML decoding, defusedxml, marking modes n2s/foreign, inventory); `extract.py`: `extract_drawn` (no invented names, issues list), attribute carry-through, case-preserving `n2s_net` naming, `wire_nets` union-find, grid spatial hash; `schematic.py` behaviour | 5.0 | 10-16 → 10-24 |
| **WP-E** | EDA I/O & re-verification [I7 O1, O3, V1, F4] | `eda/names.py` (`emit_name`, `NameMap`), `eda/spice_out.py` (`write_spice`, pragmas), `eda/ltspice.py` (`read_asc` with Value/Value2/SpiceLine, K, TEXT directives, IOPIN, ledger), `eda/xschem.py` (writer, bundle, generated symbols, conformance tests, `renetlist`), `reverify.py`, `simcheck.py`, `cli.py` (`reverify`, `renetlist`, `relabel`, `adopt-visible`), `eco.py` (parameter-only, stretch) | 6.5 | O1 10-19 → 10-21; `read_asc` → 10-26; xschem 10-17 → 11-01; reverify 10-28 → **11-02** |
| **WP-F** | Engine factorization & baseline adapters [I5, I1 A5, I2/I7 Weave fixes] | `config.py` behaviour, `ablation.py`, `placers.py` (anchor, reduced, cfree, template, elk, weave, from_drawing + fidelity), `routers.py` (anchor, rrr0, blind0, elk_ia with rail-seeded adapter, libavoid, native), `route.py` (`RouterConfig`, switchable junction rules, per-stage statistics, I2 tuple keys, I6 region cost), `contacts.py` (`contact_audit`), `baselines/elk.py` (interactive, K candidates, shared symbols/rail text), `baselines/weave.py` (true / polarity-safe inputs, no fabricated ctrl, no ground merging, Value/WINDOW read-back via `read_asc`, per-key survival, `verify_asc`), `scripts/libavoid_route.js`, `run_factorial.py`, `analyze_factorial.py`, `gen_fidelity.py`, `launch_r3_factorial.sh` | 6.5 | 10-15 → 10-24 (libavoid gate **10-24**) |
| **WP-G** | Realization & symbols [I1 layout, I2 generator, I5 representation, I6 containers, I7 attributes] | `realize.py`: `Inst.attrs` copy; device text from `display`; multi-line label boxes, text blocks outside the routing grid, pitch rung; `three_terminal_ok`, `rail_text`, declared ports and direction glyphs, body glyphs; `Repr` levels (rails stub/routed/free, ports terminal/label); router via registry; `_optimize_flips` gated by `gate_side`; container boxes, header reservation, hport insertion and edge split; ladder gate = certificate; `symbols.py` (`vneg`, `body`, direction glyphs, K dot, `+` marks, generic N-pin box); `render.py` (one text element per line) | 5.5 | 10-19 → 10-27 |
| **WP-H** | Roles, recognition & hierarchy [I6 items 1, 2, 4, 8-check; I2/I8 `classify_port`] | `roles.py` (RoleMap, modes, R0/R1/R3, R2 gated on parsed DC values, ambiguity, control roles), `canon.py` (WL colours, shared with `canonical_order`), `recognize.py` (candidates, joint CP-SAT selection, margins, composites with extras, banks, tails, cascodes, accepted-only legacy fields, `classify_port` token rules excluding hier/generated nets), `recognize_legacy.py` (verbatim round-2 + golden test), `hierarchy.py` (stages, bias merge, ownership, overlay, signal flow, merge/split with canonical min-cut), `containers.py` (`quotient_check`, `view_check`) | 4.5 | 10-15 → 10-22 |
| **WP-P** | Placement [I6 items 3, 7; I5 place hooks; I8 `canonical_order`] | `place.py`: explicit `roles`; lemma-safe slack domains; hint W; UNKNOWN protocol + `CONSTRUCTIVE` return; fallback L333-335 deleted; symmetry-preserving compaction; axis groups from `Structures`; weights from `cfg.conv`; `gate_side` levels; deterministic mode without wall-clock cap; `Placement` fields (union of I5/I6); rule L1 + `island_split` shim; `PlacementCache`; block-wise H and flat+contiguity FC; `canonical_order` replacing name sorts (place.py:133, 150, 229) | 3.75 | 10-19 → 10-26 (container mode decision **10-24**) |
| **WP-J** | Agent, labels & selection [I3, I4 score/toggle, I8 prompt guard, I1/I2 gates, I6 agent integration] | `labels.py` (gates, `struct_roles`, modes, rules incl. R_prompt/R3/topo_s, `violations`, `make_selector`, `reader_path_metrics`, `hier_boundary`), `search.py` (`CandidateEvaluator` + `pkey`, pool, greedy/greedy_pa/beam/oracle/greedy_cap/LS/cong/GreedyDX, budgets, `E_CAP`), `agent.py` (`validate_intent` → `label_space`; `place_for`/`realize_checked` split; label-only path through `search`; `score(ev, label_weight, label_basis, cfg, exclude)`; `realize_intent(wire_label_nets=bool|set)` + name tags; gate = `verified`, ladder via `verify_file`; `prompt_netlist` with opaque-name guard; legacy hints; one-partner enforcement; cache; candidate logs), `llm.py` (offline mode → `CacheMiss`), `configs/reader_cost.json`, `baselines/llm_direct.py` and `eeschematic.py` (prompt sites), `scripts/run_label_suite.py`, `analyze_v3_labels.py` | 7.0 | 10-15 → 10-23 (hooks merged **10-23**) |
| **WP-K** | Evaluation, schema & runners [I1/I2 schema, I4/I5/I6 metrics] | `pipeline.py` (`generate(..., placer, router, representation, labels, seed, cfg)`, `evaluate(c, sch, *, policy, roles, gt)` → schema 3), `metrics.py` (crossing decomposition, text metrics, orbit conventions, accepted-only `conv_symmetry`, `net_styles`/`trace_features`/`label_jumps`, re-exports), `schema.py` behaviour; `scripts/run_bench.py` (method registry, `--condition`, `--label-gate`, `--timeout`, profiles), `rescore.py`, `analyze_v2.py` + schema-2 shim users, `summarize.py`, `select_final.py`, `paper_stats.py`, `label_ablation.py`, `analyze.py`, `stats.py`, `make_gallery.py`, `export_outputs_v2.py` (input + `write_spice`); nightly regression gates R-1…R-5 | 5.0 | 10-16 → 10-26 |
| **WP-I** | Benchmarks, conditions & NSX lock [I8] | `scripts/nsx_tools/*` (mirror, enumerate, `.sch` count, dedup, caps, ceiling set-aside, beacon draw, seal, netlist, netgen; **import nothing from n2s**), `datasets.py` (`make_condition` raw/anon/desc/title/hier, opaque names + `item['title']`, loaders returning `(items, rejects)` with manifests, `nsx_locked`/`nsx_dev`, AG dataset ground declaration, `requires` flags, LTspice via `read_asc`), `pdk.py` (sky130, sg13g2 rules), `eda/xschem_read.py` (reference reader + two-way validation, `wired_pin_share`), `designer_metrics.py` (τ-b, own-slot κ for legacy `ref_agree`, ARI, pin-geometry mirror pairs, terminal order, label decisions/F1, `conventions(gt=)`), `scripts/analyze_v3.py`, `prereg/NSX_v1.md`, `data/locked/nsx_v1/*` | 12 eng + people | 10-14 → 11-08 (seal **10-17**; G2 **10-20**; G3 **10-27**) |
| **WP-L** | Reader evidence [I4] | `comprehension.py` (imports only `netlist`), `stimuli.py` (`label_net`, `bridge_crossings`, `net_crossings`), `evals.py` (`score_readback`, `visual_roundtrip(drawing=)`, `ask_task`, `preference` consistency, explicit lenient parse with `vrt_unparsed`, explicit `'topo_nobulk'`), `scripts/make_stimuli.py`, `make_tasks.py`, `make_comprehension_study.py`, `analyze_comprehension_study.py` (+ R lme4 export), `rescore_readback.py`, `reselect_label_weight.py`, `run_evals.py`, `launch_v3_i4.sh`, `human_study/*` (README, PREREG_I4), `data/annotations/*` | 10.5 eng + 4.5 study | 10-14 → 11-15 (OSF **10-24**, stimuli **10-27**) |
| **WP-V** | Oracles & validation harness [I1 X1–X4/X7, I2 E1/E5, I5 E0/E3, I7 E1–E4] | `scripts/oracles/` (ngspice-41 dump harness `listing e` + `show`, draw.io desktop re-save + SVG export runner on the hub, run minimised; draw.io editor-model oracle via `app.asar` + CDP; netgen LVS wrapper; Weave `verify.js` wrapper), the conformance corpus (~60 decks, frozen before the parser freeze), the **single frozen operator list** (`refine-logs/round3/I5_E3_operators.md`: LVS classes, image-to-netlist classes, I1 M1–M10, I2 name faults, I7 editor actions, hard semantics-preserving cases), `scripts/mutation_verify.py`, `i1_mutate.py`, `i1_oracle.py`, `i1_textcal.py`, `e4_mutation/`, `audit_inputs.py`, `fidelity_bench.py` | 5.0 | 10-20 → 11-07 |
| **WP-M** | Paper, results, docs [all] | `paper/**` (all sections; title; delta table; relabelling), `results/RESULTS_v3.md`, `README.md`, `THIRD_PARTY.md` (libavoid LGPL separate process, netgen GPL external tool, xschem, PDK licences); claims audit (every sentence ↔ a RESULTS_v3 row; §1.3 forbidden list) | 7.0 | 10-24 → 11-18 |
| **WP-N** | People operations (non-code) [I4, I6, I8] | ethics/IRB exemption filing (10-14/15); one annotation campaign and schema (structures, net roles, stages and roles, input pair, main path, loops with type, port roles) serving I6 gold (40 circuits = NSX sampled cells + ALIGN core, 20 double-annotated), I8 `gt_structures` (NSX, 30% double) and I4 T3/T5 (AG-test, optional); 50-net rail audit; 2 reference-quality raters; 2 redraw designers (8 NSX-dev-B cells); class labeller + second rater (30%); study recruitment 16–24 + pilot 3–4; custodian for the sealed manifest | user time | 10-14 → 11-12 |

**Total** ≈ 103 agent-days of engineering + ≈ 10 of evidence supervision, versus the issue estimates (I1 14, I2 9, I3 8,
I4 15, I5 12, I6 10, I7 16.5, I8 25 incl. people time). Pre-freeze load ≈ 78 agent-days in 13 calendar days, i.e.
**8–10 concurrent implementation agents** plus one integrator.

### 3.3 File ownership matrix (one owner per file; "implements" lists the specs other issues feed into it)

| File | Owner | Implements specs from |
|---|---|---|
| `src/n2s/netlist.py` | WP0 (fields, 10-15/16) → WP-A | I7 §4.1–4.5; I1 §4.2, 4.4; I2 §4.2–4.3; I6 §4.2 shim, §4.9.1; I8 §4.1–4.2 |
| `src/n2s/spice/{lexer,grammar,params,ledger}.py` (new) | WP-A | I7 §4.2; I1 A3; I8 §4.2 |
| `src/n2s/spice/numbers.py`, `semantics.py`, `display.py` (new) | WP-B | I1 §4.3–4.7 |
| `src/n2s/graph.py` | WP-B | I1 §4.5; I2 §3.8, §4.8; I6 §4.12; I7 §4.4 (oriented σ) |
| `src/n2s/verdict.py`, `schema.py`, `config.py` (new) | WP0 → C / K / F | I2 §4.5; I1 §3.2 + I2 §3.1; I5 §5.3 |
| `src/n2s/names.py`, `binding.py`, `railspec.py` (new); `baselines/annotate.py` | WP-C | I2 §3–4; I1 §6.2; I6 R0 body row |
| `src/n2s/drawio.py`, `extract.py`, `schematic.py` | WP0 (schematic fields) → WP-D | I7 §4.5–4.6; I1 §4.8, §4.10; I2 §3.2–3.3, §4.4; I6 §4.13 read/emit; I5 §5.4.8 `wire_nets` |
| `src/n2s/eda/{__init__,names,spice_out,ltspice,xschem}.py`, `reverify.py`, `simcheck.py`, `cli.py`, `eco.py` (new) | WP-E | I7 §4.3, 4.5, 4.7–4.11; I2 railspec; I1 verify |
| `src/n2s/ablation.py`, `placers.py`, `routers.py`, `contacts.py` (new), `route.py`; `baselines/elk.py`, `baselines/weave.py` | WP-F | I5 §5.3–5.6; I2 tuple keys/elk rules; I6 region cost; I1 §6.1; I7 §6.2 |
| `src/n2s/realize.py`, `symbols.py`, `render.py` | WP-G | I1 §4.7–4.9; I2 §3.6, §4.6; I5 §5.4.6; I6 §4.13 emit; I7 §4.4–4.5 |
| `src/n2s/roles.py`, `canon.py`, `recognize.py`, `recognize_legacy.py`, `hierarchy.py`, `containers.py` (new except recognize) | WP-H | I6 §4.2–4.9, §4.13 level 2; I2 §4.10 (`classify_port`); I8 §4.13 |
| `src/n2s/place.py` | WP-P | I6 §4.10; I5 §5.4.1–5.4.4; I8 §4.9 |
| `src/n2s/agent.py`, `llm.py`, `labels.py`, `search.py` (new); `configs/reader_cost.json`; `baselines/llm_direct.py`, `baselines/eeschematic.py` | WP-J | I3 §6; I4 §4.4, 4.7; I5 §5.4.9; I6 §4.11; I8 §4.4–4.5; I1/I2 gates; I7 prompt sites |
| `src/n2s/pipeline.py`, `metrics.py`; `scripts/run_bench.py` and the analysis scripts listed in WP-K | WP-K | I1 §3.2, §4.9; I2 §4.7, §4.9; I4 §4.2, 4.6; I5 §5.4.8; I6 §4.14; I8 §4.13 |
| `src/n2s/datasets.py`, `pdk.py`, `eda/xschem_read.py`, `designer_metrics.py` (new); `scripts/nsx_tools/*`, `analyze_v3.py`; `prereg/`, `data/locked/` | WP-I | I8 §4; I7 loader policies; I2 D1 declaration; I1 `requires` flags |
| `src/n2s/evals.py`, `comprehension.py`, `stimuli.py` (new); I4 scripts; `human_study/*`; `data/annotations/*` | WP-L | I4 §4; I7 §4.13 (lenient parse); I2 `'topo_nobulk'` |
| `scripts/oracles/*`, mutation/oracle scripts (new) | WP-V | I1 §7; I2 §7 E1/E5; I5 §8.1/§8.4; I7 §7 |
| `paper/**`, `results/RESULTS_v3.md`, `README.md`, `THIRD_PARTY.md` | WP-M | all §8/§9 claim sections |
| `tests/round3/test_<Ix>_*.py` | each WP adds tests with its issue prefix; WP0 keeps the acceptance manifest | |

### 3.4 Dependency order and critical path

```
WP0 (10-16) ──► WP-B numbers/Canon (10-17) ──► WP-A lexer→grammar→params→flatten (10-25) ──► WP-E read_asc + WP-I loaders (10-26)
   │                                                                                                   │
   ├──► WP-B graph engine ──► WP-C binding API (10-22) ──► WP-J gate/ladder + WP-K schema (10-23) ──┐   │
   ├──► WP-D reader/writer (10-24) ───────────────────────────────────────────────────────────────┤   │
   ├──► WP-H roles/recognize/hierarchy (10-22) ──► WP-P place (10-26) ──► WP-G realize (10-27) ◄──┘   │
   ├──► WP-F config/registries/route (10-24) ─────────────────────────► WP-G                         │
   └──► WP-I nsx_tools (no n2s) → seal 10-17 → toolchain 10-20 → G3 10-27 ──────────────────────────┴─► v3-method-freeze 10-28
WP-E xschem writer + reverify ─────────────────────────────────────────────────────────────────────────► v3-io-freeze 11-02
```

- **Critical path:** WP0 → Canon/numbers → strict front end (7.5 agent-days) → loaders/`read_asc` → integration →
  10-28. Slack ≈ 1 day. If WP-A slips past 10-26: unsupported directive forms are *rejected* instead of supported (the
  ledger stays complete), and the freeze date holds.
- **Second path:** binding API (10-22) → gate, ladder, schema (10-23) → realize with railspec (10-27).
- **Third path:** recognition (10-22) → placement with block-wise containers (10-26) → container emission (10-27). If
  containers are not green on 10-26, `containers=off` (hierarchy as metadata only; I6 fallback scope).

### 3.5 Tests that define "done"

| WP | Must be green (minus superseded assertions) |
|---|---|
| WP0 | All stub modules import; every GUARD stays green (I1 Weave-reader GUARD; I2 unedited-drawing GUARD; I3 A16, C1, C3; I4 default-score and determinism guards; I7 four GUARDs); `profile='r2'` bit-identical on 12 smoke circuits |
| WP-A | `test_I7_input_completeness.py` (51 MVP; Spectre by explicit rejection); `test_I7_identity_and_names.py` continuation comments ×2, duplicates ×2, instance identity ×2; `test_I1_final_contract.py` group K (parser ×4), G (Spectre dialect), scoped-param flatten; `test_I8_pdk_hierarchy_inputs.py` (7); `test_I8_final_contract.py::test_flatten_binds_*` and `::test_xschem_sim_mode_primitives_are_typed_devices` ×3 (with WP-I registry); `test_I2_final_r3b.py::test_global_directive_is_honoured_by_flatten`; conformance corpus agrees with ngspice where ngspice accepts (V1-lite) |
| WP-B | `test_I1_final_contract.py` groups B (except Weave adapter), C, D (compare), E, F (with WP-D), H; `test_I1_param_equivalence.py` (attribute cases read as `exact_full is False`); `test_I1_contract_r3.py`; `test_I2_final_r3b.py` E (orbit, undecided, fast path vs VF2) and F (modes); `test_I7_identity_and_names.py` reversed winding and `ic=` orientation; WL-pruned verdicts identical on all saved drawings; `al_test_vga` verification < 10 s |
| WP-C | `test_I2_final_r3b.py` A, B, C, D; `test_I2_port_binding.py` (15, `exact_strict` read as `verified`); `test_I2_contract_r3.py` (minus superseded column names); regression R-2 on 3,693 drawings |
| WP-D | `test_I6_review2_contract.py::test_object_wrapped_cells_keep_id_and_label`, `::test_free_text_is_an_annotation_not_a_net_label`, `::test_edge_waypoints_inside_a_container_are_parent_relative`; `test_I7_output_fidelity.py` draw.io re-netlist, Edit-Data value, stale text, typed value, free text, compressed; `test_I7_identity_and_names.py` renetlisted drawing reproduces every source net name; `test_I1_final_contract.py` E (Edit-Data wrap, HTML rewrite) and D (directives box present) |
| WP-E | `test_I7_output_fidelity.py` writer round trip, reverify ×4, xschem MVP-native ×2 (skip only without the binary); `test_I7_identity_and_names.py` independent SYMATTR scan; LTspice K/values tests in `test_I7_input_completeness.py` (with WP-I); randomized `parse(write_spice(c)) ≅ c`; extractor differential test (draw.io extraction vs xschem netlist on identical geometry, 20 circuits) |
| WP-F | `test_I5_component_attribution.py`: config mapping (15), router registry external level, rail representation factor, composable (with WP-K), crossing decomposition (with WP-K); `test_I5_final_contract.py` contact audit, `from_drawing` fidelity; `test_I1_contract_r3.py::test_weave_adapter_true_values_and_polarity`; `test_I1_final_contract.py::test_weave_adapter_never_fabricates_a_controlling_source`; `test_I7_output_fidelity.py` Weave grounds; libavoid gate result recorded |
| WP-G | `test_I2_final_r3b.py` A (bulk-only rail drawn, generator shares `implied_bulk`); `test_I1_final_contract.py` C (expression + `.param` in header); `test_I7_output_fidelity.py` visible values; `test_I6_review2_contract.py::test_boundary_ports_bind_every_crossing_net`, `::test_containers_are_disjoint_and_hold_only_their_members` (with WP-H); `test_I4_stimuli_toggle.py` realized set (with WP-J); R-3 byte-identical AG renders under `profile='r2'` |
| WP-H | `test_I6_review2_contract.py` roles ×4, odd-node composite, block-size control, one owner, containers quotient/view; `test_I6_hierarchy_recognition.py`, `test_I6_final_contract.py` (minus superseded); `test_I8_eval_noncircular.py` recognizer matching; prototype oracle 26/26; renaming invariance (AnalogGenie 2914 identical + 3 up to ties) |
| WP-P | `test_I6_review2_contract.py` budget exhaustion, out-of-range plan targets, compaction, placement cache; `test_I5_final_contract.py` UNKNOWN and K4-clique; `test_I5_component_attribution.py` noflip, noconv, conflicting symmetry, consistent/conflicting pairs, deterministic mode; `test_I8_revised_acceptance.py::test_layout_does_not_depend_on_device_line_order`; R-3 |
| WP-J | `test_I3_contract_r3.py` (34: A, B, C); `test_I4_selection_score_v2.py`; `test_I4_stimuli_toggle.py`; toggle part of `test_I4_stimuli_factorial.py`; `test_I5_final_contract.py::test_selection_score_can_exclude_the_reported_outcome`; `test_I8_final_contract.py::test_llm_prompt_carries_no_circuit_title[*]`; I8 name-gate test (`g_free`); `test_I7_output_fidelity.py` prompt view frozen; R-4 |
| WP-K | `test_I2_final_r3b.py::test_result_schema_3_fields`; `test_I1_final_contract.py` A (minus the `exact_strict` key) and L; `test_I1_contract_r3.py` levels; `test_I8_eval_noncircular.py` and `test_I8_revised_acceptance.py` `evaluate(gt=)`; schema-2 shim reproduces the round-2 paper tables; R-1…R-5 green |
| WP-I | `test_I8_benchmark_protocol.py` (4); `test_I8_final_contract.py` conditions ×3, own-slot τ-b, pin-geometry mirrors, terminal order, `nsx_tools` imports nothing from n2s; `test_I8_revised_acceptance.py` anonymize keeps typed rails, `order_agreement` exists; `test_I1_final_contract.py::test_ltspice_k_and_function_circuits_are_flagged`; gates G0–G3 |
| WP-L | `test_I4_task_ground_truth_v2/_v3.py`, `test_I4_study_design_v2/_v3.py`, `test_I4_readback_v2.py`, `test_I4_reselect_report.py`, editor part of `test_I4_stimuli_factorial.py`, `test_I4_readback_scoring.py`, `test_I4_task_ground_truth.py` |
| WP-V | Oracles run on fixtures; operator list file committed before any V3 run; GUARD Weave `verify.js` 53/54 |
| WP-M | Claims audit table complete; no sentence from the §1.3 forbidden list; page limit; anonymity |

**Superseded assertions** (recorded in the acceptance manifest, never silently skipped):
`test_I1_param_equivalence.py:189, :202` and `test_I1_contract_r3.py:149` (read as `exact_full is False`);
`test_I1_contract_r3.py::test_result_levels_are_separate_and_na_without_attributes` (rev-1 key names);
`test_I1_param_equivalence.py::test_weave_adapter_passes_true_values`; the `exact_strict` key in
`test_I1_final_contract.py::test_exact_full_is_na_without_attributes` and `::test_exact_strict_keeps_round2_topology_meaning`
(read as `exact_topo`; decision D-9); `test_I2_contract_r3.py` column-name test (superseded by r3b F);
`test_I3_label_controls.py`, `test_I3_saved_runs.py`, `test_I3_final_contract.py` (retired);
`test_I4_selection_score.py::test_single_name_tags_are_not_charged_as_wire_replacing_labels`; the "all five task types"
and "paired with rules_bon" assertions of `test_I4_human_study_instrument.py`;
`test_I6_hierarchy_recognition.py::test_grouped_drawio_reads_back_identically[True]`;
`test_I8_eval_noncircular.py::test_convention_score_does_not_rank_rules_above_the_human_reference`.

**Cross-issue test checks on day 1 (integrator):** (a) `test_I5_final_contract.py::test_ambiguous_clique_*` (FOUR_TAIL,
4 equal branches on one tail) must agree with I6's bank rule (expected: bank, no pair enforced, reason `bank:tail`);
(b) `test_I5_component_attribution.py::test_placer_keeps_consistent_pairs_and_drops_conflicting_ones` vs I6's joint
selection (I6 semantics win; adjust the I5 assertion if it encodes the greedy subset); (c) I3 `g_name` default vs I8
`g_free` (I3 tests pass both gates explicitly; the default flips at the freeze).

---------------------------------------------------------------------------------------------------------------------

## 4. Experiment matrix

### 4.1 Benchmarks

| Set | n | Content | Attributes | Exposure | Role |
|---|---|---|---|---|---|
| AG-dev S–L / XL | 90 / 17 | AnalogGenie, captioned, opaque ids | none (`exact_attr` N/A) | development | C\* selection; development tables; factorial development |
| AG-test S–L | 90 | i.i.d. held-out split (0 isomorphic duplicates; 1/90 within one edit) | none | held out in round 2, inspected by round-3 pilots (stated) | pooled AG label decision (with AG-dev, n = 180); secondary tables |
| AG anonymized | 45 + 45 | renamed copies of AG-dev/AG-test; round-2 version kept captions | none | development | C-anon (`anon_raw`, `anon_test_raw`) |
| ALIGN | 33 + 4 VCOs (core 21) | real designs, HSPICE dialect, 1576 parameterized devices; max 156 devices (VCOs 144–158, 600 s cap) | yes | development | attribute contract; exploratory attribution; C-raw re-run (new calls) |
| LTspice (Circuits-LTSpice) | 54 included (core 46, flagged 8 with K/`.function`) + recovered files | human `.asc` drawings, single author | values, K, F refs (after `read_asc`) | development | attribute contract; human-drawing secondary agreement (no ceiling) |
| **NSX-v1 (locked)** | ≤ 56 (48 flat: {sky130, sg13g2} × {S, M, L} × 8, + ≤ 8 hierarchical ≤ 80 devices) | human-drawn open-PDK xschem cells, ~679 candidates from 59 repos, beacon-sampled, manifest sealed ≈ 10-17 | full PDK models and sizes | **none before unseal** | confirmatory: ingest, fidelity, H2/H3, designer agreement, I5 primary family |
| NSX-dev-B, P0 | 15% of projects; PDK collateral | | | development (parser/reader) | G3 ingest gate, redraw ceiling cells |
| Multi-domain set (I2 E6) | 20–30 | 27 LTspice split-supply files, 3 ALIGN multi-rail designs, NSX multi-domain cells, 8 textbook circuits (committed before runs) | | locked with NSX | supply-domain binding; else "unit-tested only" |
| Conformance corpus (I7) | ~60 decks | one per element/directive form from ngspice/HSPICE manuals, frozen before the parser freeze | | | front-end conformance |
| User counterexamples | 5 | divider values; MOS model/W; CCCS control; vinp/vinn swap; six-statement B/S/K deck | | | V3/V4 named cases |

### 4.2 Conditions (`datasets.make_condition`; reported separately)

| Condition | Content | Where |
|---|---|---|
| **C-raw** (no description, no title) | simulation-mode netlist without title, comments, paths, PININFO (directions → `top_ports`); top cell `top`, subckts `cell_<k>`; device lines shuffled; auto-numbered instance names renumbered within letter class; semantic names and net names kept | NSX (primary), ALIGN, LTspice (new LLM calls), AG-test (no caption; 90 new calls) |
| **C-anon** | C-raw + every non-rail net (ports included) → `n<k>`; typed rails kept; devices `<letter><k>`; rename maps stored | NSX, AG `anon_raw`/`anon_test_raw` |
| C-desc | C-raw + one blind README sentence stored in the sealed manifest | NSX cells with a README sentence |
| C-title | C-raw + original title line (continuity; X2b title effect) | ALIGN ≤ 45 devices, LTspice (optional, 520 calls) |
| C-hier | hierarchical input, flattened for placement, hierarchy + per-instance parameters kept | NSX hierarchical stratum, ALIGN VCOs |
| captioned AG | round-2 prompts (caption present), replayed from cache | AG-dev/AG-test pooled label decision (scope stated) |

### 4.3 Methods and baselines

- **ANCHOR** = frozen `agent_labels` on the r3 engine (Claude Sonnet 5, T = 0, one sample; NSX: 3 sample ids, cell mean).
- **Zero-LLM label selectors (strong controls; I3 §6, all through ANCHOR's pool on common placements, `g_free`, same
  verification gate):**
  - Family **P** (primary, structural convention space `conv_s` = bias references, gate-only external lines, named
    clock phases; within ANCHOR's compute): `topo_s` (topology rule: every line of `conv_s`), `R3_s`, `cong_s`
    (congestion: nets of `conv_s` that take part in crossings of the unlabelled drawing), `greedy_s_cap` (greedy by
    crossing reduction, capped at ≤ 4 placements and E_cap = 77/15/8 evaluations from the recorded planner latency).
    **C\*** = the member with the lowest mean frozen score on post-freeze AG-dev S–L (fixed 10-30).
  - Family **N** (a-priori prompt rules): `R_prompt` ("bias, clock, port"), `R3` ("bias lines, clocks").
  - Family **B** (bounds, more search than ANCHOR): `greedy_s`, pool-aware `greedy_s_pa`, `beam3_s`, exhaustive
    `oracle_s` (S/M), GreedyDX front over label budgets B ∈ {0, 1, 2, 4, 6, 8, 12, ∞}.
  - Family **H** (LLM + local search, same label budget): `llm_ls_s`, `llm_ls_all`.
  - Registered: `HierBoundary` (I6, zero-LLM); trivial label policies (`P_none`, `P_free_all`, `P_free_fanout3`,
    `P_named_all` on C-raw only); exploratory: unrestricted capped search, R4 (post hoc), LLM-budgeted variants;
    legacy rows Rules-BoN, Rules-BoN+L (legacy pool).
- **Engine levels (factorial, I5):** placers anchor / reduced / cfree / template (Hsu & Lin-style building-block
  templates, no CP-SAT) / elk_slot / weave_slot (device order mapped to the slot grid, fidelity reported); orientation
  none / mirror_only / heuristic / heuristic+local; routers anchor / rrr0 / blind0 / **libavoid** (external,
  object-avoiding; if approved and certified ≥ 90% AG-dev by 10-24) or **elk_ia** (ELK interactive, rail-seeded
  adapter); representation rails stub/routed/free × ports terminal/label.
- **External generators:** Weave (true netlist for fidelity; polarity-safe for readability; SAFE_MODES); ELK native
  (RIGHT/DOWN × seed 1/2, K = 1 and 4); LLM-direct and EEschematic (round-2 replays, title present, `foreign` mode);
  asg (if installable); human drawings (LTspice, NSX designers). Virtuoso Spice In and SpiceVision are
  documentation-only unless access is provided (D-17).

### 4.4 Experiment table

| ID | Question | Sets × conditions | Arms | Primary outcome / decision rule | From | WP | MVP | When |
|---|---|---|---|---|---|---|---|---|
| **V1** | Is every input line/token accounted for; do we read decks like a simulator? | AG 2950, ALIGN 39 files, LTspice 131 `.asc`, conformance corpus, NSX (R1) | parser round 2 vs r3 | ledger invariants 0 violations; per-source disposition table; ngspice agreement rate; NSX ingest coverage LB ≥ 0.85 | I7 E1/E2, I1 X2/X3/X10, I8 R1 | A, V, I | yes | 10-26 → 11-05 |
| **V2** | What did the round-2 check miss on published drawings? | 3,693 saved drawings (19 runs, all methods) | round-2 check vs r3 contract (policies sg/st/dc) | sound/complete counts and causes; real-producer faults; E2-after following the generator fix | I2 E2/E1c, I1 X5, I7 E3d | C, K | yes | 10-23; 11-03 |
| **V3** | Does the contract reject semantic changes and accept benign edits? | drawings of ANCHOR, Rules-BoN+L, ELK, Weave on ALIGN 33 + LTspice core 46 (+ AG for name faults) | frozen operators (LVS classes, image-to-netlist classes, I1 M1–M10, I2 name faults, I7 editor actions via draw.io's own code, hard semantics-preserving cases incl. `m=2` vs 2 devices, D/S swap, unit spellings); competitors: round-2 check, Weave `verify.js`, netgen | false accepts per operator (target 0; Clopper–Pearson upper bound) and false alarms on benign edits (target 0) vs adjudicated truth; κ vs netgen; **go/no-go "certified" 11-01** | I1 X1, I2 E1/E5, I5 E3, I7 E4a | V | yes (E4b xschem edits: full) | 10-29 → 11-07 |
| **V4** | Do generators silently change the design? | ALIGN 33 (true netlists), LTspice core 46, NSX accepted cells, user counterexamples | ANCHOR r3, Weave (true), ELK adapter, asg, LLM-direct (replay) | per circuit: devices, polarity, model, instance parameters, values, controlled-source refs, ports bound; netgen L2 pass; **silent-corruption rate** = own check MATCH ∧ netgen fail | I5 E0 | F, V | yes | 11-02 → 11-06 |
| **V5** | Does the native file, read by its own tool, give back the source? | AG, ALIGN, LTspice core, NSX | xschem netlister on `.sch`; ngspice simulation on the simulatable subset; netgen L1/L2 | `renetlist_exact[sch]`, `identity_kept[sch]` with Wilson CIs; extractor differential agreement; `.op`/`.ac`/`.tran` agreement (rel 1e-6/abs 1e-9) k/K | I7 E3b, I1 X4, I8 §4.6 | E, V, I | yes (floor: none) | 11-02 → 11-07 |
| **V6** | Is every attribute visibly shown, and what does showing cost? | ALIGN 33, LTspice 54 | text policy topology vs D+L, every method | `visible_full`, `attr_visible`; G3 estimator calibrated (≥ 99% of boxes within ±4 px of draw.io SVG export); Δ crossings/area/rung | I1 X6/X7, I7 E3c(i) | B, V | yes | 10-29 → 11-04 |
| **V7** | Verification cost | all ALIGN drawings, AG L tier, 3,693 drawings | name-pinned vs anonymous vs WL-pruned | time per tier; `al_test_vga` < 10 s; undecided count | I1 X8, I2 E4, I6 §4.12 | B, K | yes | 11-01 |
| **R1** | Which component produces readability? | AG-dev S–L (dev), AG-test, ALIGN core 21 (exploratory), **NSX-v1 (confirmatory)** | Core P × O × R; blocks Repr, Labels {none, C\*, LLM}, Search K ∈ {1, 4}; native baselines | per-circuit log((1+X_a)/(1+X_b)) as GMR with bootstrap CI; certificate pass as outcome (ITT, bounds); Shapley over P × O × R; **primary family (Holm 3): H1 router anchor vs external, H2 placement anchor vs elk_slot, H3 orientation heuristic+local vs none** | I5 E1 | F | yes | 10-28 → 11-05 |
| **R2** | Do individual conventions and structure mechanisms matter? | AG-dev, AG-test, conflict subset | drop-one: noorder, norailrow, nostack, noportside, nosym/softsym, mirroronly, none; I6 E4 (a) topological vs name rails, (b) joint vs pairwise selection, (c) lemma vs round-2 fallback on conflict circuits, (d) F/FC/H at equal det-s, (e) partitions, (f1) L1 vs label-cut islands, (f2) reuse | as R1, only on circuits that contain the structure; noise band (identical-rerun rate, p95 \|ΔX\|) | I5 E2, I6 E4 | F, P, H | yes ((d) reduced curves) | 10-29 → 11-04 |
| **R3** | Budget-matched baselines; is crossing count gamed? | AG, ALIGN, LTspice, NSX | ELK K1/K4, Weave modes, ANCHOR K1/K4; crossings all vs different-net; rail-involving share; selection with the outcome term held out | GMR under full vs held-out selection | I5 E4/E5/§2.4 D | F, K | yes | with R1 |
| **L1** | What does the LLM decide? | AG-test 90, AG-dev 45 backbone subset, XL 17, ALIGN | Sonnet, Haiku, GPT-6-astra, DeepSeek; no caption; no hints (cached replays) | identity with R3 / R_prompt / topo_s; structural role mix of the label set | I3 E1/E2b | J | yes | 10-28 → 10-31 |
| **L2** | Is the LLM needed for label selection? | **pooled AG S–L (n = 180)**; XL, ALIGN core (descriptive); NSX (replication, CI only) | ANCHOR vs Families P (C\*), N, B, H; exploratory; 3 placement seed blocks {0, 1000, 2000}; common placements | d = X(C\*) − X(ANCHOR), e = Lw diff, d_s = X(C\*) − X(llm_s); V_s; **outcome N/S/T/T′/I** (I3 §7.4; δ_X = 0.269, δ_L = 0.213); reader-path `lookups_io`, `fb_broken` | I3 E2/E3/E4/E8/E11 | J | yes | 10-28 → **11-03** |
| **L3** | How sensitive are conclusions to the label weight 0.3? | AG-test, AG-dev, ALIGN | re-selection of stored pools at w ∈ {0, 0.25, 0.3, 0.5, 1, 2} (+ w\* if identified); equal-pool budgets; same-seed and same-placement exchange rates | X, Lw, X + λ·Lw (λ ∈ {0.25, 0.5, 1}); λ\* with bootstrap CIs | I3 E5, I4 E0 | J, L | yes | 11-03 → 11-05 |
| **L4** | Does the LLM contribute without names or description? | AG `anon_raw`/`anon_test_raw`, NSX C-anon | ANCHOR (`g_free`) vs `topo_s` (name-free), `cong_s`, `greedy_s_cap`, none | **activity check**: ≥ 25% of cells differ from the strongest control, else "not testable"; then X + Lw and interaction with C-raw | I3 E6, I8 X2 | J, I | yes | 10-31 → 11-05 |
| **G1** | Does the framework replicate on locked new sources? | NSX-v1 C-raw (+ C-desc) | ANCHOR ×3, C\*, Rules-BoN(+L), Families P/N, trivial policies, Weave, ELK | pre-registered (§4.6): R1 ingest, H2 X+Lw vs C\*, H4 vs Weave/ELK, R2 fidelity | I8 X1 | I | yes (G-gates) | 10-30 → 11-05 |
| **G2** | Effect of title, description, names | NSX C-raw/C-anon/C-desc; ALIGN/LTspice C-raw vs C-title; AG-test C-raw (no caption) | ANCHOR, C\* | H3 + C-raw − C-anon interaction; title effect Δ (X2b, optional) | I8 X2/X2b | I, J | yes (X2b optional) | 10-31 → 11-05 |
| **G3** | Hierarchy | NSX hierarchical stratum, ALIGN VCOs | | hierarchy-preserving verification (flat + per-cell), parameter-binding coverage (ALIGN today 89/1576 unresolved), runtime | I8 X3, I7 E7 | I, A | descriptive | 11-01 → 11-05 |
| **G4** | Agreement with designers' drawings; circularity; leakage | NSX flat cells with accepted references (C-raw primary, C-anon); LTspice secondary | all methods + content-free baselines (random grid, export-order, name-order, default orientation) + ceiling (≥ 6 cross-project pairs and the redraw task) | mean Kendall τ-b (chance 0) with TOST ±0.10 ANCHOR vs C\*; ARI; pin-geometry mirror-pair F1; terminal-order agreement; label-style F1 on C-anon (min support 20 nets/10 cells); rule compliance ≥ 0.90 & LB ≥ 0.80; leakage/exposure table | I8 X4/X5/X8 | I | yes | 11-03 → 11-06 |
| **S1** | Are recognition, roles and stages right? | 40 gold circuits (NSX + ALIGN core; 20 double), 50-net rail audit | r3 recognizer vs round-2 vs ALIGN annotator (if mirrored) vs ablations | P/R/F1 per structure kind; role accuracy; stage ARI and role accuracy per class; AUROC of margins; E1c per-rule sensitivity | I6 E1 | H, N | if annotators | 11-01 → 11-06 |
| **S2** | Invariants, renaming invariance, container round trips | AnalogGenie 2917, AG, ALIGN | | 0 one-partner violations, 0 silent relaxations, 0 INFEASIBLE, `budget_exhausted` count; name-free invariance up to automorphic ties; E6 fault injection (levels 1 and 2) | I6 E0/E6/E7 | H, P, D | yes | 10-29 → 11-03 |
| **S3** | Is the r3 engine non-inferior to round 2? | AG-test, NSX | round-2 flat vs r3 MVP | verified 100%, `quotient_ok` 100%; NI on mean X and Lw (+0.5 per circuit) | I6 E3 | P | yes | 11-02 |
| **H1** | Name-anchored read-back; VLM task proxy | AG-test 57 circuits with LLM labels | C1, C1w, C2, C3, P-easy/P-hard | error classes; within-net McNemar label vs wire; T1/T2 accuracy gated by its own positive control (proxy only) | I4 E1/E2 | L | E1 yes; E2 if budget | 11-02 → 11-06 |
| **H2** | Do designers read label-drawn nets faster/more accurately? | AG-test (block A: 52 valid C1/C1w pairs, L/M 50/50), AG-dev (positive control, calibration) | **gate G-pc**: P-easy vs P-hard (ELK, ≥ 3–5 extra crossings on the answer path); **H1/H2** C1 vs C1w; **H4** C1 vs C3 (R3 at budget ≤ Lw(C1)); **H5** C1 vs C2 (descriptive); H3 calibration 2×2 (exploratory, if G-cal) | log RT LMM on all answered trials; accuracy GLMM; decisions better / worse / inconclusive (no equivalence below N = 48); tasks T1 trace_connection, T2 net_members (primary), T3 signal path and T5 diff pair if annotated by 10-24; T4 feedback and T6 locate-error are full-study | I4 E3/E4 | L, N | pilot or main as approved | 10-28 → 11-13 |
| **H3** | Proxy validity; VLM calibration; designer ceiling | | | VLM vs human item accuracy and sign agreement; judge κ vs designers (use only if LB ≥ 0.4); redraw ceiling | I4 E5, I8 X7, §4.7 | L, I | lite | 11-05 → 11-13 |
| **T1** | Runtime and scaling | tiers S/M/L/XL, ALIGN ≤ 156 (978-device attempt, 30-min cap) | round-2 flat vs r3 MVP (cache + L1 + block-wise), 1 and 4 candidates; Weave; ELK | per-stage time and det-s; time to first verified schematic; quality–time Pareto; targets: L-tier placement det-s ≤ 0.75× (reuse) and ≤ 0.5× (block-wise); no wall-time parity claim | I6 E2, I3 E7, I5 E6 | P, K | yes (quiet window) | 11-01 |

### 4.5 Statistics policy (harmonized)

- **Unit:** circuit (cell on NSX, clustered by author/project). Paired comparisons on common placements wherever the
  design allows; cross-process comparisons are flagged as non-paired.
- **Estimands are means** (of X, Lw, X + λLw, or log1p X for GMRs). CIs: percentile bootstrap, 10,000 resamples, by
  circuit (author-clustered on NSX). Tests: paired t or sign-flip permutation on the mean. Wilcoxon signed-rank only as
  a robustness column with the zero count; Hodges–Lehmann and pseudo-medians are not used for inference.
- **Failures** (certificate failure at every rung, timeout, parser reject, undecided) count by ITT: rank-based test with
  failures ranked worst, plus bounds (failure imputed as 0 and as the circuit maximum); complete case only alongside.
- **Families and multiplicity:** Holm within each pre-registered family (I3 P/N/B/H; I5 H1–H3; I8 H4 pair; I4 H1/H2);
  primary comparisons unadjusted.
- **Margins (each tied to one question):** I3 label decision δ_X = 0.269, δ_L = 0.213 (pooled AG, n = 180; from
  ANCHOR's own seed blocks); I6 E3 non-inferiority +0.5 mean crossings and +0.5 label symbols; I8 δ_verified = 0.03,
  τ-b ±0.10, label-style ΔF1 ≥ 0.05, rule compliance 0.90/0.80, ingest 0.85, activity 25%; I4 SESOI ±10% time and
  ±8 pp accuracy; I1 G4 thresholds 40 px / 4 px, G2 6 px and 3:1.
- **Rates:** Clopper–Pearson (mutation false accepts), Wilson (verified rates); deterministic properties stated as
  lemmas (I2 Lemma 1/2, I6 feasibility lemma), not estimated.
- **Reporting:** means with CIs, better/worse/zero counts, identical-drawing counts; "n.s." always with a CI, never
  "no effect"; "undecided counts as not verified" footnote in every table.

### 4.6 Pre-registration text for the locked test set (to be copied to `prereg/NSX_v1.md`; anonymized)

> **Title.** NSX-v1: a locked new-source evaluation of netlist-to-schematic generation (round 3).
>
> **Registration.** Anonymized OSF registration with an embargoed view-only link, or a hash-only commitment (the paper
> cites the SHA-256 of this document; the de-anonymized registration follows acceptance). Registered before the
> manifest is unsealed. Part A (development-exposed analyses fixed on 2026-10-14) is summarized at the end.
>
> **1. Aims.** Test once, on human-drawn open-PDK schematics that were never used in development: (i) whether the frozen
> framework ingests real PDK netlists and preserves and independently verifies them; (ii) whether its readability
> advantage over the strongest zero-LLM label control and over prior generators holds without title, description or
> meaningful names; (iii) how its drawings agree with the designers' own drawings; (iv) whether the component
> attribution found on development sets replicates.
>
> **2. Frozen artefacts.** Method tag `v3-method-freeze` (commit hash and tarball SHA-256 appended), evaluation tag
> `v3-eval-freeze` (reader, metrics, condition builders, analysis script `analyze_v3.py`, netgen setup). Selection
> configuration `configs/reader_cost.json` "published" (0.3 × n_labels; convention term weight 10, stated as house
> style). LLM `claude-sonnet-5`, temperature 0, sample ids {0, 1, 2}, model fingerprint logged per call (a silent model
> change invalidates the run). Label gate `g_free`; candidate pool = labels at seeds 0, 1, 2 + unlabelled seed 0; rule
> L1 (labels affect routing only); `canonical_order` placement; CP-SAT deterministic time 10, 2 workers,
> `PYTHONHASHSEED=0`. Timeout 1800 s per cell and method (a timeout is a failure). **Headline zero-LLM control C\*** =
> the member of Family P {topo_s, R3_s, cong_s, greedy_s_cap} with the lowest mean frozen selection score on the
> post-freeze AG-dev S–L run (ties: fewer evaluations, then this order); its identity is appended, dated, before
> unsealing.
>
> **3. Population and sampling.** Candidates: non-testbench xschem `.sch` cells in permissively licensed public
> repositories (licence SPDX recorded; repositories without a licence excluded), pinned at the last commit before
> 2026-10-14T00:00Z; cells containing standard cells excluded; eligibility 4–45 primitive symbol instances for flat
> cells (≤ 80 flattened devices for hierarchical cells) and ≥ 2 MOS, counted by toolchain-free scripts that import
> nothing from the method code. `projects.json` and `candidates.json` and their SHA-256 are published at time T1.
> Randomness ρ = drand quicknet randomness of round R = ceil((T1 + 86400 − 1692803367) / 3) + 1 (chain
> 52db9ba7…e971, period 3 s). Development split: projects ordered by SHA256(project_id ‖ ρ ‖ "dev"); the first 15% form
> NSX-dev-B. A ceiling pool of ≤ 10 cross-author near-duplicate pairs is set aside before sampling. Test sample from the
> remaining projects with seed SHA256(candidates_sha256 ‖ ρ ‖ "test"): PDK {sky130, sg13g2} × tier {S ≤ 10, M 11–25,
> L 26–45 primitives} × 8 = 48 flat cells, plus ≤ 8 hierarchical cells. Caps: ≤ 2 cells per project, ≤ 4 per author.
> Under-filled strata take all their cells; the deficit moves to the same tier of the other PDK, then to the adjacent
> tier (moves reported). The manifest is encrypted (AES-256, custodian-held passphrase) and its plaintext SHA-256 is
> published before the method freeze.
>
> **4. Conditions.** C-raw (primary): simulation-mode netlist without title, comments, paths and PININFO (directions
> as structured top ports), top cell `top`, subckts `cell_<k>`, device lines shuffled, auto-numbered instance names
> renumbered within their letter class. C-anon: C-raw plus every non-rail net renamed `n<k>`, devices `<letter><k>`,
> typed rails kept. C-desc (secondary): C-raw plus one README-derived sentence written blind before any run and stored
> in the sealed manifest. C-hier (descriptive): hierarchical cells with per-instance parameter binding.
>
> **5. Methods.** ANCHOR; C\*; Rules-BoN and Rules-BoN+L (legacy pool); Family P and N members; trivial label policies
> (none, all admissible nets, admissible nets with ≥ 3 pins; all name-admissible nets on C-raw only); Weave
> (polarity-safe input for readability, true input for fidelity); ELK (RIGHT, K = 1 and K = 4). Factorial cells for
> §6.4: placement {anchor, elk_slot} × orientation {none, heuristic+local} × router {anchor, external = libavoid if it
> was certified on ≥ 90% of AG-dev by 2026-10-24, else ELK interactive}.
>
> **6. Hypotheses and outcomes.**
> 6.1 *R1 ingest coverage (primary):* accepted / attempted cells per PDK × tier by intent-to-treat. "ANCHOR ingests
> real open-PDK netlists" is claimed only if the author-clustered lower 95% bound is ≥ 0.85.
> 6.2 *H2 (C-raw, primary):* mean per-cell X + Lw (crossings plus wire-replacing label symbols), ANCHOR vs C\*; one-sided
> superiority at α = 0.05 (author-clustered sign-flip permutation, 10,000 draws), reported with the two-sided 95% CI;
> X and Lw also reported separately. Non-inferiority of the `verified` rate with δ = 0.03.
> 6.3 *H3 (C-anon):* the H2 contrast and the C-raw − C-anon interaction, tested only if ≥ 25% of cells have a selected
> ANCHOR drawing that differs from C\*'s (placement hash or label set); otherwise reported as "not testable: the LLM
> channel is inactive without names". If H3 is null while H2 is positive, the paper states that the contribution
> depends on meaningful names.
> 6.4 *Attribution (primary family, Holm over 3):* H1 router anchor vs external; H2′ placement anchor vs elk_slot;
> H3′ orientation heuristic+local vs none; outcome log((1+X_a)/(1+X_b)) by ITT with bounds.
> 6.5 *Designer agreement:* mean Kendall τ-b (mean of axes; exact chance 0 under own-slot permutation) vs the accepted
> designer drawing, ANCHOR vs C\* by TOST at ±0.10; ANCHOR vs Weave and vs ELK (Holm over 2); each method's own-slot
> permutation p-value; reported as absolute, chance, ceiling (with CI) and ratio to the ceiling if ≥ 6 verified
> ceiling pairs exist, otherwise as between-method contrasts only.
> 6.6 *Secondary:* fidelity among accepted cells (`exact_topo`, `exact_bound`, `exact_attr`, `verified` at L2 for every
> method; independent L1 for ANCHOR via xschem's netlister and netgen); X + Lw and crossings vs Weave/ELK; ARI,
> pin-geometry mirror-pair F1, terminal-order agreement; label-style F1 on C-anon next to every trivial policy and the
> designers' own density (computed only with ≥ 20 designer label nets in ≥ 10 cells; "designer-like" only if ΔF1 ≥ 0.05
> over the best trivial policy and the best zero-LLM control with a bootstrap lower bound > 0); per-rule designer
> compliance (a rule is a "designer convention" only if compliance ≥ 0.90 and the lower bound ≥ 0.80, evaluated with
> annotated structures); strata PDK, tier, novelty (isomorphic/near/novel vs development), class seen/unseen,
> post-cutoff (descriptive).
>
> **7. References and quality screen.** Reference = repository netlist, layout-extracted netlist, and xschem
> re-netlist under the pinned PDK; disagreement → `ref_inconsistent`, not used as exactness evidence. A reference
> drawing is accepted if the reader's extraction equals xschem's on topology, device class, W, L, nf, m/mult and pin
> coordinates, `wired_pin_share` ≥ 0.5, and two blind raters give a mean ≥ 3/5 ("acceptable in a design review").
> Hierarchical cells are excluded from §6.5.
>
> **8. Analysis rules.** Author-clustered bootstrap (10,000) and sign-flip permutation; Holm within each family;
> rejects, timeouts and undecided verifications are failures under ITT, with denominators per stratum; paired geometric
> tests use cells where both methods drew, with excluded counts reported; no equivalence claim from a non-significant
> difference; NSX is too small for non-inferiority at the AG label margin, so the label decision on NSX is reported
> with CIs only.
>
> **9. Deviations.** Any fix after unsealing is reported as a separately labelled re-run, never a replacement. A leak of
> the manifest to method developers is recorded as a protocol deviation.
>
> **10. Exposure statement.** During the survey the team saw repository and cell names and device counts, not drawings
> or results; the sample was drawn mechanically from a hashed list with a public beacon after the list was published.
>
> **Part A (development-exposed, fixed 2026-10-14).** Label decision on pooled AG S–L (I3 §7: Families P/N/B/H, C\*
> rule, δ_X = 0.269, δ_L = 0.213, outcomes N/S/T/T′/I in that order, three placement seed blocks); factorial on AG-dev,
> AG-test and ALIGN core labelled exploratory; drop-one ablations reported only on circuits that contain the
> structure; label-weight sweep reported as a sweep.

---------------------------------------------------------------------------------------------------------------------

## 5. Timeline, budgets, MVP and cut list

### 5.1 Day by day (weekends are agent working days; human gates avoid them where possible)

| Date | Engineering | Evidence / compute | People, decisions, gates |
|---|---|---|---|
| **10-13 Tue** | Round-3 analysis and review loops for I1–I8 | pilots (I3 groups A/B/abl/X, I5 factorial under the I2 v3 prototype, I2 rescoring of 3,693 drawings) | — |
| **10-14 Wed** | Final designs I1–I8; this integrated plan | — | **User decisions batch 1 (§6.1, blocking)**; ethics/IRB exemption request filed; `nsx_tools` mirroring with retries starts; OSF project created |
| 10-15 Thu | **WP0 skeleton**; WP-B numbers/Canon; WP-H `roles.py`; WP-F config/registries; WP-J `labels.py`/`search.py` port from pilots; WP-L E0 promotion, `comprehension.py`; WP-I enumerate/count/dedup | toolchain env install on pw-server (if approved); libavoid install trial | ethics filing confirmed |
| 10-16 Fri | WP0 merged (`r3-skeleton`); WP-A lexer/ledger/title policy; WP-C `names.py`/`railspec.py`; WP-D reader decoding; WP-K schema-3 pipeline skeleton | — | **G0** toolchain + mirroring approved, ethics filed; **T1** candidate hashes published |
| 10-17 Sat | WP-B Canon/numbers merged (unblocks WP-A params); WP-H joint selection; WP-E xschem env + symbol conformance | blind xschem netlisting of P0 + NSX-dev-B + all candidates | **G1** beacon round reached → dev split, sample, **sealed manifest hash published** |
| 10-18 Sun | WP-A grammar table; WP-B `full` graphs, pseudo-nets; WP-F route hooks, `contact_audit`; WP-J `place_for`/`realize_checked`; WP-L router toggle, `stimuli.py` prototype | — | — |
| 10-19 Mon | **IR fields + ledger merged**; WP-E `write_spice`/`NameMap`, `topology_view` at 4 sites (via WP-J); WP-P lemma/witness/compaction; WP-G realize skeleton; WP-I `make_condition`, opaque names | I3 suite green on the round-2 engine | — |
| 10-20 Tue | WP-C `binding.py` core; WP-D `extract_drawn`; WP-H `hierarchy.py`; WP-V ngspice harness, conformance corpus frozen | — | **G2** xschem netlists ≥ 80% of P0/dev/candidates in both PDKs (else sky130 only) |
| 10-21 Wed | WP-A params evaluator, precedence, flatten; WP-B `display.py` API; WP-D object writer; WP-K metrics; WP-I designer metrics; WP-L `make_tasks`, study page | — | annotation campaign starts on decrypted NSX cells (annotators only) |
| 10-22 Thu | **Verifier API freeze** (`verdict.py`, `graph.verify`, `binding.verify_file`, `rail_text`, `implied_bulk`); WP-H `containers.py` | — | — |
| 10-23 Fri | Hooks merged (gate = verified, ladder via `verify_file`, score config, toggle, `prompt_netlist`, `g_free`, roles, cache) | **R-1, R-2** regression gates | **G-C3** R3 selector to WP-L; **G-cal** decision (≥ 24 editor items) |
| 10-24 Sat | WP-G containers/hports; WP-P block-wise H vs FC | **libavoid gate** (≥ 90% AG-dev certified); I6 E4(d)-lite + E4(f1) on AG-dev (≥ 30 circuits, 3 seeds) → container placement and L1 confirmation; ALIGN canary run in deliverable mode | **OSF study pre-registration posted** (recruitment may start after it) |
| 10-25 Sun | Integration day 1: nightly full suite; WP-A directives/includes/black boxes complete | R-3 | — |
| 10-26 Mon | Integration day 2: WP-E `read_asc` + WP-I loaders/manifests merged; LTspice core/flagged sets fixed; WP-K method registry | R-4, R-5 | — |
| **10-27 Tue** | **Renderer/style freeze** (`v3-render-freeze`): display rule, railspec, AG legend, deliverable mode; `profile='r3'` defaults flipped | I4 stimuli generated once; acceptance suite green (minus superseded) | OSF amendment with stimulus hashes; **G3** ingest coverage on NSX-dev-B ≥ 0.85 per PDK (else NSX descriptive) |
| **10-28 Wed** | **`v3-method-freeze`** | E0 guards (cache 90/90, replay 12 circuits); **re-run block 1**: AG-dev S–L × {ANCHOR, Families P/N/B/H, Rules-BoN(+L), none} × 3 seed blocks; baselines; R1 factorial on AG-dev starts | study pilot N = 3–4 (if ethics determination received) |
| 10-29 Thu | WP-E `reverify`/CLI; WP-V operator list frozen | AG-dev XL; ALIGN and LTspice C-raw (new LLM calls ≈ 91 × 3); R1 on AG-test and ALIGN core; S2 invariants | annotation continues |
| **10-30 Fri** | **`v3-eval-freeze`** | **C\* fixed** from AG-dev → appended to NSX pre-registration; NSX pre-registration final | **unseal**; main study collection opens (to 11-12) if approved |
| 10-31 Sat | — | **NSX one-shot runs** start (C-raw, C-anon, C-desc); AG-test S–L label suite (3 blocks); AG `anon_raw`/`anon_test_raw` (270 calls); AG-test C-raw (90 calls) | — |
| 11-01 Sun | — | **Certificate go/no-go** (netgen agreement on the frozen V3 subset); **T1 isolated runtime** in a reserved quiet window | — |
| 11-02 Mon | **`v3-io-freeze`** (xschem writer, `reverify`, CLI, `simcheck`) | V5 xschem re-netlisting + ngspice simulation; V3 editor harness (E4a) | — |
| **11-03 Tue** | — | **Label decision** (outcome N/S/T/T′/I) → title/abstract branch and default configuration; R1 analysis (Shapley; dev sets) | user informed of the branch |
| 11-04 Wed | — | NSX netgen L1/L2; G4 designer agreement (ceiling if ≥ 6 pairs); S1 if annotations complete | — |
| 11-05 Thu | — | **G5** NSX one-shot complete (ITT denominators); L3 sweep; H1 VLM battery (if approved); L4 activity check | — |
| 11-06 Fri | WP-M: RESULTS_v3 tables frozen; method and setup sections; round-2 relabelling | V4 generator-level fidelity complete | — |
| 11-07 Sat | WP-M: results, related work (delta table), limitations; figures | V3/V5 complete | — |
| **11-08 Sun** | **G6 abstract fixed** (variant A NSX complete / B descriptive); claims audit | — | — |
| 11-09 Mon | abstract polish; internal "kill-argument" review; anonymity check of pre-registration links | — | — |
| 11-10 Tue | buffer; abstract final | — | — |
| **11-11 Wed** | **ABSTRACT SUBMISSION** | — | — |
| 11-12 Thu | full draft v1 | — | study collection closes (N ≥ 16 → pre-registered analysis; else descriptive pilot) |
| 11-13 Fri | human-results section per pre-written branch | study analysis exactly as pre-registered (G-pc first) | — |
| 11-14 Sat | draft v2; figures final; artefact manifest (licences, manifests, download scripts) | — | — |
| 11-15 Sun | claims-vs-evidence review pass and fixes | — | — |
| 11-16 Mon | page fitting; reproducibility appendix; README/THIRD_PARTY | — | — |
| 11-17 Tue | final audits (numbers ↔ RESULTS_v3, citations, anonymity, AI-use disclosure) | — | — |
| **11-18 Wed** | **PAPER SUBMISSION** | — | — |

### 5.2 Compute and API budget

**Compute (pw-server, 40 cores, shared; observed load 15–143):**

| Block | Worker-hours | Wall (10–16 workers) | Window |
|---|---|---|---|
| Coordinated re-run in deliverable mode: AG-dev 107, AG-test 90, AG anonymized 90, ALIGN 37, LTspice 54 × {ANCHOR, C\*, Rules, Rules-BoN, Rules-BoN+L, ELK K1/K4, Weave ×2} | ≈ 120 | ≈ 12–15 h | 10-28 → 10-31 |
| I3 label suite (Families P/N/B/H, 3 seed blocks, AG S–L; XL/ALIGN capped) under L1 | ≈ 24 | ≈ 3 h | 10-28 → 11-02 |
| I5 factorial (≈ 15k realizations, 1.4k CP-SAT solves) + NSX factorial cells | ≈ 60 | ≈ 6 h | 10-28 → 11-03 |
| I8 NSX one-shot (≤ 56 cells × conditions × methods) + netgen | ≈ 40 | ≈ 3 h | 10-31 → 11-05 |
| I6 S1–S3, R2 structure ablations, T1 (exclusive quiet window ≈ 1 day) | ≈ 30 | ≈ 4 h + 1 quiet day | 10-29 → 11-04 |
| V-series harnesses (mutation suite, ngspice, xschem renetlist, editor harness, SVG calibration on the hub) | ≈ 25 | ≈ 4 h | 11-02 → 11-07 |
| I4 stimuli, rescoring | ≈ 5 | — | 10-27, 11-02 |
| **Total** | **≈ 305** | **≈ 4 server-days at 10–16 workers + 1 quiet day** | |

Reserve 10–16 workers 10-28 → 11-05 and one quiet day around 11-01 (I5 D8, I6 E2, I3 E7). Wall times under load are
never used for cost claims; det-s and single-job timings are.

**API (ledger list prices, `llm.py` PRICES; Sonnet 5 $3/$15 per M tokens, GPT-6-astra $5/$40, Opus 5.5 $5/$25):**

| Item | Calls | Estimate |
|---|---|---|
| ALIGN + LTspice under C-raw (opaque names) × 3 sample ids | ≈ 275 | ≈ $10 |
| NSX planner calls (C-raw, C-anon, C-desc × 3) | ≈ 340–500 | ≈ $15 |
| AG C-anon arms (90 × 3) + AG-test C-raw (90) | 360 | ≈ $8 |
| 4 ALIGN VCOs (declared deviation) | 4–12 | < $1 |
| Optional: X2b title effect (520); I3 options (seed-block re-samples 180, conv_s-prompted 90, k-sample 360, full-netlist 90) | ≤ 1,240 | ≈ $25 |
| **LLM subtotal** | | **≈ $35 (≈ $60 with options; cap $75)** |
| I4 VLM task battery + L-tier and ALIGN ≤ 45 read-back (2 readers) | ≈ 2,200 | ≈ $110 (cap $150) |
| I1 value read-back/preference on D+L drawings (ALIGN + LTspice) | ≈ 1,500 | ≈ $100–150 |
| I2 re-evaluation of changed ALIGN and bulk-only drawings | ≈ 200 | ≈ $20 |
| **VLM subtotal** | | **≈ $230–280 (cap $350)** |

### 5.3 Minimum viable version at the deadline

**Ships for 11-11 / 11-18:**
- Contract: schema 3 with `exact_topo`, `exact_bound`, `interface_complete(_native)`, `exact_attr`, `verified`,
  `visible_full`, `verify_level`; name-pinned engine; railspec incl. AG legend; attribute layer, directives box,
  distinguish + legend, G1–G6; attribute claims on ALIGN 33 (+ VCOs if parsed) and LTspice core 46 (+ K circuits if
  their tests pass before the freeze); AG attribute-N/A.
- Front end: strict subset with ledger and rejections; `.global`; hierarchical parameter binding; `read_asc` with
  values and K; manifests.
- EDA: `write_spice` with name map; **xschem native target with its own netlister** (io-freeze 11-02); `n2s reverify`.
- Engine: profiles; rule L1; `canonical_order`; explicit roles; conflict-free recognition; lemma symmetry; hierarchy
  (containers if Tier 2 lands, else metadata); WL-pruned VF2; placement cache.
- Labels: `g_free`; Families P/N/B/H; C\*; pooled AG decision; backbone/caption replays.
- Attribution: factorial core (P × O × R with libavoid or elk_ia) + Repr/Labels/Search blocks on AG-dev, AG-test,
  ALIGN core; primary family confirmatory on NSX.
- Generalization: NSX-v1 C-raw/C-anon/C-desc; AG C-anon; ALIGN/LTspice C-raw; designer agreement; leakage audit.
- Readers: E0 trade-off with CIs; name-anchored rescoring; VLM battery if approved; study as pilot unless N ≥ 16; no
  comprehension claim in the abstract.
- Runtime: per-tier isolated measurements; claims ≤ 45 devices.

**Deferred (full version):** hierarchical routing, `place_hier`, collapsed block page, ELK + hierarchy baseline;
LTspice/KiCad writers; typed drawing of B/S/W/J/Z/T; full ECO (parameter-only ECO is a stretch utility); full Spectre,
`.if/.func`, POLY; gf180 and XL NSX strata; equivalence-powered human study (N ≥ 48), T4/T5/T6 tasks, calibrated label
weight; xschem-edited files (E4b); nfin oracle.

### 5.4 Cut list if late (in this order; consequence for claims in brackets)

1. Human study main collection → pilot/protocol only [no human result; already no comprehension claim].
2. I4 calibration block B (H3) → full study [exchange rate unresolved, published weight stays].
3. I3 optional live calls, X2b title effect [no causal title estimate; association reported].
4. Containers (I6 Tier 2) → hierarchy as metadata [no container/quotient claims].
5. libavoid → elk_ia only [router sentence names ELK-interactive and its contact diagnosis only].
6. I5 template placer and Repr = label ports [no Hsu & Lin-style template contrast].
7. I1 cut line: polarity-adapted Weave variant, G2 contrast rule, X7 calibration (estimator reported uncalibrated),
   re-runs limited to ALIGN core 21 + LTspice core 46.
8. E4a draw.io-editor harness → scripted mutations only [edit re-verification claim weakened to scripted edits].
9. NSX → descriptive pilot if G0–G3 fail [no confirmatory claim; development-exposed conditions only].
10. xschem native target → I7 floor option [drop "continued in EDA flows" and "independently verified"; positioning
    "editable, visibly faithful drawing with input accounting"].

**Never cut:** I2 binding contract and I1 attribute contract; strict front end with ledger; relabelling of round-2
claims; title-leak fix and opaque names; `g_free` matched-pool label controls with C\*; the factorial core with at
least elk_ia; the leakage/exposure audit table.

---------------------------------------------------------------------------------------------------------------------

## 6. Decisions that need the user, and risks

### 6.1 Decisions (recommended default in bold; "accept defaults" lets every package proceed)

**Blocking, by 10-16:**

| ID | Decision | Default | From |
|---|---|---|---|
| D-1 | Tooling on pw-server: user-space conda env from litex-hub (xschem 3.4.4, netgen 1.5.272, ngspice, magic 8.3.465, open_pdks sky130a 1.0.471) + IHP-Open-PDK git clone at a pinned tag; libavoid-js (npm, LGPL, separate Node process); optional `pip install asg`; statistics via R lme4/lmerTest export or statsmodels in the n2s env | **approve all; no Docker** | I7 D1, I8 D1, I5 D1/D2, I2 D5, I4 D6 |
| D-2 | Mirror ~60 public repositories at pinned SHAs + ALIGN-public at a pinned SHA (designer constraints, annotator); licence policy; artefact redistribution (cell files with licences vs manifests + download scripts) | **approve; manifests + scripts where licences are unclear** | I8 D2/D11, I6 D7 |
| D-3 | Ethics/IRB exemption filing now; run a human study before the deadline (16–24 analog designers 10-30 → 11-12, compensation; pilot 3–4) | **file now; run only if the determination arrives by ~10-28; otherwise protocol only** | I4 D1/D8, I8 D9 |
| D-4 | Freeze dates: render 10-27, method 10-28, evaluation ≤ 10-30, I/O 11-02, manifest seal ≈ 10-17; custodian of the sealed manifest | **as listed; custodian = you** | I8 D3, I7 D2, I6, I3 |
| D-5 | Pre-registration venue | **OSF anonymized embargoed registration (hash-only as fallback)** | I8 D10 |
| D-6 | Method changes for round 3 (all declared in the paper): rule L1; `g_free` gate; `canonical_order`; declared rail mode default (name-free only for invariance claims); R4 rail rule removed, R2 gated on parsed DC values; legacy hint freeze for prompts; one-partner recognition with banks; container placement H (confirmed on AG-dev 10-24); published label weight 0.3 and convention weight 10 kept; today's pool shapes | **adopt all** | I6 D1–D5, I8 D4–D6, I3 D6, I4 D4, I5 D9 |
| D-7 | People: 2 annotating designers (≈ 55 h: I6 gold 40 circuits/20 double + rail audit, NSX structures, optional I4 T3/T5); 2 reference-quality raters (≈ 10 h); 2 redraw designers (≈ 16 h); class labeller + second rater; all blind to tool outputs | **recruit; if unavailable, S1 and the ceiling become descriptive** | I6 D6, I8 D9, I4 D8 |
| D-8 | API budget caps | **LLM $75, VLM $350** | I4 D5, I1 D10, I2 D4, I8 D7, I3 D7 |
| D-9 | Result schema: drop `exact_strict`/`exact_nobulk`/`ports_named` in schema 3 with a schema-2 shim (I2), or keep them as unchanged-meaning aliases (I1) | **drop (I2)** | I1 D1, I2 D2 |
| D-10 | Server capacity: 10–16 workers 10-28 → 11-05 and one quiet day for runtime | **reserve** | I5 D8, I3 D9 |

**By 10-23/10-24 (gates are automatic; confirm the defaults now):** AnalogGenie ground **D1(b) legend for tables, (a)
named glyphs for new inputs/export** (I2 D1); display **distinguish + legend**, Spectre `M` = mega, expression display
with checked value cache (I1 D2–D4); **deliverable mode primary**, value-off as continuity column (I7 D5); selection gate
**`verified ∧ exact_full ≠ False`** with ownership/collision as hard-term penalties (I1 D5); Weave **true input for
fidelity, polarity-safe for readability, native in appendix** (I1 D7, I5 D6); `.function` circuits flagged, **core 46**
(I1 D6); benchmark membership **+4 VCOs (new calls declared), LTspice values/K, Weave fix** (I7 D4); `verified`
requires visible instance names (**yes**, `exact_bound_nets_only` secondary) (I2 D8); AG completeness relative to the
inferred rule (I2 D9); legacy hidden data reported separately (I2 D3); `title=None` library default (I7 D9);
SESOI ±10% / ±8 pp, ELK positive control, block C = C1 vs C3 (R3) + C2 (I4 D2, D7, D9); block B only if G-cal (I4 D10);
C3/Family P and margins as pre-registered (I3 D1–D3); multi-domain set composition locked with NSX (I2 D6); port
direction glyphs where sources declare directions (I2 D7); scale claim ≤ 45 devices (I6 D10); no hierarchical routing
or ELK + hierarchy baseline before the deadline (I6 D11).

**By 11-03:** title and abstract branch from the label decision and the certificate go/no-go (I3 D4/D5, I5 D3,
I8 D13, I1 D9); default configuration C\* only under outcome N.

**Optional, any time:** LTspice on the Windows hub for an independent `-netlist` reference and `.asy` text windows
(I1 D8, I7 D3); ACM access to the Hsu & Lin full text; anyone with Virtuoso Spice In or SpiceVision (I5 D10); training
cutoffs of claude-sonnet-5, gpt-6-astra, grok-4.6 for the post-cutoff stratum (I8 D8); X2b title-effect experiment
(I8 D7); I3 optional live calls (I3 D7); VLM value read-back E3c(ii) (I7 D6).

### 6.2 Risk register

| # | Risk | Likelihood / impact | Mitigation | Owner |
|---|---|---|---|---|
| 1 | Integration conflicts in shared files (`netlist.py`, `drawio.py`, `extract.py`, `graph.py`, `agent.py`, `realize.py`) | high / high | single-owner matrix (§3.3); WP0 stubs and dataclasses; flags with `profile='r2'`; daily ordered merges; nightly R-1…R-5 | integrator |
| 2 | Freeze slips (front end is the critical path) | medium / high | reject instead of support; cut list §5.4; I/O freeze for serializers; freeze date held | WP-A, integrator |
| 3 | Toolchain approval or GitHub intermittency delays NSX | medium / high | decide D-1/D-2 by 10-16; mirror with retries since 10-14; sky130-only fallback; G-gates | WP-I, user |
| 4 | People unavailable (annotators, raters, designers) | high / medium | abstract independent of study and NSX; S1/ceiling descriptive fallback; study as pilot | WP-N, user |
| 5 | Label decision returns T or I (predicted) | high / medium (framing) | pre-written branches; C\* in every table; LLM leaves the title | WP-J, WP-M |
| 6 | Deliverable-mode text erodes geometric gains or slows routing | medium / medium | distinguish + legend (median 11 characters/device), text blocks outside grid, pitch rung, ALIGN canary 10-24; cost reported (V6) | WP-G, WP-B |
| 7 | "Self-certification" critique (our writer and reader) | high / high | xschem netlister path, netgen oracle, ngspice decks, draw.io SVG export, Weave `verify.js`; "independently verified" only for xschem/netgen | WP-E, WP-V |
| 8 | Stricter contract favours Weave on some sets (bulk-only rails; LTspice values) | medium / low | reported honestly; generator fixed; Weave's attribute/polarity/port losses measured | WP-C, WP-F |
| 9 | Server load breaks determinism or timing | high / medium | pinned solver env; det-s as effort; single-job quiet window; replica checks | WP-K |
| 10 | Prompt changes invalidate cached intents | low / medium | `topology_view` frozen; legacy hints; GUARD C1; offline mode raises; budgeted re-calls only where prompts must change (opaque names) | WP-J |
| 11 | Strict parsing shrinks benchmarks or NSX ingest < 0.85 | medium / medium | generic and black-box dispositions; manifests; ITT; G3 → descriptive | WP-A, WP-I |
| 12 | Recognition/role heuristics wrong on unseen classes | medium / medium | `other` role; gold per class; margins as AUROC; declared rails override; no role claim beyond gold | WP-H |
| 13 | Double-blind exposure via the pre-registration | low / high | anonymized embargoed OSF or hash-only | WP-I |
| 14 | Credibility cost of relabelling round-2 claims | certain / medium | present round 3 as a corrected contract plus measured findings about prior tools; explicit erratum-style sentences | WP-M |

---------------------------------------------------------------------------------------------------------------------

## Appendix — source map

| Plan element | Primary source sections |
|---|---|
| Contract parts T/B/A/R/C/S≡D/V, equivalence policy, levels | I1 §3, §4.3–4.7; I2 §3.1–3.9 |
| Railspec, implied bulk, typed cells, visible-only rule | I2 §3.2, §3.5–3.6; I1 §4.7–4.8; I7 §3 authority rule |
| IR, ledger, identity, opaque elements, directives | I7 §4.1–4.5; I1 §4.2; I8 §4.1–4.2 |
| Roles, structures, hierarchy, containers, lemma | I6 §4.2–4.13 |
| Factorial, registries, Weave/ELK facts | I5 §2.4, §5, §8 |
| Label controls, margins, decision table | I3 §5–§7 |
| Reader study, exchange rates, score decision (a) | I4 §2, §4, §5 |
| NSX lock, conditions, designer metrics, title leak | I8 §2.3, §4, §5, §7 |
