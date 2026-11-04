"""Geometric connectivity extraction: drawn schematic -> Circuit (the 'LVS' of our flow).

Electrical rules (standard schematic convention, also what image->netlist readers assume):
  * a wire end touching a pin, a dot, or any point of another wire connects to it (T-junction)
  * two wires whose interiors cross do NOT connect unless a junction dot sits on the crossing
  * equal net labels / port names / rail labels are the same net
  * 3-terminal MOS symbols tie bulk to the (single) ground rail for NMOS, supply rail for PMOS

Round 3 (WP-D; ROUND3_PLAN.md §2.3-2.4, I7 §4.3/§4.6, I1 §4.10, I2 §4.4, I5 §5.4.8, I6 §4.13):
  * one geometric union-find for every consumer (`extract`, `extract_drawn`, `wire_nets`), with a uniform-grid index
    for the pin-on-segment and end-on-segment tests (the round-2 O(pins x segments) loops dominated large drawings).
    The index returns candidates in the round-2 iteration order, so the unions, and hence the round-2 result, are
    unchanged;
  * `extract(sch, name, *, cfg=None, naming=None, ir=None)`: naming 'r2' is the round-2 extractor (lower-cased labels,
    synthetic `_uN`, round-2 implied bulks); naming 'r3' (files with the n2s provenance header, or the object writer
    selected by the configuration) builds the circuit from `extract_drawn` and the stored attribute layer:
      - net names: a visible name (net label, port, named rail glyph; a text-less ground glyph is node 0, or the
        declared ground of a visible `alias` cell) keeps its case; union keys are case-folded per dialect; else the
        wires' `n2s_net` (naming and identity recovery only, never connectivity); else an hport name; else a
        synthetic `_uN` that collides with no other name. Two visible names on one net -> LabelConflict; two n2s_net
        values -> NetNameConflict; one n2s_net on two nets -> NetNameSplit; visible vs hidden -> HiddenVisibleMismatch
        (files with the provenance header; HiddenMismatchLegacy otherwise);
      - devices: name = visible line 1 (identity; n2s_name is cross-checked only); kind from the symbol (n2s_kind
        cross-checked, KindSymbolMismatch); a 3-terminal MOS takes its bulk from the shared implied-bulk rule over the
        drawn rails (binding.implied_bulk, I2 §3.6) or its `*_lt3` shape (bulk = source); unresolved ->
        ImpliedBulkUnresolved and the bulk is NEVER invented (round-2 filling only in 'foreign' mode, reported);
        n2s_bulk is cross-checked only;
      - attributes carried through: n2s_model, n2s_p_<k> (raw text, authoritative) evaluated in the header scope
        (the `.param` lines of the directives box), n2s_x_<k> scope provenance, n2s_ref_* relations, n2s_expr, letter,
        emitted prefix, path, ledger id; `kind_source='drawing'`. The IR types follow the file (`n2s_ir` of the
        provenance: 'canon' -> Canon values, else the round-2 str types, ROUND3_DECISIONS K3); n2s_v_<k> is a checked
        cache (StaleValue); an unparseable value is ParamUnparseable;
      - circuit cards from the directives box (stored statements S == visible lines, VisibleTextMismatch otherwise):
        .param / .model / .global / .option / .temp / K lines / undrawn .subckt bodies (C1) and the kept testbench
        text (C2);
      - `ext.meta`: 'issues', 'drawn' (DrawnCircuit), 'visible_text' {device: lines}, 'cells' {device: cell id}.
    The stats dict keeps the round-2 keys (dangling_ends, unattached_pins, label_conflicts).
  * `extract_drawn(sch, dialect=None) -> DrawnCircuit` (I2 §4.4): the drawn nets and devices without any reference
    knowledge, for binding.verify_file (WP-C);
  * `wire_nets(sch) -> {wire index: (net, is_rail)}` (I5 §5.4.8).
Free text is never a net: the reader keeps annotations out of `sch.insts`.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .netlist import Circuit, Device, PIN_ROLES
from .schematic import HIGH_RAIL_ROLES, LOW_RAIL_ROLES, RAIL_ROLES, Schematic
from .spice.numbers import CASE_SENSITIVE

TOL = 1.5
GRID = 32.0                     # spatial-hash cell (px); must be >= 2 * TOL


class UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def _on_segment(p, a, b, tol=TOL):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) <= tol:   # vertical
        return abs(px - ax) <= tol and min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ay - by) <= tol:   # horizontal
        return abs(py - ay) <= tol and min(ax, bx) - tol <= px <= max(ax, bx) + tol
    # oblique segment (LLM drawings): distance to segment
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2 <= tol * tol


def _near(p, q, tol=TOL):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


SYM_KIND = {"nmos3": "nmos", "nmos4": "nmos", "pmos3": "pmos", "pmos4": "pmos", "nmos_lt3": "nmos", "pmos_lt3": "pmos", "npn": "npn", "pnp": "pnp", "npn4": "npn", "pnp4": "pnp",
            "res_v": "res", "res_h": "res", "cap_v": "cap", "cap_h": "cap", "ind_v": "ind", "ind_h": "ind",
            "diode_v": "diode", "diode_h": "diode", "vsrc": "vsrc", "isrc": "isrc", "vcvs": "vcvs", "vccs": "vccs",
            "cccs": "cccs", "ccvs": "ccvs",
            # EEschematic baseline (baselines/eeschematic.py): their symbol geometry, our kinds
            "nmos_ee": "nmos", "pmos_ee": "pmos", "npn_ee": "npn", "pnp_ee": "pnp", "vsrc_ee": "vsrc", "isrc_ee": "isrc",
            "res_ee_h": "res", "res_ee_v": "res", "cap_ee_h": "cap", "cap_ee_v": "cap", "ind_ee_h": "ind", "ind_ee_v": "ind",
            "diode_ee_h": "diode", "diode_ee_v": "diode"}


def sym_kind(name: str) -> str | None:
    """Device kind of a symbol (round-3 registry view): SYM_KIND, subcircuit boxes ('sub_' -> 'subckt'), generic
    N-pin boxes ('gbox_' -> 'generic'), marked variants ('<base>_k' K dot, '<base>_plus' '+' mark -> kind of base)."""
    if name in SYM_KIND:
        return SYM_KIND[name]
    if name.startswith("sub_"):
        return "subckt"
    if name.startswith("gbox_"):
        return "generic"
    for suf in ("_k", "_plus"):
        if name.endswith(suf) and name[: -len(suf)] in SYM_KIND:
            return SYM_KIND[name[: -len(suf)]]
    from .symbols import SHAPE_KIND          # round 5 glyphs (switch-drawn MOS)
    return SHAPE_KIND.get(name)


# ============================================================================================ spatial index
class _SegIndex:
    """Uniform grid over segment boxes grown by TOL. candidates(p) lists, in ascending segment order, every segment
    whose grown box holds p (a superset of the segments `_on_segment` accepts)."""

    def __init__(self, segs, cell=GRID, tol=TOL):
        self.cell = cell
        self.grid = {}
        for i, (_, a, b) in enumerate(segs):
            x0, x1 = min(a[0], b[0]) - tol, max(a[0], b[0]) + tol
            y0, y1 = min(a[1], b[1]) - tol, max(a[1], b[1]) + tol
            for gx in range(math.floor(x0 / cell), math.floor(x1 / cell) + 1):
                for gy in range(math.floor(y0 / cell), math.floor(y1 / cell) + 1):
                    self.grid.setdefault((gx, gy), []).append(i)

    def candidates(self, p):
        return self.grid.get((math.floor(p[0] / self.cell), math.floor(p[1] / self.cell)), ())


class _PtIndex:
    """Uniform grid over points; near(p) lists, ascending, the indices of points within TOL of p (both axes)."""

    def __init__(self, pts, cell=GRID):
        self.cell = cell
        self.pts = pts
        self.grid = {}
        for i, q in enumerate(pts):
            self.grid.setdefault((math.floor(q[0] / cell), math.floor(q[1] / cell)), []).append(i)

    def near(self, p, tol=TOL):
        gx, gy = math.floor(p[0] / self.cell), math.floor(p[1] / self.cell)
        out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in self.grid.get((gx + dx, gy + dy), ()):
                    if _near(p, self.pts[i], tol):
                        out.append(i)
        out.sort()
        return out

    def any_near(self, p, tol=TOL):
        gx, gy = math.floor(p[0] / self.cell), math.floor(p[1] / self.cell)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in self.grid.get((gx + dx, gy + dy), ()):
                    if _near(p, self.pts[i], tol):
                        return True
        return False


def _geom_unions(uf: UF, pins: list, dots: list, wires: list, stats: dict, dangling: list | None = None) -> list:
    """The geometric unions of round 2 (extract.py:81-110 at HEAD), in the same order: pins/dots on wires, wire ends on
    other wires (T-junctions) with the dangling-end count, coincident pins. Returns the segments."""
    segs = []
    for k, w in enumerate(wires):
        wk = ("w", k)
        uf.find(wk)
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((wk, a, b))
    sidx = _SegIndex(segs)
    pts = pins + dots
    for key, p in pts:
        for i in sidx.candidates(p):
            wk, a, b = segs[i]
            if _on_segment(p, a, b):
                uf.union(key, wk)
    pidx = _PtIndex([q for _, q in pts])
    for k, w in enumerate(wires):
        wk = ("w", k)
        for p in (w.pts[0], w.pts[-1]):
            touched = False
            for i in sidx.candidates(p):
                wk2, a, b = segs[i]
                if wk2 != wk and _on_segment(p, a, b):
                    uf.union(wk, wk2)
                    touched = True
            if not touched and not pidx.any_near(p):
                stats["dangling_ends"] += 1
                if dangling is not None:
                    dangling.append((k, p))
    qidx = _PtIndex([q for _, q in pins])
    for i in range(len(pins)):
        for j in qidx.near(pins[i][1]):
            if j > i:
                uf.union(pins[i][0], pins[j][0])
    return segs


# ============================================================================================ round-2 extractor
def _extract_r2(sch: Schematic, name="extracted"):
    """The round-2 extractor (profile 'r2'): identical result, faster geometry."""
    uf = UF()
    pins = []      # (key, (x,y))
    rail_keys = {"gnd": [], "vdd": []}     # pins of drawn rail symbols: their nets are rails, whatever their name
    for inst in sch.insts.values():
        if inst.role in ("gnd", "vdd"):
            rail_keys[inst.role].append(("pin", inst.id, "t"))
        for role in inst.sym.pins:
            pins.append((("pin", inst.id, role), inst.pin_xy(role)))
            uf.find(("pin", inst.id, role))
        # net names are case-insensitive (SPICE/LTspice); labels, ports and named rail symbols share one key space
        if inst.role in ("netlabel", "port") and inst.label:
            uf.union(("pin", inst.id, "t"), ("net", inst.label.strip().lower()))
        elif inst.role == "gnd":
            lab = (inst.label or "").strip().lower()
            uf.union(("pin", inst.id, "t"), ("net", lab) if lab else ("rail", "gnd:"))
        elif inst.role == "vdd":
            uf.union(("pin", inst.id, "t"), ("net", (inst.label or "VDD").strip().lower()))
    dots = [(("dot", did), (x, y)) for did, (x, y, _) in sch.dots.items()]
    stats = {"dangling_ends": 0, "unattached_pins": 0}
    _geom_unions(uf, pins, dots, sch.wires, stats)

    # rail bookkeeping for implied bulks (3-terminal MOS): a net is a ground (supply) rail if a ground (supply)
    # symbol is drawn on it -- this covers rails declared by role, e.g. an LDO's VIN -- or if its name says so
    from .netlist import is_ground_by_name, is_supply_by_name
    gnd_roots, vdd_roots = set(), set()
    for key in list(uf.p):
        if key == ("rail", "gnd:") or (key[0] == "net" and is_ground_by_name(key[1])):
            gnd_roots.add(uf.find(key))
        elif key[0] == "net" and is_supply_by_name(key[1]):
            vdd_roots.add(uf.find(key))
    gnd_roots |= {uf.find(k) for k in rail_keys["gnd"]}
    vdd_roots |= {uf.find(k) for k in rail_keys["vdd"]} - gnd_roots
    gnd_roots = sorted(gnd_roots, key=str)
    vdd_roots = sorted(vdd_roots, key=str)

    # name components (the unions are final here: members per root are computed once, same sets as round 2)
    names = {}
    counter = [0]
    groups = {}
    for m in uf.p:
        groups.setdefault(uf.find(m), []).append(m)
    label_names = {m[1] for m in uf.p if m[0] == "net"}

    def comp_name(root):
        if root in names:
            return names[root]
        members = groups[root]
        labs = sorted({m[1] for m in members if m[0] == "net"})
        unnamed_gnd = any(m == ("rail", "gnd:") for m in members)
        if unnamed_gnd and not labs:
            nm = "0"
        elif labs:
            nm = labs[0]
            if len(labs) > 1:
                stats["label_conflicts"] = stats.get("label_conflicts", 0) + 1
        else:   # synthetic names must never collide with a real (label) name
            taken = label_names | set(names.values())
            while True:
                counter[0] += 1
                nm = f"_u{counter[0]}"
                if nm not in taken:
                    break
        names[root] = nm
        return nm

    devices = []
    for inst in sch.insts.values():
        if inst.role != "device":      # rails/labels/ports/helpers carry no device
            continue
        sname = inst.sym.name
        if sname.startswith("sub_"):
            kind = "subckt"
            model = sname.split("_")[1]
            label = inst.label or inst.id
            devname, model = (label.split(":", 1) + [model])[:2] if ":" in label else (label, model)
        else:
            kind = SYM_KIND.get(sname)
            if kind is None:
                continue
            devname, model = (inst.label or inst.dev or inst.id), ""
        pins_d = {}
        for role in inst.sym.pins:
            root = uf.find(("pin", inst.id, role))
            if len(groups[root]) <= 1:
                stats["unattached_pins"] += 1
            pins_d[role] = comp_name(root)
        if kind in ("nmos", "pmos") and "b" not in pins_d and sname.endswith("_lt3"):
            pins_d["b"] = pins_d["s"]          # LTspice 3-terminal MOS: bulk tied to source
        if kind in ("nmos", "pmos") and "b" not in pins_d:
            roots = gnd_roots if kind == "nmos" else vdd_roots
            pins_d["b"] = comp_name(roots[0]) if roots else ("0" if kind == "nmos" else "VDD")
        if kind in PIN_ROLES:
            order = PIN_ROLES[kind]
            if not all(r in pins_d for r in order):
                continue
            from .symbols import OPTIONAL_PINS        # round 5: substrate / centre-tap pins of passives
            pins_d = {r: pins_d[r] for r in tuple(order) + tuple(x for x in OPTIONAL_PINS.get(kind, ()) if x in pins_d)}
        elif kind == "subckt" and all(re.fullmatch(r"p\d+", r) for r in pins_d):
            pins_d = dict(sorted(pins_d.items(), key=lambda kv: int(kv[0][1:])))   # port order (positional writers)
        devices.append(Device(name=devname, kind=kind, pins=pins_d, model=model, params={"inst": inst.id}))
    return Circuit(name=name, devices=devices), stats


# ============================================================================================ round-3 drawn circuit
@dataclass
class DrawnNet:
    """One drawn net (connected component) of a drawing, before any reference knowledge (I2 §4.4)."""
    id: str                                     # the extracted net name (visible > n2s_net > hport > synthetic)
    names: set = field(default_factory=set)     # case-folded visible names bound to it
    display: set = field(default_factory=set)   # visible spellings
    glyphs: list = field(default_factory=list)  # [(cell id, role)] rail glyphs on the net
    textless_ground: bool = False
    textless_supply: bool = False
    wires: list = field(default_factory=list)   # wire indices
    hidden: set = field(default_factory=set)    # n2s_net values of its wires / dots (naming only)
    hports: set = field(default_factory=set)    # names of the boundary ports on it
    cells: list = field(default_factory=list)   # name cells (netlabel / port / rail) on it
    source: str = ""                            # 'visible' | 'ground' | 'hidden' | 'hport' | 'synthetic'


@dataclass
class DrawnDevice:
    cell: str
    name: str | None                            # visible line 1 (instance name), None when the cell shows no name
    kind: str
    text_lines: list = field(default_factory=list)
    pins: dict = field(default_factory=dict)    # pin role -> DrawnNet.id (no 'b' when an implied bulk is unresolved)
    implied_bulk: bool = False
    shape_semantics: str = ""                   # '' | 'implied_bulk' | 'lt3' (bulk = source)
    hidden: dict = field(default_factory=dict)  # the cell's stored n2s_* data
    model: str | None = None                    # cell name of a subcircuit box from the visible text ('X1:ota')
    symbol: str = ""                            # symbol (stencil) name


@dataclass
class DrawnCircuit:
    nets: dict = field(default_factory=dict)        # id -> DrawnNet
    devices: list = field(default_factory=list)     # [DrawnDevice]
    free_text: list = field(default_factory=list)   # reader meta['free_text']
    issues: list = field(default_factory=list)      # verdict.Issue (reader issues first)
    mode: str = "n2s"                               # 'n2s' | 'foreign' | 'legacy'
    alias_cells: dict = field(default_factory=dict)  # {'ground': G, 'supply': S} from typed alias cells
    header: dict = field(default_factory=dict)
    dialect: str = "spice"
    drawn_rails: dict = field(default_factory=dict)  # {net: 'low' | 'high'} (implied-bulk rule input)
    ports: list = field(default_factory=list)        # [(net id, cell id, direction | None)] drawn port cells
    skipped: list = field(default_factory=list)      # device cells not extracted (unknown symbol), by id
    stats: dict = field(default_factory=dict)        # round-2 keys: dangling_ends, unattached_pins[, label_conflicts]


_ALIAS_RE = re.compile(r"^\s*(ground|supply)\s*=\s*(\S+)\s*$", re.I)


def _fold(s: str, dialect: str | None) -> str:
    return s if (dialect or "spice") in CASE_SENSITIVE else s.lower()


def _net_alias_keys(aliases, dialect):
    """Validated net-only identity keys; no names or source fields are inferred."""
    from collections.abc import Mapping
    from .spice.grammar import _node_ok
    from .spice.lexer import lex

    if aliases is None:
        aliases = {}
    if not isinstance(aliases, Mapping):
        raise ValueError("net_aliases must be a mapping of explicit net names")
    edges, spellings = {}, {}
    for name, target in aliases.items():
        for token in (name, target):
            if not isinstance(token, str) or not token or token.strip() != token or any(c.isspace() for c in token):
                raise ValueError(f"invalid net alias name {token!r}")
            statements = lex(token, dialect="spice", title=False)
            tokens = [t for statement in statements for t in statement.tokens]
            if len(tokens) != 1 or tokens[0].text != token or not _node_ok(tokens[0]):
                raise ValueError(f"invalid net alias name {token!r}")
        key, value = _fold(name, dialect), _fold(target, dialect)
        edges.setdefault(key, set())
        if key != value:  # Self maps are explicit no-ops, not cycles.
            edges[key].add(value)
        spellings.setdefault(value, set()).add(target)
        spellings.setdefault(key, set()).add(name)
    resolved = {}

    def terminal(key, active):
        if key in active:
            raise ValueError(f"cyclic net_aliases involving {key!r}")
        if key not in resolved:
            endpoints = {terminal(value, active | {key}) for value in sorted(edges.get(key, ()))}
            if len(endpoints) > 1:
                raise ValueError(f"conflicting folded net alias {key!r}: {sorted(endpoints)!r}")
            resolved[key] = next(iter(endpoints)) if endpoints else key
        return resolved[key]

    for key in sorted(edges):
        terminal(key, set())

    def net_key(name):
        key = _fold(name, dialect)
        return resolved.get(key, key)

    def canonical_name(name):
        key = _fold(name, dialect)
        end = resolved.get(key, key)
        return sorted(spellings[end])[0] if end != key else name

    return net_key, canonical_name


def _issue(code, **kw):
    from .verdict import make_issue
    return make_issue(code, **kw)


def _implied_bulk(kind: str, drawn_rails: dict):
    """binding.implied_bulk (WP-C, the one shared rule); until it lands, the same rule (I2 §3.6): the unique drawn
    rail of the MOS polarity class (nmos -> 'low', pmos -> 'high'), else None."""
    try:
        from .binding import implied_bulk
        return implied_bulk(kind, drawn_rails)
    except NotImplementedError:
        want = "low" if kind == "nmos" else "high" if kind == "pmos" else None
        cands = sorted(n for n, c in drawn_rails.items() if c == want)
        return cands[0] if len(cands) == 1 else None


def extract_drawn(sch: Schematic, dialect: str | None = None, mode: str | None = None, *,
                  net_aliases=None, net_alias_dialect: str | None = None) -> DrawnCircuit:
    """The drawn nets/devices; optional parser-established aliases affect net identity only."""
    header = dict(getattr(sch, "header", None) or {})
    meta = getattr(sch, "meta", None) or {}
    dialect = dialect or header.get("n2s_dialect") or "spice"
    mode = mode or meta.get("mode") or "n2s"
    has_header = bool(header)
    dc = DrawnCircuit(mode=mode, header=header, dialect=dialect, free_text=list(meta.get("free_text") or []))
    # Retain the exact old naming path for absent/empty context. A nonempty map
    # uses the source's net dialect, without changing instance/model/param folds.
    if net_aliases is not None and not isinstance(net_aliases, dict):
        from collections.abc import Mapping
        if not isinstance(net_aliases, Mapping):
            raise ValueError("net_aliases must be a mapping of explicit net names")
    alias_context = bool(net_aliases)
    if alias_context:
        net_key, canonical_name = _net_alias_keys(net_aliases, net_alias_dialect or dialect)
        dc.net_alias_context = {"aliases": dict(net_aliases), "dialect": net_alias_dialect or dialect}
    else:
        net_key = lambda name: _fold(name, dialect)
        canonical_name = lambda name: name
    issues = dc.issues
    issues.extend(meta.get("issues") or [])
    hid_code = "HiddenVisibleMismatch" if has_header else "HiddenMismatchLegacy"

    # ---- alias cells (visible declarations of a global ground / supply shown by text-less glyphs)
    for inst in sch.insts.values():
        if inst.role != "alias":
            continue
        for ln in inst.lines():
            m = _ALIAS_RE.match(ln)
            if m:
                dc.alias_cells[m.group(1).lower()] = m.group(2)
        a = inst.attrs or {}
        shown = dc.alias_cells.get(a.get("n2s_alias"))
        different = (shown is not None and net_key(shown) != net_key(a["n2s_net"])) if alias_context and a.get("n2s_net") else shown not in (None, a.get("n2s_net"))
        if a.get("n2s_alias") and a.get("n2s_net") and different:
            issues.append(_issue(hid_code, cell=inst.id, detail=f"alias cell shows {inst.label!r}, data "
                                                                f"{a['n2s_alias']} = {a['n2s_net']}"))

    # ---- keys: pins with visible-name unions; dots and hports are junction points
    uf = UF()
    pins = []
    spell = {}                       # ('name', folded) -> set of visible spellings
    name_cells = {}                  # ('name', folded) -> [cell ids]
    glyph_of = []                    # (key, cell id, role)
    textless = []                    # (key, 'ground' | 'supply' | role)
    for inst in sch.insts.values():
        for role in inst.sym.pins:
            pins.append((("pin", inst.id, role), inst.pin_xy(role)))
            uf.find(("pin", inst.id, role))
        if not inst.sym.pins:
            continue
        key = ("pin", inst.id, "t")
        lab = (inst.label or "").strip()
        if inst.role in ("netlabel", "port") and lab:
            nk = ("name", net_key(lab))
            uf.union(key, nk)
            spell.setdefault(nk, set()).add(lab)
            name_cells.setdefault(nk, []).append(inst.id)
            if inst.role == "port":
                dc.ports.append((nk, inst.id, (inst.attrs or {}).get("n2s_dir")))
        elif inst.role in RAIL_ROLES and "t" in inst.sym.pins:
            glyph_of.append((key, inst.id, inst.role))
            if lab:
                nk = ("name", net_key(lab))
                uf.union(key, nk)
                spell.setdefault(nk, set()).add(lab)
                name_cells.setdefault(nk, []).append(inst.id)
            elif inst.role == "gnd":
                g = dc.alias_cells.get("ground") or "0"
                nk = ("name", net_key(g))
                uf.union(key, nk)
                spell.setdefault(nk, set()).add(g)
                textless.append((key, "ground"))
                hn = (inst.attrs or {}).get("n2s_net")
                if hn is not None and net_key(str(hn)) != net_key(g):
                    issues.append(_issue(hid_code, ref=str(hn), cell=inst.id,
                                         detail=f"text-less ground glyph denotes {g!r} but n2s_net={hn!r}"))
            elif inst.role == "vdd":
                textless.append((key, "supply"))
                s = dc.alias_cells.get("supply")
                if s:
                    nk = ("name", net_key(s))
                    uf.union(key, nk)
                    spell.setdefault(nk, set()).add(s)
            else:
                textless.append((key, inst.role))
    junctions = [(("dot", did), (x, y)) for did, (x, y, _) in sch.dots.items()]
    junctions += [(("hport", hid), (hp.x, hp.y)) for hid, hp in (getattr(sch, "hports", None) or {}).items()]
    stats = {"dangling_ends": 0, "unattached_pins": 0}
    dangling = []
    _geom_unions(uf, pins, junctions, sch.wires, stats, dangling)
    wire_ids = meta.get("wire_ids") or []
    for k, p in dangling:
        issues.append(_issue("DanglingWireEnd", cell=wire_ids[k] if k < len(wire_ids) else f"w{k}",
                             detail=f"wire end at ({p[0]:g}, {p[1]:g}) touches nothing"))

    # ---- components in a deterministic order (first appearance: device pins, other pins, wires, junctions)
    order = []
    seen = set()

    def visit(key):
        r = uf.find(key)
        if r not in seen:
            seen.add(r)
            order.append(r)
    for inst in sch.insts.values():
        if inst.role == "device":
            for role in inst.sym.pins:
                visit(("pin", inst.id, role))
    for key, _ in pins:
        visit(key)
    for k in range(len(sch.wires)):
        visit(("w", k))
    for key, _ in junctions:
        visit(key)
    for nk in spell:
        visit(nk)
    members = {}
    for key in uf.p:
        members.setdefault(uf.find(key), []).append(key)

    comp = {r: DrawnNet(id="") for r in order}
    for r in order:
        dn = comp[r]
        for m in members.get(r, ()):
            if m[0] == "name":
                dn.names.add(m[1])
                dn.display |= spell.get(m, set())
                dn.cells += name_cells.get(m, [])
            elif m[0] == "w":
                dn.wires.append(m[1])
                net = sch.wires[m[1]].net
                if net:
                    dn.hidden.add(net)
            elif m[0] == "dot":
                net = sch.dots[m[1]][2]
                if net:
                    dn.hidden.add(net)
            elif m[0] == "hport":
                hp = sch.hports[m[1]]
                if hp.net:
                    dn.hports.add(hp.net)
        dn.wires.sort()
    for key, cid, role in glyph_of:
        comp[uf.find(key)].glyphs.append((cid, role))
    for key, what in textless:
        dn = comp[uf.find(key)]
        if what == "ground":
            dn.textless_ground = True
        elif what == "supply":
            dn.textless_supply = True

    # ---- naming: visible > text-less ground > hidden n2s_net > hport > synthetic; never two nets with one name
    taken = set()
    for r in order:
        dn = comp[r]
        if not dn.names:
            continue
        f = sorted(dn.names)[0]
        sp = sorted(s for s in dn.display if net_key(s) == f)
        hid = sorted(h for h in dn.hidden if net_key(h) == f)
        dn.id = hid[0] if hid else (sp[0] if sp else f)
        affected = sorted(name for name in dn.display | dn.hidden | dn.hports if canonical_name(name) != name)
        if affected:
            dn.id = canonical_name(affected[0])
        dn.source = "visible" if dn.cells else "ground"
        taken.add(f)
        if len(dn.names) > 1:
            stats["label_conflicts"] = stats.get("label_conflicts", 0) + 1
            issues.append(_issue("LabelConflict", ref=dn.id, cell=",".join(sorted(dn.cells)) or None,
                                 detail=f"names {sorted(dn.display)} on one drawn net"))
        bad = sorted(h for h in dn.hidden if net_key(h) not in dn.names)
        if bad and dn.names:
            issues.append(_issue(hid_code, ref=dn.id, cell=",".join(sorted(dn.cells)) or None,
                                 detail=f"visible {sorted(dn.display)} but n2s_net {bad}"))
    hidden_owner = {}
    for r in order:
        dn = comp[r]
        hs = sorted({net_key(h) for h in dn.hidden})
        if len(hs) > 1:
            issues.append(_issue("NetNameConflict", ref=",".join(sorted(dn.hidden)),
                                 detail=f"one drawn net carries n2s_net {sorted(dn.hidden)} (two source nets merged)"))
        for h in hs:
            hidden_owner.setdefault(h, []).append(r)
    for h, owners in hidden_owner.items():
        if len(owners) > 1:
            issues.append(_issue("NetNameSplit", ref=h, detail=f"n2s_net {h!r} on {len(owners)} disconnected nets"))
    for r in order:
        dn = comp[r]
        if dn.id:
            continue
        for src, pool in (("hidden", dn.hidden), ("hport", dn.hports)):
            cand = [x for x in sorted(pool) if net_key(x) not in taken]
            if cand:
                dn.id, dn.source = canonical_name(cand[0]), src
                taken.add(net_key(cand[0]))
                break
    counter = 0
    all_names = taken | {net_key(h) for dn in comp.values() for h in dn.hidden | dn.hports}
    if alias_context:
        all_names |= {net_key(name) for name in list(net_aliases) + list(net_aliases.values())}
    for r in order:
        dn = comp[r]
        if dn.id:
            continue
        while True:
            counter += 1
            nm = f"_u{counter}"
            if net_key(nm) not in all_names:
                break
        dn.id, dn.source = nm, "synthetic"
        all_names.add(net_key(nm))
        taken.add(net_key(nm))
    for r in order:
        dc.nets[comp[r].id] = comp[r]
    dc.ports = [(comp[uf.find(nk)].id, cid, d) for nk, cid, d in dc.ports]

    # ---- drawn rails (implied-bulk rule input): NAMED nets carrying a rail glyph, class from the glyph shape
    for dn in dc.nets.values():
        if not dn.glyphs or not dn.names:
            continue
        roles = {r for _, r in dn.glyphs}
        if roles & set(LOW_RAIL_ROLES):
            dc.drawn_rails[dn.id] = "low"
        elif roles & set(HIGH_RAIL_ROLES):
            dc.drawn_rails[dn.id] = "high"

    # ---- devices
    seen_names = {}
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        sname = inst.sym.name
        kind = sym_kind(sname)
        a = dict(inst.attrs or {})
        if kind is None:
            dc.skipped.append(inst.id)
            issues.append(_issue("UnrecognizedElectricalCell", cell=inst.id, detail=f"symbol {sname!r}"))
            continue
        lines = inst.lines()
        first = lines[0].strip() if lines else ""
        model = None
        if kind == "subckt" and ":" in first:
            first, model = first.split(":", 1)
        nm = first or None
        pins_d = {}
        for role in inst.sym.pins:
            root = uf.find(("pin", inst.id, role))
            if len(members.get(root, ())) <= 1:
                stats["unattached_pins"] += 1
                issues.append(_issue("UnattachedPin", ref=f"{nm or inst.id}.{role}", cell=inst.id))
            pins_d[role] = comp[root].id
        dd = DrawnDevice(cell=inst.id, name=nm, kind=kind, text_lines=lines, pins=pins_d, hidden=a, model=model,
                         symbol=sname)
        if kind in ("nmos", "pmos") and "b" not in pins_d:
            if sname.endswith("_lt3"):
                pins_d["b"] = pins_d.get("s")
                dd.shape_semantics = "lt3"
            else:
                dd.implied_bulk, dd.shape_semantics = True, "implied_bulk"
                b = _implied_bulk(kind, dc.drawn_rails)
                if b is None and mode == "foreign":
                    lows = sorted(n for n, c in dc.drawn_rails.items() if c == ("low" if kind == "nmos" else "high"))
                    b = lows[0] if lows else None
                    issues.append(_issue("ImpliedBulkUnresolved", ref=nm or inst.id, cell=inst.id, severity="warning",
                                         detail=f"foreign file: bulk filled with {b!r} (round-2 rule)"))
                if b is None:
                    if mode != "foreign":
                        issues.append(_issue("ImpliedBulkUnresolved", ref=nm or inst.id, cell=inst.id,
                                             detail=f"drawn rails {dc.drawn_rails}"))
                else:
                    pins_d["b"] = b
        if a.get("n2s_bulk") is not None and pins_d.get("b") is not None and \
                net_key(str(a["n2s_bulk"])) != net_key(pins_d["b"]):
            issues.append(_issue(hid_code, ref=nm or inst.id, cell=inst.id,
                                 detail=f"bulk drawn on {pins_d['b']!r} but n2s_bulk={a['n2s_bulk']!r}"))
        if a.get("n2s_kind") and a["n2s_kind"] != kind:
            issues.append(_issue("KindSymbolMismatch", ref=nm or inst.id, cell=inst.id,
                                 detail=f"symbol {sname!r} is {kind}, n2s_kind={a['n2s_kind']!r}"))
        if nm is not None:
            f = _fold(nm, dialect)
            if f in seen_names:
                issues.append(_issue("DuplicateInstance", ref=nm, cell=inst.id,
                                     detail=f"also drawn as cell {seen_names[f]!r}"))
            else:
                seen_names[f] = inst.id
        dc.devices.append(dd)
    dc.stats = stats
    return dc


def wire_nets(sch: Schematic) -> dict:
    """{wire index: (net, is_rail)} from the shared union-find (I5 §5.4.8): `net` is the extracted (round-3) name of the
    wire's drawn net; `is_rail` when the net carries a rail glyph or has a ground / supply name."""
    from .netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    dc = extract_drawn(sch)
    out = {}
    for dn in dc.nets.values():
        rail = bool(dn.glyphs) or is_ground_by_name(dn.id) or is_supply_by_name(dn.id)
        for k in dn.wires:
            out[k] = (dn.id, rail)
    return out


