"""Statement ledger of the strict front end (WP-A; ROUND3_PLAN.md §2.2 "ledger", I7 §4.1-4.2).

Invariant (part I of the contract, §2.4): every physical line has exactly one owner statement; within an element or
directive statement every non-blank character belongs to exactly one token; every token has exactly one role from
ROLES; no statement is `rejected`. `Ledger.complete` is True iff all of this holds.

WP0 skeleton: the records and errors are defined; `Ledger.summary` / `Ledger.rejected` raise NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# token roles (I7 §4.1)
ROLES = ("name", "node", "model", "value", "value_part", "param", "area", "ref", "keyword", "expr", "comment",
         "continuation", "directive", "directive_arg", "title_text", "control_text", "after_end_text", "pragma")

# statement classes (§2.2; I7 adds if/alter/spectre_kw, which are always rejected in the MVP)
STATEMENT_CLASSES = ("element", "model", "param", "subckt", "ends", "include", "lib", "global", "option", "temp",
                     "func", "analysis", "output", "measure", "ic", "control", "title", "comment", "blank",
                     "after_end", "pragma", "if", "alter", "spectre_kw", "unknown")

DISPOSITIONS = ("device", "blackbox", "generic", "applied", "kept_verbatim", "external_ref", "comment", "title",
                "rejected")

TITLE_POLICIES = ("none", "true", "false", "auto")


@dataclass
class Token:
    text: str
    line: int
    col: int
    end: int
    role: str                     # one of ROLES; never None after parsing


@dataclass
class Statement:
    id: str                       # "<file>:<first line>"
    file: str
    lines: tuple                  # (first, last) physical line numbers
    raw: str
    dialect: str
    cls: str = "unknown"          # one of STATEMENT_CLASSES
    disposition: str = "rejected"   # one of DISPOSITIONS
    tokens: list = field(default_factory=list)   # list[Token]
    ref: str | None = None        # device path / card name this statement produced
    reason: str | None = None     # rejection reason (file:line: reason: raw)


@dataclass
class Ledger:
    statements: list = field(default_factory=list)       # list[Statement], in source order
    line_owner: dict = field(default_factory=dict)       # (file, line) -> statement id
    title_policy: str = "none"                           # one of TITLE_POLICIES
    dialect: str = "spice"
    complete: bool = False                               # no rejected statement and exact coverage

    def summary(self) -> dict:
        """Counts per class and disposition, number of lines/tokens, rejected count (for manifests and rows)."""
        raise NotImplementedError("WP-A: spice.ledger.Ledger.summary (I7 §4.1)")

    def rejected(self) -> list:
        """The rejected statements, in source order."""
        raise NotImplementedError("WP-A: spice.ledger.Ledger.rejected (I7 §4.1)")


class UnsupportedNetlistError(ValueError):
    """ONE error listing every rejected statement as 'file:line: reason: raw' (I7 §4.1; I1 §4.4 strict mode)."""

    def __init__(self, message: str = "", statements=()):
        super().__init__(message)
        self.statements = list(statements)


class TitleAmbiguityError(UnsupportedNetlistError):
    """title='auto' and the first line parses as a valid element or directive (I7 §4.2 title policy)."""


__all__ = ["ROLES", "STATEMENT_CLASSES", "DISPOSITIONS", "TITLE_POLICIES", "Token", "Statement", "Ledger",
           "UnsupportedNetlistError", "TitleAmbiguityError"]
