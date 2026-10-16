"""Historical label-only selector skeleton, RETIRED by METHOD_V3.

The active r3 APIs are n2s.search.arrangement_context/run_arrangement. Their common
label space and zero-LLM greedy label stage are implemented in probe/m3/labels.py
and probe/m3/search.py. The records below preserve the superseded design vocabulary;
these stubs are not dependencies of the supported production path.

Historical specification (WP-J; I3 §6.1-6.3, §6.11; I6 §4.10.7 hier_boundary;
I8 §4.5 g_free; ROUND3_PLAN.md §2.5 #9: g_free frozen in the method, g_name only as a continuity analysis).

F1 - one admissible set: label_space(c, gate, mode) is the only eligibility function; agent.validate_intent and every
control call it. gate=None reads current_gate() (env N2S_LABEL_GATE; default 'g_name' until the method freeze, then
config.EngineConfig.label_gate of the frozen profile).
  g_name: non-rail and recognize.classify_port(n) is not None (round-2 rule, agent.py L140-142)
  g_free: non-rail, >= 2 pin incidences, bulk excluded (I8 §4.5)
  mode 'conv_s': role in CONV_S (structural convention subset); 'conv_name': first-design name space (legacy replay)

WP0 skeleton: constants and the RULES table are data from I3 §6.2-6.3; every function raises NotImplementedError.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

GATES = ("g_name", "g_free")
MODES = ("all", "conv_s", "conv_name")
ROLES = ("sig_in", "bias_ref", "gate_ext", "fb", "chan", "isolated", "clk_named")
CONV_S = ("bias_ref", "gate_ext", "clk_named")      # lines that may be drawn as labels
VIOL_S = ("sig_in", "fb", "chan", "isolated")       # a label there cuts a signal path
BUDGET_RULES = ("none", "k_prompt", "k_fixed", "k_llm", "sym_llm", "cap")
SELECTORS = ("greedy", "greedy_pa", "beam", "oracle", "greedy_cap", "local_search", "cong", "greedy_dx", "rule",
             "topo", "llm", "llm_s", "llm_ls_s", "llm_ls_all", "llm_k", "hier_boundary")


@dataclass(frozen=True)
class RuleSpec:
    name: str                 # R1, R2, R3, R4, R5, R_prompt, topo_s
    classes: tuple            # name classes (empty for topo_s)
    a_priori: bool            # False for R4 (fitted to LLM outputs)
    source: str


RULES = {r.name: r for r in (
    RuleSpec("R_prompt", ("bias", "clk", "in", "out"), True, "agent.py L59 literal 'externally named nets (bias, "
             "clock, port)'"),
    RuleSpec("R3", ("bias", "clk"), True, "agent.py L41 examples '(bias lines, clocks)'"),
    RuleSpec("topo_s", (), True, "I3 §6.3 structural convention space (name-free with use_names=False)"),
    RuleSpec("R2", ("in", "bias", "clk"), True, "run_bench.py L91 round-2 rule without its threshold"),
    RuleSpec("R4", ("bias", "clk", "other"), False, "analysis stage: post hoc (R4 = L on 66/90 AG-test)"),
    RuleSpec("R5", (), True, "whole space (reference)"),
    RuleSpec("R1", ("in", "bias", "clk"), True, "run_bench.py L84-92 legacy heuristic_labels (fan-out >= 3)"),
)}


@dataclass
class LabelDecision:
    nets: list                        # chosen S (subset of label_space(c, gate, mode))
    selector: str = ""
    gate: str = "g_name"
    mode: str = "conv_s"
    budget_rule: str = "none"
    llm_budgeted: bool = False        # True iff the budget uses the LLM's output
    n_evals: int = 0                  # requests incl. cache hits and the final pool
    n_placements: int = 0
    llm_calls: int = 0
    llm_latency_s: float = 0.0
    wall_s: float = 0.0
    drawn_labels: list = field(default_factory=list)
    drawn_wire: list = field(default_factory=list)
    rollbacks: list = field(default_factory=list)
    auto: list = field(default_factory=list)
    struct_violations: list = field(default_factory=list)   # drawn_wire nets with role in VIOL_S
    raw_llm_nets: list | None = None
    trace: list = field(default_factory=list)              # (S, seed, score, X, Lw) per search step


def current_gate() -> str:
    """The method gate: env N2S_LABEL_GATE, default 'g_name' until the freeze (I3 §6.3)."""
    return os.environ.get("N2S_LABEL_GATE", "g_name")


def label_space(c, gate: str | None = None, mode: str = "all", rails=()) -> list:
    """Sorted admissible label nets under a gate and mode (F1)."""
    raise NotImplementedError("WP-J: labels.label_space (I3 §6.3)")


def struct_roles(c, st=None, use_names: bool = True) -> dict:
    """{net: role} from device-pin incidences (ROLES); MOS bulk and rails excluded (I3 §6.3)."""
    raise NotImplementedError("WP-J: labels.struct_roles (I3 §6.3)")


def net_role(c, net: str) -> str | None:
    """Role of one net (struct_roles(c)[net])."""
    raise NotImplementedError("WP-J: labels.net_role (I3 §6.3)")


def violations(nets, roles: dict) -> list:
    """Sorted nets whose role is in VIOL_S."""
    raise NotImplementedError("WP-J: labels.violations (I3 §6.3)")


def rule_nets(c, rule: str, gate: str | None = None) -> list:
    """Nets selected by a RULES entry, intersected with label_space(c, gate)."""
    raise NotImplementedError("WP-J: labels.rule_nets (I3 §6.3)")


def make_selector(name: str, gate: str | None = None, mode: str = "conv_s", budget_rule: str = "none",
                  compute=None, start=None, L=None, sym_budget=None):
    """Selector object with .name, .uses_llm, .llm_budgeted, .net_budget(c). budget_rule 'k_llm' / 'sym_llm' need L
    (ValueError otherwise) and set llm_budgeted=True; 'k_prompt' uses |R_prompt(c)| (I3 §6.3, §6.6)."""
    raise NotImplementedError("WP-J: labels.make_selector (I3 §6.3)")


def reader_path_metrics(c, drawn_labels, roles: dict | None = None) -> dict:
    """{'lookups_io', 'fb_broken', 'has_fb'} (evaluation only; never enters selection, F8)."""
    raise NotImplementedError("WP-J: labels.reader_path_metrics (I3 §6.3)")


def hier_boundary(c, h, roles=None, k: int = 3) -> list:
    """Name-free selector: bias / control_in nets spanning >= 2 leaf blocks with fan-out >= k (I6 §4.10.7)."""
    raise NotImplementedError("WP-J: labels.hier_boundary (I6 §4.10.7)")


__all__ = ["GATES", "MODES", "ROLES", "CONV_S", "VIOL_S", "BUDGET_RULES", "SELECTORS", "RuleSpec", "RULES",
           "LabelDecision", "current_gate", "label_space", "struct_roles", "net_role", "violations", "rule_nets",
           "make_selector", "reader_path_metrics", "hier_boundary"]