# ============================================================================================ directives box
_PARAM_RE = re.compile(r"([A-Za-z_][\w.$]*)\s*=\s*(\{[^}]*\}|'[^']*'|\"[^\"]*\"|[^\s=]+)")


def parse_directive_lines(lines: list, dialect: str = "spice", typed: bool = False) -> dict:
    """Circuit cards from the directives box (interim reader until WP-A's front end parses the box with its own
    ledger): {'params', 'models', 'globals', 'options', 'sim_context', 'directives', 'couplings', 'subckts',
    'unparsed'}. Parameter declarations share the drawing-header scope, across
    all directives boxes. Collect that complete environment before evaluating
    expressions, preserving text and the existing last-declaration precedence."""
    from .netlist import ModelCard
    out = {"params": {}, "models": {}, "globals": set(), "options": {}, "sim_context": {}, "directives": [],
           "couplings": [], "subckts": {}, "unparsed": []}
    env = {}
    block = None                                  # (kind, [lines]) for .control / .subckt blocks
    for raw in lines:
        ln = str(raw).strip()
        if not ln or ln.startswith("*"):
            continue
        low = ln.lower()
        if block is not None:
            block[1].append(ln)
            if (block[0] == "control" and low.startswith(".endc")) or (block[0] == "subckt" and low.startswith(".ends")):
                if block[0] == "control":
                    out["directives"].append("\n".join(block[1]))
                else:
                    try:
                        from .netlist import parse_netlist
                        # a drawn definition card carries the circuit's canonical net names (round 5): no gnd
                        # alias on re-read, or a cell port literally named GND (Spectre source) would become node 0
                        sub = parse_netlist("\n".join(block[1]) + "\n.end", "box", ground_aliases=False)
                        out["subckts"].update(sub.subckts)
                    except Exception:
                        out["unparsed"].append("\n".join(block[1]))
                block = None
            continue
        if low.startswith(".control"):
            block = ("control", [ln])
            continue
        if low.startswith(".subckt"):
            block = ("subckt", [ln])
            continue
        if low in (".end", ".ends"):
            continue
        tok = low.split()[0]
        if tok == ".param" or tok == ".params":
            body = ln.split(None, 1)[1] if len(ln.split(None, 1)) > 1 else ""
            pairs = _PARAM_RE.findall(body)
            if not pairs:
                t = body.split()
                pairs = [(t[0], t[1])] if len(t) == 2 else []
            if not pairs:
                out["unparsed"].append(ln)
            for k, v in pairs:
                out["params"][k] = v
        elif tok == ".model":
            t = ln.split(None, 2)
            if len(t) < 3:
                out["unparsed"].append(ln)
                continue
            mname, rest = t[1], t[2]
            m = re.match(r"\s*([A-Za-z_][\w]*)\s*\(?(.*?)\)?\s*$", rest, re.S)
            typ, body = (m.group(1), m.group(2)) if m else (rest.split()[0], "")
            praw = {k.lower(): v for k, v in _PARAM_RE.findall(body.replace("(", " ").replace(")", " "))}
            lvl = praw.pop("level", None)
            out["models"][mname] = ModelCard(name=mname, type=typ, level=lvl, params_raw=praw)
        elif tok == ".global":
            out["globals"] |= set(ln.split()[1:])
        elif tok in (".option", ".options", ".opt"):
            # Apply the same declared option contract as the source frontend.
            # Kept simulator/output options (including bare POST) stay visible
            # verbatim cards; they must not turn into extra applied parameters.
            try:
                from .netlist import parse_netlist
                options = parse_netlist(ln + "\n.end", "_option_card", profile="r3",
                                        dialect=dialect, title=False)
                out["options"].update(options.options)
                out["sim_context"].update(options.sim_context)
                out["directives"].extend(options.directives)
            except ValueError:
                out["unparsed"].append(ln)
        elif tok == ".temp":
            t = ln.split()
            if len(t) >= 2:
                out["sim_context"]["temp"] = t[1]
        elif tok[0] == "k" and not tok.startswith("."):
            t = ln.split()
            if len(t) >= 4:
                out["couplings"].append((t[0], t[1:-1], t[-1]))
            else:
                out["unparsed"].append(ln)
        else:
            out["directives"].append(ln)
    # The source frontend resolves a parameter against its complete same-scope
    # declarations. Eager evaluation used to freeze forward references as None,
    # even after their definitions appeared later in this box or another box.
    from .semantics import Canon, canon_value
    from .spice.params import Scope, ParamError, evaluate_param
    raw_params = dict(out["params"])
    scope = Scope(local=raw_params)
    for k, v in raw_params.items():
        if dialect in CASE_SENSITIVE:
            # Preserve the existing case-sensitive evaluator. Scope/resolve in
            # the SPICE frontend folds names; it must not merge Spectre A/a.
            cv = canon_value(v, dialect, None, raw_params, strict=False)
        else:
            try:
                resolved = evaluate_param(v, scope, raw_params, dialect, out["options"])
                cv = Canon(resolved.kind, v, resolved.value, resolved.scope, resolved.dialect)
            except ParamError:
                # Missing/cyclic/unsupported expressions stay unresolved; never
                # substitute a cached source value or guess a missing binding.
                cv = canon_value(v, dialect, None, None, strict=False)
        env[k] = cv
    if typed:
        out["params"] = dict(env)
    out["env"] = env
    return out


