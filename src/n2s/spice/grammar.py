"""Grammar of the strict front end (WP-A; I7 §4.2 "Supported subset and grammar", "Directive classification").

One entry per element letter; every token must receive a role (spice.ledger.ROLES); a leftover or ambiguous token
rejects the statement ('file:line: unconsumed token ...'). Generic boxes (B S W J Z T, E/G VALUE/TABLE/LAPLACE) are
exact, opaque elements. Rejected in the MVP: letters A N O U P Y, POLY, .alter, .option scale, .if/.else, .func outside
LTspice, Spectre beyond instance syntax, unknown directives/options, unresolved includes (ROUND3_PLAN §2.2).

Decisions recorded here (beyond the I7 table):
  * R/C/L without any value token (AnalogGenie topology-only form `R1 a b`) is accepted: the device has no value.
    A third token that is neither a number, an expression, a known parameter, a defined .model, a kind keyword
    (resistor/capacitor/inductor) nor a model name next to an explicit value parameter (HSPICE `R2 a b rmod r=1k`)
    rejects the statement; this is what keeps a title line ('Current mirror bias circuit') from becoming a capacitor.
  * MOS model kind: .model card type, else the PDK registry, else a keyword table (nmos/pmos/nch/pch/nfet/pfet ...),
    else the round-2 name heuristic with kind_source='heuristic'. BJT: .model, registry, a small part table
    (2N3904 npn, 2N3906 pnp, ...), keyword, else heuristic ('pnp' in the name) with kind_source='heuristic'.
  * X-called PDK primitives: `pdk.lookup(model)` (WP-I) when implemented, else the interim fallback rules below
    (sky130, sg13g2, gf180 subsets; replaced by WP-I's registry as soon as it lands).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import numbers as NUM
from .params import num_dialect, strip_delims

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
# accuracy / output / bookkeeping option keys that never change the circuit (kept verbatim as testbench text)
OPTION_KEYS_KEPT_EXTRA = ("reltol", "abstol", "vntol", "chgtol", "trtol", "gmin", "gmindc", "itl1", "itl2", "itl3",
                          "itl4", "itl5", "itl6", "method", "maxord", "savecurrents", "nopage", "noacct", "noinit",
                          "numdgt", "warn", "acct", "keepopinfo", "nofloat", "lvltim", "pivtol", "pivrel", "srcsteps",
                          "gminsteps", "klu", "sparse", "interp", "brief", "runlim", "dccap", "captab", "opts",
                          "nomod", "nowarn", "plotwinsize", "measdgt", "statfl", "dcon", "converge", "absv", "relv",
                          "absi", "reli", "absmos", "relmos", "delmax", "fast", "symb", "autostop", "gshunt", "cshunt",
                          "seed", "rshunt")
OPTION_KEYS_APPLIED = ("parhier", "temp", "tnom")
OPTION_KEYS_REJECTED = ("scale", "scalm", "geoshrink", "geo_shrink", "shrink")
DIRECTIVES_REJECTED = (".alter", ".if", ".else", ".elseif", ".endif", ".data", ".option scale")

ANALYSES = (".op", ".ac", ".dc", ".tran", ".noise", ".tf", ".sens", ".pz", ".disto", ".four", ".sp", ".step")
OUTPUTS = (".print", ".plot", ".probe", ".save")

_DIRECTIVE_CLASS = {
    ".param": "param", ".params": "param", ".global": "global", ".model": "model", ".subckt": "subckt",
    ".ends": "ends", ".include": "include", ".inc": "include", ".lib": "lib", ".end": "end", ".title": "title",
    ".option": "option", ".options": "option", ".opt": "option", ".temp": "temp", ".func": "func",
    ".function": "func", ".meas": "measure", ".measure": "measure", ".ic": "ic", ".nodeset": "nodeset",
    ".control": "control", ".alter": "alter", ".if": "if", ".else": "if", ".elseif": "if", ".endif": "if",
    ".data": "data", ".enddata": "data", ".endl": "lib",
}
for _d in ANALYSES:
    _DIRECTIVE_CLASS[_d] = "analysis"
for _d in OUTPUTS:
    _DIRECTIVE_CLASS[_d] = "output"

SPECTRE_KEYWORDS = ("subckt", "ends", "model", "parameters", "include", "ahdl_include", "global", "save", "options",
                    "statistics", "library", "endlibrary", "section", "endsection", "real", "inline", "paramset",
                    "simulator", "export", "info", "alter", "altergroup", "if", "else")

# masters of the Spectre instance syntax and kind keywords used as SPICE model names (round-2 SPECTRE_MODEL_KIND)
KIND_KEYWORDS = {
    "nmos4": "nmos", "nmos": "nmos", "nch": "nmos", "nfet": "nmos", "nmos3": "nmos",
    "pmos4": "pmos", "pmos": "pmos", "pch": "pmos", "pfet": "pmos", "pmos3": "pmos",
    "resistor": "res", "res": "res", "capacitor": "cap", "cap": "cap", "inductor": "ind", "ind": "ind",
    "npn": "npn", "pnp": "pnp", "diode": "diode", "vsource": "vsrc", "isource": "isrc",
    "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs",
}
MODEL_TYPE_KIND = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "d": "diode", "r": "res", "res": "res",
                   "c": "cap", "cap": "cap", "l": "ind", "ind": "ind", "sw": "sw", "csw": "csw", "njf": "njf",
                   "pjf": "pjf", "nmf": "nmf", "pmf": "pmf", "vdmos": "vdmos", "ltra": "ltra", "urc": "urc",
                   "lpnp": "pnp", "nigbt": "nigbt"}
BJT_PARTS = {"2n3904": "npn", "2n2222": "npn", "2n2222a": "npn", "2n4401": "npn", "2n3055": "npn", "bc547": "npn",
             "bc547b": "npn", "bc548": "npn", "bc549": "npn", "bc337": "npn", "2n5088": "npn", "2n5089": "npn",
             "bd139": "npn", "tip31": "npn", "tip41": "npn", "2n3906": "pnp", "2n2907": "pnp", "2n2907a": "pnp",
             "2n4403": "pnp", "2n2955": "pnp", "bc557": "pnp", "bc557b": "pnp", "bc558": "pnp", "bc559": "pnp",
             "bc327": "pnp", "2n5087": "pnp", "bd140": "pnp", "tip32": "pnp", "tip42": "pnp"}
SOURCE_KEYWORDS = {"dc", "ac", "distof1", "distof2", "pulse", "sin", "sine", "exp", "pwl", "sffm", "am", "trnoise",
                   "trrandom", "file", "r", "td"}
VALUE_KEYS = {"res": ("r", "value", "resistance"), "cap": ("c", "value", "capacitance"),
              "ind": ("l", "value", "inductance")}
BARE_KIND_MODELS = {"res": {"resistor", "res"}, "cap": {"capacitor", "cap"}, "ind": {"inductor", "ind"}}

LETTER_KIND = {"R": "res", "C": "cap", "L": "ind", "D": "diode", "V": "vsrc", "I": "isrc", "E": "vcvs", "G": "vccs",
               "F": "cccs", "H": "ccvs", "K": "coupling", "X": "subckt"}
KIND_LETTER = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G",
               "cccs": "F", "ccvs": "H", "coupling": "K", "subckt": "X", "nmos": "M", "pmos": "M", "npn": "Q",
               "pnp": "Q", "blackbox": "X"}
GENERIC_PINS = {"B": ("p", "n"), "S": ("p", "n", "cp", "cn"), "W": ("p", "n"), "J": ("d", "g", "s"),
                "Z": ("d", "g", "s"), "T": ("p1", "n1", "p2", "n2"), "E": ("p", "n"), "G": ("p", "n")}
REJECT_WHY = {"A": "XSPICE code model", "N": "OSDI / Verilog-A instance", "O": "lossy transmission line",
              "U": "uniform RC line", "P": "coupled multiconductor line", "Y": "single lossy line / admittance"}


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


class GrammarError(ValueError):
    """One statement does not fit the supported subset; the message is the ledger's rejection reason."""


