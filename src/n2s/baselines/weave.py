"""Baseline: Weave (arXiv 2607.03835, github.com/senolgulgonul/weave) — deterministic elkjs layered
layout to LTspice .asc with round-trip verification. We run its official CLI, then convert the .asc
into the shared IR (LTspice 16-unit grid scaled by 0.625 -> our 10-px grid) so every metric is
computed identically. LTspice semantics: the 3-terminal nmos/pmos symbol ties bulk to source.

Round 3 (WP-F; plan §2.5 #12, I1 §6.1, I2 §4.9, I5 §5.5, I7 §6.2). Weave's input netlist:
  mode 'polarity_safe' (default; the readability baseline): every value, source spec, controlling source and net name
      is the true one; MOS/BJT model names are NMOS / PMOS / NPN / PNP so that Weave's name-based polarity guess
      (core.js: /pmos|irf9.../ -> pmos, default nmos) draws the right symbol; the true model and instance parameters
      are kept on the line (Weave drops `k=v` tails) and in a comment. Rail nets other than node 0 get a DC helper
      source to 0 (removed again from the drawing) so Weave draws them as named rail flags, the way an LTspice user
      would; NO ground merging (agnd and vss stay two nets).
  mode 'true' (generator-level fidelity, E0): the netlist exactly, real model names, no helper sources.
  mode 'r2_adapted': the round-2 adapter verbatim (grounds renamed to 0, fixed placeholder values, NMOS/PMOS, a
      fabricated 'V1' controlling source), only to reproduce round-2 rows.
A controlled source without its controlling element raises ValueError (never fabricated) in the round-3 modes.
Read-back: SYMATTR InstName / Value / Value2 and WINDOW visibility of every symbol go into Inst.attrs (n2s_name,
n2s_p_value, n2s_model, n2s_ref_ctrl, n2s_vis_value); `run` reports per-key attribute survival; `verify_asc` runs
Weave's own compare() (verify.js) on a netlist / .asc pair.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from ..netlist import Circuit
from ..schematic import Inst, Schematic, Wire
from ..symbols import C, F, L, Symbol

WEAVE_DIR = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli")
SCALE = 0.625
MODES = ("polarity_safe", "true", "r2_adapted")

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
KIND_OF = {"nmos_lt3": "nmos", "pmos_lt3": "pmos", "nmos4": "nmos", "pmos4": "pmos", "npn": "npn", "pnp": "pnp",
           "res_v": "res", "cap_v": "cap", "ind_v": "ind", "diode_v": "diode", "vsrc": "vsrc", "isrc": "isrc",
           "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs"}
MODEL_KINDS = ("nmos", "pmos", "npn", "pnp", "diode")     # SYMATTR Value is the model name


@lru_cache(maxsize=1)
def _symbols():
    # A reader-only table override does not imply that the Weave CLI is installed.
    path = Path(os.environ.get("N2S_WEAVE_SYMBOLS", str(WEAVE_DIR / "symbols.json")))
    return json.loads(path.read_text())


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


def _readback_attrs(cur):
    """Stored-attribute view of what the .asc shows for one symbol (SYMATTR Value / Value2, WINDOW visibility)."""
    inst = cur.get("inst")
    if inst is None:
        return
    kind = KIND_OF.get(inst.sym.name)
    a = {"n2s_name": cur.get("name", ""), "n2s_src": "weave"}
    if kind:
        a["n2s_kind"] = kind
    val = " ".join(x for x in (cur.get("Value"), cur.get("Value2")) if x)
    if val:
        if kind in MODEL_KINDS:
            a["n2s_model"] = cur["Value"]
        elif kind in ("cccs", "ccvs"):
            parts = val.split(None, 1)
            a["n2s_ref_ctrl"] = parts[0]
            if len(parts) > 1:
                a["n2s_p_value"] = parts[1]
        else:
            a["n2s_p_value"] = val
    if cur.get("value_hidden"):
        a["n2s_vis_value"] = "0"
    inst.attrs = a


def asc_to_schematic(asc: str, name="weave", show_values: bool = False) -> Schematic:
    """LTspice .asc -> Schematic. show_values=True puts SYMATTR Value on line 2 of the device text (round-3
    deliverable rendering); False keeps the round-2 rendering (instance name only)."""
    S = _symbols()
    sch = Schematic(name=name)
    cur = None
    syms = []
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
            syms.append(cur)
        elif t[0] == "WINDOW" and cur is not None and len(t) >= 2 and t[1] == "3":
            cur["value_hidden"] = "Invisible" in t
        elif t[0] == "SYMATTR" and cur is not None and t[1] == "InstName":
            nm = " ".join(t[2:])
            cur["name"] = nm
            cur["inst"].label = nm
            cur["inst"].dev = nm
        elif t[0] == "SYMATTR" and cur is not None and t[1] in ("Value", "Value2"):
            cur[t[1]] = " ".join(t[2:])
    for cur in syms:
        _readback_attrs(cur)
        inst = cur["inst"]
        v = (inst.attrs or {}).get("n2s_p_value") or (inst.attrs or {}).get("n2s_model")
        if show_values and v and not cur.get("value_hidden") and inst.label:
            inst.label = f"{inst.label}\n{v}"
    return sch


HELPER_PREFIX = "VSUPPLY_"


def _val(d, key="value"):
    v = (getattr(d, "params_raw", None) or {}).get(key)
    if v is None:
        v = (d.params or {}).get(key)
    if v is None:
        return ""
    return getattr(v, "text", None) if isinstance(getattr(v, "text", None), str) else str(v)


def _ctrl(d):
    refs = getattr(d, "refs", None) or {}
    c = refs.get("ctrl")
    if isinstance(c, tuple):
        c = "/".join(c)
    return c or _val(d, "ctrl")


def _inst_params(d, skip=("value", "ctrl", "inst")):
    raw = dict(getattr(d, "params_raw", None) or {}) or {k: v for k, v in (d.params or {}).items()}
    return " ".join(f"{k}={getattr(v, 'text', v)}" for k, v in raw.items() if k not in skip)


def _model_text(d):
    m = d.model
    return getattr(m, "text", None) if isinstance(getattr(m, "text", None), str) else (m or "")


def to_ltspice_netlist(c: Circuit, mode: str = "polarity_safe", adapt=None) -> str:
    """Weave's input netlist (see the module docstring for the modes). `adapt` is the round-2 keyword: adapt=True
    selects 'r2_adapted'."""
    if adapt is not None:
        mode = "r2_adapted" if adapt else "true"
    if mode == "r2_adapted":
        return _to_ltspice_netlist_r2(c, adapt=True)
    if mode not in MODES:
        raise ValueError(f"unknown Weave input mode {mode!r}; known: {MODES}")
    from ..netlist import is_ground, is_supply
    lines = [f"* {c.name}"]
    if mode == "polarity_safe":
        sourced = set()
        for d in c.devices:
            if d.kind == "vsrc" and "0" in d.pins.values():
                sourced |= set(d.pins.values()) - {"0"}
        k = 0
        for n in sorted(x for x in c.nets() if x != "0" and (is_supply(x) or is_ground(x)) and x not in sourced):
            lines.append(f"{HELPER_PREFIX}{k} {n} 0 {0 if is_ground(n) else 1.8}")
            k += 1
    for d in c.devices:
        n = " ".join(d.pins.values())
        prm = _inst_params(d)
        if d.kind in ("nmos", "pmos", "npn", "pnp"):
            letter = "M" if d.kind in ("nmos", "pmos") else "Q"
            true_model = _model_text(d)
            model = d.kind.upper() if mode == "polarity_safe" else (true_model or d.kind.upper())
            if mode == "polarity_safe" and true_model and true_model.upper() != model:
                lines.append(f"* {d.name}: model={true_model}" + (f" {prm}" if prm else ""))
            lines.append(f"{_pref(d.name, letter)} {n} {model}" + (f" {prm}" if prm else ""))
        elif d.kind in ("res", "cap", "ind"):
            letter = {"res": "R", "cap": "C", "ind": "L"}[d.kind]
            lines.append(f"{_pref(d.name, letter)} {n} {_val(d)}".rstrip() + (f" {prm}" if prm else ""))
        elif d.kind == "diode":
            lines.append(f"{_pref(d.name, 'D')} {n} {_model_text(d) or 'D'}" + (f" {prm}" if prm else ""))
        elif d.kind in ("vsrc", "isrc"):
            lines.append(f"{_pref(d.name, 'V' if d.kind == 'vsrc' else 'I')} {n} {_val(d)}".rstrip())
        elif d.kind in ("cccs", "ccvs"):
            ctrl = _ctrl(d)
            if not ctrl:
                raise ValueError(f"{d.name}: current-controlled source without a controlling element "
                                 "(never fabricated for Weave)")
            lines.append(f"{_pref(d.name, 'F' if d.kind == 'cccs' else 'H')} {n} {ctrl} {_val(d)}".rstrip())
        elif d.kind in ("vcvs", "vccs"):
            lines.append(f"{_pref(d.name, 'E' if d.kind == 'vcvs' else 'G')} {n} {_val(d)}".rstrip())
        elif d.kind == "subckt":
            lines.append(f"{_pref(d.name, 'X')} {n} {_model_text(d)}" + (f" {prm}" if prm else ""))
        else:
            raise ValueError(f"unsupported for Weave: {d.kind}")
    lines.append(".end")
    return "\n".join(lines)


def _to_ltspice_netlist_r2(c: Circuit, adapt: bool = True) -> str:
    """The round-2 adapter, verbatim (ground nets renamed to 0, one DC source per supply net, placeholder values,
    a fabricated 'V1' controlling source). Kept only to reproduce round-2 rows (mode 'r2_adapted')."""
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


def run(c: Circuit, timeout=300, mode: str = "polarity_safe", fair: bool = True, show_values=None):
    """Returns (schematic, info). Device names may get a SPICE prefix letter; we map them back.
    show_values=None: device values are shown (line 2) iff the active profile's text policy is 'dl'."""
    if show_values is None:
        from ..config import EngineConfig
        show_values = EngineConfig.active().text_policy == "dl"
    with tempfile.TemporaryDirectory() as td:
        net = Path(td) / f"{c.name}.net"
        asc = Path(td) / f"{c.name}.asc"
        net_text = to_ltspice_netlist(c, mode=mode)
        net.write_text(net_text)
        t0 = __import__("time").time()
        p = subprocess.run(["node", "weave.js", "convert", str(net), str(asc)], cwd=WEAVE_DIR,
                           capture_output=True, text=True, timeout=timeout)
        msg = (p.stdout or "") + (p.stderr or "")
        info = {"stdout": msg[-300:], "match": "MATCH" in msg and "NO MATCH" not in msg.upper(),
                "t_gen": __import__("time").time() - t0, "mode": mode}   # Weave's own time (before post-processing)
        m = re.search(r"\[mode (\d+)\]", msg)
        if m:
            info["safe_mode"] = int(m.group(1))
        if not asc.exists():
            return Schematic(name=c.name), info
        text = asc.read_text(encoding="latin-1")
    sch, pinfo = postprocess(c, text, fair=fair, show_values=show_values)
    info.update(pinfo)
    info["asc"] = text
    info["net"] = net_text
    info["survival"] = attribute_survival(c, sch)
    return sch, info


