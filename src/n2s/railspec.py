"""Railspec: the single source for rail drawing and rail reading (WP-C; ROUND3_PLAN.md §2.1 item 5, §2.3 railspec
table; I2 §3.5; I6 R0 body row). The verifier's resolver is the inverse of the writer function `rail_text`.

| class           | net                                              | draw.io                                         | xschem            | LTspice   |
| node0           | node 0 and parser-resolved dialect aliases       | text-less gnd glyph                             | gnd.sym           | FLAG 0    |
| global_ground   | declared global ground G != 0                    | text-less gnd + visible alias cell 'ground = G', else named glyph | ground symbol named G | FLAG G |
| ground          | other ground-class net                           | gnd glyph with name                             | lab_pin/gnd named | FLAG name |
| negsupply       | negative supply                                  | vneg glyph with name (never the ground glyph)   | lab_pin named     | FLAG name |
| global_supply   | declared global supply S                         | text-less vdd only with alias cell 'supply = S', else named | vdd.sym lab=S | FLAG S |
| supply          | other supply / inferred supply domain            | vdd glyph with name                             | vdd.sym named     | FLAG name |
| body            | bulk-only net (I6 R0)                            | body glyph with visible name; MOS 4-terminal; not a supply domain | lab_pin named | FLAG name |

A text-less ground glyph denotes node 0 (UnknownName('0') if the reference has none); a text-less supply glyph
without a declared global supply is TextlessSupplyGlyph. Aliases are parser semantics, never guessed.

Classification order (`rail_class`): node 0 (after the interface's parser aliases) > the declared global ground /
supply of the interface (`Interface.ground_alias` / `supply_alias`) > a declared `RailDecl` in `Interface.rails` >
the name rule (NEG_SUPPLY names -> negsupply, other ground names -> ground, supply names -> supply). The name rule is
the round-2 `netlist.GROUND_NAMES` / `is_supply_by_name` split into true grounds and negative supplies (I2 §4.2).
"""
from __future__ import annotations

from dataclasses import dataclass

from . import names as _nm

RAIL_CLASSES = ("node0", "global_ground", "ground", "negsupply", "global_supply", "supply", "body")
GLYPHS = ("gnd", "vneg", "vdd", "body")
LOW_GLYPHS = ("gnd", "vneg")                  # implied-bulk class 'low' (binding.implied_bulk)
HIGH_GLYPHS = ("vdd",)                        # implied-bulk class 'high'
NEG_SUPPLY = frozenset({"vee", "vneg", "vnb"})
ALIAS_WORDS = {"ground": "ground", "gnd": "ground", "supply": "supply", "vdd": "supply"}


@dataclass(frozen=True)
class RailRow:
    rail_class: str
    glyph: str            # draw.io glyph role
    textless: str         # 'always' | 'with_alias_cell' | 'never'
    xschem: str
    ltspice: str


RAILSPEC = (
    RailRow("node0", "gnd", "always", "gnd.sym", "FLAG 0"),
    RailRow("global_ground", "gnd", "with_alias_cell", "ground symbol named G", "FLAG G"),
    RailRow("ground", "gnd", "never", "lab_pin/gnd.sym named", "FLAG name"),
    RailRow("negsupply", "vneg", "never", "lab_pin named", "FLAG name"),
    RailRow("global_supply", "vdd", "with_alias_cell", "vdd.sym lab=S", "FLAG S"),
    RailRow("supply", "vdd", "never", "vdd.sym named", "FLAG name"),
    RailRow("body", "body", "never", "lab_pin named", "FLAG name"),
)
ROW = {r.rail_class: r for r in RAILSPEC}
_DECL_CLASS = {"ground": "ground", "negsupply": "negsupply", "supply": "supply", "body": "body"}


# ------------------------------------------------------------------------------------------------- helpers
def _iface(iface):
    if iface is None:
        from .netlist import Interface
        return Interface()
    return iface


def _dialect(iface) -> str:
    return getattr(iface, "dialect", None) or "spice"


def key(net: str, iface=None) -> str:
    """Comparison key of a net name under an interface: names.canon in the interface dialect, then the parser's
    aliases (`Interface.aliases`, alias -> canonical net; e.g. ngspice 'gnd' -> '0')."""
    iface = _iface(iface)
    d = _dialect(iface)
    k = _nm.canon(net, d)
    aliases = getattr(iface, "aliases", None) or {}
    seen = set()
    while True:                                  # aliases may chain (gnd -> 0); never loop
        nxt = None
        for a, t in aliases.items():
            if _nm.canon(a, d) == k:
                nxt = _nm.canon(t, d)
                break
        if nxt is None or nxt == k or nxt in seen:
            return k
        seen.add(k)
        k = nxt


def _is_ground_name(k: str) -> bool:
    from .netlist import is_ground_by_name
    return is_ground_by_name(k)