# ---------------------------------------------------------------------------------------------------- PDK hook
@dataclass(frozen=True)
class _FallbackRule:
    pattern: str
    kind: str
    pins: tuple
    optional: int = 0             # trailing pins that may be absent


# Interim rules (WP-A) until WP-I's pdk.lookup lands; pin orders follow the PDK xschem symbols as listed in pdk.py.
_PDK_FALLBACK = (
    _FallbackRule(r"sky130_fd_pr__(special_)?nfet_\w+", "nmos", ("d", "g", "s", "b")),
    _FallbackRule(r"sky130_fd_pr__(special_)?pfet_\w+", "pmos", ("d", "g", "s", "b")),
    _FallbackRule(r"sky130_fd_pr__res_\w+", "res", ("p", "n", "b"), 1),
    _FallbackRule(r"sky130_fd_pr__cap_(mim|var)\w*", "cap", ("p", "n", "b"), 1),
    _FallbackRule(r"sky130_fd_pr__diode_\w+", "diode", ("a", "k")),
    _FallbackRule(r"sky130_fd_pr__pnp_\w+", "pnp", ("c", "b", "e", "s"), 1),
    _FallbackRule(r"sky130_fd_pr__npn_\w+", "npn", ("c", "b", "e", "s"), 1),
    _FallbackRule(r"sg13_(lv|hv)_nmos\w*", "nmos", ("d", "g", "s", "b")),
    _FallbackRule(r"sg13_(lv|hv)_pmos\w*", "pmos", ("d", "g", "s", "b")),
    _FallbackRule(r"(rhigh|rppd|rsil)\w*", "res", ("p", "n", "b"), 1),
    _FallbackRule(r"(cap_cmim|cap_rfcmim)\w*", "cap", ("p", "n", "b"), 1),
    _FallbackRule(r"npn13g2\w*", "npn", ("c", "b", "e", "s"), 1),
    _FallbackRule(r"pnpmpa\w*", "pnp", ("c", "b", "e", "s"), 1),
    _FallbackRule(r"(dantenna|dpantenna)\w*", "diode", ("a", "k")),
    _FallbackRule(r"nfet_0[356]v[03]\w*", "nmos", ("d", "g", "s", "b")),
    _FallbackRule(r"pfet_0[356]v[03]\w*", "pmos", ("d", "g", "s", "b")),
)


# Generic model names of ALIGN-public decks (round 5): X-called primitives such as `xp1 d g s b pmos`, `xr0 a b vss
# resistor`, `xc3 a b vss mimcap`, `xc4 a b vss moscap` (varactor, drawn as a capacitor), `xl0 a b vss ind`; and the
# generic MOS model names of its Spectre decks (pch_hvt, nch_lvt, pch_25, nmos_rf ...). Consulted after the PDK registry.
_ALIGN_GENERIC = (
    _FallbackRule(r"(nmos|nfet|nch)(_?[a-z0-9]+)*", "nmos", ("d", "g", "s", "b")),
    _FallbackRule(r"(pmos|pfet|pch)(_?[a-z0-9]+)*", "pmos", ("d", "g", "s", "b")),
    _FallbackRule(r"resistor", "res", ("p", "n", "b"), 1),
    _FallbackRule(r"(mimcap|momcap|capacitor|moscap)(_[a-z0-9]+)*", "cap", ("p", "n", "b"), 1),
    _FallbackRule(r"(ind|inductor)", "ind", ("p", "n", "b", "ct"), 2),
    _FallbackRule(r"spiral_sym_ct\w*", "ind", ("p", "n", "b", "ct")),
)


def align_generic_lookup(model: str):
    """(kind, pin_order, n_optional) of an ALIGN-public generic primitive model name, or None."""
    m = (model or "").lower()
    for r in _ALIGN_GENERIC:
        if re.fullmatch(r.pattern, m):
            return r.kind, r.pins, r.optional
    return None


def fallback_lookup(model: str):
    """(kind, pin_order, n_optional) of an X-called PDK primitive under the interim WP-A rules, or None."""
    m = (model or "").lower()
    for r in _PDK_FALLBACK:
        if re.fullmatch(r.pattern, m):
            return r.kind, r.pins, r.optional
    return None


