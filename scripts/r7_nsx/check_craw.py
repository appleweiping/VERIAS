"""Round 7 (NSX generality test): independent check of the chain designer netlist -> C-raw input -> drawing.

Why: the C-raw input is produced by the framework's own code (n2s.pdk.to_primitive_spice, the strict front end,
make_condition, device_tokens), and every later check compares against that input: r6_ngspice_check.py side A is the
C-raw deck, Netgen / name_bound compare with it, and make_inputs.py's round trip only re-reads the deck it wrote. A
conversion error (a pin order, a polarity card, a lost parameter or body pin) would be invisible to all of them. This
script compares, with its own small SPICE reader (no n2s code on either side):

  1. C-raw deck <-> the designer's xschem simulation netlist (the stage-2 hash-locked text), through
     <inputs>/<id>.rename.json: every device maps to exactly one designer instance of the same letter class, pins
     bind through ONE injective net map that this script derives itself (and must equal rename.json's `net`), the
     model word and every parameter agree (whitespace-insensitive text, else by value), a PDK 3-terminal passive's
     body net equals its `n2s_b=` text, ports keep their order and directions. The SPICE ground alias is applied on
     the designer side (gnd / GND -> 0, case-insensitive, as ngspice reads them) and reported.
  2. with --drawings DEL: the delivered drawing <-> the designer's netlist, i.e. "the drawing's names map back":
     xschem's own netlists of the drawing (LVS mode for connectivity, simulation mode for parameters and port
     directions; the same route as scripts/r4_native_lvs.py) are mapped through rename.json (C-raw name -> designer
     instance; IHP's lvs_format spells M1 as MM1) and must bind to the designer's netlist with one injective net map
     (MOS drain / source interchangeable), equal models, equal w / l / nf / ng / m / mult, every designer port present
     (under its framework name) with its direction.

usage: python scripts/r7_nsx/check_craw.py --ids c_x,c_y [--nsx /tmp/claude-0/r7/nsx] [--drawings DEL] [--code DIR]
Writes <nsx>/CRAW_CHECK.json; prints one line per cell (and per issue).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r7common as R  # noqa: E402

_SUF = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
SIZE_KEYS = ("w", "l", "nf", "ng", "m", "mult")


def num(v):
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmunpf])?[a-z]*", str(v).strip().lower())
    return float(m.group(1)) * _SUF.get(m.group(2) or "", 1.0) if m else None


def same_value(a, b) -> bool:
    ta, tb = re.sub(r"[\s'\"{}]", "", str(a)).lower(), re.sub(r"[\s'\"{}]", "", str(b)).lower()
    if ta == tb:
        return True
    x, y = num(ta), num(tb)
    return x is not None and y is not None and abs(x - y) <= 1e-12 * max(abs(x), abs(y), 1e-30)


def _device(s: str):
    t = re.findall(r"(?:[^\s']+|'[^']*')+", s)
    k = next((j for j, x in enumerate(t) if "=" in x), len(t))
    pos, kv = t[1:k], t[k:]
    params = {}
    for x in kv:
        a, _, b = x.partition("=")
        params[a.lower()] = b
    c0 = t[0][0].upper()
    if c0 == "X":
        pins, model = pos[:-1], pos[-1] if pos else None
    elif c0 == "M":
        pins, model = pos[:4], pos[4] if len(pos) > 4 else None
    elif c0 in "RCL":
        pins, model = pos[:2], pos[2] if len(pos) > 2 else None
    elif c0 == "Q":                         # BJT: c b e [s] [t] model (the converter writes the area as a=...)
        k = max((j for j, x in enumerate(pos) if num(x) is None), default=len(pos) - 1)
        pins, model = pos[:k], pos[k] if pos else None
    else:
        pins, model = pos[:2], " ".join(pos[2:]) or None
    return t[0], {"pins": pins, "model": model, "params": params}


def parse_cells(text: str) -> dict:
    """Top cell and sub-cell definitions of a netlist. The first .subckt line (xschem's commented '**.subckt' of the
    top, or a real one) opens the top cell; every later real '.subckt' line opens a definition until its '.ends'.
    Port directions (*.ipin / *.opin / *.iopin / *.PININFO) are taken from the top cell only."""
    lines = []
    for ln in text.splitlines():
        if ln.startswith("+") and lines:
            lines[-1] += " " + ln[1:]
        else:
            lines.append(ln)
    top = {"devices": {}, "ports": [], "dirs": {}}
    pin_names = []
    cells, glob, cur, seen_top = {}, set(), None, False
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        m = re.match(r"(?i)^\.global\s+(.*)$", s)
        if m:
            glob |= set(m.group(1).split())
            continue
        m = re.match(r"^\*\.(ipin|opin|iopin)\s+(\S+)", s)
        if m:
            if cur is None:
                for n in m.group(2).split(","):                 # a bus pin: ctl[15],ctl[14],...
                    top["dirs"][n] = {"ipin": "in", "opin": "out", "iopin": "inout"}[m.group(1)]
                    pin_names.append(n)
            continue
        m = re.match(r"^\*\.PININFO\s+(.*)$", s, re.I)
        if m:
            if cur is None:
                for tok in m.group(1).split():
                    n, _, d = tok.rpartition(":")
                    top["dirs"].setdefault(n, {"I": "in", "O": "out", "B": "inout"}.get(d.upper(), d))
            continue
        m = re.match(r"(?i)^(\*{0,2})\.subckt\s+(\S+)\s*(.*)$", s)
        if m:
            toks = m.group(3).split()
            if not seen_top:          # the declared order: this line's names (a bus list split), then the pins
                seen_top, cur = True, None  # declared only by pin comments (the loader's rule, n2s.datasets)
                top["ports"] = [n for x in toks if "=" not in x for n in x.split(",") if n]
            elif not m.group(1):
                cur = m.group(2).lower()
                cells[cur] = {"pins": [x for x in toks if "=" not in x], "devices": {},
                              "params": {a.lower(): b for a, _, b in (x.partition("=") for x in toks if "=" in x)}}
            continue
        if re.match(r"(?i)^\*{0,2}\.ends\b", s):
            cur = None
            continue
        if s[0] in "*.":
            continue
        name, rec = _device(s)
        (top if cur is None else cells[cur])["devices"][name] = rec
    # ports: the .subckt line's names, then pins declared only by pin comments (xschem may leave them off that line)
    top["ports"] = top["ports"] + [n for n in dict.fromkeys(pin_names) if n not in top["ports"]]
    return {"top": top, "cells": cells, "globals": glob}


def evaluate(text, env: dict):
    """Round 7 (generality): the numeric value of a parameter expression (numbers with SI suffixes, names bound in
    `env`, + - * / ** and parentheses only; quotes and braces stripped), else None. Independent of n2s."""
    import ast
    t = re.sub(r"[\s'\"{}]", "", str(text))
    if not t:
        return None
    t = re.sub(r"(?<![\w.])(\d+\.?\d*|\.\d+)(?:e([-+]?\d+))?(meg|[tgkmunpf])[a-z]*",
               lambda m: repr(float(m.group(1) + (f"e{m.group(2)}" if m.group(2) else "")) * _SUF[m.group(3).lower()]),
               t, flags=re.I)
    try:
        tree = ast.parse(t, mode="eval")
    except SyntaxError:
        return None

    def ev(n, depth=0):
        if isinstance(n, ast.Expression):
            return ev(n.body, depth)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name):
            v = env.get(n.id.lower())
            if v is None or depth > 16:
                raise ValueError(n.id)
            x = v if isinstance(v, float) else evaluate(v, {k: e for k, e in env.items() if k != n.id.lower()})
            if x is None:
                raise ValueError(n.id)
            return x
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            x = ev(n.operand, depth)
            return -x if isinstance(n.op, ast.USub) else x
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            a, b = ev(n.left, depth), ev(n.right, depth)
            return {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b,
                    ast.Div: a / b if b else float("nan"), ast.Pow: a ** b}[type(n.op)]
        raise ValueError(type(n).__name__)
    try:
        return ev(tree)
    except (ValueError, OverflowError, ZeroDivisionError):
        return None


def flatten(P: dict) -> dict:
    """The top cell with every X-instance of a sub-cell defined in the same netlist expanded (round 7, hierarchical
    cells): device '<inst>/<name>' (e.g. x1/XM5), formal pins replaced by the instance's nets, other nets of the
    sub-cell named '<inst>/<net>' (global nets and node 0 kept). A device parameter that is exactly a sub-cell
    parameter's name takes the instance's value (or the default); other expressions are kept as written."""
    out = {}

    def expand(devs, prefix, netmap, env, depth):
        for name, rec in devs.items():
            cell = P["cells"].get((rec["model"] or "").lower()) if name[:1].upper() == "X" else None
            if cell is not None and depth < 32:
                fm = dict(zip(cell["pins"], [netmap(n) for n in rec["pins"]]))
                inst = prefix + name
                penv = {**cell["params"], **{k: env.get(v.lower(), v) for k, v in rec["params"].items()}}

                def sub(n, fm=fm, inst=inst):
                    if n in fm:
                        return fm[n]
                    return n if n in P["globals"] or n == "0" else f"{inst}/{n}"
                expand(cell["devices"], inst + "/", sub, {k.lower(): v for k, v in penv.items()}, depth + 1)
            else:
                params = {}
                for k, v in rec["params"].items():
                    v = env.get(str(v).lower(), v)
                    if env and num(v) is None:         # round 7: an expression of the sub-cell's parameters
                        x = evaluate(v, env)
                        if x is not None:
                            v = repr(x)
                    params[k] = v
                out[prefix + name] = dict(rec, pins=[netmap(n) for n in rec["pins"]], params=params)
    expand(P["top"]["devices"], "", lambda n: n, {}, 0)
    return out


def parse(text: str) -> dict:
    """{'devices': {name: {pins, model, params}}, 'ports': [...], 'dirs': {port: in|out|inout}} of a netlist (xschem
    simulation or LVS mode, or a C-raw deck), hierarchy flattened (`flatten`). X-lines: pins = tokens before the model
    word (the last token before the first key=value); M-lines: 4 pins; R/C/L: 2 pins (+ model word); V/I: 2 pins.
    A C-raw deck's '*n2s:map inst|net <emitted> <ir>' pragmas are applied: devices, pins and ports by IR name."""
    from urllib.parse import unquote
    P = parse_cells(text)
    devs = flatten(P)
    inst, net = {}, {}
    for ln in text.splitlines():
        m = re.match(r"^\*n2s:map\s+(inst|net)\s+(\S+)\s+(\S+)\s*$", ln.strip(), re.I)
        if m:
            (inst if m.group(1).lower() == "inst" else net)[m.group(2)] = unquote(m.group(3))
    if inst or net:
        rn = lambda n: net.get(n, n)   # noqa: E731
        devs = {inst.get(k, k): dict(v, pins=[rn(n) for n in v["pins"]]) for k, v in devs.items()}
        P["top"]["ports"] = [rn(p) for p in P["top"]["ports"]]
        P["top"]["dirs"] = {rn(p): d for p, d in P["top"]["dirs"].items()}
    # round 7 (generality): a net the designer declared as several pins (nCLK nCLK nCLK) is one port
    return {"devices": devs, "ports": list(dict.fromkeys(P["top"]["ports"])), "dirs": P["top"]["dirs"]}


