"""Round 6: electrical check of delivered drawings with ngspice (no Virtuoso available).

For every delivered drawing two netlists are simulated and compared:
  A  the ORIGINAL deck (the generation input built from the official ALIGN files), read by this script's own small
     SPICE / Spectre reader -- nothing of the project's netlist parser is used on this side;
  B  xschem's own netlist of the delivered .drawio (connectivity from the drawing geometry, the same path as
     scripts/r4_native_lvs.py: drawing read back, xschem bundle written, xschem netlister run).
Both are flattened by this script down to primitive devices (devices are matched by hierarchical instance name),
given the same generic device models (level-1 MOS whose polarity comes from the model name, resistors / capacitors /
inductors whose values come from their parameters; a parameter without a numeric value gets a value derived from
its text, so a changed expression is still seen) and put in the same testbench: an ideal voltage source on every
port (one realistic vector with the rails at 0 / VDD by name, four seeded random vectors), each source with its own
AC magnitude and phase. Simulated: DC operating point and AC analysis (1 kHz .. 10 GHz) per vector.
Compared: the voltage (DC) and phasor (AC) at every terminal of every device (MOS drain / source and the two ends of
a two-terminal element as an unordered pair), every port current, and every device's evaluated values.

`--mutations N` adds N mutants of netlist B per drawing (one terminal moved to another net, one gate / drain swap,
one value scaled by 1.1) that must all be detected, plus controls that must NOT be detected (devices shuffled and
internal nets renamed; a MOS drain / source swap, which is electrically the same device).

usage: python scripts/r6_ngspice_check.py --deliverables DIR --inputs data/align_pairs/inputs --out OUT
       [--ids ID ...] [--mutations N] [--keep]
Writes OUT/ngspice.jsonl (one record per drawing) and OUT/NGSPICE.md (table).
"""
from __future__ import annotations

import argparse
import ast
import cmath
import hashlib
import json
import math
import operator
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

VDD = 1.0
N_RANDOM = 4
FREQS = (1e3, 1e5, 1e7, 1e9, 1e10)
FIN_W = 30e-9                       # effective width of one fin (FinFET decks give nfin instead of w)
W_DEF, L_DEF = 1e-6, 100e-9         # MOS defaults
R_SHEET, C_MIM, C_MOS = 100.0, 2e-3, 1e-2      # ohm / square, F / m^2 (MIM), F / m^2 (MOS varactor)
R_DEF, C_DEF, L_IND_DEF, I_DEF = 1e3, 1e-13, 1e-9, 1e-5
C_SUB = 1e-15                       # parasitic capacitance of a passive's main terminals to its substrate pin
R_IND = 1.0                         # series resistance of an inductor (no loop of ideal inductors and sources)
TOL_V_ABS, TOL_REL = 1e-7, 1e-5     # DC voltages
TOL_I_ABS = 1e-11                   # DC currents
TOL_AC_ABS = 1e-9                   # AC phasors (with TOL_REL)

ANALYSES = {"options", "dc", "ac", "tran", "noise", "info", "alter", "altergroup", "set", "sp", "pss", "pac",
            "pnoise", "hb", "xf", "stb", "sens", "montecarlo", "sweep", "check", "checklimit", "save", "print"}


# ===================================================================================================== numbers
SPICE_SUF = (("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
             ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18))
SPECTRE_SUF = {"T": 1e12, "G": 1e9, "M": 1e6, "K": 1e3, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12,
               "f": 1e-15, "a": 1e-18}
NUM_RE = re.compile(r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([A-Za-z%_]*)$")


def number(tok: str, dialect: str):
    """A SPICE / Spectre number with scale suffix (Spectre: M = mega, m = milli; SPICE: m = milli, meg = mega)."""
    m = NUM_RE.match(str(tok).strip())
    if not m:
        return None
    v, suf = float(m.group(1)), m.group(2)
    if not suf:
        return v
    if dialect == "spectre":
        return v * SPECTRE_SUF.get(suf[0], 1.0)
    low = suf.lower()
    for k, f in SPICE_SUF:
        if low.startswith(k):
            return v * f
    return v


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUN = {"sqrt": math.sqrt, "abs": abs, "min": min, "max": max, "pow": pow, "exp": math.exp, "log": math.log,
        "ln": math.log, "log10": math.log10, "int": int, "floor": math.floor, "ceil": math.ceil}
_TOK = re.compile(r"(?<![A-Za-z_\d.])((?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([A-Za-z%_]*)")


def evaluate(expr, scope: dict, dialect: str):
    """Numeric value of a parameter expression in `scope` (lower-case names -> values or expressions), or None."""
    if expr is None:
        return None
    s = str(expr).strip()
    v = number(s, dialect)
    if v is not None:
        return v
    s = s.strip("'\"{}").strip()
    if not s:
        return None
    v = number(s, dialect)
    if v is not None:
        return v

    def sub_num(m):
        x = number(m.group(1) + m.group(2), dialect)
        return repr(x) if x is not None else m.group(0)
    py = _TOK.sub(sub_num, s).replace("^", "**")
    try:
        tree = ast.parse(py, mode="eval")
    except SyntaxError:
        return None

    def ev(n, depth=0):
        if isinstance(n, ast.Expression):
            return ev(n.body, depth)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left, depth), ev(n.right, depth))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand, depth))
        if isinstance(n, ast.Name):
            k = n.id.lower()
            if k not in scope or depth > 20:
                raise KeyError(k)
            val = scope[k]
            if isinstance(val, (int, float)):
                return float(val)
            r = evaluate_inner(val, depth + 1)
            if r is None:
                raise KeyError(k)
            return r
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id.lower() in _FUN:
            return float(_FUN[n.func.id.lower()](*[ev(a, depth) for a in n.args]))
        raise ValueError(ast.dump(n))

    def evaluate_inner(val, depth):
        if depth > 20:
            return None
        return evaluate(val, {k: x for k, x in scope.items()}, dialect)
    try:
        return float(ev(tree))
    except (KeyError, ValueError, ZeroDivisionError, OverflowError, TypeError):
        return None


def text_factor(text: str) -> float:
    """A deterministic factor in [0.5, 1.5) derived from a parameter's text (for values without a number)."""
    h = hashlib.sha1(re.sub(r"\s+", "", str(text)).lower().encode()).hexdigest()
    return 0.5 + int(h[:12], 16) / float(16 ** 12)


# ===================================================================================================== deck reader
@dataclass
class Card:
    name: str
    nodes: list
    master: str | None
    params: dict
    rest: list              # positional tokens after the nodes (SPICE values / source specs)
    dialect: str
    text: str


@dataclass
class Sub:
    name: str
    ports: list
    params: dict
    dialect: str
    cards: list = field(default_factory=list)
    local_params: dict = field(default_factory=dict)


@dataclass
class Deck:
    subs: dict = field(default_factory=dict)          # lower name -> Sub
    top_cards: list = field(default_factory=list)
    params: dict = field(default_factory=dict)
    globals: set = field(default_factory=set)
    models: dict = field(default_factory=dict)        # lower model name -> lower type
    order: list = field(default_factory=list)         # subckt names in definition order
    unsupported: list = field(default_factory=list)
    case_sensitive: bool = False


def _split(line: str) -> list:
    """Whitespace tokens; quotes, braces and parentheses kept together; 'k = v' joined to 'k=v'."""
    line = re.sub(r"\s*=\s*", "=", line)
    toks, cur, depth, quote = [], "", 0, None
    for ch in line:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
            cur += ch
            continue
        if ch in "({":
            if depth == 0 and cur == "" and ch == "(":
                toks.append("(")
                continue
            depth += 1
            cur += ch
            continue
        if ch in ")}":
            if depth == 0 and ch == ")":
                if cur:
                    toks.append(cur)
                    cur = ""
                toks.append(")")
                continue
            depth -= 1
            cur += ch
            continue
        if ch.isspace() and depth == 0:
            if cur:
                toks.append(cur)
                cur = ""
            continue
        cur += ch
    if cur:
        toks.append(cur)
    return toks


def _is_param(t: str) -> bool:
    return "=" in t and not t.startswith(("(", "'", '"')) and re.match(r"^[A-Za-z_][\w.]*=", t) is not None


