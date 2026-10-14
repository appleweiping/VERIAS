"""Attribute semantics (WP-B; ROUND3_PLAN.md §2.2 "values", §2.4 parts A/R/C; I1 §4.2, §4.4).

`Canon` is the canonical value of a parameter, model or source spec: never a float. Expressions keep their text and
their evaluated value with the evaluation scope.

Constants (from I1 §4.4; WP-B owns and may extend them): PIN_ATTACHED, LAYOUT_KEYS, KEY_ALIASES, REF_KINDS.
DEFAULTS (per-kind SPICE defaults removed before comparison: m=1, nf=1, area=1, ...) is filled by WP-B.

WP0 skeleton: `Canon` and the constants are data; every function raises NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

CANON_KINDS = ("num", "expr", "src", "id", "text")


@dataclass(frozen=True)
class Canon:
    """Canonical value (§2.2)."""
    kind: str                     # 'num' | 'expr' | 'src' | 'id' | 'text'
    text: str                     # raw text as written (expression kept)
    value: Decimal | None = None  # evaluated value (per-dialect scale table; Spectre M = mega)
    scope: str | None = None      # evaluation scope path ('<top>', 'X1/')


# pin-attached keys travel with their terminal (I1 §4.4)
PIN_ATTACHED = {"d": ("ad", "pd", "nrd"), "s": ("as", "ps", "nrs")}
# layout-only keys: verified, may be hidden on the page with a '(+k)' marker (I1 §4.4; I8's PDK set added by WP-I)
LAYOUT_KEYS = frozenset({"ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "sca", "scb", "scc"})
# per-kind key aliases (I1 §4.4 signature): r/resistance -> value (res), c -> value (cap), l -> value (ind only);
# 'mult' stays separate from 'm'
KEY_ALIASES = {"res": {"r": "value", "resistance": "value"}, "cap": {"c": "value"}, "ind": {"l": "value"}}
# allowed reference kinds per element (I1 §4.4 table): element -> (relation, allowed target kinds, dialects)
REF_KINDS = (
    ("cccs", "ctrl", ("vsrc",), ("spice", "ngspice", "hspice", "ltspice")),
    ("ccvs", "ctrl", ("vsrc",), ("spice", "ngspice", "hspice", "ltspice")),
    ("cccs", "ctrl", ("*2t",), ("spectre",)),          # Spectre probe= : any two-terminal instance
    ("ccvs", "ctrl", ("*2t",), ("spectre",)),
    ("W", "ctrl", ("vsrc",), ("*",)),
    ("coupling", "l", ("ind",), ("*",)),               # >= 2 distinct inductors
    ("generic", "i_branches", ("vsrc",), ("*",)),      # B/E/G I(x)
    ("generic", "v_nodes", ("net",), ("*",)),          # B/E/G V(n)
)
DEFAULTS: dict = {}   # kind -> {key: Canon}; WP-B


def canon_value(text: str, dialect: str, scope: str | None = None, env: dict | None = None) -> Canon:
    """Canon of one parameter text (number, expression, source spec or identifier)."""
    raise NotImplementedError("WP-B: semantics.canon_value (I1 §4.2-4.4)")


def canon_params(dev) -> dict:
    """{key: Canon} of the electrical parameters of a device (aliases applied, defaults removed, pin-attached keys
    excluded)."""
    raise NotImplementedError("WP-B: semantics.canon_params (I1 §4.4)")


def signature(dev) -> tuple:
    """(kind, Canon(model), frozenset((key, Canon))) for electrical keys; pin-attached keys excluded."""
    raise NotImplementedError("WP-B: semantics.signature (I1 §4.4)")


def pin_records(dev) -> dict:
    """role -> frozenset of pin-attached (key, Canon) records (multiset when d and s share a net)."""
    raise NotImplementedError("WP-B: semantics.pin_records (I1 §4.4)")


def refs_canon(dev, mapping: dict | None = None) -> dict:
    """Typed references of a device under a device/net mapping (part R)."""
    raise NotImplementedError("WP-B: semantics.refs_canon (I1 §4.4)")


def ctx_items(c) -> tuple:
    """(C1 Counter, C2 Counter): parsed circuit cards and normalized testbench text (part C)."""
    raise NotImplementedError("WP-B: semantics.ctx_items (I1 §4.4 card items)")


def expr_items(c):
    """Counter of (device/param, expression text) items for expr_total / expr_preserved."""
    raise NotImplementedError("WP-B: semantics.expr_items (I1 §4.4)")


def attr_total(c) -> int:
    """Number of attribute items (model tokens that are not bare kind keywords count)."""
    raise NotImplementedError("WP-B: semantics.attr_total (I1 §3.2)")


def ref_total(c) -> int:
    raise NotImplementedError("WP-B: semantics.ref_total (I1 §3.2)")


def attr_diff(a, b, mapping: dict) -> list:
    """[(part, where, expected, got)] between two bound circuits (feeds attr_mismatches, precision/recall)."""
    raise NotImplementedError("WP-B: semantics.attr_diff (I1 §4.4)")


__all__ = ["CANON_KINDS", "Canon", "PIN_ATTACHED", "LAYOUT_KEYS", "KEY_ALIASES", "REF_KINDS", "DEFAULTS",
           "canon_value", "canon_params", "signature", "pin_records", "refs_canon", "ctx_items", "expr_items",
           "attr_total", "ref_total", "attr_diff"]
