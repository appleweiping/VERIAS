"""Lexer of the strict front end (WP-A; I7 §4.2 "Lexer: physical lines first, then statements", title policy,
tokenizer). Replaces the round-2 `netlist._join_continuations` behind `parse_netlist` (the round-2 parser stays
available verbatim as `parse_netlist(..., profile='r2')`).

Rules (I7 §4.2)
  1. Each physical line is split into code and comment BEFORE joining: full-line '*', '//', ';' and '$' comments;
     inline ';' anywhere, and '$' or '//' when preceded by whitespace, outside quotes/braces/parentheses; a '$' inside a
     token ('1k$x') is dialect-dependent and is flagged (the grammar rejects the statement in strict mode).
  2. Continuations ('+' at the start, '\\' at the end) join the code parts only; comment spans become comment tokens of
     the statement they sit in. Comment and blank lines between a statement and its '+' line are statements of their
     own (ngspice and HSPICE remove them before joining).
  3. Blocks: '.control ... .endc' is one statement (kept verbatim); '.end' closes the deck and everything after it is one
     after_end statement; 'simulator lang=' switches the dialect per statement.
  4. Every physical line has exactly one owner (internal error otherwise).
Title policy: title in {None, False, True, 'auto'}. True: line 1 is the title statement. None/False: no title line.
'auto' is decided by the deck assembly (netlist.py), which needs the grammar to know whether line 1 parses.
Tokenizer: {...}, '...', "..." and balanced (...) are single tokens (also inside a token: W={a + b}, V(out)*2,
PULSE(0 1 ...)); 'k = v' / 'k= v' / 'k =v' become one 'k=v' token spanning the source text; 'params:' is a keyword.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .ledger import Token

DIALECTS = ("spice", "ngspice", "hspice", "ltspice", "spectre", "spectre_inst", "auto")

_OPEN = {"{": "}", "(": ")", "[": "]"}
_QUOTES = ("'", '"')
SPECTRE_INST_RE = re.compile(r"^\s*([A-Za-z_][\w.\[\]<>!:#/-]*)\s*\(([^()]*)\)\s*([A-Za-z_][\w.]*)\s*(.*)$", re.S)


@dataclass
class PhysicalLine:
    file: str
    line: int                     # 1-based
    text: str                     # raw text without the newline
    code: str = ""                # code part (comment removed, continuation markers removed)
    comment: str = ""             # comment part, if any
    comment_col: int | None = None
    kind: str = "code"            # 'blank' | 'comment' | 'code'
    plus_col: int | None = None   # column of a leading '+' continuation marker
    bslash_col: int | None = None  # column of a trailing '\' continuation marker
    code_col: int = 0             # column of code[0] in `text`
    issues: list = field(default_factory=list)   # e.g. "'$' inside a token at col 7"


@dataclass
class RawStatement:
    """Joined code of one statement before grammar roles are assigned."""
    file: str
    lines: tuple                  # (first, last)
    code: str
    dialect: str
    comments: list = field(default_factory=list)   # (line, col, text)
    block: str | None = None      # 'control' | 'after_end' | 'title' | 'comment' | 'blank' | None (code)
    owned: list = field(default_factory=list)      # physical line numbers owned by this statement
    pos: list = field(default_factory=list)        # per character of `code`: (line, col) or None (joint)
    markers: list = field(default_factory=list)    # (line, col, char) continuation markers '+' / '\'
    issues: list = field(default_factory=list)
    tokens: list = field(default_factory=list)     # list[Token] (roles '' until the grammar assigns them)
    raw: str = ""                                  # source text of the owned lines, joined with '\n'


# ---------------------------------------------------------------------------------------------------- rule 1
def _scan_comment(text: str, start: int):
    """(code_end, comment_start or None, issues) for one line: first inline comment outside quotes/brackets."""
    depth = 0
    quote = None
    issues = []
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in _QUOTES:
            quote = ch
        elif ch in "{(":
            depth += 1
        elif ch in "})":
            depth = max(0, depth - 1)
        elif depth == 0:
            prev_ws = i == start or text[i - 1].isspace()
            if ch == ";":
                return i, i, issues
            if ch == "$":
                if prev_ws:
                    return i, i, issues
                issues.append(f"'$' inside a token at col {i + 1} (dialect-dependent: HSPICE comment, ngspice text)")
            if ch == "/" and text.startswith("//", i) and prev_ws:
                return i, i, issues
        i += 1
    return n, None, issues


def split_physical_lines(text: str, file: str = "<input>", dialect: str = "spice") -> list:
    """Physical lines with code/comment split (rule 1). Returns list[PhysicalLine]."""
    out = []
    for k, raw in enumerate(text.splitlines(), start=1):
        pl = PhysicalLine(file=file, line=k, text=raw)
        s = raw.strip()
        if not s:
            pl.kind = "blank"
            out.append(pl)
            continue
        lead = len(raw) - len(raw.lstrip())
        if s.startswith(("*", "//", ";", "$")):
            pl.kind = "comment"
            pl.comment = raw[lead:]
            pl.comment_col = lead
            out.append(pl)
            continue
        start = lead
        if s.startswith("+"):
            pl.plus_col = lead
            start = lead + 1
        code_end, cstart, issues = _scan_comment(raw, start)
        pl.issues = issues
        if cstart is not None:
            pl.comment = raw[cstart:]
            pl.comment_col = cstart
        code = raw[start:code_end]
        # trailing backslash continuation
        rs = code.rstrip()
        if rs.endswith("\\") and not rs.endswith("\\\\"):
            pl.bslash_col = start + len(rs) - 1
            code = rs[:-1]
        pl.code = code
        pl.code_col = start
        pl.kind = "code"
        out.append(pl)
    return out


# ---------------------------------------------------------------------------------------------------- rules 2-4
def _first_word(code: str) -> str:
    t = code.strip().split(None, 1)
    return t[0].lower() if t else ""


def _new_stmt(pl: PhysicalLine, dialect: str, block=None) -> RawStatement:
    return RawStatement(file=pl.file, lines=(pl.line, pl.line), code="", dialect=dialect, block=block,
                        owned=[pl.line], raw=pl.text)


def _append_code(rs: RawStatement, pl: PhysicalLine):
    if rs.code:
        rs.code += " "
        rs.pos.append(None)
    rs.code += pl.code
    rs.pos.extend((pl.line, pl.code_col + j) for j in range(len(pl.code)))
    if pl.comment_col is not None:
        rs.comments.append((pl.line, pl.comment_col, pl.comment))
    if pl.plus_col is not None:
        rs.markers.append((pl.line, pl.plus_col, "+"))
    if pl.bslash_col is not None:
        rs.markers.append((pl.line, pl.bslash_col, "\\"))
    rs.issues.extend(f"line {pl.line}: {x}" for x in pl.issues)


def _add_line(rs: RawStatement, pl: PhysicalLine):
    rs.owned.append(pl.line)
    rs.lines = (rs.lines[0], max(rs.lines[1], pl.line))
    rs.raw = rs.raw + "\n" + pl.text


_SIM_RE = re.compile(r"^\s*simulator\s+lang\s*=\s*(\w+)", re.I)


def join_statements(lines: list, dialect: str = "spice", title=None) -> list:
    """Join continuation lines and recognize blocks and the title (rules 2-4). Returns list[RawStatement].
    `dialect` is the deck dialect at line 1; 'simulator lang=' lines switch it for the statements that follow."""
    base = "spice" if dialect in (None, "auto") else dialect
    cur_dialect = base
    out: list = []
    cur: RawStatement | None = None        # open code statement (may still receive '+' lines)
    expect_bslash = False
    block: RawStatement | None = None      # open .control block
    after: RawStatement | None = None      # after_end statement
    for idx, pl in enumerate(lines):
        if after is not None:
            _add_line(after, pl)
            continue
        if block is not None:
            _add_line(block, pl)
            if pl.kind == "code" and _first_word(pl.code) == ".endc":
                block = None
            continue
        if idx == 0 and title is True:
            rs = _new_stmt(pl, cur_dialect, block="title")
            out.append(rs)
            continue
        if expect_bslash and cur is not None and pl.kind != "comment":
            # '\' continuation: the next physical line belongs to the statement whatever it looks like
            _add_line(cur, pl)
            if pl.kind == "code":
                _append_code(cur, pl)
                expect_bslash = pl.bslash_col is not None
            else:
                expect_bslash = False
            continue
        if pl.kind in ("blank", "comment"):
            out.append(_new_stmt(pl, cur_dialect, block=pl.kind))
            if pl.kind == "comment":
                out[-1].comments.append((pl.line, pl.comment_col, pl.comment))
            continue
        # code line
        if pl.plus_col is not None:
            if cur is not None:
                _add_line(cur, pl)
                _append_code(cur, pl)
                expect_bslash = pl.bslash_col is not None
                continue
            rs = _new_stmt(pl, cur_dialect)
            _append_code(rs, pl)
            rs.issues.append("continuation line '+' without a preceding statement")
            out.append(rs)
            cur = None
            expect_bslash = False
            continue
        word = _first_word(pl.code)
        if word == ".control":
            block = _new_stmt(pl, cur_dialect, block="control")
            out.append(block)
            cur = None
            expect_bslash = False
            continue
        rs = _new_stmt(pl, cur_dialect)
        _append_code(rs, pl)
        out.append(rs)
        cur = rs
        expect_bslash = pl.bslash_col is not None
        m = _SIM_RE.match(pl.code)
        if m:
            lang = m.group(1).lower()
            cur_dialect = "spectre" if lang == "spectre" else (base if base not in ("spectre",) else "spice")
        if word == ".end":
            if expect_bslash:
                rs.issues.append("'.end' with a continuation")
            rest = lines[idx + 1:]
            if rest:
                after = _new_stmt(rest[0], cur_dialect, block="after_end")
                for pl2 in rest[1:]:
                    _add_line(after, pl2)
                out.append(after)
            break
    return out


# ---------------------------------------------------------------------------------------------------- tokenizer
def _scan_group(s: str, i: int) -> int:
    """Index after the balanced group starting at s[i] ('{', '(', '[' or a quote); end of string if unbalanced."""
    ch = s[i]
    if ch in _QUOTES:
        j = s.find(ch, i + 1)
        return len(s) if j < 0 else j + 1
    stack = [_OPEN[ch]]
    j = i + 1
    quote = None
    while j < len(s) and stack:
        c = s[j]
        if quote:
            if c == quote:
                quote = None
        elif c in _QUOTES:
            quote = c
        elif c in _OPEN:
            stack.append(_OPEN[c])
        elif c == stack[-1]:
            stack.pop()
        j += 1
    return j


def _raw_spans(s: str) -> list:
    """(start, stop) spans of whitespace-separated tokens; groups keep their inner whitespace."""
    spans = []
    i, n = 0, len(s)
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        start = i
        while i < n and not s[i].isspace():
            if s[i] in "{(" or s[i] in _QUOTES:
                i = _scan_group(s, i)
            elif s[i] == "[" and i > start:
                i = _scan_group(s, i)      # bus suffix d[3]
            else:
                i += 1
        spans.append((start, i))
    return spans


_KEY_RE = re.compile(r"^[A-Za-z_][\w.$#!]*$")


def _merge_equals(s: str, spans: list) -> list:
    """Merge 'k = v', 'k= v', 'k =v' into one span. Returns [(start, stop, text)]; a merged span's text is 'k=v'."""
    out = []
    i = 0
    n = len(spans)
    txt = [s[a:b] for a, b in spans]
    while i < n:
        a, b = spans[i]
        t = txt[i]
        nxt = txt[i + 1] if i + 1 < n else None
        nxt2 = txt[i + 2] if i + 2 < n else None
        if nxt == "=" and nxt2 is not None and _KEY_RE.match(t):
            out.append((a, spans[i + 2][1], f"{t}={nxt2}"))
            i += 3
            continue
        if t.endswith("=") and t.count("=") == 1 and _KEY_RE.match(t[:-1]) and nxt is not None \
                and not nxt.startswith("="):
            out.append((a, spans[i + 1][1], t + nxt))
            i += 2
            continue
        if nxt is not None and nxt.startswith("=") and len(nxt) > 1 and nxt[1] != "=" and _KEY_RE.match(t):
            out.append((a, spans[i + 1][1], t + nxt))
            i += 2
            continue
        out.append((a, b, t))
        i += 1
    return out


