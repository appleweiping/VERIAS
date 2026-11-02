"""Engine configuration: one frozen record per run, with named profiles (WP0; ROUND3_PLAN.md §2.1 item 7, §3.1).

Rules
  * ``EngineConfig()`` == ``profile('r2')`` describes the round-2 engine exactly (the values equal the constants
    hard-coded in place.py / route.py / realize.py / agent.py at HEAD d107a95). The round-2 code does not read this
    module yet; every work package that turns a hard-coded behaviour into a switch reads its field from here and must
    keep ``profile='r2'`` bit-identical (regression gate R-3).
  * ``profile('r3')`` switches on the round-3 method changes. Its values are the decided targets of the issue designs;
    a field takes effect only when its owner work package implements it (until then r3 == r2 for that behaviour).
  * Every behavioural change is a field. Changes that are not modelled yet (in particular the METHOD_V3 components,
    being designed now) travel as generic named switches in ``flags`` and key/values in ``params`` and become typed
    fields once their design is frozen; ``from_env`` puts unknown ``N2S_ABL`` tokens into ``flags``.
  * ``from_env`` maps the legacy ``N2S_ABL`` flags (I5 §5.3; pinned by
    tests/round3/test_I5_component_attribution.py::test_engine_config_maps_every_ablation_flag) and the solver
    environment variables. Semantics changed by I5: ``noflip`` now removes all gate-side selection
    (gate_side='none'); the round-2 Table-IV 'noflip' arm (only the local flip search off) is ``noflipls``.

Owners: WP0 creates the module; WP-F owns behaviour of the engine fields, WP-C/WP-K add verification/evaluation
fields, WP-J the label/selection fields (§3.3).

WP-F (round 3) additions
  * ``EngineConfig.active(cfg)`` is the one way an engine module obtains its configuration: the explicit argument when
    given, else ``from_env()`` (profile from N2S_PROFILE, N2S_ABL flags, solver and label-gate variables). No module
    reads N2S_* behaviour variables on its own any more (ablation.on stays for the round-2 call sites only).
  * ``EngineConfig.current_label_gate(env)`` = ``from_env(env).label_gate``: the label gate of the active profile with
    the N2S_LABEL_GATE override (fixes the WP0 verifier note: labels.current_gate read the env directly and ignored
    the profile; labels.py should delegate here).
  * METHOD_V3 §3 component rows: one ``N2S_ABL`` token per row, each changing exactly one top-level field
    (``M3_FLAGS``; tests/round3/test_ENG2_config.py). Tokens of the form ``field=value`` (``gate_side=none``,
    ``llm_dir=zsrc``, ``score=published``, ``router.rrr_iters=0``) set a typed field directly; unknown keys go to
    ``params``.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Mapping

PROFILES_KNOWN = ("r2", "r3")


@dataclass(frozen=True)
class ConvWeights:
    """Placement objective weights of Eq. (1) (place.py:175-176, 298); round-2 values, frozen (I5 D9)."""
    order: int = 60
    rail: int = 12
    gnd: int = 6
    stack: int = 8
    sym: int = 40
    hpwl: int = 2
    vspan: int = 3
    port: int = 2
    width: int = 1
    plan: int = 6
    block: int = 3                  # W_BLOCK (LLM plan blocks), place.py:298
    border: int = 4                 # W_BORDER (LLM block order), place.py:298
    rows_from_chain: bool = True    # R sized by the current-flow chain (place.py:161-164)


@dataclass(frozen=True)
class RouterConfig:
    """Router choice and A* costs (route.py:45, 299-342; I5 §5.4.7)."""
    name: str = "anchor"            # anchor | anchor_rrr0 | blind0 | elk_ia | libavoid | native (routers.ROUTERS)
    rrr_iters: int = 4
    cross_cost: float = 10.0
    bend_cost: float = 4.0
    near_cost: float = 0.6
    par_cost: float = 0.8
    junction_rules: bool = True     # route.py:185-202 axis/T-join rules ('nojunction' lifts them)
    tuple_keys: bool = False        # I2 §3.3: (net, kind, index) routing keys instead of route.base_net strings
    region_cost: bool = False       # I6 §4.13: extra cost inside foreign containers
    hier: bool = False              # per-block routing (anchor_v3_fast only; script-level, never in anchor_v3)


@dataclass(frozen=True)
class Repr:
    """Representation levels of one realization (I5 §5.3, §5.4.6)."""
    rails: str = "stub"             # stub (round 2) | routed | free
    ports: str = "terminal"         # terminal (round 2) | label
    # a port net drawn by name labels: 'drop' (round 2/3: the net keeps only its labels, no port terminal) | 'keep'
    # (round 4: one pin of the net takes the port terminal, the others take labels; connected by name, so a native
    # netlister sees the subcircuit pin)
    label_port: str = "drop"
    # round 4 (mentor, 2026-10-19): a port terminal of a wired net never sits on the straight run between two of the
    # net's pins that face each other on one row (a gate bar), so that run stays one straight horizontal wire.
    # False = rounds 2/3 and the frozen round-4 run (the terminal may land on the bar and the wire detours around it).
    port_bar: bool = False
    # round 5 (ALIGN review): rail pins of one row that face the same way (supply pins up, ground pins down) are joined
    # by one straight bus wire carrying one rail glyph, as designers draw a supply line, instead of a glyph per pin.
    # False = rounds 2-4 (a local glyph per rail pin).
    rail_bus: bool = False
    # round 5: a port terminal leaves its net away from the drawing's centre line (a net whose pins all lie left of
    # the device centre gets its terminal on the left, and vice versa), as designers draw Voutn left and Voutp right.
    # False = rounds 2-4 (outputs exit right, everything else left, unless the anchor pin exits sideways).
    port_outward: bool = False
    # round 5: standard-cell instances kept unexpanded ('*n2s:keep') are drawn with their gate / amplifier glyph
    # (symbols.cell_glyph) instead of a pin box; MOS switches gated by a clock phase (phi1, phi2_bar, ...) are drawn as
    # switches (symbols '<kind>_sw3/4'). Both keep the certificate's view unchanged (sub_<cell> pins, MOS pins).
    cell_glyphs: bool = False
    switches: bool = False
    # round 5: a net (or rail connection) left with a single pin after glyph / label placement (a dummy device tied
    # to a rail, a resistor whose other end is a one-pin net) gets a name label at that pin instead of no connection
    lone_labels: bool = False
    # round 6: a port of a net joining two stacked devices (a bottom pin straight above a top pin) is tapped from the
    # middle of the wire between them (the official drawings' output taps), not hung off one of the two pins
    port_tap: bool = False
    # round 6: a MOS whose bulk is tied to its own source (and not implied by a rail glyph) is drawn with the 3-terminal
    # body-tied glyph '*_lt3' (bulk = source to every reader) instead of a bulk wire; primitive cells always do this
    body_source: bool = False
    # round 7: port_outward judges a port's side against the symmetry axis of the mirror pairs its pins belong to
    # (not the centre of the whole drawing, which a bias block beside the core moves), and a port whose net is exactly
    # the two facing gates of one mirror pair (a bias gate bar) keeps its pin on the bar between the gates
    port_axis: bool = False
    # round 7 (rails-fallback): rail_bus draws a row bus only over a run of rail pins with no pin of another net between
    # two of them that leaves the same pin row the same way (pin exits are reserved only 2 cells deep, so a bus over such
    # a pin sits 3+ cells away and closes it in); each run of >= 2 pins gets its own bus, a lone pin its local glyph
    rail_runs: bool = False
    # round 7 (rails-fallback): no row buses at all (a local rail glyph per pin); the tied-device rule of rail_bus stays.
    # Set only by the fallback rung of probe.m3.drawing.draw (ProbeConfig.rail_tees)
    rail_tees: bool = False
    # round 7 (flag glyphio): a port net driven only by an inverter / NAND / NOR glyph output gets its pin on the side
    # that output points to, beyond the net's other pins, at the output's height (realize._glyph_driven)
    glyph_ports: bool = False
    # round 7 (flags logicloop / converge): an inverter / NAND / NOR glyph follows the placement's flipH / flipV (a
    # gate pointing left towards the gate it drives, the lower gate of a latch upside down); False = never mirrored
    gate_flip: bool = False
    # round 7 (generality): a MOS whose drain and source sit on one rail net (a dummy, a MOS decoupling capacitor) is
    # tied to ONE rail glyph like a device whose every pin is on the rail (round 5); gate / bulk elsewhere stay wired.
    # The probe engine uses it to repair a routed rung that failed without it (probe.m3.drawing.draw, flag dsrail)
    ds_rail: bool = False
    # round 7 (generality): a w / l written as a plain number (sky130 micrometres, 'W=0.515') is shown as written, not
    # in SPICE units ('w=515m' reads as millimetres); every other value keeps its SPICE-unit spelling
    size_text: bool = False
    # round 7 (generality): a type-only `.model <m> nmos|pmos|r|c|...` card (the PDK converter's polarity cards) is not
    # repeated in the directives box: the drawn devices of that model carry it (each shows the model, its symbol the
    # kind); a legend line of a model without family-constant keys reads '<model> (<kind>)', without a bare colon
    quiet_cards: bool = False
    # round 7 (generality follow-up, flag railprune): a rail glyph the router could not join to its pins (a tie glyph
    # of a D = S / all-rail device, a per-pin glyph) is removed instead of being named on its own: the pins' piece takes
    # the rail name by a label like every failed piece; False = the glyph stays, unattached or with its own label
    rail_prune: bool = False
    pitch_ladder: bool = True       # agent.PITCH_LADDER retries
    # Round 2 draws every signal net as labels in the last ladder rungs (agent._realize_intent); I5's factorial cells
    # switch it off explicitly to keep L controlled. Default True = round-2 behaviour (I5 §5.3 lists False as the
    # factorial-cell value, not as the engine default).
    label_fallback: bool = True


@dataclass(frozen=True)
class EngineConfig:
    """One engine configuration. Defaults = profile 'r2' (round 2, bit-identical)."""
    profile: str = "r2"
    # ---- placement (WP-P / WP-F) ---------------------------------------------------------------------------------
    conv: ConvWeights = ConvWeights()
    symmetry: str = "hard"                  # hard | soft | off
    symmetry_protocol: str = "r2_retry"     # r2_retry (place.py:333-335 re-solve without symmetry) | i6 (UNKNOWN
    #                                         protocol + CONSTRUCTIVE return, I6 §4.10.2 / I5 §5.4.2)
    gate_side: str = "heuristic+local"      # heuristic+local | heuristic | mirror_only | none | native
    deterministic: bool = True              # N2S_CPSAT_DET (default '1' in round 2)
    det_time: float = 10.0                  # CP-SAT max_deterministic_time (= round-2 time_limit)
    wall_cap_factor: float | None = 12.0    # round 2: max_time_in_seconds = 12 x time_limit; None = no wall cap (I5)
    workers: int = 4                        # place(workers=4) default; N2S_CPSAT_WORKERS overrides (R-5 pins 2)
    islands: bool = True                    # round-2 island_split by label nets; False = rule L1 (I6 §4.10.7)
    auto_bridges: bool = True               # round-2 name-based auto-bridge labels; removed by rule L1
    blocks: bool = True                     # LLM plan blocks / block order honoured ('noblocks' -> False)
    canonical_order: bool = False           # I8 §4.9 / I6 canon.wl_colours order instead of name sorts
    placement_cache: bool = False           # I6 §4.10.7 PlacementCache
    containers: str = "off"                 # off | flat_contiguity | blockwise (I6 §4.10.5; decided 10-24)
    # ---- recognition and roles (WP-H) -----------------------------------------------------------------------------
    recognizer: str = "r2"                  # r2 (recognize.py at HEAD) | r3 (I6 joint selection)
    roles: str = "r2_names"                 # r2_names (name lists + rail_context) | declared | name_free | gold
    # ---- realization, symbols, text (WP-G / WP-B) -----------------------------------------------------------------
    router: RouterConfig = RouterConfig()
    representation: Repr = Repr()
    text_policy: str = "topology"           # topology (round-2 labels) | dl ("distinguish + legend", I1 §4.7)
    rail_text: str = "r2"                   # r2 (realize._place_rail) | railspec (I2 §3.5)
    bulk_rule: str = "r2"                   # r2 (choose_symbol) | implied_bulk (I2 §3.6 three_terminal_ok) | bulk4
    #                                         (every MOS 4-terminal; METHOD_V3 M6 ablation 'bulk4')
    port_policy: str = "classify_port"      # classify_port (round 2) | interface (declared ports, direction glyphs)
    writer: str = "r2"                      # r2 (bare mxCell) | object (<object> attribute layer, I7 §4.5)
    direction_norm: bool = False            # METHOD_V3 M16: mirror the routed drawing so signal flows left -> right
    # ---- METHOD_V3 search backbone and LLM components (WP-H / WP-P / WP-J read them; §3 rows) ----------------------
    place_mode: str = "flat"                # flat (round-2 single CP-SAT / islands) | blockwise (M2, I6 stages)
    align_rows: str = "flow_level"          # M3: flow_level | local (leaf rows; 'm3_localrows')
    arr_slots: str = "mix"                  # M8: mix (4 arrangements x 2 seeds) | zs8 (ZS x 8 seeds = C_struct8)
    zs_slot: bool = True                    # M9: the ZS (Z-src) slot is part of the pool
    moves: str = "on"                       # M10: on | reassign (E_move = 0, evaluations to 6 more arrangements)
    label_stage: str = "on"                 # M12: on | reassign (E_lab = 0, evaluations to the move stage)
    tie_break: str = "semantic"             # M15: semantic | none | prelabel
    decorate: str = "full"                  # M17: full (satellites + bands) | satellites | off
    score: str = "published"                # M13: published (round-2 score, legacy rows) | xl (lexicographic (K, S))
    llm_dir: str = "llm"                    # L2: llm | zsrc
    llm_pairs: str = "on"                   # L3: on | off
    llm_tie: str = "llm"                    # L4: llm | zsrc
    # ---- agent, labels, selection (WP-J) --------------------------------------------------------------------------
    llm_rails: bool = True                  # LLM rail roles honoured ('norails' / 'nollmrails' -> False)
    hints: bool = True                      # recognizer hints in the planner prompt ('nohint' -> False)
    caption: bool = True                    # caption in the planner prompt ('nocap' -> False)
    declports: bool = False                 # round-2 'declports' label-eligibility variant
    label_gate: str = "g_name"              # g_name (agent.py L140-142) | g_free (I8 D4; frozen in the method)
    prompt_guard: bool = False              # I8 E1: agent.prompt_netlist refuses non-opaque circuit names
    gate: str = "r2"                        # ladder/selection gate: r2 (graph.equivalent strict) | cert (verified)
    #                                         | rung0 (rung 0 only under the round-2 gate; METHOD_V3 M14 ablation)
    label_weight: float = 0.3               # agent.score label term (I4 decision (a): published 0.3 x n_labels)
    label_basis: str = "n_labels"           # n_labels (published) | lw (I4 §4.7; configs/reader_cost.json)
    score_text_terms: bool = False          # I1 §3.4: hard term += text_collisions + own_violations
    intent_drop: frozenset = frozenset()    # N2S_DROP: intent keys removed before realization (component ablations)
    # ---- generic switches (METHOD_V3 and anything not modelled yet) ----------------------------------------------
    flags: frozenset = frozenset()          # named boolean switches, e.g. N2S_ABL tokens without a typed field
    params: tuple = ()                      # ((key, value), ...) generic settings; values must be hashable
    abl: tuple = ()                         # provenance: the raw N2S_ABL tokens this config was built from

    # ------------------------------------------------------------------------------------------------ helpers
    def has(self, flag: str) -> bool:
        """True iff the generic switch `flag` is set."""
        return flag in self.flags

    def get(self, key: str, default: Any = None) -> Any:
        """Generic setting `key` from `params`, else `default`."""
        for k, v in self.params:
            if k == key:
                return v
        return default

    def replace(self, **changes) -> "EngineConfig":
        """dataclasses.replace; nested records may be given as dicts of their fields, e.g.
        cfg.replace(router={'rrr_iters': 0})."""
        for name in ("conv", "router", "representation"):
            if isinstance(changes.get(name), Mapping):
                changes[name] = dataclasses.replace(getattr(self, name), **changes[name])
        if "flags" in changes:
            changes["flags"] = frozenset(changes["flags"])
        if "intent_drop" in changes:
            changes["intent_drop"] = frozenset(changes["intent_drop"])
        if "params" in changes and isinstance(changes["params"], Mapping):
            changes["params"] = tuple(sorted(changes["params"].items()))
        return dataclasses.replace(self, **changes)

    def to_dict(self) -> dict:
        """JSON-ready dict (frozensets sorted), for result rows and logs."""
        def conv(v):
            if isinstance(v, (frozenset, set)):
                return sorted(v)
            if isinstance(v, tuple):
                return [conv(x) for x in v]
            if isinstance(v, dict):
                return {k: conv(x) for k, x in v.items()}
            return v
        return {k: conv(v) for k, v in dataclasses.asdict(self).items()}

    def key(self) -> str:
        """Stable short hash of the full configuration (cache keys, result rows). Excludes `abl` (provenance)."""
        d = self.to_dict()
        d.pop("abl", None)
        return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]

    # ------------------------------------------------------------------------------------------------ constructors
    @classmethod
    def profile_named(cls, name: str = "r2") -> "EngineConfig":
        """The named profile ('r2' or 'r3')."""
        return profile(name)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None, profile_name: str | None = None) -> "EngineConfig":
        """Profile (argument, else env N2S_PROFILE, else 'r2') with the legacy N2S_ABL flags and the solver
        environment applied. Unknown N2S_ABL tokens are kept as generic `flags`."""
        env = os.environ if env is None else env
        base = profile(profile_name or env.get("N2S_PROFILE") or "r2")
        toks = tuple(t.strip() for t in env.get("N2S_ABL", "").split(",") if t.strip())
        cfg = apply_flags(base, toks)
        ch: dict = {}
        if env.get("N2S_CPSAT_WORKERS"):
            ch["workers"] = int(env["N2S_CPSAT_WORKERS"])
        if "N2S_CPSAT_DET" in env:
            ch["deterministic"] = env["N2S_CPSAT_DET"] == "1"
        if env.get("N2S_LABEL_GATE"):
            ch["label_gate"] = env["N2S_LABEL_GATE"]
        drop = frozenset(k.strip() for k in env.get("N2S_DROP", "").split(",") if k.strip())
        if drop:
            ch["intent_drop"] = drop
        return dataclasses.replace(cfg, **ch) if ch else cfg

    @classmethod
    def active(cls, cfg: "EngineConfig | None" = None, env: Mapping[str, str] | None = None) -> "EngineConfig":
        """The configuration an engine module must use: `cfg` when the caller passed one, else from_env(env).
        This is the single entry point for behaviour switches (no module reads N2S_PROFILE / N2S_ABL itself)."""
        if cfg is not None:
            if not isinstance(cfg, EngineConfig):
                raise TypeError(f"expected EngineConfig, got {type(cfg).__name__}")
            return cfg
        return cls.from_env(env)

    @classmethod
    def current_label_gate(cls, env: Mapping[str, str] | None = None) -> str:
        """Label gate of the active configuration: N2S_LABEL_GATE if set, else the profile's value ('g_name' under
        'r2', 'g_free' under 'r3'). labels.current_gate() should return this (WP-J request)."""
        return cls.from_env(env).label_gate

    @staticmethod
    def field_names() -> tuple:
        """Top-level field names (for flag audits and result rows)."""
        return tuple(f.name for f in dataclasses.fields(EngineConfig))

    @staticmethod
    def diff(a: "EngineConfig", b: "EngineConfig") -> dict:
        """{field: (a value, b value)} for the top-level fields that differ, provenance (`abl`) excluded."""
        out = {}
        for f in dataclasses.fields(EngineConfig):
            if f.name == "abl":
                continue
            va, vb = getattr(a, f.name), getattr(b, f.name)
            if va != vb:
                out[f.name] = (va, vb)
        return out

    @staticmethod
    def assign(cfg: "EngineConfig", key: str, value: str) -> "EngineConfig":
        """Apply one `key=value` token: a top-level field (`gate_side=none`), a nested field (`router.rrr_iters=0`,
        `conv.order=0`, `representation.rails=routed`), else a generic `params` entry. Values are coerced to the
        type of the current value (bool: 1/0/true/false/on/off)."""
        def coerce(cur, v):
            if isinstance(cur, bool):
                lv = v.strip().lower()
                if lv in ("1", "true", "on", "yes"):
                    return True
                if lv in ("0", "false", "off", "no"):
                    return False
                raise ValueError(f"{key}={v!r}: not a boolean")
            if isinstance(cur, int):
                return int(v)
            if isinstance(cur, float):
                return float(v)
            if cur is None and v.strip().lower() in ("none", "null", ""):
                return None
            if cur is None:
                try:
                    return float(v)
                except ValueError:
                    return v
            return v
        names = {f.name for f in dataclasses.fields(EngineConfig)}
        if "." in key:
            head, sub = key.split(".", 1)
            if head in ("conv", "router", "representation") and hasattr(getattr(cfg, head), sub):
                rec = getattr(cfg, head)
                return dataclasses.replace(cfg, **{head: dataclasses.replace(rec, **{sub: coerce(getattr(rec, sub),
                                                                                                value)})})
        elif key in names and key not in ("flags", "params", "abl", "conv", "router", "representation",
                                            "intent_drop"):
            return dataclasses.replace(cfg, **{key: coerce(getattr(cfg, key), value)})
        params = dict(cfg.params)
        params[key] = value
        return dataclasses.replace(cfg, params=tuple(sorted(params.items())))


R2 = EngineConfig()

R3 = EngineConfig(
    profile="r3",
    symmetry_protocol="i6",
    gate_side="heuristic",           # METHOD_V3 §3.3 / §7.1: _optimize_flips is removed from the r3 profile (M5 keeps
    #                                  the heuristic); 'gate_side=none' is the M5 ablation
    place_mode="blockwise",          # METHOD_V3 M2 (I6 D5: H is the default placer)
    direction_norm=True,             # METHOD_V3 M16
    score="xl",                      # METHOD_V3 M13 / §7.3 D-6 superseded
    wall_cap_factor=None,            # I5 §5.4.4: no wall-clock cap in deterministic mode
    workers=2,                       # I5 §5.3 / R-5
    islands=False,                   # rule L1 (I6 §4.10.7): labels affect routing only
    auto_bridges=False,
    canonical_order=True,            # I8 §4.9
    placement_cache=True,            # I6 §4.10.7
    containers="blockwise",          # I6 §4.10.5 mode H; set to 'off' if containers are not green on 10-26 (§3.4)
    recognizer="r3",
    roles="declared",
    router=RouterConfig(tuple_keys=True, region_cost=True),
    text_policy="dl",
    rail_text="railspec",
    bulk_rule="implied_bulk",
    port_policy="interface",
    writer="object",
    label_gate="g_free",             # plan §2.5 #9
    prompt_guard=True,
    gate="cert",
    score_text_terms=True,
)

_PROFILES = {"r2": R2, "r3": R3}


def profile(name: str = "r2") -> EngineConfig:
    """The named profile. 'r2' reproduces round 2 bit-for-bit; 'r3' is the round-3 method."""
    try:
        return _PROFILES[name]
    except KeyError:
        raise ValueError(f"unknown engine profile {name!r}; known: {sorted(_PROFILES)}") from None


# N2S_ABL token -> change (I5 §5.3 table; legacy round-2 flags kept so old launch scripts stay meaningful)
def _conv(**kw):
    return lambda c: dataclasses.replace(c, conv=dataclasses.replace(c.conv, **kw))


def _router(**kw):
    return lambda c: dataclasses.replace(c, router=dataclasses.replace(c.router, **kw))


def _repr(**kw):
    return lambda c: dataclasses.replace(c, representation=dataclasses.replace(c.representation, **kw))


def _set(**kw):
    return lambda c: dataclasses.replace(c, **kw)


ABL_FLAGS = {
    "noconv": _conv(order=0, rail=0, gnd=0, port=0),
    "noorder": _conv(order=0),
    "norailrow": _conv(rail=0, gnd=0),
    "nostack": _conv(stack=0),
    "noportside": _conv(port=0),
    "nosym": _set(symmetry="off"),
    "softsym": _set(symmetry="soft"),
    "noflip": _set(gate_side="none"),
    "noflipls": _set(gate_side="heuristic"),
    "mirroronly": _set(gate_side="mirror_only"),
    "norrr": _router(rrr_iters=0),
    "nocross": _router(cross_cost=0.0),
    "nojunction": _router(junction_rules=False),
    "norails": _set(llm_rails=False),
    "nollmrails": _set(llm_rails=False),
    "routedrails": _repr(rails="routed"),
    "freerails": _repr(rails="free"),
    "labelports": _repr(ports="label"),
    "noblocks": _set(blocks=False),
    "noislands": _set(islands=False),
    "nohint": _set(hints=False),
    "nocap": _set(caption=False),
    "declports": _set(declports=True),
    # ---- METHOD_V3 §3 component rows (one token -> one top-level field; `field=value` tokens are generic) ----------
    "m3_flat": _set(place_mode="flat"),                 # M2 -> C_flat8
    "m3_localrows": _set(align_rows="local"),           # M3
    "bulk4": _set(bulk_rule="bulk4"),                   # M6
    "onearr8": _set(arr_slots="zs8"),                   # M8 -> C_struct8
    "nozsslot": _set(zs_slot=False),                    # M9
    "moves_reassign": _set(moves="reassign"),           # M10
    "rrr0": _router(rrr_iters=0),                       # M11
    "labels_reassign": _set(label_stage="reassign"),    # M12
    "rung0": _set(gate="rung0"),                        # M14
    "notie": _set(tie_break="none"),                    # M15
    "tie_prelabel": _set(tie_break="prelabel"),         # M15 redesign
    "nodir": _set(direction_norm=False),                # M16
    "nodecorate": _set(decorate="off"),                 # M17
    "satonly": _set(decorate="satellites"),             # M17 redesign
}

# METHOD_V3 §3 rows -> N2S_ABL token (tests/round3/test_ENG2_config.py: each changes exactly one top-level field of the
# r3 profile). M13 ('score=published') and the L-rows are re-selections / field settings, written as `field=value`.
M3_FLAGS = {
    "M2": "m3_flat", "M3": "m3_localrows", "M4a": "noorder", "M4b": "norailrow", "M5": "gate_side=none",
    "M6": "bulk4", "M7": "nosym", "M7soft": "softsym", "M8": "onearr8", "M9": "nozsslot", "M10": "moves_reassign",
    "M11": "rrr0", "M12": "labels_reassign", "M13": "score=published", "M14": "rung0", "M15": "notie",
    "M15b": "tie_prelabel", "M16": "nodir", "M17": "nodecorate", "M17b": "satonly",
    "L2": "llm_dir=zsrc", "L3": "llm_pairs=off", "L4": "llm_tie=zsrc",
}


def apply_flags(cfg: EngineConfig, tokens) -> EngineConfig:
    """Apply N2S_ABL tokens in order. `key=value` tokens set a field (EngineConfig.assign); other unknown tokens
    become generic `flags` (forward compatible)."""
    toks = tuple(tokens)
    extra = set(cfg.flags)
    for t in toks:
        fn = ABL_FLAGS.get(t)
        if fn is not None:
            cfg = fn(cfg)
        elif "=" in t:
            k, v = t.split("=", 1)
            cfg = EngineConfig.assign(cfg, k.strip(), v.strip())
        else:
            extra.add(t)
    return dataclasses.replace(cfg, flags=frozenset(extra), abl=tuple(cfg.abl) + toks)


__all__ = ["ConvWeights", "RouterConfig", "Repr", "EngineConfig", "R2", "R3", "profile", "apply_flags", "ABL_FLAGS",
           "M3_FLAGS", "PROFILES_KNOWN"]
