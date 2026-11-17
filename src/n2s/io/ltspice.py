"""LTspice `.asc` reader for the drawing IR (round 7).

Reads human LTspice drawings (WIRE, FLAG, IOPIN, SYMBOL with R0/R90/R180/R270/M0/M90/M180/M270, SYMATTR InstName /
Value / Value2 / SpiceLine / SpiceLine2 / SpiceModel, TEXT '!' directives) into a `drawing.Drawing` in LTspice units
(grid 16, y down). Connectivity comes from geometry only (wires, pins, flags), with the same rules as xschem and the
round-2 extractor: a pin, flag or wire end on any point of a wire joins it, coincident points join, crossing wire
interiors do not, equal flag names join (case-insensitive, as in SPICE).

Symbol pin offsets are LTspice's standard symbols (lib/sym/*.asy), checked empirically on the 131 Circuits-LTSpice
drawings (every pin of every instance of res/cap/ind/voltage/current/npn/pnp/nmos/diode/e/f/sw lands on a wire end or
flag) and against the round-2 extracted netlists of the 52 benchmark circuits (see tests/round7/test_xschem_io.py).

Orientation codes (verified on the data, including the two M90 instances in Amplifiers/Common-emitter-BJT.asc):
`Rθ` rotates the symbol θ degrees clockwise on screen ((x, y) -> (-y, x) for R90); `Mθ` rotates by θ, THEN mirrors
x -> -x. This is exactly `drawing.transform(rot=θ, mirror=('M'))`, so DDevice.rot/mirror take the code as written.
(The round-2 reader mirrored first, which differs for M90/M270 only.)

LTspice's 3-terminal `nmos`/`pmos` tie the bulk to the source inside the symbol: the device gets a `b` pin at the
source pin position on the source net (meta['bulk_tied_to_source'] lists them).
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from ..drawing import DDevice, DLabel, DPin, DWire, Drawing, transform
from .xschem import connectivity, junction_points

UNIT = 16.0


@dataclass(frozen=True)
class LtSym:
    kind: str
    pins: tuple                        # ((role, x, y), ...) in SPICE order (LTspice SpiceOrder)
    bbox: tuple                        # approximate ink box (x0, y0, x1, y1) in symbol coordinates
    bulk_to_source: bool = False


_MOS3 = (("d", 48, 0), ("g", 0, 80), ("s", 48, 96))
_MOS4 = _MOS3 + (("b", 48, 48),)
_BJT = (("c", 64, 0), ("b", 0, 48), ("e", 64, 96))
_R = (("p", 16, 16), ("n", 16, 96))
_C = (("p", 16, 0), ("n", 16, 64))
_D = (("a", 16, 0), ("k", 16, 64))
_V = (("p", 0, 16), ("n", 0, 96))
_I = (("p", 0, 0), ("n", 0, 80))
_E = (("p", 0, 16), ("n", 0, 96), ("cp", -48, 32), ("cn", -48, 80))

LT_SYMBOLS = {
    "nmos": LtSym("nmos", _MOS3, (0, 0, 48, 96), True),
    "pmos": LtSym("pmos", _MOS3, (0, 0, 48, 96), True),
    "nmos4": LtSym("nmos", _MOS4, (0, 0, 48, 96)),
    "pmos4": LtSym("pmos", _MOS4, (0, 0, 48, 96)),
    "npn": LtSym("npn", _BJT, (0, 0, 64, 96)),
    "pnp": LtSym("pnp", _BJT, (0, 0, 64, 96)),
    "res": LtSym("res", _R, (0, 16, 32, 96)),
    "ind": LtSym("ind", _R, (0, 16, 32, 96)),
    "ind2": LtSym("ind", _R, (0, 16, 32, 96)),
    "cap": LtSym("cap", _C, (0, 0, 32, 64)),
    "polcap": LtSym("cap", _C, (0, 0, 32, 64)),
    "diode": LtSym("diode", _D, (0, 0, 32, 64)),
    "schottky": LtSym("diode", _D, (0, 0, 32, 64)),
    "zener": LtSym("diode", _D, (0, 0, 32, 64)),
    "LED": LtSym("diode", _D, (0, 0, 32, 64)),
    "varactor": LtSym("diode", _D, (0, 0, 32, 64)),
    "voltage": LtSym("vsrc", _V, (-32, 16, 32, 96)),
    "bv": LtSym("vsrc", _V, (-32, 16, 32, 96)),
    "current": LtSym("isrc", _I, (-32, 0, 32, 80)),
    "bi": LtSym("isrc", _I, (-32, 0, 32, 80)),
    "e": LtSym("vcvs", _E, (-48, 16, 32, 96)),
    "g": LtSym("vccs", _E, (-48, 16, 32, 96)),
    "f": LtSym("cccs", _I, (-32, 0, 32, 80)),
    "h": LtSym("ccvs", _I, (-32, 0, 32, 80)),
    "sw": LtSym("switch", _E, (-48, 16, 32, 96)),
}
# the symbol set the round-2 benchmark accepted (Weave's SYMMAP): circuits using anything else were excluded
ROUND2_SUPPORTED = frozenset({"nmos", "pmos", "nmos4", "pmos4", "npn", "pnp", "res", "cap", "ind", "diode", "voltage",
                              "current", "e", "g", "f", "h", "schottky", "zener", "LED", "ind2", "polcap"})
# the 52 circuit ids of the round-2 LTspice benchmark (examples/all_outputs_round2/netlists/ltspice). Round 2's reader
# mirrored M-coded symbols twice, so 11 further drawable circuits (mirrored BJTs/caps) were left out; see benchmark_paths.
ROUND2_BENCH52 = (
    "lt_AM_modulator_bjt", "lt_A_class_amplifier_bjt", "lt_Astable_multivibrator",
    "lt_BJT_emitter_follower_configuration", "lt_BJT_for_simple_current_regulation",
    "lt_Cockcroft_walton_multiplier", "lt_Common_collector_emitter_follower_amplif",
    "lt_Common_emitter_amplifier_design", "lt_DC_transfer_function_analysis",
    "lt_Double_stage_common_emitter_amplifier", "lt_Example_of_DC_sweep",
    "lt_Example_of_mutually_coupled_inductors", "lt_Ferranti_effect_lines", "lt_Full_bridge_rectifier",
    "lt_How_to_set_initial_conditions", "lt_LC_and_RC_series__bandpass_filter",
    "lt_Logic_gates_diodes_transistors", "lt_Logic_gates_transistors_BJTs", "lt_Monte_Carlo_Simulation_LTSpice",
    "lt_Notch_and_band_suppress_filters", "lt_PNP_transistor_biasing", "lt_Parallel_resistor_when_negligible",
    "lt_RC_bandpass_filter_frequency_domain", "lt_RC_highpass_frequency_domain", "lt_RC_lowpass",
    "lt_RC_lowpass__frequency_domain", "lt_RC_lowpass_cascaded", "lt_RC_lowpass_step_response",
    "lt_RC_sawtooth_response", "lt_RC_square_wave_response", "lt_RLC_step_response_example",
    "lt_RLC_step_response_resonance_frequency_se", "lt_RL_highpass", "lt_RL_lowpass",
    "lt_Raw_voltage_regulator_with_zener_diode_", "lt_Single_phase_rectifier_R_load_smoothing_",
    "lt_Single_phase_rectifier_constant_current_", "lt_Single_phase_rectifier_constant_voltage_",
    "lt_Temperature_Variation_LTSpice", "lt_Temperature_Variation_and_Worst_case_LTS",
    "lt_Three_phase_naive_inverter", "lt_Three_phase_rectifier", "lt_Transformer_step_down_2_1",
    "lt_Transformer_step_down_5_1", "lt_Transformer_step_down_up", "lt_Transistor_beta",
    "lt_Worst_Case_Scenario_2_Simulation_LTSpice", "lt_Worst_Case_Scenario_Simulation_LTSpice",
    "lt_diode_ring_mixer", "lt_overvoltage_protection_zener_diodes", "lt_professional_input_stage",
    "lt_zero_crossing_detector_2",
)
MODEL_KINDS = {"nmos", "pmos", "npn", "pnp", "diode", "switch"}
PORT_DIR = {"in": "in", "out": "out", "bidir": "inout", "inout": "inout"}
LT_ROOT = Path(__file__).resolve().parents[3] / "data" / "raw" / "circuits_ltspice"


def decode_asc(data: bytes) -> str:
    """Text of an .asc file: UTF-16 (BOM or interleaved NULs), else UTF-8, else Latin-1 (older files store 'µ' as
    0xB5)."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    if len(data) > 4 and data[1:2] == b"\x00" and data[3:4] == b"\x00":
        return data.decode("utf-16-le")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def lt_orient(code: str) -> tuple:
    """LTspice orientation code -> (rot degrees clockwise, mirror) in drawing.transform's convention."""
    code = (code or "R0").strip().upper()
    m = re.fullmatch(r"([RM])(\d+)", code)
    if not m:
        raise ValueError(f"bad LTspice orientation {code!r}")
    return int(m.group(2)) % 360, m.group(1) == "M"


