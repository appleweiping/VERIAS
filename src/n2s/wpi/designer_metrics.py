"""Implementation of n2s.designer_metrics (WP-I); import it from n2s.designer_metrics (or n2s.metrics, WP-K).

Designer-agreement metrics (WP-I; I8 §4.7-4.8; plan §2.5 #20: implemented here, re-exported by metrics.py (WP-K);
ROUND3_DECISIONS.md §2: designer agreement (tau-b, mirrored-pair F1 against designer drawings and ALIGN constraints) is
a pre-registered primary outcome; METHOD_V3 §4.1 tau / MP).

  order_agreement(sch, ref, tol=5)       Kendall tau-b per axis on quantized coordinates; exact own-slot null E = 0
  ref_agree_kappa(sch, ref, n_perm, seed) legacy ref_agree with its own-slot chance and kappa (continuity only)
  grouping_ari(sch, ref, axis, tol)      row / column grouping ARI (pure Python, no scikit-learn)
  pin_coords(sch)                        {device: {pin role: (x, y)}} from the drawn geometry
  mirror_pairs_from_pins(pins, kinds, tol) mirrored pairs by pin geometry (reflection about a common axis), matched
  position_pairs(pins, kinds, tol)       position symmetry of 2-terminal devices (reported separately, I8 §4.7 c)
  pair_f1(pred, gold)                    precision / recall / F1 of unordered device pairs (MP outcome)
  terminal_order_agreement(gen, ref, tol) vertical order of terminal pairs by pin identity; bulk excluded; no roles
  label_decisions(sch) / label_f1(pred, gold)  label-style decisions and F1
  conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None)  convention compliance against gold structures

Provenance rule (I8 E3): nothing in this module imports or calls a generator component (recognize, classify_port,
upper_lower, place, realize, agent). Truth comes from the reference drawing, from supplied gold structures, or from the
device kind and the typed rails of the netlist. The legacy convention score (gt=None) is delegated to metrics.py and is
reported only as `convention_score_internal` (plan §2.5 #16).

Every agreement metric accepts `name_map` (generated device name -> reference device name), so drawings of a
renamed/renumbered condition (C-raw, C-anon) are scored through the condition's rename map (METHOD_V3 §7.1 WP-I).
Content-free baselines (random grid, export order, name order, default orientation) are produced by
`content_free_layouts` / `default_orientation_pins` and scored with the same functions.
"""
from __future__ import annotations

import math
import random
from itertools import combinations

from ..netlist import is_ground, is_supply

EPS = 1.0          # same tolerance as metrics.EPS for convention rules
MIRROR_KINDS = frozenset({"nmos", "pmos", "npn", "pnp"})
TWO_TERMINAL_KINDS = frozenset({"res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs"})
BULK_ROLE = "b"
MOS_KINDS = frozenset({"nmos", "pmos"})


# ----------------------------------------------------------------------------------------------- drawing access
def _dev_name(inst) -> str:
    return (inst.dev or inst.label or "").split(":")[0]


def dev_insts(sch) -> dict:
    """{device name: Inst} of the drawn devices (same key rule as metrics._dev_insts)."""
    out = {}
    for i in sch.insts.values():
        if i.role == "device":
            out[_dev_name(i)] = i
    return out


def center(inst) -> tuple:
    x0, y0, x1, y1 = inst.bbox()
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def centers(sch, name_map: dict | None = None) -> dict:
    """{device name: (x, y)} of a drawing; `name_map` renames generated names into reference names."""
    nm = name_map or {}
    return {nm.get(k, k): center(v) for k, v in dev_insts(sch).items()}


def pin_coords(sch, name_map: dict | None = None) -> dict:
    """{device: {device pin role: (x, y)}} from the drawn geometry. Symbol pin roles are mapped to device roles through
    Inst.pin_map (generated drawings); readers that key symbol pins by device roles (LTspice, xschem) need no map."""
    nm = name_map or {}
    out = {}
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        name = nm.get(_dev_name(inst), _dev_name(inst))
        d = out.setdefault(name, {})
        pm = inst.pin_map or {}
        for srole in inst.sym.pins:
            role = pm.get(srole, srole)
            try:
                d[role] = tuple(float(v) for v in inst.pin_xy(srole))
            except (KeyError, TypeError, ValueError):
                continue
    return out