def registry_lookup(model: str, registry=None):
    """(kind, pin_order, n_optional) of a PDK primitive: `registry(model)` if given, else pdk.lookup (WP-I) when it
    is implemented, else the interim fallback rules. Returns None when no rule matches."""
    if registry is False:
        return None
    if registry is not None:
        return _norm_reg(registry(model))
    try:
        from .. import pdk
        r = pdk.lookup(model)
    except NotImplementedError:
        r = "fallback"
    except Exception:  # noqa: BLE001 - a broken registry must not break parsing; fall back
        r = "fallback"
    if isinstance(r, str) and r == "fallback":
        return fallback_lookup(model) or align_generic_lookup(model)
    return _norm_reg(r) if r is not None else align_generic_lookup(model)


# minimum terminal count per kind when a registry returns (kind, pin_order) only: the first len(nodes) roles are
# used (resistor/capacitor bodies, BJT substrates are optional trailing terminals; DATA_to_WPA request 1)
_MIN_PINS = {"nmos": 4, "pmos": 4, "res": 2, "cap": 2, "diode": 2, "npn": 3, "pnp": 3, "ind": 2}


def _norm_reg(r):
    if r is None:
        return None
    kind, order = r[0], tuple(r[1])
    if len(r) > 2:
        return kind, order, int(r[2])
    return kind, order, max(0, len(order) - _MIN_PINS.get(kind, len(order)))


# ---------------------------------------------------------------------------------------------------- context
@dataclass
class DeckInfo:
    """What the element grammar needs to know about the deck (collected in a first pass)."""
    dialect: str = "spice"                         # deck dialect
    models: dict = field(default_factory=dict)     # lower name -> (name, type lower, params_raw)
    subckts: dict = field(default_factory=dict)    # lower name -> (name, ports tuple)
    params: dict = field(default_factory=dict)     # scope ('<top>' or subckt lower name) -> set of lower names
    registry: object = None
    case_sensitive: bool = False

    def model_type(self, name: str):
        m = self.models.get((name or "").lower())
        return m[1] if m else None

    def is_param(self, name: str, scope: str | None) -> bool:
        n = (name or "").lower()
        if n in self.params.get("<top>", set()):
            return True
        return scope is not None and n in self.params.get(scope.lower(), set())


@dataclass
class Element:
    """Result of parsing one element statement."""
    name: str
    kind: str
    letter: str
    pins: dict
    model: str = ""
    params: dict = field(default_factory=dict)      # lower key -> text (round-2 layout: 'value', 'area', 'ctrl')
    params_raw: dict = field(default_factory=dict)  # lower key -> verbatim text
    pin_names: tuple | None = None
    refs: dict = field(default_factory=dict)
    expr: str | None = None
    kind_source: str = ""
    dialect: str = "spice"
    spiceprefix: str = ""
    generic: bool = False
    syntax: str = "spice"                           # 'spice' | 'spectre'
    notes: list = field(default_factory=list)


# ---------------------------------------------------------------------------------------------------- helpers
_KV_RE = re.compile(r"^([A-Za-z_][\w.$#!]*)=(.+)$", re.S)
_IDENT_RE = re.compile(r"^[A-Za-z_][\w.$#!\[\]<>:-]*$")


def is_kv(text: str) -> bool:
    return bool(_KV_RE.match(text)) and not text.startswith(("{", "(", "'", '"'))


def split_kv(text: str):
    m = _KV_RE.match(text)
    return m.group(1), m.group(2)


def value_kind(text: str, nd: str) -> str:
    """'num' | 'ambiguous' | 'expr' | 'ident' | 'other' of a token in a value position."""
    t = (text or "").strip()
    if not t:
        return "other"
    if t[0] in "{'\"(":
        return "expr"
    st, _v, _why = NUM.classify(t, nd)
    if st == "num":
        return "num"
    if st == "ambiguous":
        return "ambiguous"
    if re.fullmatch(r"[A-Za-z_][\w.]*", t):
        return "ident"
    if re.search(r"[-+*/^()]", t):
        return "expr"
    return "other"


def _amb_reason(text: str, nd: str) -> str:
    st, _v, why = NUM.classify(text.strip(), nd)
    return f"ambiguous number {text!r} in dialect {nd}: {why}"


_REF_V_RE = re.compile(r"\bv\s*\(\s*([^,()\s]+)\s*(?:,\s*([^,()\s]+)\s*)?\)", re.I)
_REF_I_RE = re.compile(r"\bi\s*\(\s*([^,()\s]+)\s*\)", re.I)


def expr_refs(expr: str) -> dict:
    """{'v_nodes': [...], 'i_branches': [...]} extracted from a behavioural expression (V(n), V(n1,n2), I(Vx))."""
    vn, ib = [], []
    for m in _REF_V_RE.finditer(expr or ""):
        for g in m.groups():
            if g and g not in vn:
                vn.append(g)
    for m in _REF_I_RE.finditer(expr or ""):
        if m.group(1) not in ib:
            ib.append(m.group(1))
    out = {}
    if vn:
        out["v_nodes"] = vn
    if ib:
        out["i_branches"] = [(x,) for x in ib]
    return out


def mos_polarity_heuristic(model: str) -> str:
    """Round-2 name heuristic (netlist._mos_polarity without the model table)."""
    m = (model or "").lower()
    if re.search(r"(^|_|\b)(p|pmos|pfet|pch)", m) and not re.search(r"(^|_|\b)(n|nmos|nfet|nch)", m):
        return "pmos"
    if "pmos" in m or "pfet" in m or "pch" in m:
        return "pmos"
    return "nmos"