def lt_xf(p, code: str) -> tuple:
    rot, mirror = lt_orient(code)
    return transform(p[0], p[1], rot, mirror)


@dataclass
class AscSymbol:
    sym: str
    x: float
    y: float
    code: str
    line: int
    attrs: dict = field(default_factory=dict)


@dataclass
class AscDoc:
    wires: list = field(default_factory=list)          # (x1, y1, x2, y2)
    flags: list = field(default_factory=list)          # (x, y, name)
    iopins: list = field(default_factory=list)         # (x, y, dir)
    symbols: list = field(default_factory=list)        # AscSymbol
    directives: list = field(default_factory=list)     # raw '!' text
    comments: list = field(default_factory=list)


def parse_asc(text: str) -> AscDoc:
    doc = AscDoc()
    cur = None
    for i, ln in enumerate(text.splitlines(), 1):
        t = ln.split()
        if not t:
            continue
        kw = t[0]
        try:
            if kw == "WIRE" and len(t) >= 5:
                doc.wires.append(tuple(float(v) for v in t[1:5]))
            elif kw == "FLAG" and len(t) >= 4:
                doc.flags.append((float(t[1]), float(t[2]), " ".join(t[3:])))
            elif kw == "IOPIN" and len(t) >= 4:
                doc.iopins.append((float(t[1]), float(t[2]), t[3]))
            elif kw == "SYMBOL" and len(t) >= 5:
                cur = AscSymbol(t[1].replace("\\\\", "\\"), float(t[2]), float(t[3]), t[4], i)
                doc.symbols.append(cur)
            elif kw == "SYMATTR" and cur is not None and len(t) >= 2:
                cur.attrs[t[1]] = ln.split(None, 2)[2].strip() if len(t) > 2 else ""
            elif kw == "TEXT":
                m = re.match(r"^TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+(.*)$", ln)
                body = m.group(1) if m else ""
                if body.startswith("!"):
                    doc.directives += [s.strip() for s in body[1:].split("\\n") if s.strip()]
                elif body.startswith(";"):
                    doc.comments.append(body[1:])
        except ValueError:
            continue
    return doc


