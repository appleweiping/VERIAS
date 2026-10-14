"""Name codec shared by writer, reader, extractor, router and metrics (WP-C; I2 §3.3; ROUND3_PLAN.md §2.1 item 1).

  * Name-bearing cells are written with html=0 (a net named 'x<b>' is otherwise rendered 'x' by draw.io).
  * The reader decodes html=1 text as a browser does: tags dropped, '<0>' kept, entities decoded, <br>/<div> -> newline.
    It never lower-cases on its own.
  * canon(name, dialect): case-folded for SPICE/HSPICE/ngspice/LTspice, exact for Spectre; a case-folding comparison
    that meets case-colliding reference names is CaseCollision, not a merge.
  * Routing keys are tuples (net, kind, index); route.base_net (cutting 'vdd!' to 'vdd', 'k#2' to 'k') goes away.
  * Hierarchical names use HIER_SEP '/'; a flattening collision raises.
Format-specific spellings (emit_name, NameMap) live in eda/names.py (WP-E).

WP0 skeleton: constants and signatures.
"""
from __future__ import annotations

HIER_SEP = "/"
CASE_INSENSITIVE = frozenset({"spice", "ngspice", "hspice", "ltspice", "spectre_inst"})


def canon(name: str, dialect: str = "spice") -> str:
    """Comparison key of a name in a dialect (case-folded unless the dialect is case-sensitive)."""
    raise NotImplementedError("WP-C: names.canon (I2 §3.3)")


def decode_label(text: str, html: bool = True) -> str:
    """Visible text of a draw.io value as a browser shows it (html=1) or verbatim (html=0)."""
    raise NotImplementedError("WP-C: names.decode_label (I2 §3.3)")


def encode_label(name: str) -> tuple:
    """(value, style_fragment) that shows `name` verbatim in draw.io (html=0)."""
    raise NotImplementedError("WP-C: names.encode_label (I2 §3.3)")


def first_line(text: str) -> str:
    """Line 1 of a decoded device label (the instance-name anchor; I2 §3.2 device-label grammar)."""
    raise NotImplementedError("WP-C: names.first_line (I2 §3.2)")


def route_key(net: str, kind: str = "net", index: int = 0) -> tuple:
    """Tuple routing key replacing route.base_net strings."""
    raise NotImplementedError("WP-C: names.route_key (I2 §3.3)")


def hier_join(path) -> str:
    """'/'.join of a hierarchical path, refusing components that contain the separator."""
    raise NotImplementedError("WP-C: names.hier_join (I2 §3.3)")


def collisions(names, dialect: str = "spice") -> dict:
    """{canon key: [spellings]} for keys with more than one spelling (CaseCollision input)."""
    raise NotImplementedError("WP-C: names.collisions (I2 §3.3)")


__all__ = ["HIER_SEP", "CASE_INSENSITIVE", "canon", "decode_label", "encode_label", "first_line", "route_key",
           "hier_join", "collisions"]