# ---------------------------------------------------------------------------------------------------- directives
def classify_statement(stmt, dialect: str = "spice") -> tuple:
    """(cls, disposition) of a RawStatement/Statement per the directive whitelist (I7 §4.2). Elements give
    ('element', 'device'); the final disposition of directives that need deck context (.include resolution, option
    keys) is refined by the deck assembly."""
    block = getattr(stmt, "block", None)
    if block == "control":
        return "control", "kept_verbatim"
    if block == "after_end":
        return "after_end", "comment"
    if block == "title":
        return "title", "title"
    if block == "blank":
        return "blank", "comment"
    if block == "comment":
        text = (getattr(stmt, "raw", "") or "").strip()
        if text.lower().startswith("*n2s:"):
            return "pragma", "applied"
        return "comment", "comment"
    code = (getattr(stmt, "code", None) or getattr(stmt, "raw", "") or "").strip()
    if not code:
        return "blank", "comment"
    word = code.split(None, 1)[0].lower()
    d = getattr(stmt, "dialect", None) or dialect
    if word.startswith("."):
        cls = _DIRECTIVE_CLASS.get(word)
        if cls is None:
            return "unknown", "rejected"
        if cls in ("alter", "if", "data"):
            return cls, "rejected"
        if cls in ("analysis", "output", "measure", "ic", "nodeset"):
            return cls, "kept_verbatim"
        if cls == "control":
            return "control", "kept_verbatim"
        if cls == "func":
            return "func", ("kept_verbatim" if d == "ltspice" else "rejected")
        return cls, "applied"
    if word.startswith("simulator"):
        return "simulator", "applied"
    if d == "spectre" and (word in SPECTRE_KEYWORDS and not _looks_like_instance(code)):
        if word == "global":
            return "global", "applied"
        return "spectre_kw", "rejected"
    return "element", "device"


def _looks_like_instance(code: str) -> bool:
    from .lexer import SPECTRE_INST_RE
    return bool(SPECTRE_INST_RE.match(code))


# ---------------------------------------------------------------------------------------------------- elements
def _node_ok(tok) -> bool:
    t = tok.text
    return bool(t) and not is_kv(t) and t[0] not in "{'\"(" and "=" not in t


def parse_element(stmt, ctx, scope: str | None = None) -> Element:
    """Parse one element statement (RawStatement with tokens) into an Element, assigning a role to every token.
    `ctx` is a DeckInfo. Raises GrammarError with the rejection reason."""
    toks = list(stmt.tokens)
    if not toks:
        raise GrammarError("empty statement")
    name_tok = toks[0]
    name = name_tok.text
    sd = getattr(stmt, "dialect", None) or ctx.dialect
    nd = num_dialect(sd)
    if stmt.issues:
        raise GrammarError("; ".join(stmt.issues))
    code = stmt.code.strip()
    from .lexer import SPECTRE_INST_RE
    spectre_syntax = len(toks) >= 3 and toks[1].text.startswith("(") and bool(SPECTRE_INST_RE.match(code))
    if sd == "spectre" or spectre_syntax:
        if not spectre_syntax:
            raise GrammarError(f"{name}: Spectre statement outside the supported instance syntax "
                               f"'name (nodes) master [k=v ...]'")
        return _parse_spectre_instance(stmt, toks, ctx, scope)
    if not re.match(r"[A-Za-z]", name):
        raise GrammarError(f"{name!r} is not an element name (elements start with a letter)")
    name_tok.role = "name"
    letter = name[0].upper()
    if letter in REJECTED_LETTERS:
        raise GrammarError(f"{name}: element letter '{letter}' ({REJECT_WHY[letter]}) is not supported in the MVP")
    rest = toks[1:]
    fn = _LETTER_PARSERS.get(letter)
    if fn is None:
        raise GrammarError(f"{name}: unknown element letter '{letter}'")
    el = fn(name, letter, rest, ctx, scope, nd)
    el.dialect = sd if sd not in ("auto", "spectre_inst") else ("spice" if sd == "auto" else "spectre")
    left = [t for t in toks if not t.role]
    if left:
        t = left[0]
        raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    return el


def _kvs(name, toks, el: Element, nd, roles="param"):
    for t in toks:
        k, v = split_kv(t.text)
        kl = k.lower()
        if value_kind(v, nd) == "ambiguous":
            raise GrammarError(f"{name}: {_amb_reason(v, nd)} (parameter {k})")
        el.params[kl] = v
        el.params_raw[kl] = v
        t.role = roles


def _split_positional(rest):
    """(positional tokens before the first k=v, k=v tokens, leftover positional tokens after a k=v)."""
    pos, kv, late = [], [], []
    seen_kv = False
    for t in rest:
        if is_kv(t.text):
            kv.append(t)
            seen_kv = True
        elif seen_kv:
            late.append(t)
        else:
            pos.append(t)
    return pos, kv, late


def _nodes(name, toks, n, what="nodes"):
    if len(toks) < n:
        raise GrammarError(f"{name}: needs {n} {what}, got {len(toks)}")
    for t in toks[:n]:
        if not _node_ok(t):
            raise GrammarError(f"{name}: {t.text!r} is not a node name")
        t.role = "node"
    return [t.text for t in toks[:n]]


def _parse_rcl(name, letter, rest, ctx, scope, nd) -> Element:
    kind = LETTER_KIND[letter]
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    nodes = _nodes(name, pos, 2)
    el = Element(name=name, kind=kind, letter=letter, pins={"p": nodes[0], "n": nodes[1]})
    vkeys = VALUE_KEYS[kind]
    has_vparam = any(split_kv(t.text)[0].lower() in vkeys for t in kv)
    value = None
    model = None
    for t in pos[2:]:
        vk = value_kind(t.text, nd)
        if vk == "ambiguous":
            raise GrammarError(f"{name}: {_amb_reason(t.text, nd)}")
        if vk in ("num", "expr") and value is None:
            value = t
            t.role = "value"
        elif vk == "ident":
            low = t.text.lower()
            if ctx.model_type(low) is not None and model is None:
                model = t
            elif ctx.is_param(low, scope) and value is None:
                value = t
                t.role = "value"
                continue
            elif low in BARE_KIND_MODELS[kind] and model is None:
                model = t
            elif has_vparam and model is None:
                model = t
            elif (model is None and ctx.registry is not None and ctx.registry is not False and
                  registry_lookup(t.text, ctx.registry) == (kind, ("p", "n"), 0)):
                # Explicit model-only passive signature; no inferred value,
                # defaults or implicit registry lookup.
                model = t
                el.kind_source = "registry"
            else:
                raise GrammarError(f"{name}: {t.text!r} is neither a value, a defined parameter nor a defined "
                                   f".model (n+ n- [value|mname] [params])")
            t.role = "model"
        else:
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    if value is not None:
        el.params["value"] = value.text
        el.params_raw["value"] = value.text
    el.model = model.text if model is not None else ""
    _kvs(name, kv, el, nd)
    if value is not None and any(split_kv(t.text)[0].lower() == "value" for t in kv):
        raise GrammarError(f"{name}: positional value and value= both given")
    el.kind_source = el.kind_source or "keyword"
    return el