def spice_net(n: str) -> str:
    """A net as ngspice reads it: case-insensitive, gnd is node 0."""
    n = n.lower()
    return "0" if n == "gnd" else n


class NetMap:
    """One injective map designer net -> other net (after the SPICE alias on the designer side)."""

    def __init__(self):
        self.fwd, self.bwd, self.issues, self.aliased = {}, {}, [], set()

    def ok(self, a, b) -> bool:
        a, b = spice_net(a), b.lower()
        return self.fwd.get(a, b) == b and self.bwd.get(b, a) == a

    def bind(self, a, b, why) -> None:
        if spice_net(a) != a.lower():
            self.aliased.add(a)
        a, b = spice_net(a), b.lower()
        if self.fwd.setdefault(a, b) != b or self.bwd.setdefault(b, a) != a:
            self.issues.append(f"{why}: designer net {a} -> {self.fwd[a]} vs {b} (<- {self.bwd.get(b)})")


def xs_net(n: str) -> str:
    """Round 7 (generality): a net as xschem's netlist of the drawing spells it. The writer replaces the characters
    xschem reads as bus notation or attribute syntax (whitespace = ( ) , ; { } ' \" [ ] < > : \\ $) by '_'
    (ctl[15] -> ctl_15_); re-implemented here from that documented rule, independent of n2s."""
    return re.sub(r"[\s=(),;{}'\"\[\]<>:\\$]", "_", str(n)) or "_"


