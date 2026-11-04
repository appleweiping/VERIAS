"""Attribute semantics (WP-B; ROUND3_PLAN.md §2.2 "values", §2.4 parts A/R/C; I1 §3.3, §4.2, §4.4).

`Canon` is the canonical value of a parameter, model, source spec or card: never a float. Expressions keep their text
and their evaluated value with the evaluation scope.

Equality of `Canon` is SEMANTIC (the `key`), never textual:
  * 'num'  : exact Decimal after the per-dialect scale table (spice.numbers): 1k == 1000 == 1e3; SPICE 1M != Spectre 1M.
  * 'expr' : evaluated value when known (rounded to 15 significant digits, i.e. "relative 1e-12" with a consistent
             hash), so `{rb}` with rb=20k == 20k; unresolved expressions compare by normalized text (braces/quotes and
             whitespace removed, case folded outside Spectre). The expression TEXT is provenance, compared separately by
             `expr_items` (expr_preserved, I1 §3.3).
  * 'id'   : identifiers (model, cell names), case folded in case-insensitive dialects; never parsed as a number.
  * 'src'  : V/I source spec: (dc, (ac mag, ac phase), transient function + args, extra tokens); 'V1 a 0 1' ==
             'V1 a 0 DC 1' == Spectre 'vsource dc=1'; an absent DC with no function is DC 0.
  * 'text' : opaque text (whitespace collapsed, case folded outside Spectre).
`Canon.dialect` (an addition to plan §2.2, default None = case-insensitive SPICE) only decides case folding and how
numbers inside a 'src' spec are read; it never enters equality otherwise.

Round-2 compatibility (ROUND3_DECISIONS K3): every function accepts round-2 devices (`params` raw strings, `model` str,
`dialect` None, controlling source in params['ctrl'], areas ad/as in params, extract's helper key 'inst') and round-3
devices (`params` of Canon, `refs`, `pin_params`). Nothing here is imported by a round-2 code path, so profile 'r2'
output is unchanged.

Interfaces for the verifier (graph.py, VER-G) and the readers/writers:
  signature(dev)           (kind label, Canon(model) | None, frozenset((key, Canon)))  - node label of a bound device
  pin_records(dev)         {role: frozenset((generic key, Canon))} for MOS d/s: ad|as -> 'area', pd|ps -> 'perim',
                           nrd|nrs -> 'nsq' (role-agnostic, so a D/S interchange carries its records with the pin)
  incidence_records(dev)   {net: tuple(sorted record labels)}: the multiset of pin records per incident net (the
                           collapsed d+s edge on one net carries both records: ad=1p as=2p == ad=2p as=1p there)
  refs_canon(dev, mapping) typed references (part R) -> pseudo-nets 'ctrl:<V>', 'kref:<L>' in graph.py
  oriented(dev, c)         terminal order is semantic (K member, ic= on C/L, branch-current reference)
  ref_problems(c)          [(device, relation, target, 'unresolved'|'wrong_kind')] against REF_KINDS
  ctx_items(c)             (C1 Counter, C2 Counter); attr_total / ref_total / expr_items; attr_diff / attr_prf
"""
from __future__ import annotations

import ast
import math
import re
from collections import Counter
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, Decimal, InvalidOperation, localcontext

from .spice.numbers import CASE_SENSITIVE, AmbiguousScale, classify, format_eng

CANON_KINDS = ("num", "expr", "src", "id", "text")
SIG_DIGITS = 15                          # evaluated expressions compare at relative ~1e-12 (I1 §3.3)
_BIG = Context(prec=4000)
_EVAL = Context(prec=50)


def _fold(s: str, dialect: str | None) -> str:
    return s if dialect in CASE_SENSITIVE else s.lower()


def _norm_dec(v: Decimal) -> Decimal:
    if v.is_zero():
        return Decimal(0)
    with localcontext(_BIG):
        return v.normalize()


def _round_sig(v: Decimal, digits: int = SIG_DIGITS) -> Decimal:
    if not v.is_finite() or v.is_zero():
        return Decimal(0) if v.is_zero() else v
    with localcontext(_BIG):
        q = Decimal(1).scaleb(v.adjusted() - digits + 1)
        return v.quantize(q, rounding=ROUND_HALF_EVEN).normalize()


_STRIP_RE = re.compile(r"^\s*(?:\{(.*)\}|'(.*)'|\"(.*)\")\s*$", re.S)


def strip_expr(text: str) -> str:
    """The expression inside one level of {..}, '..' or ".." delimiters (whitespace kept), else the text itself."""
    m = _STRIP_RE.match(text or "")
    if not m:
        return (text or "").strip()
    return next(g for g in m.groups() if g is not None).strip()


def norm_expr_text(text: str, dialect: str | None = None) -> str:
    """Normalized expression text: delimiters and all whitespace removed, case folded outside Spectre."""
    t = text or ""
    while True:
        s = strip_expr(t)
        if s == t.strip():
            break
        t = s
    return _fold(re.sub(r"\s+", "", t), dialect)


# ---------------------------------------------------------------------------------------------------- source specs
SRC_FUNCS = {"pulse": "PULSE", "sin": "SIN", "sine": "SIN", "exp": "EXP", "pwl": "PWL", "sffm": "SFFM", "am": "AM",
             "trnoise": "TRNOISE", "trrandom": "TRRANDOM", "pat": "PAT"}
_SRC_KW = {"dc", "ac", "distof1", "distof2"} | set(SRC_FUNCS)