def _params(toks) -> dict:
    out = {}
    for t in toks:
        if _is_param(t):
            k, v = t.split("=", 1)
            out[k.lower()] = v
    return out


def _logical_lines(text: str):
    """(line, dialect) with comments removed, continuations joined, 'simulator lang=' switches applied."""
    spectre_file = bool(re.search(r"(?im)^\s*(simulator\s+lang\s*=\s*spectre|subckt\s|inline\s+subckt\s|ends\b|"
                                  r"global\s|parameters\s)", text)) or bool(re.search(r"(?m)^\s*//", text))
    dialect = "spectre" if spectre_file else "spice"
    raw = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, buf, buf_d = [], None, dialect
    in_control = False
    for line in raw:
        s = line.rstrip()
        st = s.strip()
        m = re.match(r"(?i)^simulator\s+lang\s*=\s*(\w+)", st)
        if m:
            if buf is not None:
                out.append((buf, buf_d))
                buf = None
            dialect = "spectre" if m.group(1).lower() == "spectre" else "spice"
            continue
        if re.match(r"(?i)^\.control\b", st):
            in_control = True
            continue
        if in_control:
            if re.match(r"(?i)^\.endc\b", st):
                in_control = False
            continue
        if st.startswith("*") or st.startswith("//") or not st:
            continue
        if dialect == "spectre":
            st = re.sub(r"\s//.*$", "", st)
        else:
            st = re.sub(r"\s[$;].*$", "", st)
        if st.startswith("+"):
            if buf is not None:
                buf += " " + st[1:].strip()
                continue
            st = st[1:].strip()
        if buf is not None and buf.endswith("\\"):
            buf = buf[:-1] + " " + st
            continue
        if buf is not None:
            out.append((buf, buf_d))
        buf, buf_d = st, dialect
    if buf is not None:
        out.append((buf.rstrip("\\"), buf_d))
    return out, spectre_file


def read_deck(text: str) -> Deck:
    lines, spectre_file = _logical_lines(text)
    dk = Deck(case_sensitive=spectre_file)
    stack = []                                       # open subckts

    def scope_params():
        return stack[-1].local_params if stack else dk.params

    def add_card(card):
        (stack[-1].cards if stack else dk.top_cards).append(card)
    for line, dialect in lines:
        toks = _split(line)
        if not toks:
            continue
        head = toks[0].lower()
        if head.startswith("."):
            kw = head
            if kw == ".subckt" or kw == ".macro":
                body = toks[2:]
                ports, pars, seen_params = [], {}, False
                for t in body:
                    if t.lower() == "params:":
                        seen_params = True
                        continue
                    if _is_param(t):
                        k, v = t.split("=", 1)
                        pars[k.lower()] = v
                    elif not seen_params and t not in ("(", ")"):
                        ports.append(t)
                sub = Sub(toks[1], ports, pars, "spice")
                stack.append(sub)
                continue
            if kw in (".ends", ".eom"):
                if stack:
                    sub = stack.pop()
                    dk.subs[sub.name.lower()] = sub
                    dk.order.append(sub.name.lower())
                continue
            if kw == ".param" or kw == ".params":
                scope_params().update(_params(toks[1:]))
                continue
            if kw == ".global":
                dk.globals.update(t for t in toks[1:])
                continue
            if kw == ".model":
                if len(toks) >= 3:
                    dk.models[toks[1].lower()] = toks[2].lower().strip("(")
                continue
            continue                                  # .option .temp .include .lib .end analyses ...
        if head in ("subckt", "inline") and len(toks) >= 2:
            j = 1 if head == "subckt" else 2
            name = toks[j]
            ports = [t for t in toks[j + 1:] if t not in ("(", ")") and not _is_param(t)]
            stack.append(Sub(name, ports, _params(toks[j + 1:]), "spectre"))
            continue
        if head == "ends":
            if stack:
                sub = stack.pop()
                dk.subs[sub.name.lower()] = sub
                dk.order.append(sub.name.lower())
            continue
        if head == "parameters":
            scope_params().update(_params(toks[1:]))
            continue
        if head == "global":
            dk.globals.update(toks[1:])
            continue
        if head in ("include", "ahdl_include", "library", "endlibrary", "section", "endsection", "simulator",
                    "real", "save"):
            continue
        if head == "model" and len(toks) >= 3:
            dk.models[toks[1].lower()] = toks[2].lower()
            continue
        card = _instance(toks, dialect, line)
        if card is None:
            continue
        if card.master and card.master.lower() in ANALYSES and not card.nodes:
            continue
        add_card(card)
    while stack:                                       # unterminated subckt (malformed deck): keep what we have
        sub = stack.pop()
        dk.subs[sub.name.lower()] = sub
        dk.order.append(sub.name.lower())
    return dk


def _instance(toks, dialect, line):
    name = toks[0]
    if "(" in toks[1:2]:                             # Spectre: name (n1 n2 ...) master params
        try:
            close = toks.index(")", 1)
        except ValueError:
            return None
        nodes = toks[2:close]
        after = toks[close + 1:]
        master = after[0] if after and not _is_param(after[0]) else None
        rest = [t for t in after[1:] if not _is_param(t)] if master else [t for t in after if not _is_param(t)]
        if master and master.lower() in ANALYSES:
            return None
        return Card(name, nodes, master, _params(after), rest, "spectre", line)
    pos = [t for t in toks[1:] if not _is_param(t) and t not in ("(", ")")]
    pars = _params(toks[1:])
    c = name[0].lower()
    if dialect == "spectre" and len(pos) >= 2 and not re.match(r"^[0-9.+-]", pos[-1]):
        if pos[-1].lower() in ANALYSES:
            return None
        return Card(name, pos[:-1], pos[-1], pars, [], dialect, line)
    if c in "rcl":
        return Card(name, pos[:2], None, pars, pos[2:], dialect, line)
    if c in "vi":
        return Card(name, pos[:2], None, pars, pos[2:], dialect, line)
    if c in "mxqd" or len(pos) >= 2:
        return Card(name, pos[:-1], pos[-1] if pos else None, pars, [], dialect, line)
    return Card(name, pos, None, pars, [], dialect, line)


# ===================================================================================================== flattening
@dataclass
class Prim:
    name: str               # hierarchical instance name, lower case, components joined by '.'
    kind: str               # mos res cap ind isrc vsrc
    nodes: list             # flattened net names
    values: dict            # evaluated values used by the model
    raw: dict               # parameter texts as written (lower-case keys)
    pol: str = ""           # n / p for MOS
    text: str = ""
    model: str = ""         # model / master word (lower case), compared as written
    dialect: str = "spice"  # number syntax of the parameter texts
    rawval: dict = field(default_factory=dict)   # each parameter evaluated in the device's scope (None: unresolved)


def bjt_polarity(master: str, models: dict) -> str | None:
    """round 7 (generality): npn / pnp of a BJT master, from its .model card, else from its name."""
    m = (master or "").lower()
    t = models.get(m, "")
    if t in ("npn", "pnp"):
        return t
    if "pnp" in m:
        return "pnp"
    if "npn" in m:
        return "npn"
    return None


def mos_polarity(master: str, models: dict) -> str | None:
    m = (master or "").lower()
    t = models.get(m, "")
    if t in ("nmos", "pmos"):
        return t[0]
    if re.search(r"pmos|pch|pfet", m):
        return "p"
    if re.search(r"nmos|nch|nfet", m):
        return "n"
    if m.startswith("p"):
        return "p"
    if m.startswith("n"):
        return "n"
    return None


def passive_kind(master: str) -> str | None:
    m = (master or "").lower()
    if not m:
        return None
    if "cap" in m or m in ("c", "mim", "cmim", "capacitor"):
        return "cap"
    if "ind" in m or "spiral" in m or m in ("l", "inductor"):
        return "ind"
    if m.startswith("res") or "resistor" in m or m in ("r",) or re.match(r"^r(n|p)?(poly|diff|well|ppoly|npoly)", m):
        return "res"
    return None


def _val(raw: dict, keys, scope, dialect, default, unresolved: list, tag: str):
    for k in keys:
        if k in raw:
            v = evaluate(raw[k], scope, dialect)
            if v is None:
                unresolved.append(f"{tag}{k}={raw[k]}")
                return default * text_factor(raw[k])
            return v
    return None


