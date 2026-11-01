"""Designer fidelity (round 4): agreement of a drawing with a designer reference drawing (ALIGN-Ref).

A reference is a curated annotation of a designer-drawn schematic (data/raw/align_reference_schematics/annotations):
device centres and orientations, port anchors, net presentation (wire vs label), mirror pairs with their axes,
functional groups and abstract symbols (inverter gates, op-amp triangles, switch glyphs), all in netlist names.

Both sides are reduced to the same `Layout` (device centres, optional pin geometry, port anchors, label nets), so a
generated draw.io file, a content-free baseline and a second human drawing are scored by identical code. Nothing here
calls a generator component; truth comes from the annotation only.

Scale handling: each layout is normalised by its own device pitch (median nearest-neighbour distance between device
centres); rows/columns are single-linkage clusters with a gap of `TIE` pitches. Order agreement is Kendall tau-b on
cluster ranks (expectation 0 under a random permutation of devices over the same slots). The left/right choice of a
differential drawing is partly arbitrary, so `tau_x_inv = |tau_x|` is the primary x term and port sides (which are not
reflection-invariant) carry signal direction.

Primary scalar DF = mean over the defined terms of {tau_x_inv, tau_y, ari_row, ari_col, pair_recall, port_side,
label_f1} (pair_recall = share of the designer's mirror pairs drawn mirrored about the designer's axis orientation;
pair precision/F1 are secondary because incidental local mirror images of unrelated neighbours are not errors);
DF_pos = mean of the four position terms (defined for content-free baselines too).
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

from .wpi.designer_metrics import adjusted_rand_index, kendall_tau_b

TIE = 0.35            # row/column gap tolerance in device pitches
SIDE_LO, SIDE_HI = 0.22, 0.78   # port-side thresholds on the normalised device extent
RAIL_HINTS = ("vdd", "vss", "gnd", "vcc", "avdd", "avss", "dvdd", "dvss", "0", "agnd")
POS_TERMS = ("tau_x_inv", "tau_y", "ari_row", "ari_col")
DF_TERMS = POS_TERMS + ("pair_recall", "port_side", "label_f1")
# ALIGN-Ref split fixed in refine-logs/round4/PLAN.md before any round-4 method run
DEV = ("telescopic_ota", "high_speed_comparator", "double_tail_sense_amplifier", "switched_capacitor_filter")
TEST = ("telescopic_ota_with_bias", "current_mirror_ota", "cascode_current_mirror_ota", "five_transistor_ota",
        "sc_dc_dc_converter")


def reference_paths(directory, split: str = "dev") -> dict:
    """{circuit: annotation path} of one split ('dev' | 'test' | 'all'); ceiling drawings are never included."""
    names = {"dev": DEV, "test": TEST, "all": DEV + TEST}[split]
    return {n: Path(directory) / f"{n}.json" for n in names if (Path(directory) / f"{n}.json").exists()}


def _k(s: str) -> str:
    return (s or "").strip().lower()


# ----------------------------------------------------------------------------------------------- layout model
@dataclass
class Layout:
    """Geometry needed for designer-fidelity scoring, in one drawing's own coordinates (y grows downward)."""
    centers: dict                                   # device -> (x, y)
    kinds: dict = field(default_factory=dict)       # device -> nmos | pmos | cap | res | subckt | ...
    gate_side: dict = field(default_factory=dict)   # MOS device -> 'left' | 'right' | 'top' | 'bottom'
    source_toward: dict = field(default_factory=dict)  # MOS device -> 'up' | 'down' | ... (annotation layouts)
    pins: dict = field(default_factory=dict)        # device -> {role: (x, y)} (generated drawings only)
    ports: dict = field(default_factory=dict)       # net -> [(x, y), ...] anchors of drawn ports (pin stubs / glyphs)
    label_nets: set = field(default_factory=set)    # non-rail nets shown by name labels instead of a wire
    abstracted: set = field(default_factory=set)    # reference abstract-symbol ids reproduced as one symbol
    source: str = ""


