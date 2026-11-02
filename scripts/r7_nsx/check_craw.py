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


def parse(text: str) -> dict:
    """{'devices': {name: {pins, model, params}}, 'ports': [...], 'dirs': {port: in|out|inout}} of a flat netlist
    (xschem simulation or LVS mode, or a C-raw deck). X-lines: pins = tokens before the model word (the last token
    before the first key=value); M-lines: 4 pins; R/C/L: 2 pins (+ model word); V/I: 2 pins."""
    lines = []
    for ln in text.splitlines():
        if ln.startswith("+") and lines:
            lines[-1] += " " + ln[1:]
        else:
            lines.append(ln)
    devs, ports, dirs = {}, [], {}
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        m = re.match(r"^\*\.(ipin|opin|iopin)\s+(\S+)", s)
        if m:
            dirs[m.group(2)] = {"ipin": "in", "opin": "out", "iopin": "inout"}[m.group(1)]
            continue
        m = re.match(r"^\*\.PININFO\s+(.*)$", s, re.I)
        if m:
            for tok in m.group(1).split():
                n, _, d = tok.rpartition(":")
                dirs.setdefault(n, {"I": "in", "O": "out", "B": "inout"}.get(d.upper(), d))
            continue
        if re.match(r"(?i)^\*{0,2}\.subckt\s", s):
            if not ports:
                ports = s.split()[2:]
            continue
        if s[0] in "*." or s.lower().startswith(".ends"):
            continue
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
        else:
            pins, model = pos[:2], " ".join(pos[2:]) or None
        devs[t[0]] = {"pins": pins, "model": model, "params": params}
    return {"devices": devs, "ports": ports, "dirs": dirs}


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


def designer_instance(S: dict, dn: str):
    for cand in (dn, "X" + dn, "x" + dn):
        if cand in S:
            return cand
    return None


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
        if cn[0].upper() != dev[cn][0].upper():
            issues.append(f"{cn}: letter class differs from designer {dev[cn]}")
        sp, cp = list(s["pins"]), list(rec["pins"])
        if cn[0].upper() in "RC" and len(sp) == 3:              # PDK 3-terminal passive: body moved to n2s_b=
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
    diff = {k: (v, ren_net.get(k)) for k, v in nm.fwd.items() if ren_net.get(k) != v}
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
        cn = craw.get(xn.lower()) or craw.get(xn[1:].lower())          # IHP lvs_format: M@name -> MM1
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
        f = ((ren.get("net") or {}).get(p, p)).lower()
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
