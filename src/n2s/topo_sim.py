"""Name- and layout-insensitive topology similarity, and dev-exemplar retrieval (round 7).

Similarity
----------
`topo_sim(a, b)` compares two circuits through their anonymous device-net graphs:

  * nodes: devices coloured by kind (nmos, pmos, npn, res, ..., a sub-circuit instance by its pin count) and nets
    coloured by rail class (ground / supply / signal, from the net name); names, values and drawing positions are
    ignored;
  * edges: device-net incidences labelled with the pin role (MOS drain and source merged, the two ends of a
    two-terminal part interchangeable, MOS bulk dropped because sources draw it inconsistently);
  * Weisfeiler-Lehman refinement: round k recolours every node by its round k-1 colour and the multiset of
    (edge label, neighbour colour) pairs;
  * the score is a weighted multiset Dice coefficient of the node colours at rounds 0, 1 and 2, weighted 0.2 / 0.3 /
    0.5:  Dice_k = 2 * sum_c min(A_k[c], B_k[c]) / (|A_k| + |B_k|).

This re-implements the rule analog-canvas publishes for its Gallery topology search (WL colour multiset Dice at rounds
0/1/2 with weights 0.2/0.3/0.5); the code is our own. Identical topologies score 1; any edit lowers the score.

Exemplars
---------
`exemplars(session, k)` returns the k DEV official drawings closest in topology, each as a compact slot grid
(device -> row, column, orientation code), its label nets and its port / marker sides, plus "analogous devices"
(devices of the exemplar and the session that share a unique round-2 colour, i.e. the same structural role).
Only pairs whose split is `dev` in `data/r7_bench/manifest.json` (and whose reference is exact) are ever returned:
the index is filtered against the manifest at load time and every result is checked again. Val and test references
are never read.

The dev index is `src/n2s/studio/knowledge/dev_exemplars.json.gz` (written by `scripts/r7/learn_conventions.py`);
without it the index is built from the dev references in `data/external/r7_bench/` on first use (a few seconds).
"""
from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/r7_bench/manifest.json"
BENCH = ROOT / "data/external/r7_bench"
INDEX = Path(__file__).resolve().parent / "studio" / "knowledge" / "dev_exemplars.json.gz"

WEIGHTS = (0.2, 0.3, 0.5)          # rounds 0, 1, 2
ROUNDS = len(WEIGHTS) - 1
TIE = 0.35                          # row / column gap in device pitches (as the DF-X metric)


# ============================================================================ graph and WL colours
def _h(s: str) -> str:
    return hashlib.blake2b(s.encode(), digest_size=4).hexdigest()


def _net_class(net: str) -> str:
    from .netlist import is_ground_by_name, is_supply_by_name

    if is_ground_by_name(net or ""):
        return "gnd"
    if is_supply_by_name(net or ""):
        return "vdd"
    return "sig"


def _role(kind: str, role: str, pos: int) -> str:
    if kind in ("nmos", "pmos", "njfet", "pjfet") and role in ("d", "s"):
        return "ds"
    if kind in ("res", "cap", "ind") or (kind == "switch" and role in ("p", "n")):
        return "t"
    if kind == "subckt":
        return f"x{pos}"        # sub-circuit pins: the position, never the (name-bearing) pin name
    return role


def _dev_label(d) -> str:
    if d.kind == "subckt":
        return f"D:subckt{len(d.pins)}"
    return f"D:{d.kind}"


def _as_circuit(obj):
    """Circuit from a Circuit, a Session (its .circuit), a Drawing (its own connectivity) or SPICE text."""
    from .drawing import Drawing
    from .netlist import Circuit

    if isinstance(obj, Circuit):
        return obj
    if isinstance(obj, Drawing):
        return obj.to_circuit()
    if isinstance(obj, str):
        from .bench7 import load_design
        return load_design(obj, "circuit", flatten=False)
    c = getattr(obj, "circuit", None)
    if c is not None:
        return c
    raise TypeError(f"cannot read a circuit from {type(obj).__name__}")