def device_kinds(sch, c=None, name_map: dict | None = None) -> dict:
    """{device: kind} from the circuit when given (authoritative), else from the drawn symbol name."""
    nm = name_map or {}
    if c is not None:
        return {d.name: d.kind for d in c.devices}
    out = {}
    for inst in sch.insts.values():
        if inst.role == "device":
            s = inst.sym.name.lower()
            k = next((k for k in ("nmos", "pmos", "npn", "pnp", "res", "cap", "ind", "diode", "vsrc", "isrc")
                      if s.startswith(k)), s)
            out[nm.get(_dev_name(inst), _dev_name(inst))] = k
    return out


# ----------------------------------------------------------------------------------------------- (a) Kendall tau-b
def _q(v: float, tol: float):
    return math.floor(v / tol + 0.5) if tol and tol > 0 else v


def _sign(v) -> int:
    return (v > 0) - (v < 0)


def kendall_tau_b(g: list, r: list):
    """Kendall tau-b of two equally long value lists. Returns (tau | None, n_pairs) where n_pairs counts the pairs that
    are untied in both lists. None when the reference list has no untied pair (skipped axis); 0.0 when only the
    generated list is all tied (I8 §4.7 a)."""
    n = len(g)
    if n < 2:
        return None, 0
    P = n * (n - 1) // 2
    C = D = Tg = Tr = 0
    for i in range(n):
        gi, ri = g[i], r[i]
        for j in range(i + 1, n):
            dg, dr = _sign(gi - g[j]), _sign(ri - r[j])
            if dg == 0:
                Tg += 1
            if dr == 0:
                Tr += 1
            if dg and dr:
                if dg == dr:
                    C += 1
                else:
                    D += 1
    if P - Tr == 0:
        return None, 0
    if P - Tg == 0:
        return 0.0, 0
    return (C - D) / math.sqrt((P - Tg) * (P - Tr)), C + D


def order_agreement_xy(gen: dict, ref: dict, tol: float = 5.0) -> dict:
    """tau-b per axis between two {device: (x, y)} maps (common devices only)."""
    common = sorted(set(gen) & set(ref))
    out = {"n_common": len(common)}
    for axis, key in ((0, "x"), (1, "y")):
        g = [_q(gen[k][axis], tol) for k in common]
        r = [_q(ref[k][axis], tol) for k in common]
        t, n = kendall_tau_b(g, r)
        out[f"tau_{key}"] = t
        out[f"n_pairs_{key}"] = n
    vals = [out[k] for k in ("tau_x", "tau_y") if out[k] is not None]
    out["tau"] = sum(vals) / len(vals) if vals else None
    return out


def order_agreement(sch, ref, tol: float = 5.0, name_map: dict | None = None) -> dict:
    """{'tau_x', 'tau_y', 'tau', 'n_pairs_x', 'n_pairs_y', 'n_common'}: Kendall tau-b of the device-centre order of `sch`
    against the reference drawing `ref`, per axis, on coordinates quantized to the `tol` grid; tau = mean of the defined
    axes. Under a uniform own-slot permutation of device names over the drawing's slots the expectation is exactly 0
    (the tie counts are invariant and every pair's sign is symmetric), for every method and circuit."""
    return order_agreement_xy(centers(sch, name_map), centers(ref), tol)