def _kv(text: str) -> dict:
    out = {}
    for tok in re.sub(r"\s*=\s*", "=", text or "").split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            if k:
                out[k.lower()] = v
    return out


def _device_values(kind: str, a: dict) -> tuple:
    """(model, params) from SYMATTRs."""
    model, params = "", {}
    val = a.get("Value", "")
    if kind in MODEL_KINDS:
        model = val or a.get("SpiceModel", "")
        if a.get("Value2"):
            params.update(_kv(a["Value2"]))
    elif kind in ("cccs", "ccvs"):
        parts = val.split(None, 1)
        if parts:
            params["ctrl"] = parts[0]
        if len(parts) > 1:
            params["value"] = parts[1]
    else:
        v = " ".join(x for x in (val, a.get("Value2", "")) if x)
        if v:
            params["value"] = v
    for key in ("SpiceLine", "SpiceLine2"):
        if a.get(key):
            params.update(_kv(a[key]))
    return model, params


def read_ltspice(src, name: str | None = None) -> Drawing:
    """LTspice .asc (path, bytes or text) -> Drawing in LTspice units.

    meta: 'unknown_symbols' (symbol names without a pin table: their pins are not drawn, so the drawing's
    connectivity is incomplete), 'unattached_pins' ([(device, role)] touching nothing), 'directives', 'source',
    'bulk_tied_to_source'."""
    if isinstance(src, (bytes, bytearray)):
        text, path = decode_asc(bytes(src)), None
    elif isinstance(src, Path) or (isinstance(src, str) and "\n" not in src and src.lower().endswith(".asc")):
        path = Path(src)
        text = decode_asc(path.read_bytes())
    else:
        text, path = str(src), None
    doc = parse_asc(text)
    nm = name or (path.stem if path else "asc")
    dr = Drawing(name=nm, unit=UNIT, meta={"source": "ltspice", "path": str(path) if path else ""})
    points, names, segs = [], [], []
    for i, (x1, y1, x2, y2) in enumerate(doc.wires):
        segs.append((("w", i), (x1, y1), (x2, y2)))
    for i, (x, y, fname) in enumerate(doc.flags):
        points.append((("f", i), (x, y)))
        names.append((("f", i), fname.lower()))
    unknown = Counter()
    placed = []                                        # (index, AscSymbol, LtSym, {role: (x, y)})
    for k, s in enumerate(doc.symbols):
        ls = LT_SYMBOLS.get(s.sym)
        if ls is None:
            unknown[s.sym] += 1
            continue
        try:
            rot, mirror = lt_orient(s.code)
        except ValueError:
            unknown[s.sym] += 1
            continue
        pins = {}
        for role, px, py in ls.pins:
            dx, dy = transform(px, py, rot, mirror)
            pins[role] = (s.x + dx, s.y + dy)
            points.append((("pin", k, role), pins[role]))
        placed.append((k, s, ls, pins))
    uf = connectivity(points, segs, names)
    # ---- net names: flags (first spelling in file order), '0' for ground, else N001...
    comp_name: dict = {}
    for i, (_x, _y, fname) in enumerate(doc.flags):
        comp_name.setdefault(uf.find(("f", i)), fname)
    taken = {n.lower() for n in comp_name.values()}
    counter = [0]

    def net_of(key) -> str:
        r = uf.find(key)
        if r not in comp_name:
            while True:
                counter[0] += 1
                cand = f"N{counter[0]:03d}"
                if cand.lower() not in taken:
                    break
            taken.add(cand.lower())
            comp_name[r] = cand
        return comp_name[r]

    sizes = Counter(uf.find(k) for k in list(uf.p))
    unattached, bulk_src, used_names = [], [], Counter()
    for k, s, ls, pins in placed:
        dname = s.attrs.get("InstName") or f"{s.sym}{k}"
        used_names[dname] += 1
        if used_names[dname] > 1:
            dr.meta.setdefault("duplicate_names", []).append(dname)
            dname = f"{dname}_{used_names[dname]}"
        model, params = _device_values(ls.kind, s.attrs)
        dpins = {}
        for role, (x, y) in pins.items():
            key = ("pin", k, role)
            if sizes[uf.find(key)] <= 1:
                unattached.append((dname, role))
            dpins[role] = DPin(role, x, y, net_of(key))
        if ls.bulk_to_source:
            sp = dpins["s"]
            dpins["b"] = DPin("b", sp.x, sp.y, sp.net)
            bulk_src.append(dname)
        rot, mirror = lt_orient(s.code)
        x0, y0, x1, y1 = ls.bbox
        corners = [transform(cx, cy, rot, mirror) for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        bbox = (s.x + min(c[0] for c in corners), s.y + min(c[1] for c in corners),
                s.x + max(c[0] for c in corners), s.y + max(c[1] for c in corners))
        dr.devices[dname] = DDevice(name=dname, kind=ls.kind, x=s.x, y=s.y, rot=rot, mirror=mirror, pins=dpins,
                                    bbox=bbox, model=model, params=params, symbol=s.sym)
    iop = {(x, y): d for x, y, d in doc.iopins}
    for i, (x, y, fname) in enumerate(doc.flags):
        net = net_of(("f", i))
        if fname == "0":
            dr.labels.append(DLabel(net, x, y, "ground", fname))
        elif (x, y) in iop:
            dr.labels.append(DLabel(net, x, y, "port", fname, PORT_DIR.get(iop[(x, y)].lower(), "")))
        else:
            dr.labels.append(DLabel(net, x, y, "net", fname))
    for i, (x1, y1, x2, y2) in enumerate(doc.wires):
        dr.wires.append(DWire(net_of(("w", i)), [(x1, y1), (x2, y2)]))
    pin_pts = [(p.x, p.y) for d in dr.devices.values() for r, p in d.pins.items()
               if not (r == "b" and d.name in bulk_src)]
    wsegs = [((x1, y1), (x2, y2)) for x1, y1, x2, y2 in doc.wires]
    for (x, y) in junction_points(wsegs, pin_pts):
        net = ""
        for i, (a, b) in enumerate(wsegs):
            if _near_seg((x, y), a, b):
                net = net_of(("w", i))
                break
        dr.junctions.append((x, y, net))
    if unknown:
        dr.meta["unknown_symbols"] = dict(unknown)
    if unattached:
        dr.meta["unattached_pins"] = unattached
    if bulk_src:
        dr.meta["bulk_tied_to_source"] = bulk_src
    if doc.directives:
        dr.meta["directives"] = doc.directives
    return dr


def _near_seg(p, a, b, tol=1e-3) -> bool:
    (px, py), (ax, ay), (bx, by) = p, a, b
    if not (min(ax, bx) - tol <= px <= max(ax, bx) + tol and min(ay, by) - tol <= py <= max(ay, by) + tol):
        return False
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy)
    return n < 1e-12 or abs((px - ax) * dy - (py - ay) * dx) / n <= tol


