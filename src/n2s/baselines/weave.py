"""Baseline: Weave (arXiv 2607.03835, github.com/senolgulgonul/weave) — deterministic elkjs layered
layout to LTspice .asc with round-trip verification. We run its official CLI, then convert the .asc
into the shared IR (LTspice 16-unit grid scaled by 0.625 -> our 10-px grid) so every metric is
computed identically. LTspice semantics: the 3-terminal nmos/pmos symbol ties bulk to source."""
from __future__ import annotations

import json
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from ..netlist import Circuit
from ..schematic import Inst, Schematic, Wire
from ..symbols import C, F, L, Symbol

import os as _os

# the official CLI (github.com/senolgulgonul/weave, commit 31532c9; THIRD_PARTY.md): $N2S_WEAVE_DIR, else the round-8
# container's clone, else the round-2 server path
WEAVE_DIR = Path(_os.environ.get("N2S_WEAVE_DIR") or next(
    (p for p in ("/home/user/tools/weave/cli",) if Path(p).is_dir()),
    "/media/lenovo/data2/netlist2schematic/tools/weave/cli"))
SCALE = 0.625

# LTspice symbol -> (our kind, pin roles in SpiceOrder)
SYMMAP = {
    "nmos": ("nmos_lt3", ("d", "g", "s")), "pmos": ("pmos_lt3", ("d", "g", "s")),
    "nmos4": ("nmos4", ("d", "g", "s", "b")), "pmos4": ("pmos4", ("d", "g", "s", "b")),
    "npn": ("npn", ("c", "b", "e")), "pnp": ("pnp", ("c", "b", "e")),
    "res": ("res_v", ("p", "n")), "cap": ("cap_v", ("p", "n")), "ind": ("ind_v", ("p", "n")),
    "diode": ("diode_v", ("a", "k")), "voltage": ("vsrc", ("p", "n")), "current": ("isrc", ("p", "n")),
    "e": ("vcvs", ("p", "n", "cp", "cn")), "g": ("vccs", ("p", "n", "cp", "cn")),
    "f": ("cccs", ("p", "n")), "h": ("ccvs", ("p", "n")),
    # aliases used in human-drawn LTspice schematics (Circuits-LTSpice); same terminal semantics
    "schottky": ("diode_v", ("a", "k")), "zener": ("diode_v", ("a", "k")), "LED": ("diode_v", ("a", "k")),
    "ind2": ("ind_v", ("p", "n")), "polcap": ("cap_v", ("p", "n")),
}
ART_ALIAS = {"schottky": "diode", "zener": "diode", "LED": "diode", "ind2": "ind", "polcap": "cap"}


@lru_cache(maxsize=1)
def _symbols():
    return json.loads((WEAVE_DIR / "symbols.json").read_text())


def _rot(p, code):
    x, y = p
    if code[0] == "M":
        x = -x
    k = int(code[1:])
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[k]


# approximate LTspice artwork in LTspice units (unrotated), for re-rendering only
def _art(sym):
    if sym in ("nmos", "pmos", "nmos4", "pmos4"):
        prims = [L((48, 0), (48, 16), (24, 16)), L((24, 80), (48, 80), (48, 96)), L((24, 8), (24, 88)),
                 L((16, 32), (16, 80)), L((0, 80), (16, 80))]
        prims.append(F((40, 80), (30, 75), (30, 85)) if sym.startswith("n") else F((26, 80), (36, 75), (36, 85)))
        if sym.endswith("4"):
            prims.append(L((24, 48), (48, 48)))
        return prims
    if sym in ("npn", "pnp"):
        return [L((0, 48), (16, 48)), L((16, 16), (16, 80)), L((16, 36), (64, 16), (64, 0)), L((16, 60), (64, 80), (64, 96))]
    if sym in ("res", "ind"):
        return [L((16, 16), (16, 32), (26, 36), (6, 44), (26, 52), (6, 60), (26, 68), (6, 76), (16, 80), (16, 96))]
    if sym in ("cap",):
        return [L((16, 0), (16, 28)), L((0, 28), (32, 28)), L((0, 36), (32, 36)), L((16, 36), (16, 64))]
    if sym == "diode":
        return [L((16, 0), (16, 24)), F((0, 24), (32, 24), (16, 40)), L((0, 40), (32, 40)), L((16, 40), (16, 64))]
    if sym in ("voltage", "current", "e", "g", "f", "h"):
        p = _symbols()[sym]["pins"]
        (x1, y1), (x2, y2) = p[0], p[1]
        my = (y1 + y2) / 2
        return [L((x1, y1), (x1, my - 24)), C(x1, my, 24), L((x2, my + 24), (x2, y2))]
    return []