def _src_tokens(text: str) -> list:
    """Tokens of a source spec; parentheses are separate tokens, commas separate, {..}/'..' groups kept whole."""
    out, cur, depth, quote = [], "", 0, None
    for ch in text or "":
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if depth:
            cur += ch
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            continue
        if ch == "{":
            depth = 1
            cur += ch
        elif ch in "'\"":
            quote = ch
            cur += ch
        elif ch in "(),=" or ch.isspace():
            if cur:
                out.append(cur)
                cur = ""
            if ch in "()=":
                out.append(ch)
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def parse_source(text: str, dialect: str | None = None) -> dict:
    """{'dc': Canon|None, 'ac': (Canon, Canon)|None, 'func': (NAME, (Canon, ...))|None, 'extra': (str, ...)} of a
    SPICE independent-source spec ('DC 1.8', '0 AC 1 SIN(0 1 1k)', 'PULSE(0 1.8 0 1n 1n 5n 10n)'). LTspice SINE is
    SIN. Values are read with canon_value (non-strict: an ambiguous number stays text)."""
    d = dialect or "spice"
    toks = _src_tokens(text)
    res = {"dc": None, "ac": None, "func": None, "extra": []}

    def val(t):
        return canon_value(t, d, strict=False)

    def is_val(t):
        return t not in ("(", ")", "=") and t.lower() not in _SRC_KW

    i, n, first = 0, len(toks), True
    while i < n:
        t, tl = toks[i], toks[i].lower()
        if tl == "dc":
            i += 1
            if i < n and toks[i] == "=":
                i += 1
            if i < n and is_val(toks[i]):
                res["dc"] = val(toks[i])
                i += 1
        elif tl == "ac":
            i += 1
            if i < n and toks[i] == "=":
                i += 1
            vals = []
            while i < n and len(vals) < 2 and is_val(toks[i]):
                vals.append(val(toks[i]))
                i += 1
            if vals:
                res["ac"] = (vals[0], vals[1] if len(vals) > 1 else Canon("num", "0", Decimal(0), None, d))
        elif tl in SRC_FUNCS:
            name = SRC_FUNCS[tl]
            i += 1
            args = []
            if i < n and toks[i] == "(":
                i += 1
                lvl = 1
                while i < n:
                    if toks[i] == "(":
                        lvl += 1
                    elif toks[i] == ")":
                        lvl -= 1
                        if lvl == 0:
                            i += 1
                            break
                    else:
                        args.append(val(toks[i]) if is_val(toks[i]) else Canon("text", toks[i], None, None, d))
                    i += 1
            else:
                while i < n and is_val(toks[i]):
                    args.append(val(toks[i]))
                    i += 1
            res["func"] = (name, tuple(args))
        elif tl in ("distof1", "distof2"):
            i += 1
            vals = []
            while i < n and len(vals) < 2 and is_val(toks[i]):
                vals.append(val(toks[i]).label)
                i += 1
            res["extra"].append(f"{tl}:{','.join(vals)}")
        elif t in ("(", ")", "="):
            i += 1
        elif first and res["dc"] is None and res["func"] is None and res["ac"] is None:
            res["dc"] = val(t)
            i += 1
        else:
            res["extra"].append(_fold(t, d))
            i += 1
        first = False
    res["extra"] = tuple(res["extra"])
    return res


def _src_key(text: str, dialect: str | None):
    p = parse_source(text, dialect)
    dc = p["dc"].key if p["dc"] is not None else (("v", Decimal(0)) if p["func"] is None else None)
    ac = (p["ac"][0].key, p["ac"][1].key) if p["ac"] else None
    fn = (p["func"][0], tuple(a.key for a in p["func"][1])) if p["func"] else None
    return (dc, ac, fn, p["extra"])


def render_source(c: "Canon") -> str:
    """Canonical display text of a 'src' Canon (numbers via format_eng; parses back to an equal key):
    '1.8' (DC only), '0 AC 1', 'DC 0 SIN(0,1,1k)'."""
    p = parse_source(c.text, c.dialect)
    out = []
    if p["dc"] is not None:
        out.append(display_value(p["dc"]))
        if p["func"] is not None or p["ac"] is not None or p["extra"]:
            out[0] = "DC " + out[0]
    if p["ac"] is not None:
        out.append("AC " + display_value(p["ac"][0]) + ("" if p["ac"][1].key == ("v", Decimal(0))
                                                       else " " + display_value(p["ac"][1])))
    if p["func"] is not None:
        out.append(p["func"][0] + "(" + ",".join(display_value(a) for a in p["func"][1]) + ")")
    out.extend(p["extra"])
    return " ".join(out) if out else "0"


def display_value(c: "Canon") -> str:
    """One value as the drawing shows it: numbers in engineering notation (format_eng, SPICE units), expressions as
    written without whitespace, identifiers and text as written, source specs canonical."""
    if c.kind == "num" and c.value is not None:
        return format_eng(c.value)
    if c.kind == "src":
        return render_source(c)
    if c.kind == "expr":
        return re.sub(r"\s+", "", c.text)
    return re.sub(r"\s+", " ", c.text.strip())


# ---------------------------------------------------------------------------------------------------- Canon
def _canon_key(c: "Canon"):
    k = c.kind
    if k == "num":
        if c.value is None:
            return ("x", norm_expr_text(c.text, c.dialect))
        return ("v", _norm_dec(c.value))
    if k == "expr":
        if c.value is not None:
            return ("v", _round_sig(c.value))
        return ("x", norm_expr_text(c.text, c.dialect))
    if k == "id":
        return ("id", _fold((c.text or "").strip(), c.dialect))
    if k == "text":
        return ("t", _fold(" ".join((c.text or "").split()), c.dialect))
    return ("src",) + _src_key(c.text, c.dialect)


def _key_label(key) -> str:
    if isinstance(key, Decimal):
        return str(key)
    if isinstance(key, tuple):
        return "(" + ",".join(_key_label(x) for x in key) + ")"
    return str(key)


@dataclass(frozen=True, eq=False)
class Canon:
    """Canonical value (§2.2). Equality and hash use `key` (semantic, see the module docstring)."""
    kind: str                     # 'num' | 'expr' | 'src' | 'id' | 'text'
    text: str                     # raw text as written (expression kept)
    value: Decimal | None = None  # evaluated value (per-dialect scale table; Spectre M = mega)
    scope: str | None = None      # evaluation scope path ('<top>', 'X1/')
    dialect: str | None = None    # source dialect: case rules and numbers inside 'src'; not part of equality

    def __post_init__(self):
        if self.kind not in CANON_KINDS:
            raise ValueError(f"Canon.kind must be one of {CANON_KINDS}, got {self.kind!r}")
        if self.value is not None and not isinstance(self.value, Decimal):
            object.__setattr__(self, "value", Decimal(str(self.value)))
        object.__setattr__(self, "_key", _canon_key(self))

    @property
    def key(self):
        """Semantic comparison key (hashable)."""
        return self._key

    @property
    def label(self) -> str:
        """Deterministic text of the key (graph labels, sorting, diffs)."""
        return _key_label(self._key)

    def display(self) -> str:
        return display_value(self)

    def __eq__(self, other):
        if isinstance(other, Canon):
            return self._key == other._key
        return NotImplemented

    def __hash__(self):
        return hash(self._key)

    def __str__(self):
        return self.text

    # round-2 consumers read Device.model / params as strings (K3 migration): str(c), c.lower(), c.upper() give the
    # raw text. Equality with a plain str stays False on purpose (a bare string has no dialect).
    def lower(self) -> str:
        return self.text.lower()

    def upper(self) -> str:
        return self.text.upper()


