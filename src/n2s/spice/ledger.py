"""Statement ledger of the strict front end (WP-A; ROUND3_PLAN.md §2.2 "ledger", I7 §4.1-4.2).

Invariant (part I of the contract, §2.4): every physical line has exactly one owner statement; within an element or
directive statement every non-blank character belongs to exactly one token; every token has exactly one role from
ROLES; no statement is `rejected`. `Ledger.complete` is True iff all of this holds.

Line ownership: `line_owner` maps the line numbers (int, 1-based) of the parsed text itself to statement ids;
statements read from resolved `.include`/`.lib` files are owned in `include_owner` under (file, line) keys, so the
main deck's map stays a plain {line: id} map.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

# token roles (I7 §4.1)
ROLES = ("name", "node", "model", "value", "value_part", "param", "area", "ref", "keyword", "expr", "comment",
         "continuation", "directive", "directive_arg", "title_text", "control_text", "after_end_text", "pragma")

# statement classes (§2.2; I7 adds if/alter/spectre_kw, which are always rejected in the MVP). WP-A adds 'nodeset'
# (FE1 request: .ic and .nodeset are separate C1 classes), 'end' (.end), 'simulator' ('simulator lang=') and
# 'data' (.data, rejected).
STATEMENT_CLASSES = ("element", "model", "param", "subckt", "ends", "include", "lib", "global", "option", "temp",
                     "func", "analysis", "output", "measure", "ic", "nodeset", "control", "title", "comment", "blank",
                     "after_end", "pragma", "end", "simulator", "if", "alter", "data", "spectre_kw", "unknown")

DISPOSITIONS = ("device", "blackbox", "generic", "applied", "kept_verbatim", "external_ref", "comment", "title",
                "rejected")

TITLE_POLICIES = ("none", "true", "false", "auto")


@dataclass
class Token:
    text: str
    line: int
    col: int
    end: int                      # exclusive end column on the token's last physical line
    role: str                     # one of ROLES; never empty after parsing
    end_line: int | None = None   # last physical line of a token that spans a continuation (None = `line`)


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
    reason: str | None = None     # rejection reason (or a note on an accepted statement)
    sha256: str | None = None     # .include/.lib: sha256 of the resolved file content (C2 item)
    scope: str | None = None      # subckt definition the statement sits in (None = top level)

    @property
    def line(self) -> int:
        return self.lines[0]

    def where(self) -> str:
        return f"{self.file}:{self.lines[0]}"

    def error_text(self) -> str:
        """'file:line: reason: raw' (one line; physical lines of the raw text are joined with ' | ')."""
        raw = " | ".join(x.strip() for x in self.raw.splitlines() if x.strip())
        return f"{self.where()}: {self.reason or 'rejected'}: {raw}"


@dataclass
class Ledger:
    statements: list = field(default_factory=list)       # list[Statement], in source order (included files inline)
    line_owner: dict = field(default_factory=dict)       # line (int) of the parsed text -> statement id
    title_policy: str = "none"                           # one of TITLE_POLICIES
    dialect: str = "spice"
    complete: bool = False                               # no rejected statement and exact coverage
    include_owner: dict = field(default_factory=dict)    # (file, line) -> statement id, for included files
    file: str = "<input>"
    n_lines: int = 0                                     # physical lines of the parsed text
    coverage_errors: list = field(default_factory=list)  # internal coverage violations (parser bugs), if any

    def summary(self) -> dict:
        """Counts per class and disposition, number of lines/tokens, rejected count (for manifests and rows)."""
        by_cls = Counter(s.cls for s in self.statements)
        by_disp = Counter(s.disposition for s in self.statements)
        return {
            "statements": len(self.statements),
            "lines": self.n_lines,
            "included_lines": len(self.include_owner),
            "tokens": sum(len(s.tokens) for s in self.statements),
            "by_class": dict(sorted(by_cls.items())),
            "by_disposition": dict(sorted(by_disp.items())),
            "rejected": by_disp.get("rejected", 0),
            "title_policy": self.title_policy,
            "dialect": self.dialect,
            "complete": bool(self.complete),
            "coverage_errors": len(self.coverage_errors),
        }

    def rejected(self) -> list:
        """The rejected statements, in source order."""
        return [s for s in self.statements if s.disposition == "rejected"]

    def by_id(self, sid: str):
        """The statement with id `sid` (KeyError if absent)."""
        for s in self.statements:
            if s.id == sid:
                return s
        raise KeyError(sid)

    def error_message(self) -> str:
        """The text of the one UnsupportedNetlistError: every rejected statement as 'file:line: reason: raw'."""
        rej = self.rejected()
        head = f"{len(rej)} unsupported statement(s) in {self.file}"
        return head + ":\n" + "\n".join("  " + s.error_text() for s in rej)


class UnsupportedNetlistError(ValueError):
    """ONE error listing every rejected statement as 'file:line: reason: raw' (I7 §4.1; I1 §4.4 strict mode)."""

    def __init__(self, message: str = "", statements=()):
        super().__init__(message)
        self.statements = list(statements)


class TitleAmbiguityError(UnsupportedNetlistError):
    """title='auto' and the first line parses as a valid element or directive (I7 §4.2 title policy)."""


__all__ = ["ROLES", "STATEMENT_CLASSES", "DISPOSITIONS", "TITLE_POLICIES", "Token", "Statement", "Ledger",
           "UnsupportedNetlistError", "TitleAmbiguityError"]