@dataclass
class Signature:
    """WL colour multisets of one circuit (rounds 0..ROUNDS) and each device's last-round colour."""
    rounds: list = field(default_factory=list)          # [Counter(colour -> count)] per round
    dev_colors: dict = field(default_factory=dict)      # device name -> last-round colour
    n_dev: int = 0

    def to_dict(self) -> dict:
        return {"r": [dict(c) for c in self.rounds], "dc": self.dev_colors, "n": self.n_dev}

    @classmethod
    def from_dict(cls, d: dict) -> "Signature":
        return cls([Counter(r) for r in d["r"]], dict(d.get("dc") or {}), int(d.get("n", 0)))


def signature(obj, rounds: int = ROUNDS) -> Signature:
    """WL signature of a circuit-like object (see `_as_circuit`); a Signature is returned unchanged."""
    if isinstance(obj, Signature):
        return obj
    c = _as_circuit(obj)
    adj: dict = {}
    col: dict = {}
    for i, d in enumerate(c.devices):
        dn = ("d", i)
        col[dn] = _dev_label(d)
        adj.setdefault(dn, [])
        for pos, (role, net) in enumerate(d.pins.items()):
            if not net:
                continue
            if d.kind in ("nmos", "pmos") and role == "b":
                continue
            nn = ("n", net)
            if nn not in col:
                col[nn] = f"N:{_net_class(net)}"
                adj[nn] = []
            lab = _role(d.kind, role, pos)
            adj[dn].append((lab, nn))
            adj[nn].append((lab, dn))
    hist = [Counter(col.values())]
    for _ in range(rounds):
        new = {}
        for v, c0 in col.items():
            nb = sorted(f"{lab}>{col[u]}" for lab, u in adj[v])
            new[v] = _h(c0 + "|" + ",".join(nb))
        col = new
        hist.append(Counter(col.values()))
    devs = {d.name: col[("d", i)] for i, d in enumerate(c.devices)}
    return Signature(hist, devs, len(c.devices))


def _dice(a: Counter, b: Counter) -> float:
    na, nb = sum(a.values()), sum(b.values())
    if na + nb == 0:
        return 1.0
    inter = sum(min(v, b.get(k, 0)) for k, v in a.items())
    return 2.0 * inter / (na + nb)


def topo_sim(a, b, weights=WEIGHTS) -> float:
    """Weighted WL multiset Dice similarity in [0, 1] of two circuit-like objects (Circuit, Session, Drawing,
    SPICE text or Signature). 1 for identical topologies regardless of names, values and drawing."""
    sa, sb = signature(a, len(weights) - 1), signature(b, len(weights) - 1)
    return float(sum(w * _dice(sa.rounds[k], sb.rounds[k]) for k, w in enumerate(weights)))


def analogous(sa: Signature, sb: Signature) -> list[tuple[list, list]]:
    """Device groups of two circuits with the same last-round colour and the same multiplicity: each group is one
    structural role ([devices of a], [devices of b]); singletons are one-to-one analogues."""
    ga: dict = {}
    gb: dict = {}
    for d, c in sa.dev_colors.items():
        ga.setdefault(c, []).append(d)
    for d, c in sb.dev_colors.items():
        gb.setdefault(c, []).append(d)
    out = []
    for c, xs in ga.items():
        ys = gb.get(c)
        if ys and len(ys) == len(xs):
            out.append((sorted(xs), sorted(ys)))
    out.sort(key=lambda t: (len(t[0]), t[0]))
    return out


# ============================================================================ dev slot grids
def orient_code(dev) -> str:
    """Compact orientation of a drawn device: MOS 'gL dU' (gate side, drain up/down), BJT 'bL cU', two-terminal
    'V'/'H' with the upper/left pin role ('V:p'), '' when unknown."""
    from .drawing import orientation_descriptor

    o = orientation_descriptor(dev)
    if "gate" in o:
        g, dr = o.get("gate") or "?", o.get("drain") or "?"
        if dev.kind in ("npn", "pnp"):
            return f"b{g} c{dr}"
        return f"g{g} d{dr}"
    if "axis" in o:
        return f"{o['axis']}:{o['first']}"
    return ""