# ---------------------------------------------------------------------------------------------------- constants
# pin-attached keys travel with their terminal (I1 §4.4); generic names make the record role-agnostic (D/S swap)
PIN_ATTACHED = {"d": ("ad", "pd", "nrd"), "s": ("as", "ps", "nrs")}
PIN_GENERIC = {"ad": "area", "as": "area", "pd": "perim", "ps": "perim", "nrd": "nsq", "nrs": "nsq"}
PIN_KEY_OF = {("d", "area"): "ad", ("d", "perim"): "pd", ("d", "nsq"): "nrd",
              ("s", "area"): "as", ("s", "perim"): "ps", ("s", "nsq"): "nrs"}
MOS_KINDS = frozenset({"nmos", "pmos"})
# layout-only keys: verified, may be hidden on the page with a '(+k)' marker (I1 §4.4; I8's PDK set added by WP-I)
LAYOUT_KEYS = frozenset({"ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "sca", "scb", "scc"})
# per-kind key aliases (I1 §4.4 signature; Spectre primitive parameter names added): 'mult' stays separate from 'm'
KEY_ALIASES = {"res": {"r": "value", "resistance": "value"},
               "cap": {"c": "value", "capacitance": "value"},
               "ind": {"l": "value", "inductance": "value"},
               "vcvs": {"gain": "value", "e": "value"},
               "vccs": {"gm": "value", "gain": "value"},
               "cccs": {"gain": "value", "f": "value"},
               "ccvs": {"rm": "value", "h": "value"},
               "coupling": {"value": "k", "coupling": "k"}}
# keys that are never electrical attributes: round-2 extract's helper id; the controlling source (a relation, part R)
NON_ATTR_KEYS = frozenset({"inst", "ctrl"})
# Spectre vsource/isource keys merged into the 'value' source spec
_SPECTRE_SRC = {"dc": "dc", "mag": "acmag", "phase": "acphase"}
SOURCE_KINDS = frozenset({"vsrc", "isrc"})
# model tokens that only restate the kind (I1 §3.2: not an attribute; round-2 parser defaults included)
BARE_MODELS = {"nmos": {"nmos", "pmos", "nmos4", "pmos4", "nmos3", "pmos3"},
               "pmos": {"nmos", "pmos", "nmos4", "pmos4", "nmos3", "pmos3"},
               "npn": {"npn", "pnp"}, "pnp": {"npn", "pnp"}, "diode": {"d", "diode"},
               "res": {"resistor", "res", "r"}, "cap": {"capacitor", "cap", "c"}, "ind": {"inductor", "ind", "l"},
               "vsrc": {"vsource"}, "isrc": {"isource"}, "vcvs": {"vcvs"}, "vccs": {"vccs"}, "cccs": {"cccs"},
               "ccvs": {"ccvs"}}
# allowed reference kinds per element (I1 §4.4 table): (element kind or letter, relation, allowed target kinds, dialects)
REF_KINDS = (
    ("cccs", "ctrl", ("vsrc",), ("spice", "ngspice", "hspice", "ltspice")),
    ("ccvs", "ctrl", ("vsrc",), ("spice", "ngspice", "hspice", "ltspice")),
    ("cccs", "ctrl", ("*2t",), ("spectre",)),          # Spectre probe= : any two-terminal instance
    ("ccvs", "ctrl", ("*2t",), ("spectre",)),
    ("W", "ctrl", ("vsrc",), ("*",)),
    ("coupling", "l", ("ind",), ("*",)),               # >= 2 distinct inductors
    ("generic", "i_branches", ("vsrc",), ("*",)),      # B/E/G I(x)
    ("generic", "v_nodes", ("net",), ("*",)),          # B/E/G V(n)
)
TWO_TERMINAL_KINDS = frozenset({"res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs"})


def _one(v="1"):
    return Canon("num", v, Decimal(v))


# per-kind SPICE defaults removed before comparison ('*' applies to every kind). Subcircuit instances only drop m=1:
# their other defaults come from the .subckt definition (canon_params(dev, c=...) uses SubcktDef.defaults).
DEFAULTS: dict = {
    "*": {"m": _one()},
    "nmos": {"nf": _one(), "mult": _one()}, "pmos": {"nf": _one(), "mult": _one()},
    "npn": {"area": _one()}, "pnp": {"area": _one()}, "diode": {"area": _one()},
}


# ---------------------------------------------------------------------------------------------------- evaluation
_FUNCS1 = {"sqrt": lambda x: x.sqrt(_EVAL), "exp": lambda x: x.exp(_EVAL), "ln": lambda x: x.ln(_EVAL),
           "log": lambda x: x.ln(_EVAL), "log10": lambda x: x.log10(_EVAL), "abs": abs,
           "int": lambda x: Decimal(int(x)), "floor": lambda x: Decimal(math.floor(x)),
           "ceil": lambda x: Decimal(math.ceil(x))}
_FUNCS2 = {"min": min, "max": max, "pow": lambda a, b: _pow(a, b), "pwr": lambda a, b: _pow(abs(a), b) * (1 if a >= 0 else -1)}
_NUMTOK_RE = re.compile(r"(?<![\w.])((?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?[A-Za-z]*)")


def _pow(a: Decimal, b: Decimal) -> Decimal:
    with localcontext(_EVAL):
        return a ** b


class _Unresolved(Exception):
    pass


def eval_expr(text: str, env: dict | None, dialect: str | None = "spice", _depth: int = 0):
    """Decimal value of a parameter expression, or None if it cannot be evaluated (unknown name, unsupported syntax).
    A small whitelisted evaluator (+ - * / ^ ** %, unary signs, sqrt exp ln log log10 abs int floor ceil min max pow
    pwr), numbers through the dialect scale table. It serves comparisons of round-2 data and the reference adapters;
    the front end's authoritative evaluator with scope precedence is spice.params (WP-A), which stores the evaluated
    value in Canon.value directly."""
    d = dialect or "spice"
    src = strip_expr(text)
    consts = {}

    def num(m):
        st, v, _ = classify(m.group(1), d)
        if st != "num":
            raise _Unresolved(m.group(1))
        name = f"__n{len(consts)}"
        consts[name] = v
        return name

    try:
        py = _NUMTOK_RE.sub(num, src).replace("^", "**")
        tree = ast.parse(py, mode="eval")
    except (_Unresolved, SyntaxError, ValueError):
        return None
    envf = {_fold(str(k), d): v for k, v in (env or {}).items()}

    def lookup(name):
        if name in consts:
            return consts[name]
        v = envf.get(_fold(name, d))
        if v is None:
            raise _Unresolved(name)
        if isinstance(v, Canon):
            if v.value is None:
                if _depth < 8 and v.kind == "expr":
                    r = eval_expr(v.text, env, d, _depth + 1)
                    if r is not None:
                        return r
                raise _Unresolved(name)
            return v.value
        if isinstance(v, Decimal):
            return v
        if isinstance(v, (int, float)):
            return Decimal(str(v))
        if _depth < 8:
            r = eval_expr(str(v), env, d, _depth + 1)
            if r is not None:
                return r
        raise _Unresolved(name)

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Name):
            return lookup(node.id)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return Decimal(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            x = ev(node.operand)
            return x if isinstance(node.op, ast.UAdd) else -x
        if isinstance(node, ast.BinOp):
            a, b = ev(node.left), ev(node.right)
            with localcontext(_EVAL):
                if isinstance(node.op, ast.Add):
                    return a + b
                if isinstance(node.op, ast.Sub):
                    return a - b
                if isinstance(node.op, ast.Mult):
                    return a * b
                if isinstance(node.op, ast.Div):
                    return a / b
                if isinstance(node.op, ast.Pow):
                    return a ** b
                if isinstance(node.op, ast.Mod):
                    return a % b
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            fn = node.func.id.lower()
            args = [ev(a) for a in node.args]
            if fn in _FUNCS1 and len(args) == 1:
                return _FUNCS1[fn](args[0])
            if fn in _FUNCS2 and len(args) == 2:
                return _FUNCS2[fn](*args)
        raise _Unresolved(ast.dump(node)[:40])

    try:
        r = ev(tree)
    except (_Unresolved, ArithmeticError, InvalidOperation, ValueError, TypeError, OverflowError):
        return None
    if not isinstance(r, Decimal) or not r.is_finite():
        return None
    return r


# ---------------------------------------------------------------------------------------------------- values
def canon_value(text, dialect: str | None = "spice", scope: str | None = None, env: dict | None = None,
                strict: bool = True) -> Canon:
    """Canon of one parameter text: a number ('num'), an expression or parameter reference ('expr', evaluated with
    `env` = {name: Canon | Decimal | str} when possible; '{1k}' evaluates without env), or '' ('text').
    Strict mode raises spice.numbers.AmbiguousScale for an ambiguous number ('4k7' outside LTspice, '1x'); non-strict
    mode keeps it as 'text' (compared textually, never guessed). A Canon passes through unchanged."""
    if isinstance(text, Canon):
        return text
    d = dialect or "spice"
    t = ("" if text is None else str(text)).strip()
    if not t:
        return Canon("text", "", None, scope, d)
    st, v, why = classify(t, d)
    if st == "num":
        return Canon("num", t, v, scope, d)
    if st == "ambiguous":
        if strict:
            raise AmbiguousScale(f"ambiguous number {t!r} in dialect {d}: {why}")
        return Canon("text", t, None, scope, d)
    return Canon("expr", t, eval_expr(t, env, d), scope, d)


def canon_source(text, dialect: str | None = "spice", scope: str | None = None) -> Canon:
    """'src' Canon of an independent-source value text (r2 params['value'] of V/I)."""
    if isinstance(text, Canon):
        return text if text.kind == "src" else Canon("src", text.text, text.value, text.scope, text.dialect)
    t = "" if text is None else str(text).strip()
    p = parse_source(t, dialect)
    dc = p["dc"].value if p["dc"] is not None else None
    return Canon("src", t, dc, scope, dialect or "spice")


def canon_model(model, kind: str, dialect: str | None = None):
    """Canon('id') of a model / cell token, or None when absent or a bare kind keyword (nmos, npn, d, resistor ...)."""
    if model is None:
        return None
    if isinstance(model, Canon):
        txt = model.text
        if kind != "subckt" and txt.strip().lower() in BARE_MODELS.get(kind, ()):
            return None
        return model if model.kind == "id" else Canon("id", txt, None, model.scope, model.dialect or dialect)
    txt = str(model).strip()
    if not txt:
        return None
    if kind not in ("subckt", "blackbox") and txt.lower() in BARE_MODELS.get(kind, ()):
        return None
    return Canon("id", txt, None, None, dialect or "spice")


def _dialect(dev, dialect=None) -> str:
    return dialect or getattr(dev, "dialect", None) or "spice"


def kind_label(dev) -> str:
    """Kind used in signatures: generic/blackbox elements carry their letter (a J box is not a Z box)."""
    k = getattr(dev, "kind", "")
    if k in ("generic",):
        return f"generic:{(getattr(dev, 'letter', '') or getattr(dev, 'name', '')[:1]).upper()}"
    return k


def _defaults_for(dev, c=None) -> dict:
    k = dev.kind
    out = dict(DEFAULTS.get("*", {}))
    out.update(DEFAULTS.get(k, {}))
    if k == "subckt" and c is not None:
        sd = (getattr(c, "subckts", {}) or {}).get(str(getattr(dev, "model", "") or ""))
        for kk, vv in (getattr(sd, "defaults", {}) or {}).items():
            out.setdefault(str(kk).lower(), canon_value(vv, _dialect(dev), strict=False))
    return out


def effective_params(dev) -> dict:
    """Serializable leaf parameters after flattening. Scoped bindings are specialized to their evaluated values;
    params_raw and param_scope retain the original expression and its source scope on the IR for provenance.
    A flattened deck cannot reuse a child-local expression whose value differs between instances."""
    params = getattr(dev, "params", {}) or {}
    raw = getattr(dev, "params_raw", None) or params
    out = {str(k): str(getattr(v, "text", v)) for k, v in raw.items()}
    bound = getattr(dev, "specialized_params", None) or set()
    values = getattr(dev, "_pvalues", {})
    for k in bound:
        v = params.get(k)
        value = getattr(v, "value", None)
        if value is None:
            value = values.get(k, (None, None, None))[1]
        if value is not None:
            out[k] = str(value)  # decimal/exponent notation has the same scale in SPICE and Spectre
    return out


def specialized_param_keys(dev) -> set:
    """Canonical keys explicitly bound by flattening to known values; their output contract is the effective
    literal. Unbound/global expressions keep the expression-preservation contract."""
    params = getattr(dev, "params", {}) or {}
    values = getattr(dev, "_pvalues", {})
    alias = KEY_ALIASES.get(dev.kind, {})
    return {alias.get(k, k) for k in (getattr(dev, "specialized_params", None) or set())
            if getattr(params.get(k), "value", None) is not None or values.get(k, (None, None, None))[1] is not None}


def canon_params(dev, dialect: str | None = None, env: dict | None = None, c=None, keep_defaults: bool = False) -> dict:
    """{key: Canon} of the electrical parameters of a device: keys lower case, aliases applied ('r' -> 'value' on a
    resistor, Spectre 'dc' merged into the source spec), per-kind defaults removed, pin-attached MOS keys (ad as pd ps
    nrd nrs) and non-attribute keys ('ctrl', 'inst') excluded. K couplings carry their coefficient as 'k'; B / VALUE
    expressions as 'expr'. Ambiguous numbers in raw text stay 'text' (non-strict)."""
    d = _dialect(dev, dialect)
    kind = dev.kind
    alias = KEY_ALIASES.get(kind, {})
    out, spectre_src = {}, {}
    for k0, v in (getattr(dev, "params", {}) or {}).items():
        k = str(k0).lower()
        if k in NON_ATTR_KEYS:
            continue
        if kind in MOS_KINDS and k in PIN_GENERIC:
            continue
        if kind in SOURCE_KINDS and k in _SPECTRE_SRC and k0 != "value":
            spectre_src[_SPECTRE_SRC[k]] = v
            continue
        if kind in SOURCE_KINDS and k == "type" and str(v).strip().lower() == "dc":
            continue
        k = alias.get(k, k)
        scope = (getattr(dev, "param_scope", {}) or {}).get(k0)
        if kind in SOURCE_KINDS and k == "value":
            out[k] = canon_source(v, d, scope)
        else:
            out[k] = canon_value(v, d, scope, env, strict=False)
    if spectre_src:
        parts = []
        if "dc" in spectre_src:
            parts.append(f"DC {spectre_src['dc']}")
        if "acmag" in spectre_src:
            parts.append(f"AC {spectre_src['acmag']} {spectre_src.get('acphase', 0)}")
        base = out.get("value")
        txt = " ".join(([base.text] if base is not None and base.text else []) + parts)
        out["value"] = canon_source(txt, d)
    if kind == "coupling":
        kref = (getattr(dev, "refs", {}) or {}).get("k")
        if kref is not None and "k" not in out:
            out["k"] = canon_value(kref, d, strict=False)
    expr = getattr(dev, "expr", None)
    if expr:
        out["expr"] = Canon("text", re.sub(r"\s+", "", str(expr)), None, None, d)
    if not keep_defaults:
        for k, dv in _defaults_for(dev, c).items():
            if k in out and out[k] == dv:
                del out[k]
    return out


def signature(dev, dialect: str | None = None, c=None) -> tuple:
    """(kind label, Canon(model) | None, frozenset((key, Canon))) over the electrical keys; pin-attached keys are
    excluded (they live on the incidence edges, `incidence_records`)."""
    d = _dialect(dev, dialect)
    return (kind_label(dev), canon_model(getattr(dev, "model", None), dev.kind, d),
            frozenset(canon_params(dev, d, c=c).items()))


def signature_label(sig) -> str:
    """Deterministic text of a signature (sortable; for labels and diffs)."""
    kind, model, items = sig
    body = ";".join(f"{k}={v.label}" for k, v in sorted(items, key=lambda kv: (kv[0], kv[1].label)))
    return f"{kind}|{model.label if model is not None else '-'}|{body}"


def pin_records(dev, dialect: str | None = None) -> dict:
    """{role: frozenset((generic key, Canon))} of the pin-attached keys of a MOS (d: ad pd nrd, s: as ps nrs), read
    from `pin_params` (round 3: {role: iterable of (key, value)} or {role: {key: value}}) or from `params` (round 2).
    Non-MOS devices: {}."""
    if dev.kind not in MOS_KINDS:
        return {}
    d = _dialect(dev, dialect)
    recs = {"d": {}, "s": {}}
    pp = getattr(dev, "pin_params", None) or {}
    if pp:
        for role, rec in pp.items():
            items = rec.items() if isinstance(rec, dict) else rec
            for k, v in items:
                k = str(k).lower()
                recs.setdefault(role, {})[PIN_GENERIC.get(k, k)] = canon_value(v, d, strict=False)
    else:
        for k0, v in (getattr(dev, "params", {}) or {}).items():
            k = str(k0).lower()
            if k in PIN_GENERIC:
                role = "d" if k in PIN_ATTACHED["d"] else "s"
                recs[role][PIN_GENERIC[k]] = canon_value(v, d, strict=False)
    return {r: frozenset(m.items()) for r, m in recs.items()}


def record_label(rec: frozenset) -> str:
    return ";".join(f"{k}={v.label}" for k, v in sorted(rec, key=lambda kv: (kv[0], kv[1].label)))


def incidence_records(dev, dialect: str | None = None) -> dict:
    """{net: tuple(sorted record labels)} for the pin-attached terminals of a MOS: the multiset of records that sit
    on each incident net (d and s on one net -> both records on that edge). Non-MOS devices: {}."""
    recs = pin_records(dev, dialect)
    if not recs:
        return {}
    out = {}
    for role in ("d", "s"):
        net = dev.pins.get(role)
        if net is None:
            continue
        out.setdefault(net, []).append(record_label(recs.get(role, frozenset())))
    return {n: tuple(sorted(v)) for n, v in out.items()}


# ---------------------------------------------------------------------------------------------------- relations
def _refname(r) -> str:
    if isinstance(r, (tuple, list)):
        return "/".join(str(x) for x in r)
    return str(r)


def raw_refs(dev) -> dict:
    """Typed references of a device as names: {'ctrl': name} | {'l': [names]} | {'v_nodes': [...], 'i_branches': [...]}
    (round 3 `refs`; round 2 params['ctrl'] of F/H)."""
    out = {}
    refs = getattr(dev, "refs", {}) or {}
    for rel, val in refs.items():
        if rel == "k":
            continue
        if rel == "ctrl":
            out["ctrl"] = _refname(val)
        elif isinstance(val, (list, tuple)) and val and isinstance(val[0], (list, tuple)):
            out[rel] = [_refname(x) for x in val]
        elif isinstance(val, (list, tuple, set, frozenset)):
            out[rel] = [_refname(x) for x in val]
        else:
            out[rel] = [_refname(val)]
    if "ctrl" not in out and dev.kind in ("cccs", "ccvs"):
        ctrl = (getattr(dev, "params", {}) or {}).get("ctrl")
        if ctrl:
            out["ctrl"] = str(ctrl)
    return out


def _maps(mapping):
    if not mapping:
        return {}, {}
    if "devices" in mapping or "nets" in mapping:
        return mapping.get("devices", {}) or {}, mapping.get("nets", {}) or {}
    return mapping, {}


def _mapped(name, m: dict, dialect):
    if name in m:
        return m[name]
    f = _fold(name, dialect)
    for k, v in m.items():
        if _fold(str(k), dialect) == f:
            return v
    return name


def refs_canon(dev, mapping: dict | None = None, dialect: str | None = None) -> dict:
    """Typed references under a mapping ({'devices': {a: b}, 'nets': {a: b}} or a plain device map), names case
    folded per dialect: {'ctrl': name} | {'l': tuple(sorted)} | {'v_nodes': tuple(sorted), 'i_branches': ...}."""
    d = _dialect(dev, dialect)
    dm, nm = _maps(mapping)
    out = {}
    for rel, val in raw_refs(dev).items():
        m = nm if rel == "v_nodes" else dm
        if rel == "ctrl":
            out[rel] = _fold(str(_mapped(val, m, d)), d)
        else:
            out[rel] = tuple(sorted(_fold(str(_mapped(x, m, d)), d) for x in val))
    return out


def allowed_ref_kinds(kind: str, rel: str, dialect: str | None = "spice", letter: str = "") -> set:
    """Target kinds allowed for relation `rel` of an element (REF_KINDS); '*2t' expands to the two-terminal kinds."""
    d = dialect or "spice"
    out = set()
    for el, r, kinds, dials in REF_KINDS:
        if r != rel or (el != kind and el != (letter or "").upper()):
            continue
        if "*" not in dials and d not in dials:
            continue
        for k in kinds:
            out |= set(TWO_TERMINAL_KINDS) if k == "*2t" else {k}
    return out


def ref_problems(c, dialect: str | None = None) -> list:
    """[(device, relation, target, 'unresolved' | 'wrong_kind')] for every typed reference of `c` (I1 §4.4: strict mode
    raises on any; reverify reports RefUnresolved / RefWrongKind)."""
    out = []
    byname = {}
    for x in c.devices:
        byname[_fold(x.name, _dialect(x, dialect))] = x
    nets = set()
    for x in c.devices:
        nets.update(_fold(n, _dialect(x, dialect)) for n in x.pins.values())
    for dev in c.devices:
        d = _dialect(dev, dialect)
        for rel, val in raw_refs(dev).items():
            targets = [val] if rel == "ctrl" else list(val)
            if rel == "l" and len({_fold(t, d) for t in targets}) < 2:
                out.append((dev.name, rel, ",".join(targets), "unresolved"))
            allowed = allowed_ref_kinds(dev.kind, rel, d, getattr(dev, "letter", "") or "")
            for t in targets:
                if rel == "v_nodes":
                    if _fold(t, d) not in nets:
                        out.append((dev.name, rel, t, "unresolved"))
                    continue
                tgt = byname.get(_fold(t, d))
                if tgt is None:
                    out.append((dev.name, rel, t, "unresolved"))
                elif allowed and tgt.kind not in allowed:
                    out.append((dev.name, rel, t, "wrong_kind"))
    return out


def oriented(dev, c=None, dialect: str | None = None) -> bool:
    """Terminal order is semantic: Device.oriented, an inductor coupled by a K, a C/L with ic=, or a device whose
    branch current another element references (F/H ctrl, B/E/G I(x))."""
    if getattr(dev, "oriented", False):
        return True
    if dev.kind in ("cap", "ind") and "ic" in {str(k).lower() for k in (getattr(dev, "params", {}) or {})}:
        return True
    if c is None:
        return False
    d = _dialect(dev, dialect)
    me = _fold(dev.name, d)
    for x in c.devices:
        for rel, val in raw_refs(x).items():
            if rel == "v_nodes":
                continue
            names = [val] if rel == "ctrl" else val
            if any(_fold(n, d) == me for n in names):
                return True
    return False


# ---------------------------------------------------------------------------------------------------- cards
C1_CLASSES = frozenset({"param", "model", "subckt", "ends", "global", "option", "temp"})
_IC_RE = re.compile(r"v\(\s*([^)\s]+)\s*\)\s*=\s*(\S+)", re.I)


def _stmt_text(s) -> str:
    return getattr(s, "raw", None) if getattr(s, "raw", None) is not None else str(s)


def _stmt_cls(s) -> str:
    cls = getattr(s, "cls", None)
    if cls:
        return cls
    t = _stmt_text(s).strip().split()
    w = t[0].lower() if t else ""
    return {".ic": "ic", ".nodeset": "nodeset", ".param": "param", ".model": "model", ".global": "global",
            ".option": "option", ".options": "option", ".temp": "temp", ".include": "include", ".inc": "include",
            ".lib": "lib", ".meas": "measure", ".measure": "measure", ".control": "control", ".func": "func",
            ".function": "func", ".print": "output", ".plot": "output", ".probe": "output", ".save": "output",
            }.get(w, "analysis" if w in (".tran", ".ac", ".dc", ".op", ".noise", ".tf", ".disto", ".pz", ".sens",
                                       ".four", ".step") else "directive")


def norm_card_text(text: str, dialect: str | None = None) -> str:
    """C2 normalization: continuation lines joined, whitespace collapsed, case folded outside Spectre."""
    t = re.sub(r"\n\s*\+", " ", text or "")
    return _fold(" ".join(t.split()), dialect)


def _body_record(dev, dialect):
    d = dialect
    sig = signature(dev, d)
    roles = []
    for role, net in dev.pins.items():
        lab = "ds" if dev.kind in MOS_KINDS and role in ("d", "s") else \
              ("t" if dev.kind in ("res", "cap", "ind") and not oriented(dev) else role)
        roles.append((lab, _fold(net, d)))
    return (_fold(dev.name, d), signature_label(sig), tuple(sorted(roles)),
            tuple(sorted(incidence_records(dev, d).items())))


def ctx_items(c, dialect: str | None = None) -> tuple:
    """(C1 Counter, C2 Counter): parsed circuit cards compared by value and normalized testbench text (part C).
    C1 items: ('param', name, Canon) · ('model', name, type, frozenset(params)) · ('subckt', name, ports, body, defaults)
    for undrawn definitions · ('global', net) · ('option', key, Canon) · ('temp', Canon) · ('ic'|'nodeset', net, Canon).
    C2 items: ('tb', class, normalized text[, sha256]) for analyses, outputs, .meas, .control, .lib/.include, .func."""
    d = dialect or getattr(c, "dialect", None) or "spice"
    c1, c2 = Counter(), Counter()
    params = getattr(c, "params", {}) or {}
    for name, v in params.items():
        cv = canon_value(v, d, None, params, strict=False) if not isinstance(v, Canon) else v
        c1[("param", _fold(str(name), d), cv)] += 1
    for name, mc in (getattr(c, "models", {}) or {}).items():
        typ = _fold(str(getattr(mc, "type", "") or ""), d)
        ps = dict(getattr(mc, "params", {}) or {})
        if not ps:
            ps = {str(k).lower(): canon_value(v, d, strict=False)
                  for k, v in (getattr(mc, "params_raw", {}) or {}).items()}
        else:
            ps = {str(k).lower(): canon_value(v, d, strict=False) for k, v in ps.items()}
        lvl = getattr(mc, "level", None)
        if lvl is not None and "level" not in ps:
            ps["level"] = canon_value(lvl, d, strict=False)
        c1[("model", _fold(str(getattr(mc, "name", name)), d), typ, frozenset(ps.items()))] += 1
    for name, sd in (getattr(c, "subckts", {}) or {}).items():
        if getattr(sd, "drawn", False):
            continue
        body = getattr(sd, "body", None)
        if body is None:
            body = getattr(sd, "devices", []) or []
        ports = tuple(_fold(str(p), d) for p in (getattr(sd, "ports", ()) or ()))
        dflt = {**(getattr(sd, "defaults", {}) or {}), **(getattr(sd, "local_params", {}) or {})}
        dflt = frozenset((str(k).lower(), canon_value(v, d, strict=False)) for k, v in dflt.items())
        c1[("subckt", _fold(str(name), d), ports, tuple(sorted(_body_record(x, d) for x in body)), dflt)] += 1
    for net in sorted(getattr(c, "globals", set()) or set()):
        if net != "0":
            c1[("global", _fold(str(net), d))] += 1
    for k, v in (getattr(c, "options", {}) or {}).items():
        c1[("option", str(k).lower(), canon_value(v, d, strict=False))] += 1
    ics = []
    for s in getattr(c, "directives", []) or []:
        cls = _stmt_cls(s)
        txt = _stmt_text(s)
        if cls in ("ic", "nodeset"):
            for net, val in _IC_RE.findall(txt):
                ics.append((cls, _fold(net, d), canon_value(val, d, strict=False)))
        elif cls in C1_CLASSES and cls != "option":
            continue
        else:
            item = ("tb", cls, norm_card_text(txt, d))
            sha = getattr(s, "sha256", None)
            c2[item + ((sha,) if sha else ())] += 1
    sim = getattr(c, "sim_context", {}) or {}
    for k, v in sim.items():
        kl = str(k).lower()
        if kl == "temp":
            c1[("temp", canon_value(v, d, strict=False))] += 1
        elif kl == "tnom":
            c1[("option", "tnom", canon_value(v, d, strict=False))] += 1
        elif kl in ("ic", "nodeset") and not ics and isinstance(v, dict):
            for net, val in v.items():
                ics.append((kl, _fold(str(net), d), canon_value(val, d, strict=False)))
        elif kl not in ("ic", "nodeset"):
            c1[("sim", kl, canon_value(v, d, strict=False))] += 1
    for it in ics:
        c1[it] += 1
    return c1, c2


def ctx_total(c, dialect: str | None = None) -> int:
    return sum(ctx_items(c, dialect)[0].values())


def tb_total(c, dialect: str | None = None) -> int:
    return sum(ctx_items(c, dialect)[1].values())


def expr_items(c, dialect: str | None = None) -> Counter:
    """Counter of expression provenance items: ('dev', device, key, normalized text) for device parameters written as
    expressions and ('param', name, normalized text) for .param definitions that are expressions. Known leaf
    bindings specialized by flattening are value-checked attributes, not preserved adjustable expressions."""
    out = Counter()
    for dev in c.devices:
        dd = _dialect(dev, dialect)
        specialized = specialized_param_keys(dev)
        for k, v in canon_params(dev, dd).items():
            if v.kind == "expr" and k not in specialized:
                out[("dev", _fold(dev.name, dd), k, norm_expr_text(v.text, dd))] += 1
    d = dialect or getattr(c, "dialect", None) or "spice"
    for name, v in (getattr(c, "params", {}) or {}).items():
        cv = canon_value(v, d, strict=False)
        if cv.kind == "expr":
            out[("param", _fold(str(name), d), norm_expr_text(cv.text, d))] += 1
    return out


def model_counts(dev, dialect: str | None = None) -> bool:
    """True iff the device's model token is an attribute: present, not a bare kind keyword, and not the cell name of
    a subcircuit / black-box instance (the cell is part of the topology level: round-2 `sub:<cell>` labels, I2
    DeviceKindMismatch), so AnalogGenie stays attribute-free (N/A) with its X instances."""
    if dev.kind in ("subckt", "blackbox"):
        return False
    return canon_model(getattr(dev, "model", None), dev.kind, _dialect(dev, dialect)) is not None


def device_attr_count(dev, dialect: str | None = None) -> int:
    d = _dialect(dev, dialect)
    n = int(model_counts(dev, d)) + len(canon_params(dev, d))
    n += sum(len(r) for r in pin_records(dev, d).values())
    return n


def attr_total(c, dialect: str | None = None) -> int:
    """Number of attribute items: per device the model token (when not a bare kind keyword), every electrical key
    after aliasing and default removal, and every pin-attached key (I1 §3.2)."""
    return sum(device_attr_count(dev, dialect) for dev in c.devices)


def ref_total(c, dialect: str | None = None) -> int:
    """Number of typed references (ctrl 1; K members; B/VALUE nets and branch currents)."""
    n = 0
    for dev in c.devices:
        for rel, val in raw_refs(dev).items():
            n += 1 if rel == "ctrl" else len(val)
    return n


# ---------------------------------------------------------------------------------------------------- diffs
def _txt(v):
    return None if v is None else (v.display() if isinstance(v, Canon) else str(v))


def attr_diff(a, b, mapping: dict, dialect: str | None = None) -> list:
    """[(part, where, expected, got)] between two bound circuits; `mapping` = {'devices': {a: b}, 'nets': {a: b}} or a
    plain device map. Parts: 'A' (model / parameter / pin-attached records), 'R' (typed references, mapped), 'expr'
    (equal value, different expression text: expr_preserved), 'C' (C1 cards), 'tb' (C2 text). Unmapped devices are
    the binding's business and are skipped."""
    dm, nm = _maps(mapping)
    bdev = {x.name: x for x in b.devices}
    bfold = {_fold(x.name, _dialect(x, dialect)): x for x in b.devices}
    out = []
    for da in a.devices:
        dd = _dialect(da, dialect)
        bn = dm.get(da.name, da.name) if dm else da.name
        db = bdev.get(bn) or bfold.get(_fold(str(bn), dd))
        if db is None:
            continue
        db_d = _dialect(db, dialect)
        ma, mb = canon_model(da.model, da.kind, dd), canon_model(db.model, db.kind, db_d)
        if ma != mb:
            out.append(("A", f"{da.name}.model", _txt(ma), _txt(mb)))
        pa, pb = canon_params(da, dd, c=a), canon_params(db, db_d, c=b)
        specialized = specialized_param_keys(da) | specialized_param_keys(db)
        for k in sorted(set(pa) | set(pb)):
            va, vb = pa.get(k), pb.get(k)
            if va != vb:
                out.append(("A", f"{da.name}.{k}", _txt(va), _txt(vb)))
            elif k not in specialized and va is not None and (va.kind == "expr" or vb.kind == "expr") and \
                    norm_expr_text(va.text, dd) != norm_expr_text(vb.text, db_d) and (va.kind, vb.kind) != ("num", "num"):
                out.append(("expr", f"{da.name}.{k}", va.text, vb.text))
        ra, rb = incidence_records(da, dd), incidence_records(db, db_d)
        if ra or rb:
            if nm:
                ra_m = {_fold(str(_mapped(n, nm, dd)), dd): v for n, v in ra.items()}
                rb_m = {_fold(n, db_d): v for n, v in rb.items()}
            else:
                ra_m = {"*": tuple(sorted(x for v in ra.values() for x in v))}
                rb_m = {"*": tuple(sorted(x for v in rb.values() for x in v))}
            if ra_m != rb_m:
                out.append(("A", f"{da.name}.pins", str(sorted(ra_m.items())), str(sorted(rb_m.items()))))
        fa, fb = refs_canon(da, mapping, dd), refs_canon(db, None, db_d)
        for rel in sorted(set(fa) | set(fb)):
            if fa.get(rel) != fb.get(rel):
                out.append(("R", f"{da.name}.{rel}", fa.get(rel), fb.get(rel)))
    c1a, c2a = ctx_items(a, dialect)
    c1b, c2b = ctx_items(b, dialect)
    for it in sorted((c1a - c1b).elements(), key=repr):
        out.append(("C", it[0], _item_text(it), None))
    for it in sorted((c1b - c1a).elements(), key=repr):
        out.append(("C", it[0], None, _item_text(it)))
    for it in sorted((c2a - c2b).elements(), key=repr):
        out.append(("tb", it[1], it[2], None))
    for it in sorted((c2b - c2a).elements(), key=repr):
        out.append(("tb", it[1], None, it[2]))
    return out


def _item_text(it) -> str:
    parts = []
    for x in it:
        if isinstance(x, Canon):
            parts.append(x.display())
        elif isinstance(x, frozenset):
            parts.append(" ".join(f"{k}={v.display() if isinstance(v, Canon) else v}"
                                  for k, v in sorted(x, key=lambda kv: str(kv[0]))))
        else:
            parts.append(str(x))
    return " ".join(parts)


def attr_triples(c, dialect: str | None = None, dev_map: dict | None = None) -> set:
    """{(device, key, value label)} over bound devices (model as key 'model', pin records as 'pin:<role-free key>');
    device names go through `dev_map` and are case folded per dialect."""
    out = set()
    for dev in c.devices:
        d = _dialect(dev, dialect)
        nm = _fold(str((dev_map or {}).get(dev.name, dev.name)), d)
        m = canon_model(dev.model, dev.kind, d)
        if m is not None and model_counts(dev, d):
            out.add((nm, "model", m.label))
        for k, v in canon_params(dev, d, c=c).items():
            out.add((nm, k, v.label))
        labs = sorted(lab for lab in (record_label(r) for r in pin_records(dev, d).values()) if lab)
        for i, lab in enumerate(labs):
            out.add((nm, f"pin:{i}", lab))
    return out


def attr_prf(ref, drawn, mapping: dict | None = None, dialect: str | None = None) -> tuple:
    """(precision, recall) of the drawn (device, key, value) triples against the reference ones, with the drawn
    device names mapped back through the inverse of `mapping` (reference -> drawn). 1.0 when both sets are empty."""
    dm, _ = _maps(mapping)
    inv = {v: k for k, v in dm.items()}
    a = attr_triples(ref, dialect)
    b = attr_triples(drawn, dialect, inv)
    if not a and not b:
        return 1.0, 1.0
    hit = len(a & b)
    return (hit / len(b) if b else 1.0), (hit / len(a) if a else 1.0)


__all__ = ["CANON_KINDS", "Canon", "PIN_ATTACHED", "PIN_GENERIC", "LAYOUT_KEYS", "KEY_ALIASES", "REF_KINDS",
           "DEFAULTS", "BARE_MODELS", "NON_ATTR_KEYS", "SRC_FUNCS", "strip_expr", "norm_expr_text", "parse_source",
           "render_source", "display_value", "eval_expr", "canon_value", "canon_source", "canon_model", "kind_label",
           "canon_params", "signature", "signature_label", "pin_records", "record_label", "incidence_records",
           "raw_refs", "refs_canon", "allowed_ref_kinds", "ref_problems", "oriented", "norm_card_text", "ctx_items",
           "ctx_total", "tb_total", "expr_items", "model_counts", "device_attr_count", "attr_total", "ref_total",
           "attr_diff", "attr_triples", "attr_prf"]