def tokenize_code(code: str, pos: list) -> list:
    """Tokens of a joined statement code with per-character positions (`pos[i]` = (line, col) or None)."""
    toks = []
    for a, b, text in _merge_equals(code, _raw_spans(code)):
        first = next((p for p in pos[a:b] if p is not None), None)
        last = next((p for p in reversed(pos[a:b]) if p is not None), None)
        if first is None:
            continue
        tok = Token(text=text, line=first[0], col=first[1], end=last[1] + 1, role="",
                    end_line=None if last[0] == first[0] else last[0])
        tok.offset, tok.stop = a, b          # offsets into the statement code (for sub-tokens)
        toks.append(tok)
    return toks


def tokenize(code: str, line: int, col0: int = 0) -> list:
    """Tokens of one statement's code (quotes, braces, balanced parentheses kept whole; 'k = v' normalized).
    Returns list[spice.ledger.Token] with role '' until the grammar assigns one."""
    pos = [(line, col0 + j) for j in range(len(code))]
    return tokenize_code(code, pos)


def subtokens(rs: RawStatement, tok: Token, pieces: list) -> list:
    """Split `tok` (a token of `rs`) into sub-tokens at the given (start, stop) offsets relative to tok.text's source
    span. Used for Spectre '(n1 n2 ...)' node groups."""
    out = []
    base = getattr(tok, "offset", None)
    for a, b in pieces:
        if base is None:
            t = Token(text=tok.text[a:b], line=tok.line, col=tok.col + a, end=tok.col + b, role="")
        else:
            seg = rs.pos[base + a:base + b]
            first = next((p for p in seg if p is not None), (tok.line, tok.col))
            last = next((p for p in reversed(seg) if p is not None), first)
            t = Token(text=rs.code[base + a:base + b], line=first[0], col=first[1], end=last[1] + 1, role="",
                      end_line=None if last[0] == first[0] else last[0])
            t.offset, t.stop = base + a, base + b
        out.append(t)
    return out