def bench_id(path) -> str:
    """Round-2 circuit id of an .asc file (datasets.circuits_ltspice)."""
    stem = Path(path).stem
    return "lt_" + "".join(ch if ch.isalnum() else "_" for ch in stem)[:40]


def round2_eligible(dr: Drawing) -> tuple:
    """(ok, reason) under the round-2 benchmark rule (datasets.circuits_ltspice): only Weave-supported symbols, at
    least one device, no unattached pin, unique device names."""
    syms = {d.symbol for d in dr.devices.values()}
    unk = set((dr.meta or {}).get("unknown_symbols") or {}) | (syms - ROUND2_SUPPORTED)
    if unk:
        return False, f"unsupported symbols {sorted(unk)}"
    if not dr.devices:
        return False, "no devices"
    if (dr.meta or {}).get("unattached_pins"):
        return False, f"unattached pins {dr.meta['unattached_pins'][:4]}"
    if (dr.meta or {}).get("duplicate_names"):
        return False, f"duplicate device names {dr.meta['duplicate_names'][:4]}"
    return True, ""


def ltspice_inventory(root=LT_ROOT) -> list:
    """One row per .asc under root: id, path, devices, unknown symbols, unattached pins, round-2 eligibility."""
    rows = []
    for p in sorted(Path(root).rglob("*.asc")):
        try:
            dr = read_ltspice(p)
        except Exception as e:  # noqa: BLE001 - reported, not raised
            rows.append({"id": bench_id(p), "path": str(p), "error": repr(e)})
            continue
        ok, why = round2_eligible(dr)
        rows.append({"id": bench_id(p), "path": str(p), "n_dev": len(dr.devices),
                     "kinds": dict(Counter(d.kind for d in dr.devices.values())),
                     "unknown_symbols": (dr.meta or {}).get("unknown_symbols", {}),
                     "unattached_pins": len((dr.meta or {}).get("unattached_pins") or []),
                     "round2_eligible": ok, "reason": why})
    return rows


def benchmark_paths(root=LT_ROOT, which: str = "round2") -> list:
    """.asc files of the LTspice benchmark, first eligible file per circuit id (sorted paths, as datasets.py).

    which='round2': the 52 circuits of the round-2 benchmark (ROUND2_BENCH52); which='eligible': every circuit that
    passes round2_eligible with this reader (63: the 52 plus 11 with mirrored symbols that round 2 dropped)."""
    out, seen = [], set()
    for row in ltspice_inventory(root):
        if which == "round2" and row["id"] not in ROUND2_BENCH52:
            continue
        if row.get("round2_eligible") and row["id"] not in seen:
            seen.add(row["id"])
            out.append(Path(row["path"]))
    return out


__all__ = ["LT_SYMBOLS", "LtSym", "ROUND2_SUPPORTED", "UNIT", "AscDoc", "AscSymbol", "decode_asc", "parse_asc",
           "lt_orient", "lt_xf", "read_ltspice", "bench_id", "round2_eligible", "ltspice_inventory",
           "benchmark_paths", "LT_ROOT", "ROUND2_BENCH52"]