def _is_supply_name(k: str) -> bool:
    from .netlist import is_supply_by_name
    return is_supply_by_name(k)


def _decl(net: str, iface):
    rails = getattr(iface, "rails", None) or {}
    if net in rails:
        return rails[net]
    k = key(net, iface)
    for n, r in rails.items():
        if key(n, iface) == k:
            return r
    return None


# ------------------------------------------------------------------------------------------------- writer side
def rail_class(net: str, iface=None) -> str | None:
    """Railspec class of `net` under a netlist.Interface (None = not a rail)."""
    if net is None or not str(net).strip():
        return None
    iface = _iface(iface)
    k = key(net, iface)
    if k == "0":
        return "node0"
    ga, sa = getattr(iface, "ground_alias", None), getattr(iface, "supply_alias", None)
    if ga and k == key(ga, iface):
        return "global_ground"
    if sa and k == key(sa, iface):
        return "global_supply"
    d = _decl(net, iface)
    if d is not None and getattr(d, "kind", None) in _DECL_CLASS:
        return _DECL_CLASS[d.kind]
    low = k.lower()
    if low in NEG_SUPPLY:
        return "negsupply"
    if _is_ground_name(low):
        return "ground"
    if _is_supply_name(low):
        return "supply"
    return None


def legend_entry(rail_cls: str, net: str) -> str | None:
    """Visible alias-cell text that declares a text-less global rail: 'ground = G' / 'supply = S'."""
    if rail_cls == "global_ground":
        return f"ground = {net}"
    if rail_cls == "global_supply":
        return f"supply = {net}"
    return None


def rail_text(net: str, iface=None) -> tuple:
    """Writer function: (glyph, visible_text, legend_entry | None) for a rail net (shared by realize, elk, annotate
    and the I7 writers). visible_text '' = a text-less glyph; then legend_entry (if any) must be drawn as a visible
    typed `alias` cell. Raises ValueError for a net that is not a rail (rail_class None)."""
    cls = rail_class(net, iface)
    if cls is None:
        raise ValueError(f"{net!r} is not a rail under this interface (railspec.rail_class is None)")
    row = ROW[cls]
    if cls == "node0":
        return (row.glyph, "", None)
    if row.textless == "with_alias_cell":
        return (row.glyph, "", legend_entry(cls, net))
    return (row.glyph, str(net), None)


def xschem_rail(net: str, iface=None) -> tuple:
    """(symbol, lab) of a rail in the xschem writer (WP-E consumes; I7 §4.7). node 0 -> ('gnd.sym', '0'); declared
    global ground G -> ('gnd.sym', G) (a generated ground symbol if the stock one hides its lab; I7 oracle); other
    grounds, negative supplies and body nets -> ('lab_pin.sym', name); supplies -> ('vdd.sym', name)."""
    cls = rail_class(net, iface)
    if cls is None:
        raise ValueError(f"{net!r} is not a rail under this interface")
    if cls == "node0":
        return ("gnd.sym", "0")
    if cls == "global_ground":
        return ("gnd.sym", str(net))
    if cls in ("global_supply", "supply"):
        return ("vdd.sym", str(net))
    return ("lab_pin.sym", str(net))


def ltspice_flag(net: str, iface=None) -> str:
    """LTspice FLAG text of a rail (WP-E consumes): '0' for node 0, else the net name (LTspice has no named ground)."""
    cls = rail_class(net, iface)
    if cls is None:
        raise ValueError(f"{net!r} is not a rail under this interface")
    return "0" if cls == "node0" else str(net)


# ------------------------------------------------------------------------------------------------- BJT substrate
def default_substrate(dev, iface=None) -> bool:
    """A BJT whose substrate is node 0: SPICE's DEFAULT substrate (an omitted substrate node is ground), so
    'Q1 c b e 0 npn' and 'Q1 c b e npn' are the same device. The ONE canonical rule of the generator (realize draws it
    3-terminal, representation.bjt_sub3; the house writer netlists the 0 explicitly, so the xschem netlist line is the
    source statement) and of every comparison (graph / binding / reverify drop that substrate pin on BOTH sides, so a
    3- and a 4-terminal drawing of it are equivalent). A substrate on any other net is a real pin and stays drawn."""
    pins = getattr(dev, "pins", None) or {}
    return getattr(dev, "kind", None) in ("npn", "pnp") and "s" in pins and rail_class(pins["s"], iface) == "node0"


def implicit_pin(dev, role, iface=None) -> bool:
    """Is (dev, role) a pin the canonical comparison form drops (the default BJT substrate)?"""
    return role == "s" and default_substrate(dev, iface)


