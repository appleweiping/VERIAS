"""Grammar of the strict front end (WP-A; I7 §4.2 "Supported subset and grammar", "Directive classification").

One entry per element letter; every token must receive a role (spice.ledger.ROLES); a leftover or ambiguous token
rejects the statement ('file:line: unconsumed token ...'). Generic boxes (B S W J Z T, E/G VALUE/TABLE/LAPLACE) are
exact, opaque elements. Rejected in the MVP: letters A N O U P Y, POLY, .alter, .option scale, .if/.else, .func outside
LTspice, Spectre beyond instance syntax, unknown directives/options, unresolved includes (ROUND3_PLAN §2.2).

WP0 skeleton: the tables below record the design; functions raise NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass

TYPED_LETTERS = frozenset("RCLKDQMVIEFHX")
GENERIC_LETTERS = frozenset("BSWJZT")
REJECTED_LETTERS = frozenset("ANOUPY")

DIRECTIVES_APPLIED = (".param", ".global", ".model", ".subckt", ".ends", ".include", ".inc", ".lib", ".end",
                      ".title", ".option parhier", ".temp", ".option temp", ".option tnom", ".function",
                      "simulator lang=")
DIRECTIVES_KEPT = (".op", ".ac", ".dc", ".tran", ".noise", ".tf", ".sens", ".pz", ".disto", ".four", ".sp", ".step",
                   ".print", ".plot", ".probe", ".save", ".meas", ".measure", ".ic", ".nodeset", ".control")
OPTION_KEYS_KEPT = ("ingold", "artist", "psf", "measout", "probe", "march", "accuracy", "post", "list", "node",
                    "nomod")
DIRECTIVES_REJECTED = (".alter", ".if", ".else", ".elseif", ".endif", ".data", ".option scale")


@dataclass(frozen=True)
class ElementRule:
    letter: str
    kind: str              # IR kind or 'generic' / 'subckt'
    form: str              # human-readable form, e.g. 'n+ n- [value|mname] [params]'
    mvp: str               # 'typed' | 'generic' | 'rejected'


GRAMMAR = {r.letter: r for r in (
    ElementRule("R", "res", "n+ n- [value|mname] [params]; value or value parameter required", "typed"),
    ElementRule("C", "cap", "n+ n- [value|mname] [params]; value or value parameter required", "typed"),
    ElementRule("L", "ind", "n+ n- [value|mname] [params]; value or value parameter required", "typed"),
    ElementRule("K", "coupling", "L1 L2 [L3...] k; refs resolve to inductors", "typed"),
    ElementRule("D", "diode", "a k mname [area] [params]", "typed"),
    ElementRule("Q", "bjt", "c b e [s] mname [area] [params]; model = last non-numeric non-k=v token", "typed"),
    ElementRule("M", "mos", "d g s b mname [params]; 3 nodes only for known VDMOS; 5-7 only for known models", "typed"),
    ElementRule("V", "vsrc", "n+ n- [[DC] v] [AC m [ph]] [FUNC(...)]", "typed"),
    ElementRule("I", "isrc", "n+ n- [[DC] v] [AC m [ph]] [FUNC(...)]", "typed"),
    ElementRule("E", "vcvs", "n+ n- nc+ nc- gain | VALUE=/TABLE/LAPLACE (generic); POLY rejected", "typed"),
    ElementRule("G", "vccs", "n+ n- nc+ nc- gain | VALUE=/TABLE/LAPLACE (generic); POLY rejected", "typed"),
    ElementRule("F", "cccs", "n+ n- vname gain; ctrl resolves to a V source; POLY rejected", "typed"),
    ElementRule("H", "ccvs", "n+ n- vname gain; ctrl resolves to a V source; POLY rejected", "typed"),
    ElementRule("X", "subckt", "nodes... subname [params:] [k=v...]; arity checked against the definition", "typed"),
    ElementRule("B", "generic", "n+ n- V=expr|I=expr; V(n), V(n1,n2), I(Vx) extracted as references", "generic"),
    ElementRule("S", "generic", "n+ n- nc+ nc- mname [on|off]", "generic"),
    ElementRule("W", "generic", "n+ n- vname mname [on|off]", "generic"),
    ElementRule("J", "generic", "d g s mname [area]", "generic"),
    ElementRule("Z", "generic", "d g s mname [area]", "generic"),
    ElementRule("T", "generic", "n1 n2 n3 n4 k=v...", "generic"),
)}


def classify_statement(stmt, dialect: str = "spice") -> tuple:
    """(cls, disposition) of a RawStatement/Statement per the directive whitelist (I7 §4.2)."""
    raise NotImplementedError("WP-A: spice.grammar.classify_statement (I7 §4.2 directive classification)")


def assign_roles(stmt, dialect: str = "spice", registry=None) -> list:
    """Give every token of an element statement exactly one role; raise UnsupportedNetlistError on leftovers."""
    raise NotImplementedError("WP-A: spice.grammar.assign_roles (I7 §4.2 grammar table)")


def parse_element(stmt, ctx):
    """Build the IR Device (kind, letter, pins, model, params_raw, refs, expr, ...) of one element statement.
    `ctx` carries models, subckt definitions, the PDK registry hook (pdk.lookup) and the dialect."""
    raise NotImplementedError("WP-A: spice.grammar.parse_element (I7 §4.2, §4.1 Device additions)")


__all__ = ["TYPED_LETTERS", "GENERIC_LETTERS", "REJECTED_LETTERS", "DIRECTIVES_APPLIED", "DIRECTIVES_KEPT",
           "OPTION_KEYS_KEPT", "DIRECTIVES_REJECTED", "ElementRule", "GRAMMAR", "classify_statement", "assign_roles",
           "parse_element"]
