"""Lexer of the strict front end (WP-A; I7 §4.2 "Lexer: physical lines first, then statements", title policy,
tokenizer). Replaces netlist.py:177-195 (`_join_continuations`) behind `parse_netlist` once WP-A flips its flag.

Rules (I7 §4.2)
  1. Each physical line is split into code and comment BEFORE joining: full-line '*' (SPICE) and '//' (Spectre/ALIGN);
     inline ';', and '$' or '//' preceded by whitespace, outside quotes/braces/parentheses; '$' inside a token is
     rejected in strict mode.
  2. Continuations ('+' at the start, '\\' at the end) join the code parts only; comment spans become comment tokens.
  3. Blocks: '.control ... .endc' is one statement (kept verbatim); everything after '.end' is one after_end
     statement; 'simulator lang=' switches the dialect per statement.
  4. Every physical line has exactly one owner (internal error otherwise).
Title policy: title in {None, True, False, 'auto'} (library default None = fragment semantics).
Tokenizer: {...}, '...', "..." and balanced (...) are single tokens; 'k = v' / 'k= v' / 'k =v' become 'k=v';
'params:' is a keyword.

WP0 skeleton: signatures only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DIALECTS = ("spice", "ngspice", "hspice", "ltspice", "spectre", "spectre_inst", "auto")


@dataclass
class PhysicalLine:
    file: str
    line: int                     # 1-based
    text: str                     # raw text without the newline
    code: str = ""                # code part (comment removed)
    comment: str = ""             # comment part, if any
    comment_col: int | None = None


@dataclass
class RawStatement:
    """Joined code of one statement before grammar roles are assigned."""
    file: str
    lines: tuple                  # (first, last)
    code: str
    dialect: str
    comments: list = field(default_factory=list)   # (line, col, text)
    block: str | None = None      # 'control' | 'after_end' | None


def split_physical_lines(text: str, file: str = "<input>", dialect: str = "spice") -> list:
    """Physical lines with code/comment split per dialect (rule 1). Returns list[PhysicalLine]."""
    raise NotImplementedError("WP-A: spice.lexer.split_physical_lines (I7 §4.2 rule 1)")


def join_statements(lines: list, dialect: str = "spice", title=None) -> list:
    """Join continuation lines and recognize blocks and the title (rules 2-4). Returns list[RawStatement]."""
    raise NotImplementedError("WP-A: spice.lexer.join_statements (I7 §4.2 rules 2-4)")


def tokenize(code: str, line: int, col0: int = 0) -> list:
    """Tokens of one statement's code (quotes, braces, balanced parentheses kept whole; 'k = v' normalized).
    Returns list[spice.ledger.Token] with role 'unknown' until the grammar assigns one."""
    raise NotImplementedError("WP-A: spice.lexer.tokenize (I7 §4.2 tokenizer)")


def detect_dialect(text: str, hint: str = "auto") -> str:
    """Dialect of a deck: explicit hint, 'simulator lang=' lines, Spectre instance syntax (I1 §4.3), else 'spice'."""
    raise NotImplementedError("WP-A: spice.lexer.detect_dialect (I1 §4.3, I7 §4.2)")


def lex(text: str, file: str = "<input>", dialect: str = "auto", title=None) -> list:
    """split_physical_lines + join_statements + tokenize: list[RawStatement] with tokens attached."""
    raise NotImplementedError("WP-A: spice.lexer.lex (I7 §4.2)")


__all__ = ["DIALECTS", "PhysicalLine", "RawStatement", "split_physical_lines", "join_statements", "tokenize",
           "detect_dialect", "lex"]