def canon_substrate(dev, iface=None):
    """The device itself, or a shallow copy without its default substrate pin (comparison form)."""
    if not default_substrate(dev, iface):
        return dev
    import copy
    d = copy.copy(dev)
    d.pins = {r: n for r, n in dev.pins.items() if r != "s"}
    return d


# ------------------------------------------------------------------------------------------------- bulk default
def bulk_default_text(kind: str, net: str) -> str:
    """Visible declaration of a polarity's bulk default (round 6b): 'nmos bulk = vss' - every 3-terminal MOS of that
    polarity has its bulk on `net` when several rails of its class are drawn (binding.implied_bulk's default). Drawn
    as an alias cell beside the legend; the readers parse it with parse_bulk_default."""
    return f"{kind} bulk = {net}"


def parse_bulk_default(text: str):
    """('nmos' | 'pmos', net) for a visible 'nmos bulk = N' / 'pmos bulk = N' declaration, else None."""
    import re
    m = re.match(r"^\s*(nmos|pmos)\s+bulk\s*=\s*(\S+)\s*$", text or "", re.I)
    if not m or not _nm.is_name_token(m.group(2)):
        return None
    return m.group(1).lower(), m.group(2)


def declared_bulk_defaults(c, planned: dict, on_pins=None) -> dict:
    """{kind: net} of the polarities whose bulk default a drawing declares (round 6b bulk audit, SC filters: vss and
    agnd are both drawn ground rails, so no NMOS could imply its bulk and every switch carried a vss bulk stub). When
    several planned rails of a polarity's class are drawn ('low' for nmos, 'high' for pmos) and EVERY device of that
    polarity has its bulk on one of them, that rail is the polarity's declared bulk default: the drawing shows it by a
    visible bulk_default_text cell, which the readers parse (parse_bulk_default). planned = {rail net: 'low' | 'high'}
    of the rail glyphs the drawing shows; on_pins = the nets on a non-bulk pin of some device (None: no restriction).
    The one rule of the engine and the baselines (realize.bulk_policy; ELK, the direct-drawing library)."""
    from .binding import implied_bulk
    out = {}
    if not planned:
        return out
    for kind, want in (("nmos", "low"), ("pmos", "high")):
        bs = {d.pins.get("b") for d in c.devices if d.kind == kind}
        b = next(iter(bs)) if len(bs) == 1 else None
        if b is None or implied_bulk(kind, planned) is not None or planned.get(b) != want or \
                (on_pins is not None and b not in on_pins):
            continue
        out[kind] = b
    return out


# ------------------------------------------------------------------------------------------------- reader side
def parse_alias_cell(text: str):
    """('ground' | 'supply', name) for a visible alias cell 'ground = G' / 'supply = S' (also 'gnd = G',
    'vdd = S'); None if the text is not one alias declaration."""
    t = (text or "").strip()
    if "=" not in t:
        return None
    word, _, name = t.partition("=")
    word, name = word.strip().lower(), name.strip()
    if word not in ALIAS_WORDS or not _nm.is_name_token(name):
        return None
    return ALIAS_WORDS[word], name


def resolve(glyph: str, text: str, iface=None, alias_cells: dict | None = None):
    """Reader function, inverse of rail_text: the reference net a drawn rail glyph denotes, or a verdict.Issue
    (TextlessSupplyGlyph). A glyph with visible text denotes the net of that name (checked against the reference by
    the caller: UnknownName / AliasConflict). A text-less ground glyph denotes node '0', or the declared global ground
    G when the interface declares G (`ground_alias`) AND the drawing shows the alias cell 'ground = G'. A text-less
    supply glyph denotes the declared global supply S only with the alias cell 'supply = S'; any other text-less
    rail glyph (vdd without declaration, vneg, body) is TextlessSupplyGlyph. Aliases are never guessed."""
    t = (text or "").strip()
    if t:
        return t
    iface = _iface(iface)
    cells = alias_cells or {}
    if glyph == "gnd":
        g, shown = getattr(iface, "ground_alias", None), cells.get("ground")
        if g and shown and key(shown, iface) == key(g, iface):
            return g
        return "0"
    if glyph == "vdd":
        s, shown = getattr(iface, "supply_alias", None), cells.get("supply")
        if s and shown and key(shown, iface) == key(s, iface):
            return s
    from .verdict import make_issue
    return make_issue("TextlessSupplyGlyph", detail=f"text-less {glyph} glyph without a declared, shown global rail")


__all__ = ["RAIL_CLASSES", "GLYPHS", "LOW_GLYPHS", "HIGH_GLYPHS", "NEG_SUPPLY", "RailRow", "RAILSPEC", "ROW", "key",
           "rail_class", "legend_entry", "rail_text", "resolve", "parse_alias_cell", "xschem_rail", "ltspice_flag",
           "default_substrate", "implicit_pin", "canon_substrate", "bulk_default_text", "parse_bulk_default",
           "declared_bulk_defaults"]
