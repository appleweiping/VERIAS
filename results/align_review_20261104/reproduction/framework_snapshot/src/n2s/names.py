"""Name codec shared by writer, reader, extractor, router and metrics (WP-C; I2 §3.3; ROUND3_PLAN.md §2.1 item 1).

  * Name-bearing cells are written with html=0 (a net named 'x<b>' is otherwise rendered 'x' by draw.io).
  * The reader decodes html=1 text as a browser does: tags dropped, '<0>' kept, entities decoded, <br>/<div> -> newline.
    It never lower-cases on its own.
  * canon(name, dialect): case-folded for SPICE/HSPICE/ngspice/LTspice, exact for Spectre; a case-folding comparison
    that meets case-colliding reference names is CaseCollision, not a merge (`collisions`).
  * Routing keys are tuples (net, kind, index); route.base_net (cutting 'vdd!' to 'vdd', 'k#2' to 'k') goes away.
  * Hierarchical names use HIER_SEP '/'; a flattening collision raises.
Format-specific spellings (emit_name, NameMap) live in eda/names.py (WP-E).
"""
from __future__ import annotations

from html.parser import HTMLParser

HIER_SEP = "/"
CASE_INSENSITIVE = frozenset({"spice", "ngspice", "hspice", "ltspice", "spectre_inst"})
CASE_SENSITIVE = frozenset({"spectre"})


def _dialect(dialect) -> str:
    return (dialect or "spice").lower()


def canon(name: str, dialect: str = "spice") -> str:
    """Comparison key of a name in a dialect: stripped, case-folded unless the dialect is case-sensitive (Spectre).
    `None` and unknown dialects are read as SPICE. Never applies aliases (parser semantics, I2 §3.5)."""
    n = "" if name is None else str(name).strip()
    return n if _dialect(dialect) in CASE_SENSITIVE else n.lower()


def same(a: str, b: str, dialect: str = "spice") -> bool:
    """True iff two spellings denote the same name in `dialect`."""
    return canon(a, dialect) == canon(b, dialect)


class _BrowserText(HTMLParser):
    """Visible text of an html=1 draw.io label: tags dropped, block tags and <br> as line breaks, character
    references decoded. Text that is not a tag (e.g. '<0>', 'a < b') stays as written, as in a browser."""
    BREAK_START = ("br", "div", "p", "li")
    BREAK_END = ("div", "p", "li")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []

    def handle_data(self, data):
        self.out.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in self.BREAK_START:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.BREAK_END:
            self.out.append("\n")


def decode_label(text: str, html: bool = True) -> str:
    """Visible text of a draw.io value as a browser shows it (html=1) or verbatim (html=0). Non-breaking spaces read
    as spaces. Case is never changed."""
    v = "" if text is None else str(text)
    if html:
        p = _BrowserText()
        p.feed(v)
        p.close()
        v = "".join(p.out)
    return v.replace("\xa0", " ")


def encode_label(name: str) -> tuple:
    """(value, style_fragment) that shows `name` verbatim in draw.io: the value is the name itself (the XML
    serializer escapes it) and the style fragment switches the cell to plain text (html=0)."""
    return ("" if name is None else str(name)), "html=0;"


def first_line(text: str) -> str:
    """Line 1 of a decoded device label (the instance-name anchor; I2 §3.2 device-label grammar): the first non-blank
    line, stripped."""
    for line in ("" if text is None else str(text)).split("\n"):
        if line.strip():
            return line.strip()
    return ""


def is_name_token(text: str) -> bool:
    """True iff `text` is one name token: non-empty, no whitespace, no '=' (device line 1; foreign-file typing rule)."""
    t = "" if text is None else str(text).strip()
    return bool(t) and not any(ch.isspace() for ch in t) and "=" not in t


def route_key(net: str, kind: str = "net", index: int = 0) -> tuple:
    """Tuple routing key replacing route.base_net strings: (net, kind, index). The net name is kept verbatim."""
    return (net, kind, int(index))


def hier_join(path) -> str:
    """'/'.join of a hierarchical path, refusing components that contain the separator or are empty."""
    parts = [str(p) for p in path]
    for p in parts:
        if not p or HIER_SEP in p:
            raise ValueError(f"hierarchical path component {p!r} is empty or contains {HIER_SEP!r}")
    return HIER_SEP.join(parts)


def hier_split(name: str) -> tuple:
    """Inverse of hier_join: ('X1', 'M1') for 'X1/M1'."""
    return tuple(str(name).split(HIER_SEP)) if name else ()


def collisions(names, dialect: str = "spice") -> dict:
    """{canon key: [spellings]} for keys with more than one distinct spelling (CaseCollision input)."""
    seen: dict = {}
    for n in names:
        if n is None:
            continue
        s = str(n).strip()
        seen.setdefault(canon(s, dialect), set()).add(s)
    return {k: sorted(v) for k, v in seen.items() if len(v) > 1}


__all__ = ["HIER_SEP", "CASE_INSENSITIVE", "CASE_SENSITIVE", "canon", "same", "decode_label", "encode_label",
           "first_line", "is_name_token", "route_key", "hier_join", "hier_split", "collisions"]