def _carried_cards(carried: list, models: dict, issues: list):
    """Round 7 (generality, Repr.quiet_cards): type-only `.model <m> <type>` cards that the drawn devices of model m
    carry (attribute n2s_model_type) instead of a directives-box line. The card is what the drawing shows: every such
    device shows its model and its symbol shows the kind the type declares. A type that contradicts a device's drawn
    kind, or two types for one model, is a VisibleTextMismatch; a card the box defines itself is kept from the box.
    carried: [(model, type, drawn kind, cell)]; adds to `models` in place."""
    from .display import CARD_KIND
    from .netlist import ModelCard
    have = {str(k).lower() for k in models}
    by = {}
    for m, t, kind, cell in carried:
        by.setdefault(m, []).append((t, kind, cell))
    for m, lst in sorted(by.items()):
        types = {t.lower() for t, _, _ in lst}
        bad = [cell for t, kind, cell in lst if CARD_KIND.get(t.lower()) != kind]
        if not m or len(types) != 1 or bad:
            issues.append(_issue("VisibleTextMismatch", ref=f"model {m}", cell=(bad or [lst[0][2]])[0],
                                 detail=f"devices carry the card types {sorted(types)} for model {m!r}, drawn as "
                                        f"{sorted({k for _, k, _ in lst})}"))
            continue
        if m.lower() not in have:
            models[m] = ModelCard(name=m, type=lst[0][0], level=None, params_raw={})