@dataclass
class Reference:
    circuit: str
    layout: Layout
    pairs: list                                     # [(a, b, 'vertical'|'horizontal', axis_coord)]
    groups: list                                    # [(name, [devices])]
    merges: dict                                    # virtual device -> [netlist devices] (abstract symbols)
    subckts: set                                    # devices that are subckt instances (drawn as one symbol)
    rails: set
    port_sides: dict                                # net -> {sides} of drawn pin-stub ports
    abstract_kinds: dict                            # abstract id -> kind
    meta: dict = field(default_factory=dict)
    net_devices: dict = field(default_factory=dict)  # net -> {devices} (reference vocabulary, from the netlist)


def load_reference(path, netlist=None) -> Reference:
    """Read an adjudicated ALIGN-Ref annotation; 
etlist (default: ../netlists/<circuit>.sp) gives net membership."""
    a = json.loads(Path(path).read_text(encoding="utf-8"))
    centers, kinds, gs, st = {}, {}, {}, {}
    merges: dict = {}
    absorbed = {}
    for d in a["devices"]:
        n = _k(d["netlist_name"]).rstrip("?")
        centers[n] = tuple(float(v) for v in d["center"])
        kinds[n] = _k(d.get("netlist_kind") or "")
        if d.get("gate_side"):
            gs[n] = _k(d["gate_side"])
        if d.get("source_toward"):
            st[n] = _k(d["source_toward"])
        if d.get("absorbed_into"):
            absorbed[n] = d["absorbed_into"]
    abstract_kinds = {}
    for s in a.get("abstract_symbols", []) or []:
        devs = [_k(x).rstrip("?") for x in s.get("netlist_devices", [])]
        abstract_kinds[s["id"]] = _k(s.get("kind", ""))
        if len(devs) >= 2:
            merges["@" + s["id"]] = devs
            if s.get("center"):
                centers["@" + s["id"]] = tuple(float(v) for v in s["center"])
    for v, devs in merges.items():
        for d in devs:
            centers.pop(d, None)
        if v not in centers:
            continue
    subckts = {n for n, k in kinds.items() if k == "subckt"}
    rails = {_k(r["net"]) for r in a.get("rails", []) or []}
    ports = {}
    for p in a.get("ports", []) or []:
        if p.get("drawn_as") == "pin_stub" and p.get("anchor"):
            ports.setdefault(_k(p["net"]), []).append(tuple(float(v) for v in p["anchor"]))
    label_nets = set()
    for np_ in a.get("net_presentation", []) or []:
        net = _k(np_["net"])
        if np_.get("style") in ("label_only", "split_wire_and_labels") and net not in rails and not _is_rail_name(net):
            label_nets.add(net)
    pairs = []
    for s in a.get("symmetry", []) or []:
        ax = _k(s.get("axis", "vertical"))
        for p in s.get("pairs", []) or []:
            x, y = (_k(p[0]).rstrip("?"), _k(p[1]).rstrip("?"))
            pairs.append((x, y, ax, s.get("coord")))
    groups = [(g.get("name", ""), [_k(d).rstrip("?") for d in g.get("devices", [])]) for g in a.get("groups", []) or []]
    lay = Layout(centers=centers, kinds=kinds, gate_side=gs, source_toward=st, ports=ports, label_nets=label_nets,
                 abstracted=set(abstract_kinds), source=str(path))
    ref = Reference(circuit=a.get("circuit", Path(path).stem), layout=lay, pairs=pairs, groups=groups, merges=merges,
                    subckts=subckts, rails=rails, port_sides={}, abstract_kinds=abstract_kinds,
                    meta={"image_px": a.get("image_px"), "absorbed": absorbed})
    nl = Path(netlist) if netlist else Path(path).parent.parent / "netlists" / f"{ref.circuit}.sp"
    if nl.exists():
        ref.net_devices = net_devices_from_netlist(nl, set(centers) | subckts, merges)
    ref.port_sides = port_sides(lay, ref.net_devices)
    return ref


