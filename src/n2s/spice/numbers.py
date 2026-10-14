"""Numbers per dialect (WP-B; I1 §4.3, ROUND3_PLAN.md §2.4 equivalence policy). Canonical values are exact Decimals.

Scale tables (every SPICE-family row was checked against the ngspice-41 oracle on the server, 2026-10-14:
`ngspice -b` with `print @r<i>[resistance]`, default mode and `ngbehavior=hs` / `ngbehavior=lt`; scripts and logs under
r3/wp/FE1/ng_scale*.sh, oracle*/). The first letters of the suffix decide; `meg`/`mil` are matched before `m`.

| dialect         | case        | M     | MEG      | scale letters                        | strict-mode rejections (AmbiguousScale)      |
|-----------------|-------------|-------|----------|--------------------------------------|----------------------------------------------|
| spice / ngspice | insensitive | milli | mega     | t g meg k mil m u n p f a(=atto)     | x suffix, R-notation (4k7), 1e, 25%, 1_0     |
| hspice          | insensitive | milli | mega     | as spice (a = atto; ngspice hs agrees) | x suffix (HSPICE: mega, ngspice hs: 1), 4k7 |
| ltspice         | insensitive | milli | mega     | t g meg k mil m u n p f (no atto)    | x suffix, 1e, 25%; R-notation 4k7 = 4.7k is ACCEPTED |
| spectre         | sensitive   | MEGA  | rejected | T G M K k % c m u n p f a            | anything else after the number (Meg, _, units) |

Other letters after the scale are unit letters and are ignored in the SPICE family ('10pF', '1MEGohm', '2.5ns'),
exactly as ngspice does (so '1F' is one femto and '1MHz' one milli-hertz). Oracle facts behind the table: ngspice
reads '1a' as 1e-18 (default and hs mode) but as 1 in lt mode; '1x' as 1 in every mode while HSPICE documents x = 1e6
(ambiguous: rejected); '4k7' as 4e3 in default/hs mode (digits silently dropped: rejected) but 4.7e3 in lt mode
(LTspice R-notation: accepted for ltspice only); '1e' and '25%' as 1 and 25 (malformed: rejected). Spectre `_` is listed
in I1 §4.3 without a confirmed value: rejected.

Identifier positions (M/Q/D model tokens, F/H/W control tokens, X cell names) are never numbers ('2N3904'): the element
grammar (WP-A) decides the position and never calls this module there. In a VALUE position '2N3904' looks like
R-notation and is rejected.

API (I1 §4.11):
  parse_number(tok, dialect)  -> Decimal | None       None: not a number in this dialect (ambiguous tokens included)
  classify(tok, dialect)      -> ('num', Decimal, '') | ('ambiguous', None, reason) | ('none', None, '')
  canon_number(tok, dialect, strict=True) -> semantics.Canon('num', tok, value, None, dialect)
                                 raises AmbiguousScale (strict mode) / ValueError (not a number)
  format_eng(d)               -> exact engineering text; parse_number(format_eng(d), 'spice') == d
No default dialect: every caller states it (unknown dialects raise ValueError).

Display: engineering notation {f,p,n,u,m,k,Meg,G,T}, mantissa in [1, 1000), every digit kept (no rounding); values
outside [1e-15, 1e15) use exponent form ('1e-18', '2.5e15'), so an atto or x letter is never written.
"""
from __future__ import annotations

import re
from decimal import Context, Decimal, InvalidOperation, localcontext

DIALECTS = ("spice", "ngspice", "hspice", "ltspice", "spectre")
CASE_SENSITIVE = frozenset({"spectre"})
SPICE_FAMILY = frozenset({"spice", "ngspice", "hspice", "ltspice"})

_D = Decimal
# SPICE family scale letters (lower case; first letter of the suffix; 'meg'/'mil' are tested before 'm')
_SPICE_SCALE = {"t": _D("1e12"), "g": _D("1e9"), "k": _D("1e3"), "m": _D("1e-3"), "u": _D("1e-6"), "n": _D("1e-9"),
                "p": _D("1e-12"), "f": _D("1e-15"), "a": _D("1e-18")}