def classify(card: Card, deck: Deck, scope: dict, unresolved: list):
    """(kind, nodes, values, polarity) of a primitive card, or ('sub', ...) for a subckt instance."""
    c0 = card.name[0].lower()
    master = card.master
    ml = (master or "").lower()
    d = card.dialect
    raw = dict(card.params)
    if master and ml in deck.subs and (c0 in "xi" or d == "spectre" or c0 not in "mrclvi"):
        return "sub", card.nodes, {}, ""
    kind = None
    if d == "spectre" and master:
        if ml in ("resistor",):
            kind = "res"
        elif ml in ("capacitor",):
            kind = "cap"
        elif ml in ("inductor",):
            kind = "ind"
        elif ml in ("vsource",):
            kind = "vsrc"
        elif ml in ("isource",):
            kind = "isrc"
    if kind is None and master and len(card.nodes) == 2 and \
            (c0 == "d" or (c0 == "x" and deck.models.get(ml, "") == "d")):
        kind = "dio"                              # round 7 (generality): anode cathode
    if kind is None and master and len(card.nodes) in (3, 4, 5) and bjt_polarity(master, deck.models) and \
            (c0 == "q" or (c0 == "x" and deck.models.get(ml, "") in ("npn", "pnp"))):
        kind = "bjt"                              # round 7 (generality): c b e [s [t]]
    if kind is None:
        if c0 == "m" or (c0 in "xinp" and master and mos_polarity(master, deck.models) and passive_kind(master) is None
                         and len(card.nodes) in (3, 4)):
            kind = "mos"
        elif c0 in "rcl" and not (master and ml in deck.subs):
            kind = {"r": "res", "c": "cap", "l": "ind"}[c0]
        elif c0 == "v":
            kind = "vsrc"
        elif c0 == "i" and (master is None or ml in ("isource", "dc")):
            kind = "isrc"
        elif master and passive_kind(master):
            kind = passive_kind(master)
    if kind is None:
        return None, card.nodes, {}, ""
    nodes = list(card.nodes)
    vals = {}
    tag = card.name + ":"
    if kind == "mos":
        pol = mos_polarity(master, deck.models)
        if len(nodes) == 3:
            nodes = nodes + [nodes[2]]
        w = _val(raw, ("w", "wr"), scope, d, W_DEF, unresolved, tag)
        nfin = _val(raw, ("nfin",), scope, d, 4.0, unresolved, tag)
        nf = _val(raw, ("nf", "nr", "nfing"), scope, d, 1.0, unresolved, tag) or 1.0
        lv = _val(raw, ("l", "lr"), scope, d, L_DEF, unresolved, tag)
        mm = _val(raw, ("m",), scope, d, 1.0, unresolved, tag) or 1.0
        mf = _val(raw, ("mf",), scope, d, 1.0, unresolved, tag) or 1.0
        base = w if w is not None else (FIN_W if nfin is not None else W_DEF)
        weff = base * (nfin if nfin is not None else 1.0) * nf        # every size parameter counts
        vals = {"W": weff, "L": lv if lv is not None else L_DEF, "M": mm * mf}
        return kind, nodes[:4], vals, pol
    if kind == "dio":                             # round 7: generic junction diode; area from area= or a= / pj=
        mm = _val(raw, ("m", "mult"), scope, d, 1.0, unresolved, tag) or 1.0
        ar = _val(raw, ("area",), scope, d, None, unresolved, tag)
        ae = _val(raw, ("a",), scope, d, None, unresolved, tag)
        area = ar if ar is not None else (ae / BJT_A0 if ae is not None else 1.0)
        return kind, nodes[:2], {"AREA": area, "M": mm}, ""
    if kind == "bjt":                             # round 7: generic Gummel-Poon by polarity; emitter area scales
        mm = _val(raw, ("m", "mult"), scope, d, 1.0, unresolved, tag) or 1.0
        ar = _val(raw, ("area",), scope, d, None, unresolved, tag)
        ae = _val(raw, ("a", "ae"), scope, d, None, unresolved, tag)
        area = ar if ar is not None else (ae / BJT_A0 if ae is not None else 1.0)
        return kind, nodes[:3], {"AREA": area, "M": mm}, bjt_polarity(master, deck.models)
    mm = _val(raw, ("m",), scope, d, 1.0, unresolved, tag) or 1.0
    mf = _val(raw, ("mf",), scope, d, 1.0, unresolved, tag) or 1.0
    pos_val = None
    for t in card.rest:
        if t.lower() in ("dc",):
            continue
        v = evaluate(t, scope, d)
        if v is not None:
            pos_val = v
            break
        if t.lower() in deck.models or passive_kind(t):
            continue
        if re.match(r"^[A-Za-z_'{]", t) and t.lower() not in ("ac", "pulse", "sin", "pwl", "exp", "sffm"):
            unresolved.append(f"{tag}{t}")
            pos_val = {"res": R_DEF, "cap": C_DEF, "ind": L_IND_DEF, "isrc": I_DEF, "vsrc": 0.5}.get(kind, 1.0) \
                * text_factor(t)
            break
    if kind == "res":
        r = _val(raw, ("r", "value", "res"), scope, d, R_DEF, unresolved, tag)
        if r is None:
            r = pos_val
        if r is None:
            l_ = _val(raw, ("l", "lr"), scope, d, 1e-6, unresolved, tag)
            w_ = _val(raw, ("w", "wr"), scope, d, 1e-6, unresolved, tag)
            r = R_SHEET * (l_ or 1e-6) / (w_ or 1e-6) if (l_ or w_) else R_DEF
        vals = {"R": r / (mm * mf)}
    elif kind == "cap":
        cv = _val(raw, ("c", "value", "cap"), scope, d, C_DEF, unresolved, tag)
        if cv is None:
            cv = pos_val
        if cv is None:
            lt = _val(raw, ("lt", "l"), scope, d, 1e-6, unresolved, tag)
            wt = _val(raw, ("wt", "w"), scope, d, 1e-6, unresolved, tag)
            lr = _val(raw, ("lr",), scope, d, 1e-6, unresolved, tag)
            wr = _val(raw, ("wr",), scope, d, 1e-6, unresolved, tag)
            br = _val(raw, ("br",), scope, d, 1.0, unresolved, tag) or 1.0
            gr = _val(raw, ("gr",), scope, d, 1.0, unresolved, tag) or 1.0
            if lt is not None or wt is not None:
                cv = C_MIM * (lt or 1e-6) * (wt or 1e-6)
            elif lr is not None or wr is not None:
                cv = C_MOS * (lr or 1e-6) * (wr or 1e-6) * br * gr
            else:
                cv = C_DEF
        vals = {"C": cv * mm * mf}
    elif kind == "ind":
        lv = _val(raw, ("l", "value", "ind"), scope, d, L_IND_DEF, unresolved, tag)
        if lv is None:
            lv = pos_val
        if lv is None:
            nr = _val(raw, ("nr",), scope, d, 1.0, unresolved, tag) or 1.0
            rad = _val(raw, ("rad",), scope, d, 30e-6, unresolved, tag) or 30e-6
            w_ = _val(raw, ("w",), scope, d, 3e-6, unresolved, tag) or 3e-6
            lv = 4e-7 * math.pi * nr * nr * rad * (math.log(8 * rad / w_) - 2.0 + 1.0)
        vals = {"L": lv}
    elif kind in ("isrc", "vsrc"):
        dc = _val(raw, ("dc",), scope, d, I_DEF if kind == "isrc" else 0.5, unresolved, tag)
        if dc is None:
            dc = pos_val if pos_val is not None else 0.0
        vals = {"DC": dc}
    return kind, nodes, vals, ""


def norm_name(name: str, case_sensitive: bool, gnd_alias: bool = False) -> str:
    if gnd_alias and not case_sensitive and name.lower() == "gnd":
        return "0"                                   # ngspice reads the SPICE node name gnd as node 0
    return name if case_sensitive else name.lower()