# ============================================================================================ round-3 extractor
_P_RE = re.compile(r"^n2s_p_(.+)$")
_V_RE = re.compile(r"^n2s_v_(.+)$")
_X_RE = re.compile(r"^n2s_x_(.+)$")
_REF_RE = re.compile(r"^n2s_ref_(\d+)$")


def _close(a, b) -> bool:
    if a == b:
        return True
    try:
        return abs(a - b) <= abs(max(abs(a), abs(b))) * 1e-12
    except (TypeError, ValueError, ArithmeticError):
        return False


def _record(dd: DrawnDevice, cell: str, env: dict, dialect: str, typed: bool, issues: list) -> dict:
    """Device fields from the stored attribute layer (I1 §4.10): model, params / params_raw (evaluated in the header
    scope), param_scope, refs, expr, letter, spiceprefix, path, src; StaleValue / ParamUnparseable checks."""
    from .semantics import AmbiguousScale, canon_source, canon_value
    a = dd.hidden
    nm = dd.name or cell
    raw = {}
    for k, v in a.items():
        m = _P_RE.match(k)
        if m:
            raw[m.group(1)] = str(v)
    if dd.kind == "coupling":
        raw.pop("k", None)
    fresh = {}
    for k, v in raw.items():
        try:
            if dd.kind in ("vsrc", "isrc") and k == "value":
                fresh[k] = canon_source(v, dialect)
            else:
                fresh[k] = canon_value(v, dialect, None, env, strict=True)
        except AmbiguousScale as e:
            issues.append(_issue("ParamUnparseable", ref=f"{nm}.{k}", cell=cell, detail=f"{v!r}: {e}"))
            fresh[k] = canon_value(v, dialect, None, env, strict=False)
        except Exception as e:                                      # never crash on an Edit-Data value
            issues.append(_issue("ParamUnparseable", ref=f"{nm}.{k}", cell=cell, detail=f"{v!r}: {e}"))
            fresh[k] = canon_value(v, dialect, None, env, strict=False)
    for k, v in a.items():
        m = _V_RE.match(k)
        if not m or m.group(1) not in fresh:
            continue
        try:
            cached = canon_value(str(v), "spice", strict=False)
        except Exception:
            issues.append(_issue("ParamUnparseable", ref=f"{nm}.{m.group(1)}", cell=cell, detail=f"cache {v!r}"))
            continue
        fv, cv = fresh[m.group(1)].value, cached.value
        if fv is not None and cv is not None and not _close(fv, cv):
            issues.append(_issue("StaleValue", ref=f"{nm}.{m.group(1)}", cell=cell,
                                 detail=f"n2s_v_{m.group(1)}={v!r} but n2s_p_{m.group(1)}={raw[m.group(1)]!r} "
                                        f"evaluates to {fv}"))
    scope = {}
    for k, v in a.items():
        m = _X_RE.match(k)
        if m:
            scope[m.group(1)] = str(v)
    refs = {}
    ctrl = a.get("n2s_ref_ctrl")
    if ctrl:
        refs["ctrl"] = str(ctrl)
    ls = sorted(((int(m.group(1)), str(v)) for k, v in a.items() for m in [_REF_RE.match(k)] if m))
    if ls:
        refs["l"] = [v for _, v in ls]
    model_txt = a.get("n2s_model")
    if model_txt is None and dd.model:
        model_txt = dd.model
    rec = {"params_raw": dict(raw), "param_scope": scope, "expr": a.get("n2s_expr") or None,
           "letter": a.get("n2s_letter", "") or "", "src": a.get("n2s_src") or None,
           "kind_source": a.get("n2s_kind_source") or "drawing"}
    emit = a.get("n2s_emit")
    if emit and dd.name and emit.endswith(dd.name):
        rec["spiceprefix"] = emit[: -len(dd.name)]
    if a.get("n2s_path"):
        rec["path"] = tuple(p for p in str(a["n2s_path"]).split("/") if p)
    if typed:
        from .semantics import Canon
        rec["model"] = Canon("id", str(model_txt), None, None, dialect) if model_txt else None
        params = dict(fresh)
        if dd.kind == "coupling" and a.get("n2s_p_k") is not None:
            refs["k"] = canon_value(str(a["n2s_p_k"]), dialect, None, env, strict=False)
        rec["dialect"] = dialect
    else:
        rec["model"] = str(model_txt) if model_txt else ""
        params = dict(raw)
        if ctrl:
            params["ctrl"] = str(ctrl)
        if dd.kind == "coupling" and a.get("n2s_p_k") is not None:
            refs["k"] = str(a["n2s_p_k"])
    rec["params"] = params
    rec["refs"] = refs
    return rec