def _letter(name: str) -> str:
    """Element letter of a (possibly flattened, 'x1/M5') device name."""
    return name.rpartition("/")[2][:1].upper()


def designer_instance(S: dict, dn: str):
    """The designer netlist's instance for a designer drawing name; a flattened name 'x1/M5' is looked up as the
    sub-cell instance path + the leaf (xschem netlists a PDK device M5 as XM5)."""
    path, _, leaf = dn.rpartition("/")
    for cand in (leaf, "X" + leaf, "x" + leaf):
        key = f"{path}/{cand}" if path else cand
        if key in S:
            return key
    return None


def craw_name(craw: dict, xn: str):
    """C-raw (IR) name of a drawing netlist instance: as written, without IHP's lvs_format letter (MM1 = M1), and a
    flattened name in xschem's spelling 'M.x1.M5_' read back as 'x1/M5_' (n2s.eda.names: letter + '.' + path)."""
    cands = [xn, xn[1:]]
    for s in (xn, xn[1:]):
        if len(s) > 2 and s[1] == ".":
            cands.append(s[2:].replace(".", "/"))
    return next((craw[c.lower()] for c in cands if c.lower() in craw), None)


def check_input(ren: dict, deck_text: str, sim_text: str) -> dict:
    D, S = parse(deck_text), parse(sim_text)
    issues, nm, seen = [], NetMap(), set()
    dev = ren["dev"]
    if sorted(dev) != sorted(D["devices"]):
        issues.append(f"rename map devices != deck devices: {sorted(set(dev) ^ set(D['devices']))}")
    if len(set(dev.values())) != len(dev):
        issues.append("rename map is not injective")
    for cn, rec in D["devices"].items():
        sn = designer_instance(S["devices"], dev.get(cn, ""))
        if sn is None:
            issues.append(f"{cn}: designer instance {dev.get(cn)} not in the designer netlist")
            continue
        seen.add(sn)
        s = S["devices"][sn]
        if _letter(cn) != _letter(dev[cn]) and _letter(dev[cn]) != "X":   # a designer may name a PDK device XX1
            issues.append(f"{cn}: letter class differs from designer {dev[cn]}")   # (its model is compared below)
        sp, cp = list(s["pins"]), list(rec["pins"])
        if _letter(cn) in "RC" and len(sp) == 3:                # PDK 3-terminal passive: body moved to n2s_b=
            if not same_value(spice_net(sp[2]), spice_net(rec["params"].get("n2s_b", "?"))):
                issues.append(f"{cn}: body {sp[2]} vs n2s_b={rec['params'].get('n2s_b')}")
            sp = sp[:2]
        if len(sp) != len(cp):
            issues.append(f"{cn}: {len(cp)} pins vs designer {len(sp)}")
        for k, (a, b) in enumerate(zip(sp, cp)):
            nm.bind(a, b, f"{cn}.pin{k + 1}")
        if (rec["model"] or "").lower() != (s["model"] or "").lower():
            issues.append(f"{cn}: model {rec['model']} vs designer {s['model']}")
        cpar = {k: v for k, v in rec["params"].items() if k != "n2s_b"}
        for k in sorted(set(cpar) | set(s["params"])):
            if k not in cpar or k not in s["params"]:
                issues.append(f"{cn}.{k} only on the {'designer' if k in s['params'] else 'C-raw'} side")
            elif not same_value(cpar[k], s["params"][k]):
                issues.append(f"{cn}.{k} {cpar[k]} vs designer {s['params'][k]}")
    missing = sorted(set(S["devices"]) - seen)
    if missing:
        issues.append(f"designer instances without a C-raw device: {missing}")
    issues += nm.issues
    ren_net = {spice_net(k): v.lower() for k, v in (ren.get("net") or {}).items()}
    # round 7 (hierarchical cells): a sub-cell's internal net ('x1/net3', named here) need not be in rename.json,
    # which maps the nets the designer's top cell shows; every top-cell net must be there and agree
    diff = {k: (v, ren_net.get(k)) for k, v in nm.fwd.items() if (k in ren_net or "/" not in k) and ren_net.get(k) != v}
    if diff:
        issues.append(f"derived net map differs from rename.json: {sorted(diff.items())[:5]}")
    if D["ports"] != S["ports"]:
        issues.append(f"ports {D['ports']} vs designer {S['ports']}")
    for p in S["ports"]:
        if D["dirs"].get(p) != S["dirs"].get(p):
            issues.append(f"port {p}: direction {D['dirs'].get(p)} vs designer {S['dirs'].get(p)}")
    kept = [ln for ln in deck_text.splitlines() if ln.startswith("*")
            and not re.match(r"^\* top$|^\*n2s:|^\*\.(?:i|o|io)pin ", ln)]
    if kept:
        issues.append(f"comment lines in the C-raw deck: {kept[:2]}")
    return {"ok": not issues, "issues": issues, "n_devices": len(D["devices"]),
            "spice_ground_alias": sorted(nm.aliased), "renamed_devices": sum(a != b for a, b in dev.items())}


