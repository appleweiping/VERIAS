"""Numbers per dialect (WP-B; I1 §4.3, ROUND3_PLAN.md §2.4 equivalence policy). Canonical values are exact Decimals.

| dialect            | case        | M     | MEG      | other                                                        |
| spice / ngspice    | insensitive | milli | mega     | f p n u m k meg g t mil; trailing unit letters ignored        |
| hspice             | insensitive | milli | mega     | 'x' (mega) / 'a' (atto) rejected in strict mode until confirmed |
| ltspice            | insensitive | milli | mega     | R-notation '4k7' rejected until confirmed                     |
| spectre            | sensitive   | MEGA  | rejected | T G M K k _ % c m u n p f a                                   |

Identifier positions (M/Q/D model tokens, F/H/W control tokens, X cell names) are never numbers ('2N3904').
Display: engineering notation {f,p,n,u,m,k,Meg,G,T}, mantissa in [1, 1000), every digit of the literal kept, so
parse_number(format_eng(d), 'spice') == d.

WP0 skeleton: signatures only (Canon/numbers due 10-17, plan §3.2 WP-B).
"""
from __future__ import annotations

DIALECTS = ("spice", "ngspice", "hspice", "ltspice", "spectre")


class AmbiguousScale(ValueError):
    """A scale suffix whose meaning is not confirmed for the dialect ('x' in HSPICE, '4k7' in LTspice): strict mode."""


def parse_number(tok: str, dialect: str):
    """Exact Decimal value of a numeric token in `dialect`, or None if it is not a number there. No default dialect:
    every caller states it."""
    raise NotImplementedError("WP-B: spice.numbers.parse_number (I1 §4.3)")


def canon_number(tok: str, dialect: str):
    """semantics.Canon('num', tok, value, None); raises AmbiguousScale in strict mode."""
    raise NotImplementedError("WP-B: spice.numbers.canon_number (I1 §4.3)")


def format_eng(d) -> str:
    """Exact engineering display of a Decimal (parse_number(format_eng(d), 'spice') == d)."""
    raise NotImplementedError("WP-B: spice.numbers.format_eng (I1 §4.3 display)")


__all__ = ["DIALECTS", "AmbiguousScale", "parse_number", "canon_number", "format_eng"]