def _naming(sch, cfg) -> str:
    if (getattr(sch, "header", None) or {}).get("n2s_version"):
        return "r3"
    if cfg is not None:
        return "r3" if cfg.writer == "object" else "r2"
    w = (getattr(sch, "meta", None) or {}).get("writer")
    if not w:
        from .config import EngineConfig
        act = getattr(EngineConfig, "active", None)
        w = (act() if act is not None else EngineConfig.from_env()).writer
    return "r3" if w == "object" else "r2"


def extract(sch: Schematic, name="extracted", *, cfg=None, naming: str | None = None, ir: str | None = None,
            net_aliases=None, net_alias_dialect: str | None = None, dialect: str | None = None):
    """(Circuit, stats) of a drawing. naming 'r2' | 'r3' (default: module docstring); ir 'str' | 'canon' (r3 only;
    default from the provenance `n2s_ir`, else 'str')."""
    naming = naming or _naming(sch, cfg)
    if naming == "r2":
        return _extract_r2(sch, name)
    if naming != "r3":
        raise ValueError(f"unknown extraction naming {naming!r}")
    dc = extract_drawn(sch, dialect=dialect, net_aliases=net_aliases, net_alias_dialect=net_alias_dialect)
    header = dc.header
    typed = (ir or header.get("n2s_ir") or "str") == "canon"
    dialect = dc.dialect
    issues = dc.issues

    # ---- directives box: visible lines (what the file shows) checked against the stored statements (S == D)
    cards_lines = []
    for inst in sch.insts.values():
        if inst.role != "directives":
            continue
        vis = inst.lines()
        stored = [v for k, v in sorted(((int(k[9:]), v) for k, v in (inst.attrs or {}).items()
                                        if re.fullmatch(r"n2s_card_\d+", k)))]
        if stored and [" ".join(s.split()) for s in stored] != [" ".join(s.split()) for s in vis]:
            issues.append(_issue("VisibleTextMismatch", ref="directives", cell=inst.id,
                                 detail=f"visible {vis!r} != stored {stored!r}"))
        cards_lines.extend(vis)
    cards = parse_directive_lines(cards_lines, dialect, typed)
    for ln in cards["unparsed"]:
        issues.append(_issue("ParamUnparseable", ref="directives", detail=ln[:120]))
    env = cards["env"]

    devices, vis_text, cells = [], {}, {}
    used = {}
    carried = []
    for dd in dc.devices:
        rec = _record(dd, dd.cell, env, dialect, typed, issues)
        nm = dd.name or dd.cell
        f = _fold(nm, dialect)
        if f in used:                                  # DuplicateInstance already reported; keep both devices
            used[f] += 1
            nm = f"{nm}#{used[f]}"
        else:
            used[f] = 1
        pins = dict(dd.pins)
        if dd.kind in PIN_ROLES:
            from .symbols import OPTIONAL_PINS        # round 5: substrate / centre-tap pins of passives
            pins = {r: pins[r] for r in tuple(PIN_ROLES[dd.kind]) + OPTIONAL_PINS.get(dd.kind, ()) if r in pins}
        model = rec.pop("model")
        params = rec.pop("params")
        params["inst"] = dd.cell
        if dd.kind == "subckt" and not model:          # round-2 rule: the cell name of the box symbol
            m = re.fullmatch(r"sub_(.+)_\d+", dd.symbol)
            cellname = dd.model or (m.group(1) if m else "")
            if typed and cellname:
                from .semantics import Canon
                model = Canon("id", cellname, None, None, dialect)
            else:
                model = cellname if not typed else None
        d = Device(name=nm, kind=dd.kind, pins=pins, model=model if model is not None else None, params=params, **rec)
        devices.append(d)
        vis_text[nm] = list(dd.text_lines)
        cells[nm] = dd.cell
        if dd.hidden.get("n2s_model_type"):          # round 7 (generality): a type-only card carried by the device
            carried.append((str(dd.hidden.get("n2s_model") or dd.model or "").strip(),
                            str(dd.hidden["n2s_model_type"]), dd.kind, dd.cell))
    _carried_cards(carried, cards["models"], issues)
    for kname, ls, kval in cards["couplings"]:
        if typed:
            from .semantics import canon_value
            kv = canon_value(kval, dialect, None, env, strict=False)
        else:
            kv = kval
        devices.append(Device(name=kname, kind="coupling", pins={}, model=None if typed else "",
                              params={}, refs={"l": list(ls), "k": kv}, kind_source="drawing",
                              dialect=dialect if typed else None))
    c = Circuit(name=name, devices=devices)
    c.params = cards["params"]
    c.models = cards["models"]
    c.globals = {"0"} | cards["globals"]
    c.options = cards["options"]
    c.sim_context = cards["sim_context"]
    c.directives = cards["directives"]
    c.subckts = cards["subckts"]
    if typed:
        c.dialect = dialect
    c.meta = {"issues": issues, "drawn": dc, "visible_text": vis_text, "cells": cells, "mode": dc.mode,
              "naming": "r3", "header": dict(header)}
    if hasattr(dc, "net_alias_context"):
        c.meta["net_alias_context"] = dict(dc.net_alias_context)
    return c, dc.stats


__all__ = ["TOL", "UF", "SYM_KIND", "sym_kind", "extract", "extract_drawn", "wire_nets", "parse_directive_lines",
           "DrawnNet", "DrawnDevice", "DrawnCircuit"]