def _transform_prims(prims, code, ox, oy):
    out = []
    for kind, data in prims:
        if kind in ("line", "fill"):
            out.append((kind, tuple(((_rot(p, code)[0] - ox) * SCALE, (_rot(p, code)[1] - oy) * SCALE) for p in data)))
        elif kind == "circle":
            cx, cy, r, f = data
            x, y = _rot((cx, cy), code)
            out.append((kind, ((x - ox) * SCALE, (y - oy) * SCALE, r * SCALE, f)))
    return out


def asc_to_schematic(asc: str, name="weave") -> Schematic:
    S = _symbols()
    sch = Schematic(name=name)
    cur = None
    k = 0
    for ln in asc.splitlines():
        t = ln.split()
        if not t:
            continue
        if t[0] == "WIRE":
            x1, y1, x2, y2 = map(float, t[1:5])
            sch.wires.append(Wire(net="", pts=[(x1 * SCALE, y1 * SCALE), (x2 * SCALE, y2 * SCALE)]))
        elif t[0] == "FLAG":
            x, y, nm = float(t[1]) * SCALE, float(t[2]) * SCALE, t[3]
            k += 1
            if nm == "0":
                sym = Symbol("gnd", 20, 20, {"t": (10, 0)}, [L((10, 0), (10, 8)), L((0, 8), (20, 8)), L((4, 13), (16, 13)), L((8, 18), (12, 18))])
                sch.add(Inst(id=f"f{k}", sym=sym, x=x - 10, y=y, role="gnd", net="0"))
            else:
                sym = Symbol("netlabel", max(20, 7 * len(nm)), 10, {"t": (0, 10)}, [])
                sch.add(Inst(id=f"f{k}", sym=sym, x=x, y=y - 10, role="netlabel", net=nm, label=nm))
        elif t[0] == "SYMBOL":
            sname, x, y, code = t[1], float(t[2]), float(t[3]), t[4]
            cur = {"sym": sname, "x": x, "y": y, "rot": code, "name": f"U{k}"}
            k += 1
            if sname not in S or sname not in SYMMAP:
                sch.meta.setdefault("unsupported", []).append(sname)
                cur = None
                continue
            ours, roles = SYMMAP[sname]
            pins_abs = [_rot(p, code) for p in S[sname]["pins"]]
            bx = S[sname]["bbox"]
            c1, c2 = _rot((bx[0], bx[1]), code), _rot((bx[2], bx[3]), code)
            pts = pins_abs + [c1, c2]
            ox, oy = min(p[0] for p in pts), min(p[1] for p in pts)
            w = (max(p[0] for p in pts) - ox) * SCALE
            h = (max(p[1] for p in pts) - oy) * SCALE
            pins = {r: ((p[0] - ox) * SCALE, (p[1] - oy) * SCALE) for r, p in zip(roles, pins_abs)}
            symb = Symbol(ours, max(w, 1), max(h, 1), pins, _transform_prims(_art(ART_ALIAS.get(sname, sname)), code, ox, oy))
            cur["inst"] = Inst(id=f"s{k}", sym=symb, x=x * SCALE + ox * SCALE, y=y * SCALE + oy * SCALE,
                               flipH=code.startswith("M"), role="device")
            sch.add(cur["inst"])
        elif t[0] == "SYMATTR" and cur is not None and t[1] == "InstName":
            nm = " ".join(t[2:])
            cur["inst"].label = nm
            cur["inst"].dev = nm
    return sch


HELPER_PREFIX = "VSUPPLY_"