# ---------------------------------------------------------------------------------------------------- dialect
_DOT_DIRECTIVE_RE = re.compile(r"^\s*\.[A-Za-z]", re.M)


def detect_dialect(text: str, hint: str = "auto") -> str:
    """Dialect of a deck: explicit hint, a leading 'simulator lang=' line, Spectre instance syntax on every element
    line without SPICE dot-directives ('spectre_inst', AnalogGenie), else 'spice' (I1 §4.3)."""
    if hint not in (None, "auto"):
        if hint not in DIALECTS:
            raise ValueError(f"unknown dialect {hint!r}; known: {', '.join(DIALECTS)}")
        return hint
    code_lines = []
    for pl in split_physical_lines(text):
        if pl.kind == "code" and pl.plus_col is None:
            code_lines.append(pl.code)
    if code_lines:
        m = _SIM_RE.match(code_lines[0])
        if m and m.group(1).lower() == "spectre":
            return "spectre"
    elements = [c for c in code_lines if c.strip() and not c.strip().startswith(".")]
    has_dot = any(c.strip().startswith(".") and _first_word(c) not in (".end",) for c in code_lines)
    if elements and not has_dot and all(SPECTRE_INST_RE.match(c) for c in elements):
        return "spectre_inst"
    return "spice"


def lex(text: str, file: str = "<input>", dialect: str = "auto", title=None) -> list:
    """split_physical_lines + join_statements + tokenize: list[RawStatement] with tokens attached."""
    d = detect_dialect(text, dialect)
    phys = split_physical_lines(text, file, d)
    stmts = join_statements(phys, d, title)
    for rs in stmts:
        if rs.block is None:
            rs.tokens = tokenize_code(rs.code, rs.pos)
    return stmts


__all__ = ["DIALECTS", "PhysicalLine", "RawStatement", "split_physical_lines", "join_statements", "tokenize",
           "tokenize_code", "subtokens", "detect_dialect", "lex", "SPECTRE_INST_RE"]