def own_slot_null(sch, ref, n_perm: int = 1000, seed: int = 0, tol: float = 5.0, name_map: dict | None = None) -> dict:
    """Own-slot permutation distribution of tau: device names permuted over this drawing's own slots. Returns the
    observed tau, the permutation mean (theory: 0) and the one-sided permutation p-value P(tau_perm >= tau_obs)."""
    gen = centers(sch, name_map)
    refc = centers(ref)
    obs = order_agreement_xy(gen, refc, tol)["tau"]
    names = sorted(gen)
    slots = [gen[k] for k in names]
    rng = random.Random(seed)
    vals = []
    for _ in range(n_perm):
        perm = names[:]
        rng.shuffle(perm)
        t = order_agreement_xy(dict(zip(perm, slots)), refc, tol)["tau"]
        if t is not None:
            vals.append(t)
    mean = sum(vals) / len(vals) if vals else None
    p = (1 + sum(v >= obs - 1e-12 for v in vals)) / (1 + len(vals)) if (vals and obs is not None) else None
    return {"tau": obs, "null_mean": mean, "p_perm": p, "n_perm": len(vals)}


# ----------------------------------------------------------------------------------------------- legacy ref_agree + kappa
def _ref_agree_xy(gen: dict, ref: dict, tol: float = 5.0) -> dict:
    """metrics.reference_agreement on {device: (x, y)} maps (identical semantics; continuity only)."""
    common = sorted(set(gen) & set(ref))
    out = {}
    for axis in (0, 1):
        ok = tot = 0
        for i, u in enumerate(common):
            for v in common[i + 1:]:
                dr = ref[u][axis] - ref[v][axis]
                if abs(dr) <= tol:
                    continue
                dg = gen[u][axis] - gen[v][axis]
                tot += 1
                ok += (dg > tol and dr > 0) or (dg < -tol and dr < 0)
        out["ref_agree_" + "xy"[axis]] = ok / tot if tot else None
    vals = [v for v in out.values() if v is not None]
    out["ref_agree"] = sum(vals) / len(vals) if vals else None
    return out


def ref_agree_kappa(sch, ref, n_perm: int = 1000, seed: int = 0, tol: float = 5.0, name_map: dict | None = None) -> dict:
    """Legacy ref_agree (metrics.reference_agreement) with its own-slot chance level (names permuted over this
    drawing's slots, `n_perm` draws) and kappa = (obs - chance) / (1 - chance). Reported only for continuity (I8 §4.7 a)."""
    gen = centers(sch, name_map)
    refc = centers(ref)
    obs = _ref_agree_xy(gen, refc, tol)
    names = sorted(gen)
    slots = [gen[k] for k in names]
    rng = random.Random(seed)
    acc = {"ref_agree": [], "ref_agree_x": [], "ref_agree_y": []}
    for _ in range(n_perm):
        perm = names[:]
        rng.shuffle(perm)
        r = _ref_agree_xy(dict(zip(perm, slots)), refc, tol)
        for k in acc:
            if r[k] is not None:
                acc[k].append(r[k])
    out = dict(obs)
    for k, vs in acc.items():
        ch = sum(vs) / len(vs) if vs else None
        out[f"{k}_chance"] = ch
        o = obs.get(k)
        out[f"{k}_kappa"] = ((o - ch) / (1 - ch)) if (o is not None and ch is not None and ch < 1) else None
    out["n_perm"] = n_perm
    return out


# ----------------------------------------------------------------------------------------------- (b) grouping ARI
def _groups_1d(vals: dict, tol: float) -> dict:
    """Single-linkage 1-D clustering: a new group starts where the gap to the previous sorted value exceeds tol."""
    order = sorted(vals.items(), key=lambda kv: (kv[1], kv[0]))
    lab, g, prev = {}, -1, None
    for k, v in order:
        if prev is None or v - prev > tol:
            g += 1
        lab[k] = g
        prev = v
    return lab


def _comb2(n: int) -> int:
    return n * (n - 1) // 2