_MEG, _MIL = _D("1e6"), _D("25.4e-6")
# Spectre: case-sensitive, exactly one letter, nothing after it
_SPECTRE_SCALE = {"T": _D("1e12"), "G": _D("1e9"), "M": _D("1e6"), "K": _D("1e3"), "k": _D("1e3"), "%": _D("1e-2"),
                  "c": _D("1e-2"), "m": _D("1e-3"), "u": _D("1e-6"), "n": _D("1e-9"), "p": _D("1e-12"),
                  "f": _D("1e-15"), "a": _D("1e-18")}
# public per-dialect view (WP-A / WP-V conformance tests); 'meg'/'mil' are the multi-letter SPICE entries
SCALES = {
    "spice": {**_SPICE_SCALE, "meg": _MEG, "mil": _MIL},
    "ngspice": {**_SPICE_SCALE, "meg": _MEG, "mil": _MIL},
    "hspice": {**_SPICE_SCALE, "meg": _MEG, "mil": _MIL},
    "ltspice": {**{k: v for k, v in _SPICE_SCALE.items() if k != "a"}, "meg": _MEG, "mil": _MIL},
    "spectre": dict(_SPECTRE_SCALE),
}
DISPLAY_SUFFIX = {-15: "f", -12: "p", -9: "n", -6: "u", -3: "m", 0: "", 3: "k", 6: "Meg", 9: "G", 12: "T"}
_RNOT_SCALES = ("meg", "t", "g", "k", "m", "u", "n", "p", "f")      # LTspice R-notation letters

_NUM_RE = re.compile(r"([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)(.*)", re.S)
_NUMLIKE_RE = re.compile(r"[+-]?\.?\d")
_RNOT_RE = re.compile(r"([A-Za-z]+?)(\d+)([A-Za-z]*)")       # suffix of an R-notation token: 'k7', 'meg5', 'u5F'
_BIG = Context(prec=4000)


class AmbiguousScale(ValueError):
    """A scale suffix whose meaning is not settled for the dialect ('1x' HSPICE mega vs ngspice 1, '4k7' outside
    LTspice, '1e', '25%', Spectre '1Meg'): rejected in strict mode, never guessed."""


def _check_dialect(dialect: str) -> str:
    if dialect not in DIALECTS:
        raise ValueError(f"unknown dialect {dialect!r} (known: {', '.join(DIALECTS)}); every caller states it")
    return dialect


def _mul(a: Decimal, b: Decimal) -> Decimal:
    with localcontext(_BIG):
        return a * b


def _spice_suffix(rest: str, dialect: str):
    """(factor, '') or (None, reason) for a non-empty SPICE-family suffix made of ASCII letters only."""
    low = rest.lower()
    if low.startswith("meg"):
        return _MEG, ""
    if low.startswith("mil"):
        return _MIL, ""
    c = low[0]
    if c == "x":
        return None, "x suffix: HSPICE reads mega, ngspice reads 1"
    if c == "e":
        return None, "malformed exponent"
    if c == "a" and dialect == "ltspice":
        return _D(1), ""                       # LTspice has no atto: 'a' is a unit letter (ngspice lt mode agrees)
    if c in _SPICE_SCALE:
        return _SPICE_SCALE[c], ""
    return _D(1), ""                           # unit letters only ('5V', '1ohm')


def _rnotation(mant_txt: str, rest: str):
    """LTspice R-notation value of '<int><scale><digits>[unit]' ('4k7' = 4.7k), or None."""
    if not re.fullmatch(r"[+-]?\d+", mant_txt):
        return None
    r = _RNOT_RE.fullmatch(rest)
    if not r or r.group(1).lower() not in _RNOT_SCALES:
        return None
    f = _MEG if r.group(1).lower() == "meg" else _SPICE_SCALE[r.group(1).lower()]
    with localcontext(_BIG):
        return _D(f"{mant_txt}.{r.group(2)}") * f