def _is_rail_name(net: str) -> bool:
    return _k(net) in RAIL_HINTS


# ----------------------------------------------------------------------------------------------- generated drawings
def layout_from_schematic(sch, rails=None) -> Layout:
    """Layout of a generated (or any n2s-readable) drawing: device bbox centres, pin geometry, port glyph centres,
    nets drawn as >= 2 name labels (rails excluded) and opaque subckt boxes."""
    rails = {_k(r) for r in (rails or ())}
    centers, kinds, pins, gs = {}, {}, {}, {}
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        name = _k((inst.dev or inst.label or "").split(":")[0])
        x0, y0, x1, y1 = inst.bbox()
        centers[name] = ((x0 + x1) / 2, (y0 + y1) / 2)
        sname = inst.sym.name.lower()
        kinds[name] = next((k for k in ("nmos", "pmos", "npn", "pnp", "res", "cap", "ind", "diode", "vsrc", "isrc")
                            if sname.startswith(k)), (inst.attrs or {}).get("n2s_kind", sname))
        d = {}
        pm = inst.pin_map or {}
        for srole in inst.sym.pins:
            try:
                d[pm.get(srole, srole)] = tuple(float(v) for v in inst.pin_xy(srole))
            except (KeyError, TypeError, ValueError):
                continue
        pins[name] = d
        if "g" in d:
            gs[name] = "left" if d["g"][0] < centers[name][0] else "right"
    ports, labels = {}, {}
    for inst in sch.insts.values():
        if inst.role == "port" and inst.net:
            x0, y0, x1, y1 = inst.bbox()
            ports.setdefault(_k(inst.net), []).append(((x0 + x1) / 2, (y0 + y1) / 2))
        elif inst.role == "netlabel" and inst.net:
            labels[_k(inst.net)] = labels.get(_k(inst.net), 0) + 1
    label_nets = {n for n, c in labels.items() if c >= 2 and n not in rails and not _is_rail_name(n)}
    return Layout(centers=centers, kinds=kinds, gate_side=gs, pins=pins, ports=ports, label_nets=label_nets,
                  source=getattr(sch, "name", ""))


def layout_from_drawio(path, rails=None) -> Layout:
    from .drawio import read_drawio
    sch = read_drawio(Path(path).read_text(encoding="utf-8"), Path(path).stem)
    lay = layout_from_schematic(sch, rails)
    lay.source = str(path)
    return lay


def layout_from_annotation(path) -> Layout:
    """A second human drawing (annotation) used as a 'generated' layout, e.g. for the human-to-human ceiling. Applies
    the annotation's own `map_to_align` (own device -> reference device; null = no counterpart) when present."""
    a = json.loads(Path(path).read_text(encoding="utf-8"))
    mp = {_k(k): (_k(v) if v else None) for k, v in (a.get("map_to_align") or {}).items()}
    ref = load_reference(path)
    lay = ref.layout
    if mp:
        def ren(d):
            return {mp[k]: v for k, v in d.items() if mp.get(k)} if mp else d
        lay = Layout(centers=ren(lay.centers), kinds=ren(lay.kinds), gate_side=ren(lay.gate_side),
                     source_toward=ren(lay.source_toward), ports=lay.ports,
                     label_nets=lay.label_nets, abstracted=lay.abstracted, source=lay.source)
    return lay