def adjusted_rand_index(a: list, b: list):
    """ARI of two labelings of the same items (Hubert & Arabie). None for fewer than 2 items; for the degenerate case
    (expected index equals the maximum) 1.0 if the labelings agree, else 0.0 (as scikit-learn)."""
    n = len(a)
    if n < 2:
        return None
    cont: dict = {}
    for x, y in zip(a, b):
        cont[(x, y)] = cont.get((x, y), 0) + 1
    ra: dict = {}
    rb: dict = {}
    for (x, y), v in cont.items():
        ra[x] = ra.get(x, 0) + v
        rb[y] = rb.get(y, 0) + v
    s_ij = sum(_comb2(v) for v in cont.values())
    s_a = sum(_comb2(v) for v in ra.values())
    s_b = sum(_comb2(v) for v in rb.values())
    tot = _comb2(n)
    exp = s_a * s_b / tot
    mx = (s_a + s_b) / 2
    if mx == exp:
        return 1.0 if s_ij == mx else 0.0
    return (s_ij - exp) / (mx - exp)


def grouping_ari(sch, ref, axis: int, tol: float = 5.0, name_map: dict | None = None):
    """Row (axis=1: devices grouped by y) or column (axis=0: grouped by x) grouping agreement with the reference, as
    the adjusted Rand index over the common devices (expectation 0 under permutation by construction)."""
    gen = centers(sch, name_map)
    refc = centers(ref)
    common = sorted(set(gen) & set(refc))
    if len(common) < 2:
        return None
    lg = _groups_1d({k: gen[k][axis] for k in common}, tol)
    lr = _groups_1d({k: refc[k][axis] for k in common}, tol)
    return adjusted_rand_index([lg[k] for k in common], [lr[k] for k in common])


# ----------------------------------------------------------------------------------------------- (c) mirrored pairs
def _self_symmetric(p: dict, tol: float) -> bool:
    xs = [v[0] for v in p.values()]
    return (max(xs) - min(xs)) <= tol


def _mirrored(pa: dict, pb: dict, tol: float) -> bool:
    if set(pa) != set(pb) or not pa:
        return False
    sums = []
    for r in pa:
        if abs(pa[r][1] - pb[r][1]) > tol:
            return False
        sums.append(pa[r][0] + pb[r][0])
    return (max(sums) - min(sums)) <= 2 * tol


def _pair_distance(pa: dict, pb: dict) -> float:
    return sum(abs(pa[r][0] - pb[r][0]) for r in pa) / max(1, len(pa))


def _match(cands: list) -> set:
    """Greedy matching of scored candidate pairs [(score, a, b)], smallest score first (ties by name)."""
    used, out = set(), set()
    for _, a, b in sorted(cands):
        if a in used or b in used:
            continue
        used |= {a, b}
        out.add(frozenset((a, b)))
    return out


def mirror_pairs_from_pins(pins: dict, kinds: dict, tol: float = 5.0) -> set:
    """set[frozenset] of devices drawn as mirror images (I8 §4.7 c): a and b (same kind, same pin-role set, both of a
    kind whose pin pattern is not itself reflection-symmetric: MOS, BJT) are mirrored iff there is an x0 with
    |y_a(r) - y_b(r)| <= tol and |x_a(r) + x_b(r) - 2 x0| <= tol for every pin role r. Candidates are reduced to a
    matching by the smallest |x_a - x_b|. Pin coordinates come from the drawn geometry, so flipH, rotation + flipV and
    mirrored symbols are equivalent."""
    elig = sorted(d for d, p in pins.items()
                  if kinds.get(d) in MIRROR_KINDS and p and not _self_symmetric(p, tol))
    cands = []
    for a, b in combinations(elig, 2):
        if kinds.get(a) != kinds.get(b):
            continue
        if _mirrored(pins[a], pins[b], tol):
            cands.append((_pair_distance(pins[a], pins[b]), a, b))
    return _match(cands)


def position_pairs(pins: dict, kinds: dict, tol: float = 5.0) -> set:
    """Position symmetry of same-kind 2-terminal devices: centres on one row (|dy| <= tol), matched by the smallest
    |dx| (reported separately from pin-geometry mirroring, I8 §4.7 c)."""
    cen = {d: (sum(v[0] for v in p.values()) / len(p), sum(v[1] for v in p.values()) / len(p))
           for d, p in pins.items() if p and kinds.get(d) in TWO_TERMINAL_KINDS}
    cands = []
    for a, b in combinations(sorted(cen), 2):
        if kinds.get(a) == kinds.get(b) and abs(cen[a][1] - cen[b][1]) <= tol and abs(cen[a][0] - cen[b][0]) > tol:
            cands.append((abs(cen[a][0] - cen[b][0]), a, b))
    return _match(cands)


