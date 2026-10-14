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


@dataclass(frozen=True)
class Repr:
    """Representation levels of one realization (I5 §5.3, §5.4.6)."""
    rails: str = "stub"             # stub (round 2) | routed | free
    ports: str = "terminal"         # terminal (round 2) | label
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
    bulk_rule: str = "r2"                   # r2 (choose_symbol) | implied_bulk (I2 §3.6 three_terminal_ok)
    port_policy: str = "classify_port"      # classify_port (round 2) | interface (declared ports, direction glyphs)
    writer: str = "r2"                      # r2 (bare mxCell) | object (<object> attribute layer, I7 §4.5)
    # ---- agent, labels, selection (WP-J) --------------------------------------------------------------------------
    llm_rails: bool = True                  # LLM rail roles honoured ('norails' / 'nollmrails' -> False)
    hints: bool = True                      # recognizer hints in the planner prompt ('nohint' -> False)
    caption: bool = True                    # caption in the planner prompt ('nocap' -> False)
    declports: bool = False                 # round-2 'declports' label-eligibility variant
    label_gate: str = "g_name"              # g_name (agent.py L140-142) | g_free (I8 D4; frozen in the method)
    prompt_guard: bool = False              # I8 E1: agent.prompt_netlist refuses non-opaque circuit names
    gate: str = "r2"                        # ladder/selection gate: r2 (graph.equivalent strict) | cert (verified)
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


R2 = EngineConfig()

R3 = EngineConfig(
    profile="r3",
    symmetry_protocol="i6",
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
}


def apply_flags(cfg: EngineConfig, tokens) -> EngineConfig:
    """Apply N2S_ABL tokens in order. Unknown tokens become generic `flags` (forward compatible)."""
    toks = tuple(tokens)
    extra = set(cfg.flags)
    for t in toks:
        fn = ABL_FLAGS.get(t)
        if fn is None:
            extra.add(t)
        else:
            cfg = fn(cfg)
    return dataclasses.replace(cfg, flags=frozenset(extra), abl=tuple(cfg.abl) + toks)


__all__ = ["ConvWeights", "RouterConfig", "Repr", "EngineConfig", "R2", "R3", "profile", "apply_flags", "ABL_FLAGS",
           "PROFILES_KNOWN"]