def rename_layout(lay: Layout, devmap: dict, netmap: dict) -> Layout:
    """Layout of an anonymized run expressed in the original names: device paths are renamed component by component
    ('x1/m3' -> 'xi0/m9'), nets by `netmap` (anonymized -> original); unknown names are kept."""
    dm = {k.lower(): v.lower() for k, v in devmap.items()}
    nm = {k.lower(): v.lower() for k, v in netmap.items()}

    def dev(n):
        return "/".join(dm.get(p, p) for p in n.split("/"))

    def net(n):
        if "/" in n:
            head, _, tail = n.rpartition("/")
            return dev(head) + "/" + nm.get(tail, tail)
        return nm.get(n, n)
    r = lambda d: {dev(k): v for k, v in d.items()}  # noqa: E731
    return Layout(centers=r(lay.centers), kinds=r(lay.kinds), gate_side=r(lay.gate_side),
                  source_toward=r(lay.source_toward), pins=r(lay.pins),
                  ports={net(k): v for k, v in lay.ports.items()}, label_nets={net(n) for n in lay.label_nets},
                  abstracted=lay.abstracted, source=lay.source)

# ----------------------------------------------------------------------------------------------- alignment to reference
def align_to_reference(gen: Layout, ref: Reference) -> Layout:
    """Express a generated layout in the reference's device vocabulary: flattened children of a subckt drawn as one
    reference symbol collapse to their centroid, and devices merged into one reference abstract symbol (inverter gate,
    ...) collapse to their centroid. Reference abstract symbols that the generator also drew as one symbol are noted."""
    centers = dict(gen.centers)
    kinds = dict(gen.kinds)
    for sub in ref.subckts:
        kids = [n for n in centers if n.startswith(sub + "/") or n.startswith(sub + ".")]
        if kids and sub not in centers:
            centers[sub] = _centroid([centers[n] for n in kids])
            kinds[sub] = "subckt"
            for n in kids:
                centers.pop(n, None)
    for v, devs in ref.merges.items():
        pts = [centers[d] for d in devs if d in centers]
        if pts:
            centers[v] = _centroid(pts)
            kinds[v] = "abstract"
        for d in devs:
            centers.pop(d, None)
    abstracted = set(gen.abstracted)
    for sub in ref.subckts:
        if sub in gen.centers:                    # the generator kept the instance as one opaque symbol
            abstracted |= {aid for aid, k in ref.abstract_kinds.items() if k in ("opamp", "other") and sub in aid.lower()}
    return Layout(centers=centers, kinds=kinds, gate_side=gen.gate_side, pins=gen.pins, ports=gen.ports,
                  label_nets=gen.label_nets, abstracted=abstracted, source=gen.source)


def _centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