def _pairset(pairs) -> set:
    return {frozenset(p) for p in pairs if len(set(p)) == 2}


def pair_f1(pred, gold) -> dict:
    """Precision, recall and F1 of unordered device pairs (MP outcome, METHOD_V3 §4.1). Counts are returned so tables
    can pool micro-averages; F1 is None when both sets are empty (no evidence)."""
    p, g = _pairset(pred), _pairset(gold)
    tp = len(p & g)
    prec = tp / len(p) if p else None
    rec = tp / len(g) if g else None
    if not p and not g:
        f1 = None
    elif not p or not g:
        f1 = 0.0
    else:
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"tp": tp, "fp": len(p - g), "fn": len(g - p), "precision": prec, "recall": rec, "f1": f1}


def mirror_pair_f1(sch, gold_pairs, c=None, tol: float = 5.0, name_map: dict | None = None) -> dict:
    """MP: pin-geometry mirrored pairs of a generated drawing scored against gold pairs (ALIGN .const.json symmetry
    pairs, designer-mirrored pairs). Gold pairs are restricted to devices drawn in `sch`; `c` (the circuit whose names
    the drawing uses) gives the device kinds."""
    pins = pin_coords(sch, name_map)
    if c is not None:
        nm = name_map or {}
        kinds = {nm.get(d.name, d.name): d.kind for d in c.devices}
    else:
        kinds = device_kinds(sch, None, name_map)
    pred = mirror_pairs_from_pins(pins, kinds, tol)
    gold = {p for p in _pairset(gold_pairs) if p <= set(pins)}
    return pair_f1(pred, gold)


# ----------------------------------------------------------------------------------------------- (d) terminal order
def _is_mos_pins(p: dict) -> bool:
    return "g" in p and "d" in p and "s" in p


def terminal_order_agreement(pins_gen: dict, pins_ref: dict, tol: float = 5.0, kinds: dict | None = None,
                             name_map: dict | None = None):
    """Share of terminal pairs whose vertical order in the generated drawing equals the reference's (I8 §4.7 d). Every
    device present in both drawings and every unordered pair of its terminals, by pin identity (bulk excluded for MOS;
    a BJT's 'b' is its base), that is not level (|dy| <= tol) in the reference is counted; a pair that is level in the
    generated drawing counts as a disagreement. No recognizer role and no upper/lower rule. None without a counted pair."""
    nm = name_map or {}
    gen = {nm.get(k, k): v for k, v in pins_gen.items()}
    ok = tot = 0
    for dev in sorted(set(gen) & set(pins_ref)):
        pg, pr = gen[dev], pins_ref[dev]
        if kinds and dev in kinds:
            mos = kinds[dev] in MOS_KINDS
        else:
            mos = _is_mos_pins(pr)
        roles = sorted(r for r in set(pg) & set(pr) if not (mos and r == BULK_ROLE))
        for a, b in combinations(roles, 2):
            dr = pr[a][1] - pr[b][1]
            if abs(dr) <= tol:
                continue
            dg = pg[a][1] - pg[b][1]
            tot += 1
            ok += (dg > tol and dr > 0) or (dg < -tol and dr < 0)
    return ok / tot if tot else None


# ----------------------------------------------------------------------------------------------- (e) label style
def _rail(net: str, rails=None) -> bool:
    if rails is not None:
        return net in rails
    return is_ground(net) or is_supply(net)