def slot_grid(dr) -> dict:
    """Device -> [row, col, kind, orientation code] of a drawing (rows / columns: single-linkage clusters of the
    pitch-normalised device centres, gap 0.35 pitch, as in DF-X), plus its label nets and port / marker sides."""
    from .drawcheck import resolve_nets
    from .drawing import label_nets
    from .fidelity import _extent, _side, cluster_ranks, pitch

    try:
        rr, rep = resolve_nets(dr)
    except Exception:  # noqa: BLE001 - an unresolvable drawing still has a grid
        rr, rep = dr, {"complete": False}
    cen = {n: d.center() for n, d in rr.devices.items()}
    p = pitch(cen, fallback=6.0 * (rr.unit or 10.0)) if cen else 1.0
    rows = cluster_ranks({n: c[1] / p for n, c in cen.items()}, TIE) if cen else {}
    cols = cluster_ranks({n: c[0] / p for n, c in cen.items()}, TIE) if cen else {}
    grid = {n: [rows[n], cols[n], d.kind, orient_code(d)] for n, d in rr.devices.items()}
    lnets = sorted(label_nets(rr)) if rep.get("complete") else []
    ext = _extent(cen, p) if cen else (0.0, 0.0, 1.0, 1.0)
    sides: dict = {}
    for lab in rr.labels:
        if lab.net and lab.kind in ("port", "power", "ground"):
            sides.setdefault(lab.net, set()).add(_side(lab.x, lab.y, ext))
    return {"grid": grid, "label_nets": lnets,
            "port_sides": {n: "".join(sorted(s)) for n, s in sorted(sides.items())}}


# ============================================================================ the dev index
_MAN: dict = {}


def dev_ids(manifest_path=None, exact_only: bool = True) -> dict:
    """{pair id: manifest row} of the dev split (exact references only by default). Cached per process and
    manifest file state (path, size, mtime)."""
    p = Path(manifest_path or MANIFEST)
    st = p.stat()
    key = (str(p), st.st_size, st.st_mtime_ns, exact_only)
    if key not in _MAN:
        man = json.loads(p.read_text())
        _MAN.clear()
        _MAN[key] = {r["id"]: r for r in man["pairs"]
                     if r.get("split") == "dev" and (not exact_only or r.get("reference") == "exact")}
    return _MAN[key]


def index_entry(pid: str, row: dict, bench=None) -> dict:
    """One dev pair's index entry: WL signature of its input netlist, its official drawing's slot grid, metadata."""
    from .bench7 import load_design
    from .drawing import Drawing

    if row.get("split") != "dev":
        raise ValueError(f"{pid}: not a dev pair")
    d = Path(bench or BENCH) / pid
    c = load_design((d / "input.sp").read_text(), pid, flatten=False)
    ref = Drawing.from_json((d / "reference.json").read_text())
    return {"id": pid, "split": "dev", "source": row.get("source"), "type": row.get("type"),
            "complexity": row.get("complexity"), "title": (row.get("title") or "")[:120],
            "sig": signature(c).to_dict(), **slot_grid(ref)}


def build_index(manifest_path=None, bench=None, limit: int = 0) -> list[dict]:
    ids = dev_ids(manifest_path)
    out = []
    for k, (pid, row) in enumerate(sorted(ids.items())):
        if limit and k >= limit:
            break
        try:
            out.append(index_entry(pid, row, bench))
        except Exception:  # noqa: BLE001 - a pair that cannot be read is simply not an exemplar
            continue
    return out


def save_index(entries: list[dict], path=None) -> Path:
    path = Path(path or INDEX)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump({"version": 1, "entries": entries}, f, separators=(",", ":"))
    return path


_CACHE: dict = {}


def load_index(path=None, manifest_path=None) -> list[dict]:
    """The dev exemplar index, filtered to the pairs that are dev (exact) in the CURRENT manifest. Built from the
    dev references when the index file is missing. Cached per process."""
    key = (str(path or INDEX), str(manifest_path or MANIFEST))
    if key in _CACHE:
        return _CACHE[key]
    ok = dev_ids(manifest_path)
    p = Path(path or INDEX)
    if p.exists():
        with gzip.open(p, "rt", encoding="utf-8") as f:
            entries = json.load(f)["entries"]
    else:
        entries = build_index(manifest_path)
    entries = [e for e in entries if e.get("split") == "dev" and e.get("id") in ok]
    for e in entries:
        e["_sig"] = Signature.from_dict(e["sig"])
    _CACHE[key] = entries
    return entries