def postprocess(c: Circuit, text: str, fair: bool = True, show_values: bool = False):
    """Weave's .asc -> our schematic: map device names back, drop the helper supply sources we added for Weave,
    and (fair=True) render it the way LTspice would show it (junction dots), without helper residue and with
    port names (baselines/annotate.py)."""
    sch = asc_to_schematic(text, c.name, show_values=show_values)
    for iid in [i.id for i in sch.insts.values() if i.role == "device" and (i.dev or "").startswith(HELPER_PREFIX)]:
        sch.insts[iid].role = "helper"
    names = {d.name for d in c.devices}
    for inst in sch.insts.values():
        if inst.role == "device" and inst.dev and inst.dev not in names and inst.dev[1:] in names:
            old = inst.dev
            inst.dev = inst.dev[1:]
            inst.label = inst.dev + inst.label[len(old):] if inst.label.startswith(old) else inst.dev
            if inst.attrs:
                inst.attrs["n2s_name"] = inst.dev
    info = {}
    if fair:
        from .annotate import fair_render
        info = fair_render(sch, c)
        for iid in [i.id for i in sch.insts.values() if i.role == "helper"]:
            sch.insts.pop(iid)
    return sch, info


_SFX = [("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
        ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18)]


def _num(s):
    s = str(s).strip().lower().strip("{}'\"")
    m = re.fullmatch(r"(?:dc\s+)?([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)([a-z]*)", s)
    if not m:
        return None
    x, sfx = float(m.group(1)), m.group(2)
    for k, f in _SFX:
        if sfx.startswith(k):
            return x * f
    return x