def label_decisions(sch, min_labels: int = 2, rails=None) -> set:
    """Nets the drawing shows as labels in place of a wire: non-rail nets with >= `min_labels` net-label instances
    (I8 §4.5 designer label nets). `rails` (a set of net names) overrides the typed-rail rule."""
    cnt: dict = {}
    for i in sch.insts.values():
        if i.role == "netlabel" and i.net:
            cnt[i.net] = cnt.get(i.net, 0) + 1
    return {n for n, k in cnt.items() if k >= min_labels and not _rail(n, rails)}


def label_f1(pred: set, gold: set) -> tuple:
    """(precision, recall, F1) of label-net decisions. Empty prediction: precision 1; empty gold: recall 1; both empty:
    (1, 1, 1). Use label_counts for pooled micro-averages."""
    pred, gold = set(pred), set(gold)
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 1.0
    r = tp / len(gold) if gold else 1.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return (p, r, f1)


def label_counts(pred: set, gold: set) -> tuple:
    """(tp, fp, fn) for pooling label-style F1 over cells."""
    pred, gold = set(pred), set(gold)
    return (len(pred & gold), len(pred - gold), len(gold - pred))


# ----------------------------------------------------------------------------------------------- conventions vs gold
FLOW_TERMINALS = {"nmos": ("d", "s"), "pmos": ("s", "d"), "npn": ("c", "e"), "pnp": ("e", "c"), "diode": ("a", "k")}


def _gt_rails(c, gt: dict) -> tuple:
    """(supply set, ground set): gold rails when the ground truth declares them, else the circuit's declared interface
    rails, else the typed-rail name rule (an input fact, not a generator component)."""
    sup, gnd = set(), set()
    for n, role in ((gt or {}).get("rails") or {}).items():
        (gnd if role in ("ground", "gnd", "negsupply") else sup).add(n)
    for n, role in ((gt or {}).get("ports") or {}).items():
        if role in ("supply", "vdd"):
            sup.add(n)
        elif role in ("ground", "gnd"):
            gnd.add(n)
    iface = getattr(c, "interface", None)
    for n, rd in (getattr(iface, "rails", None) or {}).items():
        k = getattr(rd, "kind", "")
        if k == "supply":
            sup.add(n)
        elif k in ("ground", "negsupply"):
            gnd.add(n)
    nets = c.nets()
    if not sup:
        sup = {n for n in nets if is_supply(n)}
    if not gnd:
        gnd = {n for n in nets if is_ground(n)}
    return sup, gnd


def flow_terminals(d, sup: set, gnd: set):
    """(upper net, lower net) of a device from its kind and the rails only: MOS/BJT/diode by terminal semantics, a
    two-terminal passive or source only when exactly one end is on a rail. None if undefined."""
    if d.kind in FLOW_TERMINALS:
        a, b = FLOW_TERMINALS[d.kind]
        if a in d.pins and b in d.pins:
            up, lo = d.pins[a], d.pins[b]
            if up in gnd or lo in sup:
                up, lo = lo, up
            return up, lo
        return None
    if d.kind in TWO_TERMINAL_KINDS and len(d.pins) >= 2:
        n1, n2 = list(d.pins.values())[:2]
        r1 = "s" if n1 in sup else "g" if n1 in gnd else None
        r2 = "s" if n2 in sup else "g" if n2 in gnd else None
        if r1 and not r2:
            return (n1, n2) if r1 == "s" else (n2, n1)
        if r2 and not r1:
            return (n2, n1) if r2 == "s" else (n1, n2)
    return None