# ============================================================================ retrieval
def _grid_text(e: dict, max_devices: int = 30) -> list[str]:
    rows: dict = {}
    for n, (r, c, kind, o) in e["grid"].items():
        rows.setdefault(r, []).append((c, n, kind, o))
    out, shown = [], 0
    for r in sorted(rows):
        cells = sorted(rows[r])
        if shown >= max_devices:
            out.append(f"  ... {sum(len(v) for k, v in rows.items() if k >= r)} more devices")
            break
        cells = cells[: max(1, max_devices - shown)]
        shown += len(cells)
        out.append(f"  r{r}: " + " | ".join(f"c{c} {n} {kind}{(' ' + o) if o else ''}" for c, n, kind, o in cells))
    return out


def exemplar_text(ex: dict, max_devices: int = 30) -> str:
    L = [f"[{ex['rank']}] {ex['id']} sim={ex['sim']:.2f} type={ex.get('type')} src={ex.get('source')}"
         f" \"{ex.get('title', '')[:70]}\""]
    L += _grid_text(ex, max_devices)
    if ex.get("label_nets"):
        L.append("  label nets: " + ", ".join(ex["label_nets"][:12]))
    if ex.get("port_sides"):
        L.append("  port/marker sides: " + ", ".join(f"{n} {s}" for n, s in list(ex["port_sides"].items())[:14]))
    if ex.get("analogous"):
        L.append("  analogous (exemplar ~ yours): " + "; ".join(
            f"{','.join(a)}~{','.join(b)}" for a, b in ex["analogous"][:12]))
    return "\n".join(L)


def _family_of(pid) -> str | None:
    """The manifest family of a pair id (any split), None when the id is not a benchmark pair."""
    if not pid:
        return None
    p = Path(MANIFEST)
    st = p.stat()
    key = ("fam", str(p), st.st_size, st.st_mtime_ns)
    if key not in _MAN:
        man = json.loads(p.read_text())
        _MAN[key] = {r["id"]: r.get("family") for r in man["pairs"]}
    return _MAN[key].get(pid)


NEAR_DUPLICATE_SIM = 0.99         # a benchmark query never sees an exemplar this similar (isomorphic in practice)
SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"


def holdout_ids(subsets_path=None, manifest_path=None, *, sim: float = NEAR_DUPLICATE_SIM, index=None,
                bench=None) -> dict:
    """The dev pairs that anything fitted on dev official drawings for use in dev evaluations leaves out: every pair
    of the hold-out families (DEV_SUBSETS.json holdout_families, the families of dev_confirm90) and every other dev
    pair (any reference kind) whose topology similarity to a dev_confirm90 pair is >= `sim` (NEAR_DUPLICATE_SIM, the
    cut `exemplars` applies at look-up). A family label does not catch every isomorphic duplicate (review r7-llm:
    ag-1446 ~ ag-1448 / 1449 / 1456 / 1460, ag-1525 ~ ag-1541 / 1542, ag-2533 ~ ag-2519, ag-3030 / ag-3036 ~
    ag-3042 / 3044 / 3062 / 3068, all sim 1.0 in families outside the hold-out), and a prior or a convention fitted
    on such a pair has effectively seen the query's drawing. Signatures come from the dev exemplar index where it
    has the pair, else from the pair's input netlist.

    Returns {"families": [...], "near_duplicates": {dev pair: [dev_confirm90 pair, sim]} (the closest query),
    "ids": [every held-out dev pair, sorted]}."""
    from .bench7 import load_design

    sub = json.loads(Path(subsets_path or SUBSETS).read_text())
    fams = set(sub["holdout_families"])
    queries = list(sub["dev_confirm90"])
    man = json.loads(Path(manifest_path or MANIFEST).read_text())
    dev = {r["id"]: r for r in man["pairs"] if r.get("split") == "dev"}
    entries = load_index(manifest_path=manifest_path) if index is None else index
    sigs = {}
    for e in entries:
        if e.get("id") in dev:
            sigs[e["id"]] = e["_sig"] if "_sig" in e else Signature.from_dict(e["sig"])
    root = Path(bench or BENCH)
    for pid in dev:
        if pid not in sigs:
            try:
                sigs[pid] = signature(load_design((root / pid / "input.sp").read_text(), pid, flatten=False))
            except Exception:  # noqa: BLE001 - a pair that cannot be read cannot be fitted on either
                continue
    held = {pid for pid, r in dev.items() if r.get("family") in fams}
    near: dict = {}
    for q in queries:
        if q not in sigs:
            continue
        for pid, sg in sigs.items():
            if pid in held or pid == q:
                continue
            x = topo_sim(sigs[q], sg)
            if x >= sim and (pid not in near or x > near[pid][1]):
                near[pid] = [q, round(x, 4)]
    return {"families": sorted(fams), "near_duplicates": dict(sorted(near.items())),
            "ids": sorted(held | set(near))}