def flatten(deck: Deck, top: str, gnd_alias: bool = False):
    """(ports, [Prim]) of subckt `top`, flattened; nets of instance path p are 'p/net', globals and '0' kept."""
    sub = deck.subs[top.lower()]
    cs = deck.case_sensitive
    glob = {norm_name(g, cs, gnd_alias) for g in deck.globals} | {"0"}
    prims, unsupported, unresolved = [], [], []

    def expand(s: Sub, path: str, netmap: dict, scope: dict, depth: int, mult: float = 1.0):
        if depth > 30:
            unsupported.append(f"recursion at {path}")
            return
        local = dict(scope)
        local.update({k: v for k, v in s.local_params.items()})

        def net(n):
            k = norm_name(n, cs, gnd_alias)
            if k in netmap:
                return netmap[k]
            if k in glob or k.lower() in ("gnd!",):
                return k
            return f"{path}/{k}" if path else k
        for card in s.cards:
            kind, nodes, vals, pol = classify(card, deck, local, unresolved)
            iname = card.name.lower()
            full = f"{path}.{iname}" if path else iname
            if kind == "sub":
                child = deck.subs[card.master.lower()]
                if len(nodes) != len(child.ports):
                    unsupported.append(f"{full}: {len(nodes)} nodes for {child.name} with {len(child.ports)} ports")
                    continue
                cmap = {norm_name(p, cs, gnd_alias): net(n) for p, n in zip(child.ports, nodes)}
                cscope = dict(deck.params)
                for k, v in child.params.items():         # defaults, evaluated in the child's own scope
                    cscope[k] = v
                for k, v in card.params.items():          # instance overrides, evaluated in the parent scope
                    ev = evaluate(v, local, card.dialect)
                    cscope[k] = ev if ev is not None else v
                im = 1.0                                  # an instance multiplier m= multiplies the whole cell
                if "m" in card.params and "m" not in {k.lower() for k in child.params}:
                    im = evaluate(card.params["m"], local, card.dialect)
                    if im is None:
                        unresolved.append(f"{full}:m={card.params['m']}")
                        im = text_factor(card.params["m"]) * 2
                expand(child, full, cmap, cscope, depth + 1, mult * im)
                continue
            if kind is None:
                unsupported.append(f"{full}: {card.text[:80]}")
                continue
            if mult != 1.0:                               # parallel copies of the cell
                for key, f in (("M", mult), ("C", mult), ("DC", mult if kind == "isrc" else 1.0),
                               ("R", 1.0 / mult), ("L", 1.0 / mult)):
                    if key in vals:
                        vals[key] *= f
            rawval = {k.lower(): evaluate(v, local, card.dialect) for k, v in card.params.items()}
            prims.append(Prim(full, kind, [net(n) for n in nodes], vals, dict(card.params), pol, card.text,
                              (card.master or "").lower(), card.dialect, rawval))
    scope = dict(deck.params)
    scope.update(sub.params)
    ports = list(sub.ports)
    expand(sub, "", {norm_name(p, cs, gnd_alias): norm_name(p, cs, gnd_alias) for p in ports}, scope, 0)
    return [norm_name(p, cs, gnd_alias) for p in ports], prims, unsupported, unresolved


def top_subckt(deck: Deck, prefer: str | None = None) -> str | None:
    if prefer and prefer.lower() in deck.subs:
        return prefer.lower()
    used = {c.master.lower() for s in deck.subs.values() for c in s.cards if c.master}
    roots = [n for n in deck.order if n not in used]
    return roots[-1] if roots else (deck.order[-1] if deck.order else None)


# ===================================================================================================== ngspice
MODELS = """.model n2s_n nmos level=1 vto=0.35 kp=200u gamma=0.45 phi=0.7 lambda=0.08 tox=3n cgso=3e-10 cgdo=3e-10 cgbo=1e-11
.model n2s_p pmos level=1 vto=-0.35 kp=80u gamma=0.4 phi=0.7 lambda=0.1 tox=3n cgso=3e-10 cgdo=3e-10 cgbo=1e-11
.model n2s_npn npn is=1e-16 bf=100 br=2 vaf=50 cje=1e-14 cjc=5e-15 tf=1e-11
.model n2s_pnp pnp is=5e-17 bf=50 br=2 vaf=40 cje=1e-14 cjc=5e-15 tf=2e-11
.model n2s_d d is=1e-14 n=1.05 cjo=5e-15 rs=10
"""
BJT_A0 = 1e-12          # round 7: an emitter area a= in m^2 counts as area / 1 um^2 for the generic model