def check_drawing(ren: dict, sim_text: str, draw_lvs: str, draw_sim: str) -> dict:
    S, L, Q = parse(sim_text), parse(draw_lvs), parse(draw_sim)
    craw = {c.lower(): c for c in ren["dev"]}
    issues, nm, seen, deferred = [], NetMap(), set(), []
    for xn, rec in L["devices"].items():
        cn = craw_name(craw, xn)                                        # IHP lvs_format: M@name -> MM1
        if cn is None:
            issues.append(f"drawing instance {xn} has no C-raw name")
            continue
        sn = designer_instance(S["devices"], ren["dev"][cn])
        if sn is None:
            issues.append(f"{xn} -> {cn} -> {ren['dev'][cn]}: not in the designer netlist")
            continue
        seen.add(sn)
        s, sp, dp = S["devices"][sn], S["devices"][sn]["pins"], rec["pins"]
        qrec = next((v for k, v in Q["devices"].items() if k.lower() in (xn.lower(), cn.lower())), rec)
        if xn[0].upper() == "M":
            nm.bind(sp[1], dp[1], f"{xn}.g")
            nm.bind(sp[3], dp[3], f"{xn}.b")
            deferred.append((xn, sp[0], sp[2], dp[0], dp[2]))
            keys = SIZE_KEYS
        elif _letter(xn) == "Q":                  # round 7: a BJT binds c b e [s] by position (no body parameter)
            for k in range(min(len(sp), len(dp))):
                nm.bind(sp[k], dp[k], f"{xn}.p{k + 1}")
            if len(sp) != len(dp):
                issues.append(f"{xn}: {len(dp)} pins vs designer {len(sp)}")
            keys = tuple(s["params"])
        else:
            for k in range(2):
                nm.bind(sp[k], dp[k], f"{xn}.p{k + 1}")
            if len(sp) == 3 and not same_value(spice_net(sp[2]), spice_net(qrec["params"].get("n2s_b", "?"))):
                issues.append(f"{xn}: designer body {sp[2]} vs drawing n2s_b={qrec['params'].get('n2s_b')}")
            keys = tuple(s["params"])
        if (s["model"] or "").lower() != (rec["model"] or "").lower():
            issues.append(f"{xn}: model {rec['model']} vs designer {s['model']}")
        for k in keys:
            if k in s["params"] and not same_value(s["params"][k], qrec["params"].get(k, "<missing>")):
                issues.append(f"{xn}.{k}: drawing {qrec['params'].get(k, '<missing>')} vs designer {s['params'][k]}")
    for _ in range(4):                          # MOS drain / source are interchangeable
        rest = []
        for xn, sd, ss, dd, ds in deferred:
            st, sw = nm.ok(sd, dd) and nm.ok(ss, ds), nm.ok(sd, ds) and nm.ok(ss, dd)
            if st and not sw:
                nm.bind(sd, dd, xn + ".d"), nm.bind(ss, ds, xn + ".s")
            elif sw and not st:
                nm.bind(sd, ds, xn + ".d"), nm.bind(ss, dd, xn + ".s")
            elif st and sw:
                rest.append((xn, sd, ss, dd, ds))
            else:
                issues.append(f"{xn}: drain / source cannot be bound")
        deferred = rest
    for xn, sd, ss, dd, ds in deferred:
        nm.bind(sd, dd, xn + ".d"), nm.bind(ss, ds, xn + ".s")
    issues += nm.issues
    missing = sorted(set(S["devices"]) - seen)
    if missing:
        issues.append(f"designer instances missing from the drawing: {missing}")
    # round 7 (generality follow-up): drawing port names are compared as drawn. The SPICE ground alias (gnd = node 0)
    # applies only to a port the designer declared gnd: its rename-map entry may be node 0, the drawing keeps the
    # declared name. A designer port drawn as node 0 has lost its name (the defect P2 fixed) and is flagged; folding
    # every drawing port through the alias (the first fix) let such a port '0' pass as 'gnd'
    dports = {p.lower(): p.lower() for p in L["ports"]}
    qdirs = {k.lower(): v for k, v in Q["dirs"].items()}
    port_issues = []
    for p in S["ports"]:
        f = xs_net((ren.get("net") or {}).get(p, p)).lower()     # as the drawing's xschem netlist spells it
        g = f if f in dports else None
        if spice_net(p) == "0" and (g is None or g == "0"):          # declared gnd: the kept port, as declared
            g = next((q for q in (p.lower(), "gnd") if q in dports), g)
        if g is None:
            port_issues.append(f"designer port {p} is not a port of the drawing (framework net {f})")
            continue
        if g == "0" and p != "0":
            port_issues.append(f"designer port {p} is drawn as node 0: the port lost its name")
            continue
        if nm.fwd.get(spice_net(p), g) != g:
            port_issues.append(f"designer port {p} binds to {nm.fwd.get(spice_net(p))}, drawing port is {g}")
        dq = qdirs.get(g)
        if dq and S["dirs"].get(p) and dq != S["dirs"][p]:
            port_issues.append(f"port {p}: designer direction {S['dirs'][p]} vs drawing {dq} (as {g})")
    return {"ok": not issues and not port_issues, "connectivity_ok": not issues, "issues": issues,
            "port_issues": port_issues, "n_instances": len(L["devices"]), "nets_bound": len(nm.fwd)}