def _same(a, b):
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return abs(na - nb) <= 1e-9 * max(abs(na), abs(nb), 1e-30)
    return str(a).strip().lower() == str(b).strip().lower()


def attribute_survival(c: Circuit, sch: Schematic) -> dict:
    """Per-key survival of the source attributes in the drawn file: {key: [kept, total]} for value, model, ctrl and
    every instance parameter key (Weave drops MOS instance parameters by design)."""
    by = {i.dev: i for i in sch.insts.values() if i.role == "device" and i.dev}
    out: dict = {}

    def tally(key, ok):
        kt = out.setdefault(key, [0, 0])
        kt[0] += bool(ok)
        kt[1] += 1
    for d in c.devices:
        a = (by.get(d.name).attrs or {}) if d.name in by else {}
        v = _val(d)
        if v:
            tally("value", _same(a.get("n2s_p_value", ""), v))
        m = _model_text(d)
        if m and d.kind in MODEL_KINDS:
            tally("model", str(a.get("n2s_model", "")).lower() == m.lower())
        ct = _ctrl(d) if d.kind in ("cccs", "ccvs") else ""
        if ct:
            tally("ctrl", str(a.get("n2s_ref_ctrl", "")).lower() == ct.lower())
        raw = dict(getattr(d, "params_raw", None) or {}) or dict(d.params or {})
        for k2 in raw:
            if k2 in ("value", "ctrl", "inst"):
                continue
            tally(k2, f"n2s_p_{k2}" in a)
    return out


def verify_asc(net_text: str, asc_text: str, timeout: int = 120):
    """Weave's own round-trip check (verify.js compare) of an .asc against a netlist -> (match, [error lines])."""
    with tempfile.TemporaryDirectory() as td:
        n, a = Path(td) / "in.net", Path(td) / "in.asc"
        n.write_text(net_text)
        a.write_text(asc_text, encoding="latin-1")
        p = subprocess.run(["node", "verify.js", str(n), str(a)], cwd=WEAVE_DIR, capture_output=True, text=True,
                           timeout=timeout)
    lines = [ln for ln in (p.stdout or "").splitlines() if ln.strip()]
    ok = any(ln.strip() == "MATCH=True" for ln in lines)
    return ok, [ln for ln in lines if not ln.startswith("MATCH=")]


__all__ = ["WEAVE_DIR", "SCALE", "MODES", "SYMMAP", "HELPER_PREFIX", "asc_to_schematic", "to_ltspice_netlist", "run",
           "postprocess", "attribute_survival", "verify_asc"]