def conventions_gt(sch, c, gt: dict, ext=None, netmap=None, tol: float = 5.0) -> dict:
    """Convention compliance on the drawn geometry against supplied gold (I8 §4.8 designer compliance): gold ports
    (`gt['ports']`: net -> in|out|bias|...), gold rails (`gt['rails']`), gold structures
    (`gt['structures']`: mirror_pairs, diff_pairs, sym_pairs). Calls no generator component."""
    di = dev_insts(sch)
    sup, gnd = _gt_rails(c, gt)
    res = {"name_coverage": sum(1 for d in c.devices if d.name in di) / max(1, len(c.devices)), "gt": True}
    pos: dict = {}
    if ext is not None and netmap is not None:
        for e in ext.devices:
            inst = sch.insts.get(e.params.get("inst"))
            if inst is None:
                continue
            for role, en in e.pins.items():
                if role in inst.sym.pins and en in netmap:
                    pos.setdefault(e.name, {}).setdefault(netmap[en], []).append(inst.pin_xy(role))
    else:
        for d in c.devices:
            inst = di.get(d.name)
            if inst is None:
                continue
            inv = {v: k for k, v in (inst.pin_map or {}).items()}
            for role, net in d.pins.items():
                srole = inv.get(role, role)
                if srole in inst.sym.pins:
                    pos.setdefault(d.name, {}).setdefault(net, []).append(inst.pin_xy(srole))

    def y_of(dev, net):
        pts = pos.get(dev, {}).get(net)
        return min(p[1] for p in pts) if pts else None

    def x_of(dev, net):
        pts = pos.get(dev, {}).get(net)
        return pts[0][0] if pts else None

    ft = {d.name: flow_terminals(d, sup, gnd) for d in c.devices}
    ok = tot = 0
    for d in c.devices:
        ul = ft[d.name]
        if ul is None or d.name not in pos or ul[0] == ul[1]:
            continue
        ya, yb = y_of(d.name, ul[0]), y_of(d.name, ul[1])
        if ya is None or yb is None:
            continue
        tot += 1
        ok += ya < yb - EPS
    res["flow_down"] = ok / tot if tot else None

    ok = tot = 0
    pm = [d for d in c.devices if d.kind == "pmos"]
    nm_ = [d for d in c.devices if d.kind == "nmos"]
    for p in pm:
        for n in nm_:
            if p.pins.get("d") == n.pins.get("d") and p.name in di and n.name in di:
                tot += 1
                ok += center(di[p.name])[1] < center(di[n.name])[1] - EPS
    res["pmos_above_nmos"] = ok / tot if tot else None

    ok = tot = 0
    for d in c.devices:
        inst = di.get(d.name)
        if inst is None or d.name not in pos:
            continue
        cy = center(inst)[1]
        nets = {n for r, n in d.pins.items() if not (d.kind in MOS_KINDS and r == BULK_ROLE)}
        for net in nets:
            for (_, y) in pos[d.name].get(net, []):
                if net in sup:
                    tot += 1
                    ok += y <= cy + EPS
                elif net in gnd:
                    tot += 1
                    ok += y >= cy - EPS
    res["rail_orientation"] = ok / tot if tot else None

    st = (gt or {}).get("structures") or {}
    gold_pairs = set()
    for key in ("mirror_pairs", "diff_pairs", "sym_pairs", "symmetry_pairs"):
        gold_pairs |= _pairset(tuple(p) for p in st.get(key, []) or [])
    pins = pin_coords(sch)
    kinds = {d.name: d.kind for d in c.devices}
    ok = tot = 0
    for pr in sorted(gold_pairs, key=sorted):
        a, b = sorted(pr)
        if a not in pins or b not in pins:
            continue
        tot += 1
        if kinds.get(a) in MIRROR_KINDS:
            ok += _mirrored(pins[a], pins[b], tol)
        else:
            (xa, ya), (xb, yb) = center(di[a]), center(di[b])
            ok += abs(ya - yb) <= tol and abs(xa - xb) > tol
    res["symmetry"] = ok / tot if tot else None

    ok = tot = 0
    above: dict = {}
    below: dict = {}
    for d in c.devices:
        ul = ft[d.name]
        if ul is None:
            continue
        below.setdefault(ul[0], []).append(d)
        above.setdefault(ul[1], []).append(d)
    for net, tops in above.items():
        bots = below.get(net, [])
        if len(tops) == 1 and len(bots) == 1 and net not in sup and net not in gnd:
            xt, xb = x_of(tops[0].name, net), x_of(bots[0].name, net)
            if xt is None or xb is None:
                continue
            tot += 1
            ok += abs(xt - xb) <= EPS
    res["stack_aligned"] = ok / tot if tot else None

    ports = (gt or {}).get("ports") or {}

    def net_x(net):
        xs = [center(di[d.name])[0] for d in c.devices if net in d.pins.values() and d.name in di]
        return sum(xs) / len(xs) if xs else None
    ins = sorted(n for n, r in ports.items() if r == "in")
    outs = sorted(n for n, r in ports.items() if r == "out")
    ok = tot = 0
    for i in ins:
        for o in outs:
            xi, xo = net_x(i), net_x(o)
            if xi is None or xo is None:
                continue
            tot += 1
            ok += xi <= xo + EPS
    res["signal_flow"] = ok / tot if tot else None
    return res


def conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None) -> dict:
    """Convention compliance. With `gt` the rules are evaluated against gold ports/rails/structures and no generator
    component is called (I8 E3); without it the legacy round-2 score of metrics.py is returned unchanged (reported as
    `convention_score_internal` only)."""
    if gt is not None:
        return conventions_gt(sch, c, gt, ext=ext, netmap=netmap)
    from .. import metrics as _m
    legacy = getattr(_m, "conventions_r2", None) or getattr(_m, "conventions", None)
    if legacy is None or legacy is conventions:
        raise RuntimeError("legacy conventions (metrics.conventions_r2) not available; pass gt= for gold evaluation")
    return legacy(sch, c, st, ext=ext, netmap=netmap)


# ----------------------------------------------------------------------------------------------- content-free baselines
def content_free_layouts(names: list, seed: int = 0, pitch: float = 100.0) -> dict:
    """Content-free baseline arrangements of the given devices as {baseline: {device: (x, y)}} (I8 §4.7): a random
    grid, the export order and the name order in a near-square grid, and the export order in one row. `names` must be
    in export (netlist, unshuffled) order."""
    n = len(names)
    w = max(1, math.ceil(math.sqrt(n)))

    def grid(order):
        return {d: ((k % w) * pitch, (k // w) * pitch) for k, d in enumerate(order)}
    rnd = list(names)
    random.Random(seed).shuffle(rnd)
    return {"random_grid": grid(rnd), "export_order": grid(list(names)), "name_order": grid(sorted(names)),
            "export_row": {d: (k * pitch, 0.0) for k, d in enumerate(names)}}


def default_orientation_pins(pins_ref: dict, kinds: dict) -> dict:
    """Baseline for terminal-order agreement: every symbol in its default (unrotated) orientation at the reference
    position: nmos drain above source, pmos source above drain, npn collector above emitter, pnp emitter above
    collector, first terminal of any other device above the second."""
    out = {}
    for d, p in pins_ref.items():
        k = kinds.get(d)
        if not p:
            continue
        cx = sum(v[0] for v in p.values()) / len(p)
        cy = sum(v[1] for v in p.values()) / len(p)
        if k == "nmos":
            dy = {"d": -30, "g": 0, "s": 30, "b": 0}
        elif k == "pmos":
            dy = {"s": -30, "g": 0, "d": 30, "b": 0}
        elif k == "npn":
            dy = {"c": -30, "b": 0, "e": 30}
        elif k == "pnp":
            dy = {"e": -30, "b": 0, "c": 30}
        else:
            dy = {r: (-30 if i == 0 else 30 if i == 1 else 0) for i, r in enumerate(p)}
        out[d] = {r: (cx, cy + dy.get(r, 0)) for r in p}
    return out


__all__ = ["order_agreement", "order_agreement_xy", "kendall_tau_b", "own_slot_null", "ref_agree_kappa",
           "grouping_ari", "adjusted_rand_index", "pin_coords", "device_kinds", "mirror_pairs_from_pins",
           "position_pairs", "pair_f1", "mirror_pair_f1", "terminal_order_agreement", "label_decisions", "label_f1",
           "label_counts", "conventions", "conventions_gt", "flow_terminals", "content_free_layouts",
           "default_orientation_pins", "dev_insts", "center", "centers"]