def sanitize_port(p: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", p.lower())


def rail_level(port: str):
    p = sanitize_port(port)
    if p in ("0", "gnd", "vss", "vgnd", "gnd_", "agnd", "avss", "dvss", "cgnd", "vssa") or p.startswith(("vss", "gnd")):
        return 0.0
    if p.startswith(("vdd", "vps", "avdd", "dvdd", "vcc", "vddsw")) or p in ("vdd_", "vpwr"):
        return VDD
    return None


def vectors(ports, seed: int):
    """[ {port: dc} ]: one realistic vector (rails by name, others mid-level random), N_RANDOM random ones."""
    rng = random.Random(seed)
    out = []
    v0 = {}
    for p in ports:
        r = rail_level(p)
        v0[p] = r if r is not None else round(0.3 + 0.4 * rng.random(), 6)
    out.append(v0)
    for _ in range(N_RANDOM):
        out.append({p: round(rng.random() * VDD, 6) for p in ports})
    ac = {p: (round(0.1 + 0.9 * rng.random(), 6), round(360 * rng.random(), 3)) for p in ports}
    return out, ac


def write_deck(ports, prims, vec, ac, path: Path, title: str):
    """ngspice deck for one side: nets renamed to safe names (n<k>), '0' kept; returns {net: safe}."""
    names = {"0": "0"}

    def nn(n):
        if n not in names:
            names[n] = f"n{len(names)}"
        return names[n]
    lines = [f"* n2s r6 ngspice check: {title}", ".options rshunt=1e12 reltol=1e-9 vntol=1e-12 abstol=1e-16 "
             "gmin=1e-15 itl1=1000 itl2=1000 noacct", MODELS.strip()]
    for k, p in enumerate(prims):
        t = [nn(x) for x in p.nodes]
        tag = f"{k}"
        if p.kind == "mos":
            lines.append(f"M{tag} {t[0]} {t[1]} {t[2]} {t[3]} n2s_{p.pol} W={p.values['W']:.9e} "
                         f"L={p.values['L']:.9e} M={p.values['M']:.9g}")
        elif p.kind == "res":
            lines.append(f"R{tag} {t[0]} {t[1]} {p.values['R']:.12e}")
            for j, x in enumerate(t[2:3]):
                lines.append(f"CS{tag}a {t[0]} {x} {C_SUB:.3e}")
                lines.append(f"CS{tag}b {t[1]} {x} {2 * C_SUB:.3e}")
        elif p.kind == "cap":
            lines.append(f"C{tag} {t[0]} {t[1]} {p.values['C']:.12e}")
            for x in t[2:3]:
                lines.append(f"CS{tag}a {t[0]} {x} {C_SUB:.3e}")
                lines.append(f"CS{tag}b {t[1]} {x} {2 * C_SUB:.3e}")
        elif p.kind == "ind":
            L = p.values["L"]
            if len(t) >= 4:                         # centre-tapped: p1 - ct - p2, substrate pin third
                lines.append(f"L{tag}a {t[0]} {nn(p.name + '#a')} {L / 2:.12e}")
                lines.append(f"RL{tag}a {nn(p.name + '#a')} {t[3]} {R_IND}")
                lines.append(f"L{tag}b {t[3]} {nn(p.name + '#b')} {L / 2:.12e}")
                lines.append(f"RL{tag}b {nn(p.name + '#b')} {t[1]} {R_IND * 1.5}")
            else:
                lines.append(f"L{tag} {t[0]} {nn(p.name + '#a')} {L:.12e}")
                lines.append(f"RL{tag} {nn(p.name + '#a')} {t[1]} {R_IND}")
            for x in t[2:3]:
                lines.append(f"CS{tag}a {t[0]} {x} {C_SUB:.3e}")
                lines.append(f"CS{tag}b {t[1]} {x} {2 * C_SUB:.3e}")
        elif p.kind == "dio":
            lines.append(f"D{tag} {t[0]} {t[1]} n2s_d area={p.values['AREA']:.9g} m={p.values['M']:.9g}")
        elif p.kind == "bjt":
            lines.append(f"Q{tag} {t[0]} {t[1]} {t[2]} n2s_{p.pol} area={p.values['AREA']:.9g} m={p.values['M']:.9g}")
        elif p.kind == "isrc":
            lines.append(f"I{tag} {t[0]} {t[1]} DC {p.values['DC']:.12e}")
        elif p.kind == "vsrc":
            lines.append(f"V{tag} {t[0]} {t[1]} DC {p.values['DC']:.12e}")
    for k, p in enumerate(ports):
        if p == "0":
            continue
        mag, ph = ac[p]
        lines.append(f"VP{k} {nn(p)} 0 DC {vec[p]:.9g} AC {mag:.9g} {ph:.6g}")
    lines += [".control", "set filetype=ascii", "op", f"write {path.with_suffix('.op.raw')}"]
    for j, f in enumerate(FREQS):
        lines += [f"ac lin 1 {f:.6g} {f:.6g}", f"write {path.with_suffix(f'.ac{j}.raw')}"]
    lines += ["quit", ".endc", ".end"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return names


def read_raw(path: Path) -> dict:
    """{vector name (lower): value (float or complex)} of the first point of an ASCII raw file."""
    txt = path.read_text(encoding="utf-8", errors="replace").splitlines()
    i, nv, names, cplx = 0, 0, [], False
    while i < len(txt):
        l = txt[i]
        if l.startswith("Flags:"):
            cplx = "complex" in l
        if l.startswith("No. Variables:"):
            nv = int(l.split(":")[1])
        if l.startswith("Variables:"):
            for j in range(nv):
                t = txt[i + 1 + j].split()
                names.append(t[1].lower())
            i += nv
        if l.startswith("Values:"):
            vals = []
            k = i + 1
            while len(vals) < nv and k < len(txt):
                t = txt[k].split()
                if t:
                    if len(vals) == 0 and len(t) == 2:
                        t = t[1:]
                    for x in t:
                        if cplx:
                            re_, im = x.split(",")
                            vals.append(complex(float(re_), float(im)))
                        else:
                            vals.append(float(x))
                k += 1
            return dict(zip(names, vals))
        i += 1
    return {}


def ngspice_exe() -> str:
    return os.environ.get("N2S_NGSPICE") or shutil.which("ngspice") or "ngspice"


def simulate(ports, prims, vecs, ac, workdir: Path, title: str):
    """[{'op': {...}, 'ac': [{...}] }] per vector, nets keyed by their flattened names; raises on failure."""
    out = []
    for j, vec in enumerate(vecs):
        deck = workdir / f"{title}_v{j}.cir"
        names = write_deck(ports, prims, vec, ac, deck, f"{title} vector {j}")
        r = subprocess.run([ngspice_exe(), "-b", str(deck)], capture_output=True, text=True, timeout=300,
                           cwd=str(workdir))
        opf = deck.with_suffix(".op.raw")
        if not opf.exists():
            raise RuntimeError(f"ngspice failed ({title} v{j}): {(r.stdout + r.stderr)[-600:]}")
        inv = {v: k for k, v in names.items()}

        def remap(raw):
            res, cur = {}, {}
            for k, v in raw.items():
                m = re.match(r"^v\((.+)\)$", k)
                if m and m.group(1) in inv:
                    res[inv[m.group(1)]] = v
                elif re.match(r"^(vp\d+#branch|i\(vp\d+\))$", k):
                    cur[ports[int(re.sub(r"\D", "", k))]] = v
                elif k in inv:
                    res[inv[k]] = v
            res["0"] = 0.0
            return res, cur
        op, opc = remap(read_raw(opf))
        acs = []
        for f in range(len(FREQS)):
            af = deck.with_suffix(f".ac{f}.raw")
            if not af.exists():
                raise RuntimeError(f"ngspice AC failed ({title} v{j} f{f}): {(r.stdout + r.stderr)[-600:]}")
            a, ac_c = remap(read_raw(af))
            a["0"] = 0j
            acs.append((a, ac_c))
        out.append({"op": op, "op_i": opc, "ac": acs})
    return out


# ===================================================================================================== comparison
def match_devices(pa, pb):
    """{name_b: name_a}: exact names first; then names that differ by a kind letter the netlister prefixed to
    one or more path components ('xi36.m0' ~ 'i36.m0', 'mn0' ~ 'n0'); the match must be unique."""
    a_names = {p.name for p in pa}
    legal = {}                                      # netlister spelling of bus names: xm44<1> -> xm44_1_
    for a in a_names:
        legal.setdefault(re.sub(r"[^a-z0-9_.]", "_", a.lower()), []).append(a)
    out, used = {}, set()
    rest = []
    for p in pb:
        n = re.sub(r"^[a-z]\.", "", p.name)
        if n in a_names and n not in used:
            out[p.name] = n
            used.add(n)
        elif p.name in a_names and p.name not in used:   # round 7: a flattened hierarchical name that both sides
            out[p.name] = p.name                         # spell with its letter ('m.x1.m5_', n2s.eda.names)
            used.add(p.name)
        else:
            rest.append((p, n))

    def lookup(k):
        if k in a_names and k not in used:
            return k
        hit = legal.get(k, [])
        return hit[0] if len(hit) == 1 and hit[0] not in used else None
    for p, n in rest:
        comps = n.split(".")
        cands = set()
        for mask in range(1 << len(comps)):
            cc = [c[1:] if (mask >> i) & 1 and len(c) > 1 and c[0] in "xmrclvi" else c for i, c in enumerate(comps)]
            k = lookup(".".join(cc))
            if k is not None:
                cands.add(k)
        if len(cands) == 1:
            k = cands.pop()
            out[p.name] = k
            used.add(k)
    return out


def port_map(ports_a, ports_b) -> dict:
    """{port of B: port of A}: equal names (case-insensitive) first; then the netlister's spelling (sanitize_port,
    'vin<1>' -> 'vin_1_') where it is unique on both sides (distinct ports such as vin+ / vin- never merge)."""
    out = {}
    la = {p.lower(): p for p in ports_a}
    for p in ports_b:
        if p.lower() in la:
            out[p] = la[p.lower()]
    rest_a = [p for p in ports_a if p not in out.values()]
    rest_b = [p for p in ports_b if p not in out]
    sa, sb = {}, {}
    for p in rest_a:
        sa.setdefault(sanitize_port(p), []).append(p)
    for p in rest_b:
        sb.setdefault(sanitize_port(p), []).append(p)
    for k, bs in sb.items():
        if len(bs) == 1 and len(sa.get(k, [])) == 1:
            out[bs[0]] = sa[k][0]
    return out


BARE_MASTERS = {"resistor", "capacitor", "inductor", "vsource", "isource", "r", "c", "l"}
# sky130 MOS symbols: the simulation-mode template parameters that their LVS-mode lvs_format does not write
# (refine-logs/round3/TOOLCHAIN.md 6.9); the drawing is netlisted in LVS mode, the original deck is a simulation netlist
SKY130_LVS_DROPPED = {"ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "mult"}
SKY130_MOS = re.compile(r"^sky130_fd_pr__[np]fet", re.I)
NEUTRAL = {"m": 1.0, "nf": 1.0, "mf": 1.0}        # a parameter at its default may be written or left out


def _norm_text(v) -> str:
    return re.sub(r"[\s'\"{}]", "", str(v)).lower()


# round 7 (generality): the per-terminal MOS parameters (drain ad pd nrd, source as ps nrs) belong to their terminal
# (n2s.semantics.PIN_ATTACHED); a drawing that shows a MOS with drain and source exchanged keeps them with the terminal
# (n2s.realize.swap_ds_attrs), so the static comparison pairs them by terminal, not by key
DS_KEYS = {"ad": "as", "as": "ad", "pd": "ps", "ps": "pd", "nrd": "nrs", "nrs": "nrd"}


def ds_exchanged(p):
    """the device's parameter texts and values with the drain and source keys exchanged"""
    return ({DS_KEYS.get(k.lower(), k.lower()): v for k, v in p.raw.items()},
            {DS_KEYS.get(k.lower(), k.lower()): v for k, v in p.rawval.items()})


def param_issues(a, b, ds_swapped=False) -> list:
    """Static comparison of two matched devices as written: the model / master word and every parameter (numbers by
    value in each side's dialect, expressions by text). ds_swapped (MOS): True when the drawing's device has drain and
    source exchanged against the original (its per-terminal parameters are compared with the original's other
    terminal); None when the correspondence is not established (drain and source on one net, or nets that the
    incidence signatures do not tell apart): either pairing is accepted and the one with fewer issues reported."""
    if a.kind == "mos" and ds_swapped is None:
        direct, crossed = param_issues(a, b, False), param_issues(a, b, True)
        return direct if len(direct) <= len(crossed) else crossed
    out = []
    ma = "" if a.model in BARE_MASTERS else a.model
    mb = "" if b.model in BARE_MASTERS else b.model
    if ma != mb:
        out.append(f"{a.name}: model {a.model or '-'} vs {b.model or '-'}")
    ra = {k.lower(): v for k, v in a.raw.items()}
    rb = {k.lower(): v for k, v in b.raw.items()}
    bval = b.rawval
    if a.kind == "mos" and ds_swapped:
        rb, bval = ds_exchanged(b)
    for k in sorted(set(ra) | set(rb)):
        if k in ra and k in rb:
            # by value where each side's own scope resolves the text (an expression of a .param and its value are
            # the same parameter), else as written
            x = number(ra[k], a.dialect)
            x = a.rawval.get(k) if x is None else x          # an expression: its value in the device's own scope
            y = number(rb[k], b.dialect)
            y = bval.get(k) if y is None else y
            if x is not None and y is not None:
                if not _close(x, y, 0.0, 1e-9):
                    out.append(f"{a.name}.{k} {ra[k]} vs {rb[k]}")
            elif _norm_text(ra[k]) != _norm_text(rb[k]):
                out.append(f"{a.name}.{k} {ra[k]} vs {rb[k]}")
        else:
            v, dial = (ra[k], a.dialect) if k in ra else (rb[k], b.dialect)
            if k in ra and k in SKY130_LVS_DROPPED and SKY130_MOS.match(a.model) and SKY130_MOS.match(b.model):
                continue
            if not (k in NEUTRAL and number(v, dial) == NEUTRAL[k]):
                out.append(f"{a.name}.{k} only on {'the original' if k in ra else 'the drawing'} ({v})")
    return out


def _close(a, b, abs_tol, rel=TOL_REL):
    return abs(a - b) <= abs_tol + rel * max(abs(a), abs(b))


def terminal_groups(p: Prim):
    """terminal index groups compared as unordered sets (MOS d/s; the two ends of a passive)"""
    if p.kind == "mos":
        return [[0, 2], [1], [3]]
    if p.kind in ("res", "cap", "ind"):
        g = [[0, 1]] + [[i] for i in range(2, len(p.nodes))]
        return g
    return [[i] for i in range(len(p.nodes))]


def incidences(prims, rename, ports) -> dict:
    """{net: sorted tuple of the (device, terminal class) incidences and port names on it}; devices by their matched
    name (rename -> None: left out)"""
    inc = {}
    for p in prims:
        nm = rename(p.name)
        if nm is None:
            continue
        for grp_i, grp in enumerate(terminal_groups(p)):
            for i in grp:
                inc.setdefault(p.nodes[i], []).append(f"{nm}#{grp_i}")
    for q in ports:
        inc.setdefault(q[1], []).append(f"port:{q[0]}")
    return {k: tuple(sorted(v)) for k, v in inc.items()}


def _sides(pa, pb, mp, ports_a, ports_b):
    names_a = set(mp.values())
    pm = port_map(ports_a, ports_b)
    return (incidences(pa, lambda n: n if n in names_a else None, [(p.lower(), p) for p in ports_a]),
            incidences(pb, lambda n: mp.get(n), [(pm.get(p, "?" + p).lower(), p) for p in ports_b]))


def net_correspondence(pa, pb, mp, ports_a, ports_b) -> dict:
    """{drawing net: original net} for the nets whose incidence signature occurs once on each side (ground: 0)"""
    ia, ib = _sides(pa, pb, mp, ports_a, ports_b)
    by_a, by_b = {}, {}
    for k, v in ia.items():
        by_a.setdefault(v, []).append(k)
    for k, v in ib.items():
        by_b.setdefault(v, []).append(k)
    out = {"0": "0"}
    for v, nets in by_b.items():
        if len(nets) == 1 and len(by_a.get(v, [])) == 1:
            out[nets[0]] = by_a[v][0]
    return out


def ds_swap_of(a, b, nm) -> bool | None:
    """True / False: the drawing's MOS b has drain and source exchanged / kept against the original a; None: not
    established (drain and source of a on one net, or a net without a unique correspondence)"""
    if a.kind != "mos" or len(a.nodes) < 3 or len(b.nodes) < 3 or a.nodes[0] == a.nodes[2]:
        return None
    d, s = nm.get(b.nodes[0]), nm.get(b.nodes[2])
    if d == a.nodes[0] and s == a.nodes[2]:
        return False
    if d == a.nodes[2] and s == a.nodes[0]:
        return True
    return None


def sim_view(prims, a_prims, ports_a, ports):
    """round 7 (generality): a side as simulated. Each MOS takes the orientation of its match in the original where
    the net correspondence establishes a drain / source exchange (the same device: n2s_nmos / n2s_pmos are symmetric
    and the per-terminal parameters move with their terminal), and the devices take the original's order. Equivalent
    netlists then give identical ngspice decks, so the DC solution of a multistable circuit (a latch, a comparator
    with hysteresis) cannot differ by the solver's path alone (the controls 'swap drain / source' and 'devices
    shuffled' of such cells did). The comparison itself still reads the side as written."""
    import copy
    mt = match_devices(a_prims, prims)
    A = {q.name: q for q in a_prims}
    nm = net_correspondence(a_prims, prims, mt, ports_a, ports)
    out = []
    for q in prims:
        a = A.get(mt.get(q.name))
        if a is not None and q.kind == "mos" and ds_swap_of(a, q, nm):
            q = copy.copy(q)
            q.nodes = [q.nodes[2], q.nodes[1], q.nodes[0]] + list(q.nodes[3:])
            q.raw, q.rawval = ds_exchanged(q)
        out.append(q)
    rank = {q.name: i for i, q in enumerate(a_prims)}
    return sorted(out, key=lambda q: (rank.get(mt.get(q.name), len(rank)), q.name))


def topology_issues(pa, pb, mp, ports_a, ports_b):
    """Structural check by instance names (a dangling dummy can be moved without any electrical effect): every net
    is described by the multiset of (device, terminal class) it touches, plus its port name; the two netlists must
    have the same multiset of such descriptions. Terminal classes: MOS drain / source one class, gate, bulk; the two
    ends of a passive one class, a third / fourth pin its own."""
    def sig(inc):
        return sorted(v for k, v in inc.items() if k != "0") + [("ground",) + tuple(inc.get("0", ()))]
    ia, ib = _sides(pa, pb, mp, ports_a, ports_b)
    sa, sb = sig(ia), sig(ib)
    if sa == sb:
        return []
    ca, cb = {}, {}
    for x in sa:
        ca[x] = ca.get(x, 0) + 1
    for x in sb:
        cb[x] = cb.get(x, 0) + 1
    only_a = [list(k) for k in ca if ca[k] > cb.get(k, 0)]
    only_b = [list(k) for k in cb if cb[k] > ca.get(k, 0)]
    return [f"topology: nets of the original not in the drawing {only_a[:3]}; nets of the drawing not in the "
            f"original {only_b[:3]}"]


def compare(pa, pb, ports_a, ports_b, sim_a, sim_b):
    issues = []
    mp = match_devices(pa, pb)
    A = {p.name: p for p in pa}
    B = {p.name: p for p in pb}
    missing = sorted(set(A) - set(mp.values()))
    extra = sorted(set(B) - set(mp))
    if missing:
        issues.append(f"devices of the original missing in the drawing: {missing[:8]}")
    if extra:
        issues.append(f"devices in the drawing not in the original: {extra[:8]}")
    pmap = port_map(ports_a, ports_b)
    if len(pmap) != len(ports_a) or len(pmap) != len(ports_b):
        issues.append(f"ports differ: original {ports_a} drawing {ports_b}")
    worst = {"dc_v": 0.0, "dc_i": 0.0, "ac": 0.0}
    n_terms = 0
    value_issues = []
    nm = net_correspondence(pa, pb, mp, ports_a, ports_b)
    for nb, na in mp.items():
        a, b = A[na], B[nb]
        if a.kind != b.kind or a.pol != b.pol:
            issues.append(f"{na}: kind {a.kind}{a.pol} vs {b.kind}{b.pol}")
            continue
        if len(a.nodes) != len(b.nodes):
            issues.append(f"{na}: {len(a.nodes)} vs {len(b.nodes)} terminals")
            continue
        value_issues += param_issues(a, b, ds_swap_of(a, b, nm))
        for k in a.values:
            va, vb = a.values[k], b.values.get(k)
            if vb is None or not _close(va, vb, 0.0, 1e-9):
                value_issues.append(f"{na}.{k} {va:.6g} vs {vb}")
        for grp in terminal_groups(a):
            for vi, (ra, rb) in enumerate(zip(sim_a, sim_b)):
                xa = sorted(ra["op"].get(a.nodes[i], float("nan")) for i in grp)
                xb = sorted(rb["op"].get(b.nodes[i], float("nan")) for i in grp)
                for u, v in zip(xa, xb):
                    n_terms += 1
                    d = abs(u - v)
                    worst["dc_v"] = max(worst["dc_v"], d if not math.isnan(d) else 1e9)
                    if math.isnan(d) or not _close(u, v, TOL_V_ABS):
                        issues.append(f"{na} terminal {grp} vector {vi}: DC {u:.6g} V vs {v:.6g} V")
                        break
                for fi, ((aa, _), (ab, _)) in enumerate(zip(ra["ac"], rb["ac"])):
                    ya = sorted((aa.get(a.nodes[i], complex("nan")) for i in grp), key=lambda z: (z.real, z.imag))
                    yb = sorted((ab.get(b.nodes[i], complex("nan")) for i in grp), key=lambda z: (z.real, z.imag))
                    if len(grp) == 2 and not all(_close(u, v, TOL_AC_ABS) for u, v in zip(ya, yb)):
                        yb = yb[::-1]
                    for u, v in zip(ya, yb):
                        d = abs(u - v)
                        worst["ac"] = max(worst["ac"], d if not math.isnan(d) else 1e9)
                        if math.isnan(d) or not _close(u, v, TOL_AC_ABS):
                            issues.append(f"{na} terminal {grp} vector {vi} {FREQS[fi]:.0e} Hz: AC {u:.6g} vs {v:.6g}")
                            break
    topo = topology_issues(pa, pb, mp, ports_a, ports_b)
    issues += topo
    for vi, (ra, rb) in enumerate(zip(sim_a, sim_b)):
        for pb_, pa_ in pmap.items():
            if pa_ == "0":
                continue
            u, v = ra["op_i"].get(pa_), rb["op_i"].get(pb_)
            if u is None or v is None:
                issues.append(f"port {pa_}: no current")
                continue
            worst["dc_i"] = max(worst["dc_i"], abs(u - v))
            if not _close(u, v, TOL_I_ABS):
                issues.append(f"port {pa_} vector {vi}: DC current {u:.6g} A vs {v:.6g} A")
            for fi, ((_, ca), (_, cb)) in enumerate(zip(ra["ac"], rb["ac"])):
                u2, v2 = ca.get(pa_), cb.get(pb_)
                if u2 is None or v2 is None or not _close(u2, v2, TOL_I_ABS):
                    issues.append(f"port {pa_} vector {vi} {FREQS[fi]:.0e} Hz: AC current {u2} vs {v2}")
    return {"ok": not issues and not value_issues, "issues": issues[:20], "n_issues": len(issues),
            "value_issues": value_issues[:20], "n_value_issues": len(value_issues), "n_matched": len(mp),
            "n_devices_a": len(pa), "n_devices_b": len(pb), "n_terminal_checks": n_terms,
            "renamed_matches": sum(1 for k, v in mp.items() if re.sub(r"^[a-z]\.", "", k) != v), "worst": worst}


# ===================================================================================================== the two sides
def side_original(deck_path: Path):
    text = deck_path.read_text(encoding="utf-8", errors="replace")
    dk = read_deck(text)
    top = top_subckt(dk, deck_path.stem)
    if top is None:
        raise RuntimeError("no subckt in the original deck")
    ports, prims, unsup, unres = flatten(dk, top, gnd_alias=not dk.case_sensitive)
    return {"top": top, "ports": ports, "prims": prims, "unsupported": unsup, "unresolved": unres,
            "globals": sorted({g.lower() for g in dk.globals} - {"0"}), "spice": not dk.case_sensitive}


def drawing_netlist(drawing: Path, deck_path: Path) -> str:
    """xschem's own netlist of the drawing (definitions of kept cells moved after the top cell)."""
    for p in (ROOT, ROOT / "src", ROOT / "scripts"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    from n2s.drawio import read_drawio
    from n2s.eda.xschem import run_xschem, write_bundle
    from n2s.extract import extract
    from r4_native_lvs import _hoist_definitions
    from run_align_deepseek import load_item
    item = load_item(deck_path)
    c_src = item["circuit"]
    sch = read_drawio(drawing.read_text(encoding="utf-8"), drawing.stem)
    ext, _ = extract(sch)
    ext.interface = c_src.interface            # declared port ORDER only; port nets come from the drawing labels
    with tempfile.TemporaryDirectory(prefix="r6ng_") as td:
        bundle = write_bundle(sch, ext, Path(td) / "bundle")
        return _hoist_definitions(run_xschem(bundle, lvs=True))


def side_netlist(text: str, gnd_alias: bool = False):
    dk = read_deck(text)
    m = re.search(r"(?im)^\s*\.subckt\s+(\S+)", text)
    top = m.group(1).lower() if m else top_subckt(dk)
    ports, prims, unsup, unres = flatten(dk, top, gnd_alias)
    return {"top": top, "ports": ports, "prims": prims, "unsupported": unsup, "unresolved": unres,
            "globals": sorted({g.lower() for g in dk.globals} - {"0"})}


# ===================================================================================================== mutations
def _nets(prims):
    s = []
    for p in prims:
        for n in p.nodes:
            if n not in s:
                s.append(n)
    return s


def mutants(side, n: int, seed: int):
    """[(label, expect_detected, side)]: n terminal moves, a gate/drain swap, a value scaled by 1.1; and controls."""
    import copy
    rng = random.Random(seed)
    prims = side["prims"]
    nets = _nets(prims)
    out = []
    for k in range(n):
        q = copy.deepcopy(prims)
        p = rng.choice(q)
        i = rng.randrange(len(p.nodes))
        others = [x for x in nets if x != p.nodes[i]]
        if not others:
            continue
        old, new = p.nodes[i], rng.choice(others)
        p.nodes[i] = new
        out.append((f"move {p.name} terminal {i} {old} -> {new}", True, {**side, "prims": q}))
    mos = [j for j, p in enumerate(prims) if p.kind == "mos" and p.nodes[0] != p.nodes[1]]
    if mos:
        q = copy.deepcopy(prims)
        p = q[rng.choice(mos)]
        p.nodes[0], p.nodes[1] = p.nodes[1], p.nodes[0]
        out.append((f"swap gate/drain of {p.name}", True, {**side, "prims": q}))
        q = copy.deepcopy(prims)
        p = q[rng.choice(mos)]
        p.nodes[0], p.nodes[2] = p.nodes[2], p.nodes[0]
        p.raw, p.rawval = ds_exchanged(p)       # the same device: its per-terminal parameters stay with the terminal
        out.append((f"control: swap drain/source of {p.name}", False, {**side, "prims": q}))
    q = copy.deepcopy(prims)
    p = rng.choice(q)
    key = next(iter(p.values))
    if p.values[key]:
        p.values[key] *= 1.1
        out.append((f"scale {p.name}.{key} by 1.1", True, {**side, "prims": q}))
    else:                       # a zero value (a 0 V ammeter) cannot be scaled: move it off zero (same RNG draws)
        p.values[key] = 0.05
        out.append((f"set {p.name}.{key} from 0 to 0.05", True, {**side, "prims": q}))
    # a size parameter changed as written (nfin, w, l, r, c, ...), and a model flavour swapped (nch -> nch_hvt)
    sized = [j for j, x in enumerate(prims) if any(number(v, x.dialect) for v in x.raw.values())]
    if sized:
        q = copy.deepcopy(prims)
        p = q[rng.choice(sized)]
        k = next(k for k, v in p.raw.items() if number(v, p.dialect))
        p.raw[k] = repr(2 * number(p.raw[k], p.dialect))
        out.append((f"parameter {p.name}.{k} doubled as written", True, {**side, "prims": q}))
    mos = [j for j, x in enumerate(prims) if x.kind == "mos"]
    if mos:
        q = copy.deepcopy(prims)
        p = q[rng.choice(mos)]
        p.model = (p.model or p.pol + "mos") + "_hvt"
        out.append((f"model of {p.name} swapped to {p.model}", True, {**side, "prims": q}))
    q = copy.deepcopy(prims)
    rng.shuffle(q)
    ren = {x: (x if x in side["ports"] or x == "0" else f"zz_{j}") for j, x in enumerate(nets)}
    for p in q:
        p.nodes = [ren[x] for x in p.nodes]
    out.append(("control: devices shuffled, internal nets renamed", False, {**side, "prims": q}))
    return out


# ===================================================================================================== driver
def check_pair(cid: str, drawing: Path, deck: Path, work: Path, n_mut: int = 0, seed: int = 0) -> dict:
    rec = {"id": cid, "drawing": str(drawing), "deck": str(deck)}
    work.mkdir(parents=True, exist_ok=True)
    a = side_original(deck)
    net_b = drawing_netlist(drawing, deck)
    (work / "drawing_xschem.spice").write_text(net_b, encoding="utf-8")
    b = side_netlist(net_b, gnd_alias=a["spice"])    # the alias follows the original deck's dialect
    rec.update(top_original=a["top"], ports=a["ports"], n_devices=len(a["prims"]),
               unsupported_original=a["unsupported"], unsupported_drawing=b["unsupported"],
               unresolved_original=len(a["unresolved"]), unresolved_drawing=len(b["unresolved"]))
    if a["unsupported"] or b["unsupported"]:
        rec.update(ok=False, verdict="UNSUPPORTED")
        return rec
    # global nets (vdd!, gnd!) are driven like ports: a supply that no port declares must not float
    nets_a = {n for q in a["prims"] for n in q.nodes}
    nets_b = {n.lower() for q in b["prims"] for n in q.nodes}
    for g in sorted(set(a.get("globals", [])) | set(b.get("globals", []))):
        if g in nets_a and g in nets_b and g not in [p.lower() for p in a["ports"]]:
            a["ports"] = a["ports"] + [g]
            b["ports"] = b["ports"] + [g]
            rec.setdefault("driven_globals", []).append(g)
    pm = port_map(a["ports"], b["ports"])
    if len(pm) != len(a["ports"]) or len(pm) != len(b["ports"]):
        rec.update(ok=False, verdict="PORTS", issues=[f"ports differ: {a['ports']} vs {b['ports']}"])
        return rec
    # one canonical order for both decks (devices by name, B's devices by their match in A): equivalent netlists then
    # produce identical ngspice decks, so an ill-conditioned circuit (a latch) cannot differ by pivoting alone
    a["prims"] = sorted(a["prims"], key=lambda q: q.name)
    mtch = match_devices(a["prims"], b["prims"])
    rank = {q.name: i for i, q in enumerate(a["prims"])}
    b["prims"] = sorted(b["prims"], key=lambda q: (rank.get(mtch.get(q.name), len(rank)), q.name))
    vecs, ac = vectors(a["ports"], seed)
    sim_a = simulate(a["ports"], a["prims"], vecs, ac, work, "original")
    vecs_b = [{pb: v[pm[pb]] for pb in b["ports"]} for v in vecs]
    ac_b = {pb: ac[pm[pb]] for pb in b["ports"]}
    sim_b = simulate(b["ports"], sim_view(b["prims"], a["prims"], a["ports"], b["ports"]), vecs_b, ac_b, work,
                     "drawing")
    cmp = compare(a["prims"], b["prims"], a["ports"], b["ports"], sim_a, sim_b)
    rec.update(cmp)
    rec["verdict"] = "EQUIVALENT" if cmp["ok"] else "DIFFERENT"
    if n_mut:
        res = []
        for j, (label, expect, side) in enumerate(mutants(b, n_mut, seed + 1)):
            try:
                sm = simulate(side["ports"], sim_view(side["prims"], a["prims"], a["ports"], side["ports"]), vecs_b,
                              ac_b, work, f"mut{j}")
                c2 = compare(a["prims"], side["prims"], a["ports"], side["ports"], sim_a, sm)
                detected = not c2["ok"]
            except RuntimeError as e:
                detected, c2 = True, {"issues": [str(e)[:200]]}
            res.append({"mutant": label, "expect_detected": expect, "detected": detected,
                        "first_issue": (c2.get("issues") or c2.get("value_issues") or [""])[0]})
        rec["mutations"] = res
        rec["mutations_as_expected"] = sum(r["detected"] == r["expect_detected"] for r in res)
        rec["mutations_total"] = len(res)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--inputs", default=str(ROOT / "data/align_pairs/inputs"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--mutations", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--keep", action="store_true", help="keep the ngspice decks and raw files")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dl = Path(a.deliverables)
    ids = a.ids or sorted(p.stem for p in dl.glob("*.drawio"))
    recs = []
    jl = out / "ngspice.jsonl"
    jl.write_text("", encoding="utf-8")
    for cid in ids:
        drawing = dl / f"{cid}.drawio"
        deck = Path(a.inputs) / f"{cid}.sp"
        work = out / "work" / cid
        try:
            r = check_pair(cid, drawing, deck, work, a.mutations, a.seed)
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            r = {"id": cid, "ok": False, "verdict": "ERROR", "error": f"{type(e).__name__}: {str(e)[:400]}"}
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)
        recs.append(r)
        with open(jl, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r, default=str) + "\n")
        mt = f" mutants {r.get('mutations_as_expected')}/{r.get('mutations_total')}" if a.mutations else ""
        print(f"{cid}: {r.get('verdict')} devices {r.get('n_matched')}/{r.get('n_devices')} "
              f"checks {r.get('n_terminal_checks')}{mt} {(r.get('issues') or r.get('value_issues') or [r.get('error', '')])[:1]}",
              flush=True)
    write_md(recs, out / "NGSPICE.md", a.mutations)


def write_md(recs, path: Path, n_mut: int):
    ok = sum(r.get("verdict") == "EQUIVALENT" for r in recs)
    lines = ["# ngspice equivalence of the delivered drawings (scripts/r6_ngspice_check.py)", "",
             f"{ok}/{len(recs)} drawings electrically equivalent to their original deck "
             f"(DC operating point at {1 + N_RANDOM} port vectors and AC at {len(FREQS)} frequencies per vector).", ""]
    hdr = "| pair | verdict | devices | terminal checks | worst DC V diff | worst AC diff | unresolved params |"
    sep = "|---|---|---|---|---|---|---|"
    if n_mut:
        hdr += " mutants as expected |"
        sep += "---|"
    lines += [hdr, sep]
    for r in recs:
        w = r.get("worst") or {}
        row = (f"| {r['id']} | {r.get('verdict')} | {r.get('n_matched', '-')}/{r.get('n_devices', '-')} | "
               f"{r.get('n_terminal_checks', '-')} | {w.get('dc_v', float('nan')):.1e} | {w.get('ac', float('nan')):.1e} | "
               f"{r.get('unresolved_original', '-')} |")
        if n_mut:
            row += f" {r.get('mutations_as_expected', '-')}/{r.get('mutations_total', '-')} |"
        lines.append(row)
    bad = [r for r in recs if r.get("verdict") != "EQUIVALENT"]
    if bad:
        lines += ["", "## Not equivalent", ""]
        for r in bad:
            lines.append(f"- {r['id']}: {r.get('verdict')}: {(r.get('issues') or r.get('value_issues') or [r.get('error', '')])[:3]}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