# ----------------------------------------------------------------------------------------------- geometry helpers
def pitch(centers: dict) -> float:
    """Median nearest-neighbour distance between device centres (the drawing's own device pitch)."""
    pts = list(centers.values())
    if len(pts) < 2:
        return 1.0
    nn = []
    for i, p in enumerate(pts):
        nn.append(min(math.hypot(p[0] - q[0], p[1] - q[1]) for j, q in enumerate(pts) if j != i) or 1.0)
    nn.sort()
    return max(nn[len(nn) // 2], 1e-6)


def cluster_ranks(vals: dict, tol: float) -> dict:
    """Single-linkage 1-D clusters (gap > tol starts a new cluster) -> cluster rank per key."""
    order = sorted(vals.items(), key=lambda kv: (kv[1], kv[0]))
    out, g, prev = {}, -1, None
    for k, v in order:
        if prev is None or v - prev > tol:
            g += 1
        out[k] = g
        prev = v
    return out


def net_devices_from_netlist(path, vocab: set, merges: dict | None = None) -> dict:
    """{net: {devices}} from a SPICE file, in a reference vocabulary: flattened children of a subckt instance that the
    vocabulary keeps as one symbol map to that instance, devices merged into an abstract symbol map to it."""
    from .netlist import parse_top
    p = Path(path)
    c = parse_top(p.read_text(encoding="utf-8"), p.stem, profile="r3", title=False, file=str(p), base_dir=p.parent)
    inv = {d: v for v, ds in (merges or {}).items() for d in ds}
    out: dict = {}
    for d in c.devices:
        name = _k(d.name)
        if name not in vocab:
            name = next((v for v in vocab if name.startswith(v + "/") or name.startswith(v + ".")), name)
        name = inv.get(name, name)
        for net in d.pins.values():
            out.setdefault(_k(net), set()).add(name)
    return out


def port_sides(lay: Layout, net_devices: dict | None = None) -> dict:
    """{net: {sides}} of drawn ports. With net membership (preferred), a port's side is where its anchor lies relative
    to the devices the net connects ('the input enters from the left'): left of all of them, right of all, else above
    or below all, else interior; tolerance 0.1 device pitch. Without it, the side within the extent of all devices."""
    if not lay.ports or len(lay.centers) < 2:
        return {}
    eps = 0.1 * pitch(lay.centers)
    xs = [p[0] for p in lay.centers.values()]
    ys = [p[1] for p in lay.centers.values()]
    X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
    out = {}
    for net, anchors in lay.ports.items():
        devs = [lay.centers[d] for d in (net_devices or {}).get(net, ()) if d in lay.centers]
        sides = set()
        for (x, y) in anchors:
            if devs:
                dx = [p[0] for p in devs]
                dy = [p[1] for p in devs]
                if x < min(dx) - eps:
                    sides.add("left")
                elif x > max(dx) + eps:
                    sides.add("right")
                elif y < min(dy) - eps:
                    sides.add("top")
                elif y > max(dy) + eps:
                    sides.add("bottom")
                else:
                    sides.add("interior")
                continue
            w, h = max(X1 - X0, 1e-6), max(Y1 - Y0, 1e-6)
            u, v = (x - X0) / w, (y - Y0) / h
            cand = []
            if u <= SIDE_LO:
                cand.append((u - SIDE_LO, "left"))
            if u >= SIDE_HI:
                cand.append((SIDE_HI - u, "right"))
            if v <= SIDE_LO:
                cand.append((v - SIDE_LO, "top"))
            if v >= SIDE_HI:
                cand.append((SIDE_HI - v, "bottom"))
            sides.add(min(cand)[1] if cand else "interior")
        out[net] = sides
    return out


PASSIVE_KINDS = ("res", "cap", "ind")


def _mirrored_pair(gen: Layout, a: str, b: str, axis: str, tol: float, ends_free: bool = False) -> tuple:
    """(is_mirrored, axis_coordinate) of devices a, b in a layout. With pin geometry: every common pin role reflects
    about one axis line (vertical axis: equal y, x_a + x_b constant; horizontal axis: equal x, y_a + y_b constant).
    Without pins (annotation layouts): same row/column within tol and opposite gate sides (MOS) or any (passives).
    ends_free (round 7): a two-terminal passive looks the same with its ends swapped, so a reflection that maps one
    end of a onto the other end of b is a mirror image too (as the centre-only annotation test already accepts)."""
    pa, pb = gen.pins.get(a), gen.pins.get(b)
    if pa and pb and ends_free and gen.kinds.get(a) in PASSIVE_KINDS and gen.kinds.get(b) in PASSIVE_KINDS \
            and set(pb) >= {"p", "n"}:
        ok, ax = _mirrored_pair(gen, a, b, axis, tol)
        if ok:
            return ok, ax
        swapped = Layout(centers=gen.centers, kinds=gen.kinds, gate_side=gen.gate_side,
                         source_toward=gen.source_toward, pins={a: pa, b: {**pb, "p": pb["n"], "n": pb["p"]}})
        return _mirrored_pair(swapped, a, b, axis, tol)
    if pa and pb:
        roles = sorted(set(pa) & set(pb) - {"b"})
        if not roles:
            return False, None
        if axis == "vertical":
            if any(abs(pa[r][1] - pb[r][1]) > tol for r in roles):
                return False, None
            sums = [pa[r][0] + pb[r][0] for r in roles]
        else:
            if any(abs(pa[r][0] - pb[r][0]) > tol for r in roles):
                return False, None
            sums = [pa[r][1] + pb[r][1] for r in roles]
        if max(sums) - min(sums) > 2 * tol:
            return False, None
        if axis == "vertical" and len(roles) >= 2 and all(abs(pa[r][0] - pb[r][0]) <= tol for r in roles):
            return False, None                     # coincident, not mirrored
        return True, sum(sums) / len(sums) / 2
    ca, cb = gen.centers.get(a), gen.centers.get(b)
    if ca is None or cb is None:
        return False, None
    if axis == "vertical":
        ok = abs(ca[1] - cb[1]) <= tol and abs(ca[0] - cb[0]) > tol
        ga, gb = gen.gate_side.get(a), gen.gate_side.get(b)
        sa, sb = gen.source_toward.get(a), gen.source_toward.get(b)
        if ok and ga and gb and {ga, gb} <= {"left", "right"}:
            ok = ga != gb
        elif ok and sa and sb and {sa, sb} <= {"left", "right"}:
            ok = sa != sb                          # a left/right mirror flips a horizontal channel (switch glyphs)
        return ok, (ca[0] + cb[0]) / 2 if ok else None
    ok = abs(ca[0] - cb[0]) <= tol and abs(ca[1] - cb[1]) > tol
    sa, sb = gen.source_toward.get(a), gen.source_toward.get(b)
    if ok and gen.kinds.get(a) in ("nmos", "pmos", "npn", "pnp") and sa and sb:
        # a top/bottom mirror flips a vertical channel (up <-> down) and keeps a horizontal one (switch glyphs)
        ok = ({sa, sb} == {"up", "down"}) if {sa, sb} <= {"up", "down"} else (sa == sb)
    return ok, (ca[1] + cb[1]) / 2 if ok else None


# ----------------------------------------------------------------------------------------------- scoring
def mirror_layout(lay: Layout) -> Layout:
    """Global left/right mirror image of a layout (x negated; gate sides and horizontal channels swap)."""
    def fx(p):
        return (-p[0], p[1])
    sw = {"left": "right", "right": "left"}
    return Layout(centers={k: fx(v) for k, v in lay.centers.items()}, kinds=lay.kinds,
                  gate_side={k: sw.get(v, v) for k, v in lay.gate_side.items()},
                  source_toward={k: sw.get(v, v) for k, v in lay.source_toward.items()},
                  pins={k: {r: fx(p) for r, p in d.items()} for k, d in lay.pins.items()},
                  ports={k: [fx(p) for p in v] for k, v in lay.ports.items()}, label_nets=lay.label_nets,
                  abstracted=lay.abstracted, source=lay.source)


def score(gen: Layout, ref: Reference, aligned: bool = False, mirror_invariant: bool = True) -> dict:
    """Designer-fidelity terms of `gen` against `ref` (undefined terms are None). A global left/right mirror is a free
    presentation choice for a drawing (tau_x is already taken as |tau_x|), so by default every term is evaluated on
    the drawing and on its mirror image and the orientation with the higher DF is reported; `DF_strict` and
    `port_side_strict` keep the values of the drawing as delivered."""
    g = gen if aligned else align_to_reference(gen, ref)
    s0 = _score_once(g, ref)
    if not mirror_invariant or s0.get("DF") is None:
        return s0 | {"DF_strict": s0.get("DF"), "port_side_strict": s0.get("port_side"), "mirror_chosen": False}
    s1 = _score_once(mirror_layout(g), ref)
    best, flag = (s1, True) if (s1.get("DF") or -9) > (s0.get("DF") or -9) + 1e-12 else (s0, False)
    return best | {"DF_strict": s0.get("DF"), "port_side_strict": s0.get("port_side"), "mirror_chosen": flag}


def _score_once(g: Layout, ref: Reference) -> dict:
    """Terms of an aligned layout in its given orientation."""
    rc = ref.layout.centers
    common = sorted(set(g.centers) & set(rc))
    out = {"n_ref": len(rc), "n_common": len(common), "coverage": len(common) / max(1, len(rc))}
    if len(common) < 2:
        return out | {k: None for k in DF_TERMS + ("DF", "DF_pos")}
    gc = {k: g.centers[k] for k in common}
    rcc = {k: rc[k] for k in common}
    pg, pr = pitch(gc), pitch(rcc)
    for axis, key in ((0, "x"), (1, "y")):
        gr = cluster_ranks({k: v[axis] / pg for k, v in gc.items()}, TIE)
        rr = cluster_ranks({k: v[axis] / pr for k, v in rcc.items()}, TIE)
        t, n = kendall_tau_b([gr[k] for k in common], [rr[k] for k in common])
        out[f"tau_{key}"] = t
        name = "ari_col" if axis == 0 else "ari_row"
        out[name] = adjusted_rand_index([gr[k] for k in common], [rr[k] for k in common])
    out["tau_x_inv"] = abs(out["tau_x"]) if out["tau_x"] is not None else None

    # mirror pairs: recall of designer pairs with the designer's axis orientation, precision over generated mirrored
    # pairs among devices of designer pairs' kinds; coaxiality of pairs that share one designer axis
    tol_px = 0.15 * pg
    gold = [(a, b, ax, c) for a, b, ax, c in ref.pairs if a in g.centers and b in g.centers]
    hit, axes = 0, {}
    for a, b, ax, c in gold:
        ok, gax = _mirrored_pair(g, a, b, ax, max(tol_px, 5.0), ends_free=True)    # round 7 metric fix
        hit += ok
        if ok:
            axes.setdefault((ax, round(float(c), 0) if c is not None else None), []).append(gax)
    pred = set()
    elig = sorted(d for d in common if g.kinds.get(d) in ("nmos", "pmos", "npn", "pnp"))
    for a, b in combinations(elig, 2):
        if g.kinds.get(a) != g.kinds.get(b):
            continue
        for ax in ("vertical", "horizontal"):
            if _mirrored_pair(g, a, b, ax, max(tol_px, 5.0), ends_free=True)[0]:
                pred.add(frozenset((a, b)))
                break
    goldset = {frozenset((a, b)) for a, b, _, _ in gold}
    if goldset or pred:
        tp = len(goldset & pred)
        prec = tp / len(pred) if pred else 0.0
        rec = hit / len(goldset) if goldset else 0.0
        out["pair_recall"] = rec if goldset else None
        out["pair_precision"] = prec if pred else None
        out["pair_f1"] = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    else:
        out["pair_recall"] = out["pair_precision"] = out["pair_f1"] = None
    co = [max(v) - min(v) <= 2 * max(tol_px, 5.0) for v in axes.values() if len(v) >= 2]
    out["coaxial"] = sum(co) / len(co) if co else None

    # port sides (same rule on both drawings: side relative to the devices the net connects)
    gs_ = port_sides(Layout(centers=g.centers, ports=g.ports), ref.net_devices)
    rs = {n: s - {"interior"} for n, s in ref.port_sides.items() if s - {"interior"}}
    out["n_ports_ref"] = len(rs)
    out["port_side"] = (sum(bool(gs_.get(n, set()) & rs[n]) for n in rs) / len(rs)) if rs else None

    # label nets (designer label-only nets vs generated label nets)
    rl, gl = ref.layout.label_nets, g.label_nets - ref.rails
    if ref.net_devices:
        # round 7 (metric fix): a net that touches no device the reference draws (an official drawing that omits part
        # of the netlist) has no presentation to compare with: it is left out, as positions are compared only on the
        # devices both drawings show (an abstract symbol stands for the devices it merges)
        drawn = set(ref.layout.centers) | {m for v, ms in (ref.merges or {}).items() if v in ref.layout.centers
                                           for m in ms}
        gl = {n for n in gl if set(ref.net_devices.get(n, ())) & drawn}
    if rl or gl:
        tp = len(rl & gl)
        p = tp / len(gl) if gl else 1.0
        r = tp / len(rl) if rl else 1.0
        out["label_f1"] = 2 * p * r / (p + r) if (p + r) else 0.0
        out["label_tp"], out["label_fp"], out["label_fn"] = tp, len(gl - rl), len(rl - gl)
    else:
        out["label_f1"] = None

    # functional groups: arrangement of group centroids (tau on centroids, x reflection-invariant) and contiguity
    gcent, rcent = {}, {}
    for name, devs in ref.groups:
        dd = [d for d in devs if d in gc]
        if dd:
            gcent[name] = _centroid([gc[d] for d in dd])
            rcent[name] = _centroid([rcc[d] for d in dd])
    if len(gcent) >= 2:
        names = sorted(gcent)
        vals = []
        for axis in (0, 1):
            t, _ = kendall_tau_b([gcent[n][axis] for n in names], [rcent[n][axis] for n in names])
            if t is not None:
                vals.append(abs(t) if axis == 0 else t)
        out["group_tau"] = sum(vals) / len(vals) if vals else None
    else:
        out["group_tau"] = None
    out["group_contiguity"] = _contiguity(gc, ref.groups)
    out["ref_group_contiguity"] = _contiguity(rcc, ref.groups)

    # abstraction (reference abstract symbols reproduced as one symbol)
    out["abstraction"] = (len(g.abstracted & set(ref.abstract_kinds)) / len(ref.abstract_kinds)
                          if ref.abstract_kinds else None)

    pos = [out[k] for k in POS_TERMS if out.get(k) is not None]
    allv = [out[k] for k in DF_TERMS if out.get(k) is not None]
    out["DF_pos"] = sum(pos) / len(pos) if pos else None
    out["DF"] = sum(allv) / len(allv) if allv else None
    return out


def _contiguity(centers: dict, groups) -> float | None:
    """Share of groups (>= 2 drawn members) whose member bounding box contains no centre of a non-member device."""
    ok = tot = 0
    for _, devs in groups:
        dd = [d for d in devs if d in centers]
        if len(dd) < 2:
            continue
        xs = [centers[d][0] for d in dd]
        ys = [centers[d][1] for d in dd]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        others = [c for n, c in centers.items() if n not in dd]
        tot += 1
        ok += not any(x0 < c[0] < x1 and y0 < c[1] < y1 for c in others)
    return ok / tot if tot else None


# ----------------------------------------------------------------------------------------------- baselines
def content_free(ref: Reference, n_random: int = 200, seed: int = 0) -> dict:
    """Mean DF_pos of content-free layouts over the reference's own devices: random permutation of the reference's
    own slots (exact chance level of every order/grouping term), and a near-square grid in netlist order."""
    names = sorted(ref.layout.centers)
    slots = [ref.layout.centers[n] for n in names]
    rng = random.Random(seed)
    acc = {k: [] for k in POS_TERMS + ("DF_pos",)}
    for _ in range(n_random):
        perm = names[:]
        rng.shuffle(perm)
        s = score(Layout(centers=dict(zip(perm, slots))), ref, aligned=True)
        for k in acc:
            if s.get(k) is not None:
                acc[k].append(s[k])
    out = {f"random_slots_{k}": (sum(v) / len(v) if v else None) for k, v in acc.items()}
    w = max(1, math.ceil(math.sqrt(len(names))))
    grid = {d: ((i % w) * 100.0, (i // w) * 100.0) for i, d in enumerate(names)}
    s = score(Layout(centers=grid), ref, aligned=True)
    out.update({f"grid_{k}": s.get(k) for k in POS_TERMS + ("DF_pos",)})
    return out


__all__ = ["DEV", "TEST", "reference_paths", "Layout", "Reference", "load_reference", "layout_from_schematic", "layout_from_drawio",
           "layout_from_annotation", "align_to_reference", "score", "mirror_layout", "rename_layout", "content_free", "pitch", "cluster_ranks",
           "port_sides", "DF_TERMS", "POS_TERMS"]