def _parse_k(name, letter, rest, ctx, scope, nd) -> Element:
    pos, kv, late = _split_positional(rest)
    if late or kv:
        bad = (late or kv)[0]
        raise GrammarError(f"{name}: unexpected {bad.text!r} (K L1 L2 [L3 ...] k)")
    if len(pos) < 3:
        raise GrammarError(f"{name}: a coupling needs at least two inductors and a coefficient")
    *ls, k = pos
    for t in ls:
        if not re.match(r"[Ll]", t.text) or not _node_ok(t):
            raise GrammarError(f"{name}: {t.text!r} is not an inductor name")
        t.role = "ref"
    vk = value_kind(k.text, nd)
    if vk == "ambiguous":
        raise GrammarError(f"{name}: {_amb_reason(k.text, nd)}")
    if vk not in ("num", "expr") and not (vk == "ident" and ctx.is_param(k.text, scope)):
        raise GrammarError(f"{name}: coupling coefficient {k.text!r} is not a value")
    k.role = "value"
    el = Element(name=name, kind="coupling", letter="K", pins={})
    el.params["k"] = k.text
    el.params_raw["k"] = k.text
    el.refs = {"l": [(t.text,) for t in ls], "k": k.text}
    el.kind_source = "keyword"
    return el


def _parse_d(name, letter, rest, ctx, scope, nd) -> Element:
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    nodes = _nodes(name, pos, 2)
    el = Element(name=name, kind="diode", letter="D", pins={"a": nodes[0], "k": nodes[1]})
    more = pos[2:]
    if more:
        m = more[0]
        if value_kind(m.text, nd) in ("num", "expr") or not _node_ok(m):
            raise GrammarError(f"{name}: {m.text!r} is not a model name (a k mname [area])")
        m.role = "model"
        el.model = m.text
        for t in more[1:]:
            vk = value_kind(t.text, nd)
            if t.text.lower() == "off":
                t.role = "keyword"
            elif vk in ("num", "expr") and "area" not in el.params:
                t.role = "area"
                el.params["area"] = t.text
                el.params_raw["area"] = t.text
            elif vk == "ambiguous":
                raise GrammarError(f"{name}: {_amb_reason(t.text, nd)}")
            else:
                raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    else:
        el.notes.append("diode without a model name")
    _kvs(name, kv, el, nd)
    t = ctx.model_type(el.model)
    el.kind_source = "model_card" if t == "d" else "keyword"
    return el


def _model_index(pos, nd):
    """Index of the last positional token that is neither numeric nor an expression nor a keyword ('off')."""
    for i in range(len(pos) - 1, -1, -1):
        t = pos[i].text
        vk = value_kind(t, nd)
        if t.lower() in ("off", "on"):
            continue
        if vk in ("num", "expr"):
            continue
        return i
    return None


def _parse_q(name, letter, rest, ctx, scope, nd) -> Element:
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    mi = _model_index(pos, nd)
    if mi is None:
        raise GrammarError(f"{name}: no model name (c b e [s] mname [area])")
    if mi not in (3, 4):
        raise GrammarError(f"{name}: {mi} node tokens before the model {pos[mi].text!r}; a BJT has 3 or 4 nodes "
                           f"(c b e [s] mname [area])")
    nodes = _nodes(name, pos, mi)
    model = pos[mi]
    model.role = "model"
    roles = ("c", "b", "e", "s")
    el = Element(name=name, kind="npn", letter="Q", pins=dict(zip(roles, nodes)), model=model.text)
    for t in pos[mi + 1:]:
        vk = value_kind(t.text, nd)
        if t.text.lower() == "off":
            t.role = "keyword"
        elif vk in ("num", "expr") and "area" not in el.params:
            t.role = "area"
            el.params["area"] = t.text
            el.params_raw["area"] = t.text
        elif vk == "ambiguous":
            raise GrammarError(f"{name}: {_amb_reason(t.text, nd)}")
        else:
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    _kvs(name, kv, el, nd)
    el.kind, el.kind_source = _bjt_kind(model.text, ctx)
    return el


def _bjt_kind(model: str, ctx):
    low = model.lower()
    t = ctx.model_type(low)
    if t in ("npn", "pnp", "lpnp"):
        return ("pnp" if t in ("pnp", "lpnp") else "npn"), "model_card"
    r = registry_lookup(model, ctx.registry)
    if r is not None and r[0] in ("npn", "pnp"):
        return r[0], "registry"
    if low in BJT_PARTS:
        return BJT_PARTS[low], "part_table"
    if low in ("npn", "pnp"):
        return low, "keyword"
    return ("pnp" if "pnp" in low else "npn"), "heuristic"


_SOI_LEVELS = {"10", "57", "58", "70"}


def _parse_m(name, letter, rest, ctx, scope, nd) -> Element:
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    mi = _model_index(pos, nd)
    if mi is None:
        raise GrammarError(f"{name}: no model name (d g s b mname [params])")
    model = pos[mi]
    for t in pos[mi + 1:]:
        if t.text.lower() == "off":
            t.role = "keyword"
        else:
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    n = mi
    mtype = ctx.model_type(model.text)
    card = ctx.models.get(model.text.lower())
    if n == 3:
        if mtype != "vdmos":
            raise GrammarError(f"{name}: 3 node tokens before the model {model.text!r}: a 3-terminal MOS is only "
                               f"accepted for a known VDMOS model (d g s b mname)")
    elif n in (5, 6, 7):
        level = None
        if card:
            level = str(card[2].get("level", "")).strip()
        if not (mtype in ("nmos", "pmos") and level in _SOI_LEVELS):
            raise GrammarError(f"{name}: {n} node tokens before the model {model.text!r}: a MOS with more than 4 "
                               f"terminals needs a known SOI model (ambiguous otherwise)")
    elif n != 4:
        raise GrammarError(f"{name}: {n} node tokens before the model {model.text!r}; a MOS has 4 nodes "
                           f"(d g s b mname)")
    nodes = _nodes(name, pos, n)
    model.role = "model"
    roles = ("d", "g", "s", "b", "n5", "n6", "n7")
    pins = dict(zip(roles, nodes))
    if n == 3:
        pins["b"] = nodes[2]
    el = Element(name=name, kind="nmos", letter="M", pins=pins, model=model.text)
    _kvs(name, kv, el, nd)
    el.kind, el.kind_source = _mos_kind(model.text, ctx)
    return el