_HELD: dict = {}


def holdout_set() -> frozenset:
    """holdout_ids()["ids"] of the current DEV_SUBSETS.json and manifest, computed once per process and file state
    (about 3 s); empty without DEV_SUBSETS.json."""
    files = [Path(SUBSETS), Path(MANIFEST)]
    if not files[0].exists():
        return frozenset()
    key = tuple((str(f), f.stat().st_size, f.stat().st_mtime_ns) for f in files)
    got = _HELD.get(key)
    if got is None:
        got = frozenset(holdout_ids()["ids"])
        _HELD.clear()
        _HELD[key] = got
    return got


def exemplars(session, k: int = 3, *, index=None, exclude_ids=(), min_sim: float = 0.0,
              exclude_family: bool = True, max_sim: float | None = NEAR_DUPLICATE_SIM,
              exclude_holdout: bool | None = None) -> list[dict]:
    """The k dev official drawings most similar in topology to the session's circuit.

    Each result: {rank, id, sim, split ('dev'), source, type, complexity, title, grid {device: [row, col, kind,
    orient]}, label_nets, port_sides, analogous [([exemplar devices], [session devices])], text}. Never returns a
    val / test pair: the index is filtered against the manifest and each result is asserted dev again.
    When the session is itself a benchmark pair (its name is a manifest id), that pair and - with `exclude_family`
    - every dev pair of the same topology family are excluded, so a dev run never sees its own official drawing;
    and, since a family label does not catch every duplicate (dev ag-2533 and ag-2519 are isomorphic, sim 1.0, in
    different families, and their official drawings agree at DF-X 0.76), every exemplar with sim >= `max_sim` too
    (None: no such cut). A query that is not a benchmark pair (a user's own netlist) keeps its near duplicates.
    A held-out dev query (a dev evaluation pair: holdout_set, the families of dev_confirm90 and their near duplicates)
    sees no held-out pair at all (`exclude_holdout`, default: exactly then), as the prior and the conventions are
    fitted without them: a dev evaluation pair is never shown another evaluation pair's official drawing (merge
    review finding 16: ag-2455 / ag-2456, ag-1047 / ag-1077 were each other's top exemplars, ag-3257 had ag-3352)."""
    ok = dev_ids()                                   # the current manifest's dev (exact) pairs
    entries = load_index() if index is None else [e for e in index if e.get("split") == "dev"]
    for e in entries:
        if "_sig" not in e:
            e["_sig"] = Signature.from_dict(e["sig"])
    sig = signature(session)
    name = getattr(session, "name", None)
    excl = set(exclude_ids) | ({name} if name else set())
    fam = _family_of(name) if exclude_family else None
    if fam:
        excl |= {pid for pid, row in ok.items() if row.get("family") == fam}
    if exclude_holdout is None:
        exclude_holdout = bool(name) and name in ok and name in holdout_set()
    if exclude_holdout:
        excl |= holdout_set()
    cut = max_sim if (max_sim is not None and _family_of(name) is not None) else None
    scored = []
    for e in entries:
        if e["id"] in excl or e["id"] not in ok:
            continue
        s = topo_sim(sig, e["_sig"])
        if s >= min_sim and (cut is None or s < cut):
            scored.append((-s, e["id"], e))
    scored.sort(key=lambda t: (t[0], t[1]))
    out = []
    for rank, (neg, _pid, e) in enumerate(scored[:k], 1):
        if e.get("split") != "dev" or e["id"] not in ok:      # defence in depth: never a val / test pair
            raise AssertionError(f"non-dev exemplar {e.get('id')}")
        ex = {"rank": rank, "id": e["id"], "sim": round(-neg, 4), "split": "dev", "source": e.get("source"),
              "type": e.get("type"), "complexity": e.get("complexity"), "title": e.get("title", ""),
              "grid": e["grid"], "label_nets": e.get("label_nets", []), "port_sides": e.get("port_sides", {}),
              "analogous": analogous(e["_sig"], sig)}
        ex["text"] = exemplar_text(ex)
        out.append(ex)
    return out