def classify(tok: str, dialect: str):
    """('num', Decimal, '') | ('ambiguous', None, reason) | ('none', None, '') for one token in `dialect`.
    A token is number-like iff it starts with an optional sign and a digit (or '.digit')."""
    _check_dialect(dialect)
    s = (tok or "").strip()
    if not s or not _NUMLIKE_RE.match(s):
        return ("none", None, "")
    m = _NUM_RE.fullmatch(s)
    if not m:                                   # pragma: no cover - _NUMLIKE_RE guarantees a mantissa
        return ("none", None, "")
    mant_txt, rest = m.group(1), m.group(2)
    try:
        mant = _D(mant_txt)
    except InvalidOperation:                    # pragma: no cover
        return ("none", None, "")
    if not rest:
        return ("num", mant, "")
    if dialect == "spectre":
        if len(rest) == 1 and rest in _SPECTRE_SCALE:
            return ("num", _mul(mant, _SPECTRE_SCALE[rest]), "")
        return ("ambiguous", None, f"Spectre scale factors are one case-sensitive letter of "
                                   f"{''.join(_SPECTRE_SCALE)}; got {rest!r}")
    if rest.isascii() and rest.isalpha():
        f, why = _spice_suffix(rest, dialect)
        if f is None:
            return ("ambiguous", None, why)
        return ("num", _mul(mant, f), "")
    rv = _rnotation(mant_txt, rest)
    if rv is not None:
        if dialect == "ltspice":
            return ("num", rv, "")
        return ("ambiguous", None, "R-notation (e.g. 4k7) outside LTspice: ngspice drops the digits after the letter")
    return ("ambiguous", None, f"characters {rest!r} after the number")


def parse_number(tok: str, dialect: str):
    """Exact Decimal value of a numeric token in `dialect`, or None if it is not a number there (an ambiguous token is
    not a number either; `classify` says why). No default dialect: every caller states it."""
    st, val, _ = classify(tok, dialect)
    return val if st == "num" else None


def _lenient(tok: str, dialect: str):
    """Documented dialect meaning of an ambiguous token (non-strict mode only), or None."""
    m = _NUM_RE.fullmatch(tok.strip())
    if not m:
        return None
    mant, rest = _D(m.group(1)), m.group(2)
    if dialect == "hspice" and rest[:1].lower() == "x" and rest.isascii() and rest.isalpha():
        return _mul(mant, _MEG)                 # HSPICE manual: X = 1e6
    return None


def canon_number(tok: str, dialect: str, strict: bool = True):
    """semantics.Canon('num', tok, value, None, dialect). Strict mode (default) raises AmbiguousScale for an ambiguous
    token; non-strict mode applies the dialect's documented meaning where one exists (HSPICE x = mega) and raises
    otherwise. A token that is not a number raises ValueError."""
    from ..semantics import Canon
    st, val, why = classify(tok, dialect)
    if st == "num":
        return Canon("num", tok.strip(), val, None, dialect)
    if st == "ambiguous":
        if not strict:
            v = _lenient(tok, dialect)
            if v is not None:
                return Canon("num", tok.strip(), v, None, dialect)
        raise AmbiguousScale(f"ambiguous number {tok!r} in dialect {dialect}: {why}")
    raise ValueError(f"not a number in dialect {dialect}: {tok!r}")


def _plain(d: Decimal) -> str:
    """Decimal as positional text without exponent and without trailing zeros ('1.80' -> '1.8', '2E+2' -> '200')."""
    with localcontext(_BIG):
        d = d.normalize()
    t = format(d, "f")
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t or "0"


def format_eng(d) -> str:
    """Exact engineering display of a Decimal: mantissa in [1, 1000) with f p n u m k Meg G T, every digit kept, so
    parse_number(format_eng(d), 'spice') == d (and the same in ngspice/hspice/ltspice). Values outside
    [1e-15, 1e15) use exponent form."""
    if not isinstance(d, Decimal):
        d = _D(str(d))
    if not d.is_finite():
        raise ValueError(f"not a finite number: {d!r}")
    if d.is_zero():
        return "0"
    sign = "-" if d.is_signed() else ""
    a = abs(d)
    adj = a.adjusted()                          # floor(log10(a))
    e3 = (adj // 3) * 3
    if e3 in DISPLAY_SUFFIX:
        with localcontext(_BIG):
            mant = a.scaleb(-e3)
        return sign + _plain(mant) + DISPLAY_SUFFIX[e3]
    with localcontext(_BIG):
        mant = a.scaleb(-adj)
    return f"{sign}{_plain(mant)}e{adj}"


__all__ = ["DIALECTS", "CASE_SENSITIVE", "SPICE_FAMILY", "SCALES", "DISPLAY_SUFFIX", "AmbiguousScale", "classify",
           "parse_number", "canon_number", "format_eng"]