def _mos_kind(model: str, ctx):
    low = model.lower()
    t = ctx.model_type(low)
    if t in ("nmos", "pmos"):
        return t, "model_card"
    if t == "vdmos":
        card = ctx.models.get(low)
        raw = " ".join(f"{k}={v}" for k, v in card[2].items()).lower() if card else ""
        return ("pmos" if "pchan" in raw else "nmos"), "model_card"
    r = registry_lookup(model, ctx.registry)
    if r is not None and r[0] in ("nmos", "pmos"):
        return r[0], "registry"
    if low in KIND_KEYWORDS and KIND_KEYWORDS[low] in ("nmos", "pmos"):
        return KIND_KEYWORDS[low], "keyword"
    return mos_polarity_heuristic(model), "heuristic"


def _parse_vi(name, letter, rest, ctx, scope, nd) -> Element:
    kind = LETTER_KIND[letter]
    pos, kv, late = _split_positional(rest)
    nodes = _nodes(name, pos, 2)
    el = Element(name=name, kind=kind, letter=letter, pins={"p": nodes[0], "n": nodes[1]})
    parts = pos[2:] + late
    for t in parts:
        vk = value_kind(t.text, nd)
        low = t.text.lower()
        if vk == "ambiguous":
            raise GrammarError(f"{name}: {_amb_reason(t.text, nd)}")
        if vk in ("num", "expr") or low in SOURCE_KEYWORDS or re.match(r"^[A-Za-z]+\(", t.text) \
                or (vk == "ident" and ctx.is_param(low, scope)):
            t.role = "value_part"
        else:
            raise GrammarError(f"{name}: {t.text!r} is not part of a source value ([[DC] v] [AC m [ph]] [FUNC(...)])")
    if parts:
        txt = " ".join(t.text for t in pos[2:] + late)
        el.params["value"] = txt
        el.params_raw["value"] = txt
    _kvs(name, kv, el, nd)
    el.kind_source = "keyword"
    return el


_GENERIC_KW = ("value", "table", "laplace", "freq", "chebyshev", "vol", "cur")


def _parse_eg(name, letter, rest, ctx, scope, nd) -> Element:
    texts = [t.text for t in rest]
    if any(x.upper().startswith("POLY") for x in texts):
        raise GrammarError(f"{name}: POLY(n) controlled sources are not supported in the MVP")
    generic = any(x.lower() in _GENERIC_KW or split_kv(x)[0].lower() in _GENERIC_KW
                  for x in texts if x and (is_kv(x) or x.lower() in _GENERIC_KW))
    if generic:
        nodes = _nodes(name, rest, 2)
        el = Element(name=name, kind="generic", letter=letter, pins={"p0": nodes[0], "p1": nodes[1]}, generic=True,
                     pin_names=("p", "n"))
        body = rest[2:]
        exprs = []
        for t in body:
            if is_kv(t.text):
                k, v = split_kv(t.text)
                el.params[k.lower()] = v
                el.params_raw[k.lower()] = v
                t.role = "expr" if k.lower() in _GENERIC_KW else "param"
                if k.lower() in _GENERIC_KW:
                    exprs.append(t.text)
            elif t.text.lower() in _GENERIC_KW or t.text == "=":
                t.role = "keyword"
                exprs.append(t.text)
            else:
                t.role = "expr"
                exprs.append(t.text)
        el.expr = " ".join(exprs)
        el.refs = expr_refs(el.expr)
        el.kind_source = "keyword"
        return el
    kind = LETTER_KIND[letter]
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    nodes = _nodes(name, pos, 4)
    el = Element(name=name, kind=kind, letter=letter, pins=dict(zip(("p", "n", "cp", "cn"), nodes)))
    gain = pos[4:]
    if len(gain) > 1:
        raise GrammarError(f"unconsumed token {gain[1].text!r} (line {gain[1].line}, col {gain[1].col + 1}) in {name}")
    if gain:
        g = gain[0]
        vk = value_kind(g.text, nd)
        if vk == "ambiguous":
            raise GrammarError(f"{name}: {_amb_reason(g.text, nd)}")
        if vk not in ("num", "expr") and not (vk == "ident" and ctx.is_param(g.text, scope)):
            raise GrammarError(f"{name}: gain {g.text!r} is not a value")
        g.role = "value"
        el.params["value"] = g.text
        el.params_raw["value"] = g.text
    _kvs(name, kv, el, nd)
    el.kind_source = "keyword"
    return el


def _parse_fh(name, letter, rest, ctx, scope, nd) -> Element:
    if any(t.text.upper().startswith("POLY") for t in rest):
        raise GrammarError(f"{name}: POLY(n) controlled sources are not supported in the MVP")
    kind = LETTER_KIND[letter]
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    nodes = _nodes(name, pos, 2)
    if len(pos) < 4:
        raise GrammarError(f"{name}: needs n+ n- vname gain")
    vname, gain = pos[2], pos[3]
    if len(pos) > 4:
        t = pos[4]
        raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    if not _node_ok(vname) or value_kind(vname.text, nd) != "ident":
        raise GrammarError(f"{name}: controlling source {vname.text!r} is not an element name")
    vname.role = "ref"
    vk = value_kind(gain.text, nd)
    if vk == "ambiguous":
        raise GrammarError(f"{name}: {_amb_reason(gain.text, nd)}")
    if vk not in ("num", "expr") and not (vk == "ident" and ctx.is_param(gain.text, scope)):
        raise GrammarError(f"{name}: gain {gain.text!r} is not a value")
    gain.role = "value"
    el = Element(name=name, kind=kind, letter=letter, pins={"p": nodes[0], "n": nodes[1]})
    el.params["ctrl"] = vname.text
    el.params_raw["ctrl"] = vname.text
    el.params["value"] = gain.text
    el.params_raw["value"] = gain.text
    el.refs = {"ctrl": (vname.text,)}
    _kvs(name, kv, el, nd)
    el.kind_source = "keyword"
    return el