def to_ltspice_netlist(c: Circuit, adapt: bool = True) -> str:
    """adapt=True prepares the netlist the way an LTspice user would (and the way Weave expects):
    ground nets renamed to 0 and one DC source per supply net, so Weave can recognise rails.
    The helper sources are removed again before evaluation (see run())."""
    from ..netlist import is_ground, is_supply
    ren = {}
    if adapt:
        for n in c.nets():
            if is_ground(n):
                ren[n] = "0"
    lines = [f"* {c.name}"]
    if adapt:
        for k, n in enumerate(sorted(x for x in c.nets() if is_supply(x))):
            lines.append(f"{HELPER_PREFIX}{k} {n} 0 1.8")
    for d in c.devices:
        n = " ".join(ren.get(x, x) for x in d.pins.values())
        if d.kind in ("nmos", "pmos"):
            lines.append(f"{_pref(d.name, 'M')} {n} {d.kind.upper()}")
        elif d.kind in ("npn", "pnp"):
            lines.append(f"{_pref(d.name, 'Q')} {n} {d.kind.upper()}")
        elif d.kind == "res":
            lines.append(f"{_pref(d.name, 'R')} {n} 1k")
        elif d.kind == "cap":
            lines.append(f"{_pref(d.name, 'C')} {n} 1p")
        elif d.kind == "ind":
            lines.append(f"{_pref(d.name, 'L')} {n} 1n")
        elif d.kind == "diode":
            lines.append(f"{_pref(d.name, 'D')} {n} D")
        elif d.kind == "vsrc":
            lines.append(f"{_pref(d.name, 'V')} {n} 1")
        elif d.kind == "isrc":
            lines.append(f"{_pref(d.name, 'I')} {n} 1u")
        elif d.kind in ("cccs", "ccvs"):
            ctrl = d.params.get("ctrl") or "V1"
            lines.append(f"{_pref(d.name, 'F' if d.kind == 'cccs' else 'H')} {n} {ctrl} {d.params.get('value', '1')}")
        elif d.kind in ("vcvs", "vccs"):
            lines.append(f"{_pref(d.name, 'E' if d.kind == 'vcvs' else 'G')} {n} {d.params.get('value', '1')}")
        else:
            raise ValueError(f"unsupported for Weave: {d.kind}")
    lines.append(".end")
    return "\n".join(lines)


def _pref(name, letter):
    return name if name[:1].upper() == letter else f"{letter}{name}"


def run(c: Circuit, timeout=300):
    """Returns (schematic, info). Device names may get a SPICE prefix letter; we map them back."""
    with tempfile.TemporaryDirectory() as td:
        net = Path(td) / f"{c.name}.net"
        asc = Path(td) / f"{c.name}.asc"
        net.write_text(to_ltspice_netlist(c))
        t0 = __import__("time").time()
        p = subprocess.run(["node", "weave.js", "convert", str(net), str(asc)], cwd=WEAVE_DIR,
                           capture_output=True, text=True, timeout=timeout)
        msg = (p.stdout or "") + (p.stderr or "")
        info = {"stdout": msg[-300:], "match": "MATCH" in msg and "NO MATCH" not in msg.upper(),
                "t_gen": __import__("time").time() - t0}     # Weave's own time (before our post-processing)
        if not asc.exists():
            return Schematic(name=c.name), info
        text = asc.read_text()
    sch, pinfo = postprocess(c, text)
    info.update(pinfo)
    info["asc"] = text
    return sch, info


def postprocess(c: Circuit, text: str, fair: bool = True):
    """Weave's .asc -> our schematic: map device names back, drop the helper supply sources we added for Weave,
    and (fair=True) render it the way LTspice would show it (junction dots), without helper residue and with
    port names (baselines/annotate.py)."""
    sch = asc_to_schematic(text, c.name)
    for iid in [i.id for i in sch.insts.values() if i.role == "device" and (i.dev or "").startswith(HELPER_PREFIX)]:
        sch.insts[iid].role = "helper"
    names = {d.name for d in c.devices}
    for inst in sch.insts.values():
        if inst.role == "device" and inst.dev and inst.dev not in names and inst.dev[1:] in names:
            inst.dev = inst.label = inst.dev[1:]
    info = {}
    if fair:
        from .annotate import fair_render
        info = fair_render(sch, c)
        for iid in [i.id for i in sch.insts.values() if i.role == "helper"]:
            sch.insts.pop(iid)
    return sch, info