def drawing_netlists(drawing: Path, deck: Path) -> tuple:
    """(LVS, simulation) netlists of a drawing by xschem's own netlister, as scripts/r4_native_lvs.py makes them."""
    from n2s.drawio import read_drawio
    from n2s.eda.xschem import run_xschem, write_bundle
    from n2s.extract import extract
    from run_align_deepseek import load_item
    item = load_item(deck)
    sch = read_drawio(drawing.read_text(encoding="utf-8"), drawing.stem)
    ext, _ = extract(sch)
    ext.interface = item["circuit"].interface
    with tempfile.TemporaryDirectory(prefix="r7craw_") as td:
        b = write_bundle(sch, ext, Path(td) / "bundle")
        return run_xschem(b, lvs=True), run_xschem(b, lvs=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--drawings", default="", help="deliverables directory (<id>.drawio) for check 2")
    ap.add_argument("--code", default=str(R.ROOT), help="framework checkout used to netlist the drawings (check 2)")
    a = ap.parse_args()
    ids = R.parse_ids(a.ids)
    R.require_p0(ids)
    nsx = Path(a.nsx)
    if a.drawings:
        code = Path(a.code)
        for p in (code / "scripts", code, code / "src"):
            sys.path.insert(0, str(p))
    out = {}
    for cid in ids:
        rp = nsx / "inputs" / f"{cid}.rename.json"
        if not rp.exists():
            out[cid] = {"id": cid, "status": "no input"}
            print(f"{cid}: no generation input")
            continue
        ren = R.load_json(rp)
        sim = Path(ren["sim_netlist"]).read_text(encoding="utf-8", errors="replace")
        deck = nsx / "inputs" / f"{cid}.sp"
        rec = {"id": cid, "input": check_input(ren, deck.read_text(encoding="utf-8"), sim),
               "diagnostic_input": bool(ren.get("diagnostic_workaround"))}
        if a.drawings:
            dw = Path(a.drawings) / f"{cid}.drawio"
            if dw.exists():
                lvs, simd = drawing_netlists(dw, deck)
                rec["drawing"] = check_drawing(ren, sim, lvs, simd)
        out[cid] = rec
        i, d = rec["input"], rec.get("drawing")
        print(f"{cid}: C-raw vs designer {'OK' if i['ok'] else 'ISSUES'} ({i['n_devices']} devices, "
              f"{i['renamed_devices']} renamed, SPICE ground alias on {i['spice_ground_alias'] or 'none'})"
              + ("" if d is None else f"; drawing maps back: connectivity {'OK' if d['connectivity_ok'] else 'NO'}"
                 f", ports {'OK' if not d['port_issues'] else 'NO'}"), flush=True)
        for x in i["issues"] + ([] if d is None else d["issues"] + d["port_issues"]):
            print("    " + x)
    (nsx / "CRAW_CHECK.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