def _parse_x(name, letter, rest, ctx, scope, nd) -> Element:
    pos, kv, params_kw = [], [], None
    seen = False
    for t in rest:
        if t.text.lower() == "params:":
            params_kw = t
            seen = True
            t.role = "keyword"
            continue
        if is_kv(t.text):
            kv.append(t)
            seen = True
        elif seen:
            raise GrammarError(f"{name}: positional token {t.text!r} after the parameters")
        else:
            pos.append(t)
    if not pos:
        raise GrammarError(f"{name}: no subcircuit name (nodes... subname [params:] [k=v ...])")
    sub = pos[-1]
    node_toks = pos[:-1]
    # round 7 (hierarchical cells): a name the deck defines as a subcircuit is one, even when it reads like an
    # expression (xschem cell names such as 'ota-5t' or 'res-13k'); only an undefined token is judged by its form
    defined = sub.text.lower() in (ctx.subckts or {})
    if not defined and (value_kind(sub.text, nd) in ("num", "expr", "ambiguous") or not _node_ok(sub)):
        raise GrammarError(f"{name}: {sub.text!r} is not a subcircuit name")
    sub.role = "model"
    # An explicit design subcircuit is authoritative. Registry patterns include short names such as nfet*, which
    # otherwise mistake ALIGN's nfet2x (two series MOS devices) for a single PDK transistor and skip its body.
    reg = None if sub.text.lower() in ctx.subckts else registry_lookup(sub.text, ctx.registry)
    if reg is not None and not (len(reg[1]) - reg[2] <= len(node_toks) <= len(reg[1])) and ctx.registry is None:
        alt = align_generic_lookup(sub.text)       # round 5: ALIGN's generic primitives (e.g. 'ind' with a substrate
        if alt is not None and len(alt[1]) - alt[2] <= len(node_toks) <= len(alt[1]):   # pin) when a PDK rule
            reg = alt                                                                      # of the same name does not fit
    if reg is not None:
        kind, order, opt = reg
        if not (len(order) - opt <= len(node_toks) <= len(order)):
            raise GrammarError(f"{name}: {len(node_toks)} nodes for the PDK primitive {sub.text} "
                               f"({' '.join(order)})")
        nodes = _nodes(name, node_toks, len(node_toks))
        order = tuple(str(x).lower() for x in order)
        el = Element(name=name, kind=kind, letter="X", pins=dict(zip(order, nodes)), model=sub.text,
                     spiceprefix="X", kind_source="registry")
        _kvs(name, kv, el, nd)
        return el
    nodes = _nodes(name, node_toks, len(node_toks)) if node_toks else []
    el = Element(name=name, kind="subckt", letter="X", pins={f"p{i}": n for i, n in enumerate(nodes)},
                 model=sub.text, kind_source="keyword")
    d = ctx.subckts.get(sub.text.lower())
    if d is not None:
        el.pin_names = tuple(d[1])
        if len(nodes) != len(d[1]):
            raise GrammarError(f"{name}: {len(nodes)} nodes for subckt {d[0]} with {len(d[1])} ports "
                               f"({' '.join(d[1])})")
    _kvs(name, kv, el, nd)
    return el


def _gpins(roles, nodes):
    """Generic boxes keep positional pins p0..pn (drawn as N-pin boxes, I7 §4.2); `pin_names` holds the letter's
    terminal names (B: p n; S: p n cp cn; J/Z: d g s; T: p1 n1 p2 n2)."""
    return {f"p{i}": n for i, n in enumerate(nodes)}, tuple(roles[:len(nodes)])


def _parse_generic(name, letter, rest, ctx, scope, nd) -> Element:
    pins_roles = GENERIC_PINS[letter]
    el = Element(name=name, kind="generic", letter=letter, pins={}, generic=True, kind_source="keyword")
    if letter == "B":
        pos, kv, late = _split_positional(rest)
        if late:
            raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
        nodes = _nodes(name, pos, 2)
        if len(pos) > 2:
            t = pos[2]
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
        el.pins, el.pin_names = _gpins(pins_roles, nodes)
        exprs = []
        for t in kv:
            k, v = split_kv(t.text)
            el.params[k.lower()] = v
            el.params_raw[k.lower()] = v
            if k.lower() in ("v", "i"):
                t.role = "expr"
                exprs.append(t.text)
            else:
                t.role = "param"
        if not exprs:
            raise GrammarError(f"{name}: a behavioural source needs V=expr or I=expr")
        el.expr = " ".join(exprs)
        el.refs = expr_refs(el.expr)
        return el
    pos, kv, late = _split_positional(rest)
    if late:
        raise GrammarError(f"{name}: positional token {late[0].text!r} after a parameter")
    if letter == "T":
        nodes = _nodes(name, pos, 4)
        if len(pos) > 4:
            t = pos[4]
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
        if not kv:
            raise GrammarError(f"{name}: a transmission line needs its parameters (z0=, td= or f=)")
        el.pins, el.pin_names = _gpins(pins_roles, nodes)
        _kvs(name, kv, el, nd)
        return el
    if letter == "W":
        nodes = _nodes(name, pos, 2)
        if len(pos) < 4:
            raise GrammarError(f"{name}: needs n+ n- vname mname")
        vname, model = pos[2], pos[3]
        if value_kind(vname.text, nd) != "ident":
            raise GrammarError(f"{name}: controlling source {vname.text!r} is not an element name")
        vname.role = "ref"
        model.role = "model"
        el.refs = {"ctrl": (vname.text,)}
        el.params["ctrl"] = vname.text
        el.params_raw["ctrl"] = vname.text
        tail = pos[4:]
    else:
        n = len(pins_roles)
        nodes = _nodes(name, pos, n)
        if len(pos) <= n:
            raise GrammarError(f"{name}: no model name")
        model = pos[n]
        if value_kind(model.text, nd) != "ident":
            raise GrammarError(f"{name}: {model.text!r} is not a model name")
        model.role = "model"
        tail = pos[n + 1:]
    el.pins, el.pin_names = _gpins(pins_roles, nodes)
    el.model = model.text
    for t in tail:
        vk = value_kind(t.text, nd)
        if t.text.lower() in ("on", "off"):
            t.role = "keyword"
        elif letter in "JZ" and vk in ("num", "expr") and "area" not in el.params:
            t.role = "area"
            el.params["area"] = t.text
            el.params_raw["area"] = t.text
        else:
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    _kvs(name, kv, el, nd)
    return el


_LETTER_PARSERS = {"R": _parse_rcl, "C": _parse_rcl, "L": _parse_rcl, "K": _parse_k, "D": _parse_d, "Q": _parse_q,
                   "M": _parse_m, "V": _parse_vi, "I": _parse_vi, "E": _parse_eg, "G": _parse_eg, "F": _parse_fh,
                   "H": _parse_fh, "X": _parse_x, "B": _parse_generic, "S": _parse_generic, "W": _parse_generic,
                   "J": _parse_generic, "Z": _parse_generic, "T": _parse_generic}


def _parse_spectre_instance(stmt, toks, ctx, scope) -> Element:
    from .lexer import subtokens
    name_tok, grp, master = toks[0], toks[1], toks[2]
    name = name_tok.text
    name_tok.role = "name"
    inner = grp.text
    pieces = [(0, 1)]
    for m in re.finditer(r"[^\s()]+", inner[1:-1]):
        pieces.append((m.start() + 1, m.end() + 1))
    pieces.append((len(inner) - 1, len(inner)))
    subs = subtokens(stmt, grp, pieces)
    subs[0].role = "keyword"
    subs[-1].role = "keyword"
    nodes = [t.text for t in subs[1:-1]]
    for t in subs[1:-1]:
        t.role = "node"
    # replace the group token by its sub-tokens in the statement's token list (coverage per character)
    idx = stmt.tokens.index(grp)
    stmt.tokens[idx:idx + 1] = subs
    master.role = "model"
    mlow = master.text.lower()
    nd = "spectre"
    el = Element(name=name, kind="subckt", letter="X", pins={}, model=master.text, syntax="spectre",
                 dialect="spectre")
    for t in toks[3:]:
        if not is_kv(t.text):
            raise GrammarError(f"unconsumed token {t.text!r} (line {t.line}, col {t.col + 1}) in {name}")
    _kvs(name, toks[3:], el, nd)
    declared = mlow in ctx.subckts
    kind = "subckt" if declared else KIND_KEYWORDS.get(mlow)
    src = "keyword"
    if kind is None:
        mt = ctx.model_type(mlow)
        if mt in MODEL_TYPE_KIND and MODEL_TYPE_KIND[mt] in ("nmos", "pmos", "npn", "pnp", "diode", "res", "cap",
                                                              "ind"):
            kind, src = MODEL_TYPE_KIND[mt], "model_card"
    reg = None
    if kind is None:
        reg = registry_lookup(master.text, ctx.registry)
        if reg is not None:
            kind, src = reg[0], "registry"
    if kind is None or kind == "subckt":
        el.kind = "subckt"
        el.pins = {f"p{i}": n for i, n in enumerate(nodes)}
        d = ctx.subckts.get(mlow)
        if d is not None:
            el.pin_names = tuple(d[1])
            if len(nodes) != len(d[1]):
                raise GrammarError(f"{name}: {len(nodes)} nodes for subckt {d[0]} with {len(d[1])} ports")
        el.kind_source = "keyword"
        return el
    from ..netlist import PIN_ROLES
    roles = reg[1] if reg is not None else PIN_ROLES[kind]
    if kind in ("nmos", "pmos") and len(nodes) == 3 and mlow.endswith("3"):
        nodes = nodes + [nodes[2]]
    if kind in ("npn", "pnp"):
        roles = ("c", "b", "e", "s")
        if len(nodes) not in (3, 4):
            raise GrammarError(f"{name}: a BJT has 3 or 4 nodes, got {len(nodes)}")
    elif len(nodes) != len(roles):
        raise GrammarError(f"{name}: {len(nodes)} nodes for a {master.text} ({' '.join(roles)})")
    el.kind = kind
    el.letter = KIND_LETTER.get(kind, "X")
    el.pins = dict(zip(roles, nodes))
    el.kind_source = src
    return el


def assign_roles(stmt, dialect: str = "spice", registry=None) -> list:
    """Give every token of an element statement exactly one role; raise UnsupportedNetlistError on leftovers.
    (Context-free use: no .model / .subckt / .param knowledge.)"""
    from .ledger import UnsupportedNetlistError
    ctx = DeckInfo(dialect=dialect, registry=registry)
    try:
        parse_element(stmt, ctx)
    except GrammarError as e:
        raise UnsupportedNetlistError(f"{getattr(stmt, 'file', '<input>')}:{stmt.lines[0]}: {e}: "
                                      f"{stmt.code.strip()}") from e
    return list(stmt.tokens)


__all__ = ["TYPED_LETTERS", "GENERIC_LETTERS", "REJECTED_LETTERS", "DIRECTIVES_APPLIED", "DIRECTIVES_KEPT",
           "OPTION_KEYS_KEPT", "OPTION_KEYS_KEPT_EXTRA", "OPTION_KEYS_APPLIED", "OPTION_KEYS_REJECTED",
           "DIRECTIVES_REJECTED", "ElementRule", "GRAMMAR", "GrammarError", "DeckInfo", "Element",
           "classify_statement", "assign_roles", "parse_element", "registry_lookup", "fallback_lookup", "value_kind",
           "is_kv", "split_kv", "expr_refs", "KIND_KEYWORDS", "MODEL_TYPE_KIND", "KIND_LETTER", "SPECTRE_KEYWORDS",
           "strip_delims"]
