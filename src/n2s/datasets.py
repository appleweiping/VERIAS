"""Benchmark datasets, evaluation conditions and gold (WP-I; I8 §4.1-4.4; ROUND3_PLAN §4.1-4.2; METHOD_V3 §4.4, §7.1).

T-AG  : AnalogGenie topologies (2,950 netlists shipped with the Masala-CHAI repo; 1-72 devices)
T-AL  : ALIGN-public real designs (hierarchical HSPICE, flattened; BSD-3)
T-LT  : Circuits-LTSpice human drawings (netlist extracted from the drawing; the drawing is the reference)
T-HM  : a few hand-written textbook circuits used in examples
NSX   : human-drawn open-PDK xschem cells. `nsx_dev()` = NSX-dev pool P0 (+ NSX-dev-B after the dev draw);
        `nsx_locked()` = the sealed NSX-v1 sample, refused before the freezes (I8 E2/E9)

Round-2 invariance (profile 'r2'). Every round-2 loader returns the same circuits as in round 2: same devices, pins,
names and order. Round-3 additions are data the round-2 engine never reads: `item['title']`, `item['opaque_id']`,
`item['requires']`, `Circuit.title/meta/requires/directives/interface`. Opaque circuit names (I8 E1: `al007`, `lt012`)
replace the round-2 names only when `opaque=True` or the process runs with `N2S_PROFILE=r3`; `item['id']` never changes
(result rows, artefact names and cache keys stay valid).

Conditions (`make_condition(item, condition, seed)`, plan §4.2, I8 §4.4): 'raw' (C-raw), 'anon' (C-anon), 'desc',
'title', 'hier', 'anon_keepdesc' (the round-2 `anonymize`, continuity only). `anonymize(item, seed)` is C-anon.

Loaders never drop silently: `align/circuits_ltspice/nsx_dev(with_rejects=True)` return `(items, rejects)` and
`write_manifest` writes `<set>.manifest.json` and `<set>.rejects.json`.

Gold: `align_gold()` reads the ALIGN-public `.const.json` designer constraints mirrored in `data/raw/align_gold/`
(MP gold, METHOD_V3 §4.1); `align_gold_pairs(item)` maps their symmetry pairs to IR device names.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import re
from pathlib import Path

from .netlist import (Circuit, Device, PortDecl, RailDecl, flatten_circuit, is_ground, is_ground_by_name, is_supply,
                      load_analoggenie_jsonl, parse_netlist, parse_top)

DATA = Path(os.environ.get("N2S_DATA", "/media/lenovo/data2/netlist2schematic/data"))
AG_PATH = DATA / "raw" / "analoggenie.jsonl"
ALIGN_DIR = DATA / "raw" / "align_examples"
REPO = Path(__file__).resolve().parents[2]
REPO_DATA = REPO / "data"
ALIGN_GOLD_DIR = REPO_DATA / "raw" / "align_gold"
NSX_LOCK_DIR = REPO_DATA / "locked" / "nsx_v1"
NSX_DIR = DATA / "nsx"

AG_GROUND = "VSS"            # I2 D1(b) / plan §2.5 #21: AnalogGenie has no node 0; VSS is its declared global ground
CONDITIONS = ("raw", "anon", "desc", "title", "hier", "anon_keepdesc")


def _r3_default() -> bool:
    """Round-3 data conventions (opaque names, read_asc) are on by default only under N2S_PROFILE=r3."""
    return os.environ.get("N2S_PROFILE", "r2") == "r3"


def size_tier(n: int) -> str:
    if n <= 10:
        return "S(<=10)"
    if n <= 25:
        return "M(11-25)"
    if n <= 45:
        return "L(26-45)"
    return "XL(>45)"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _tag(c: Circuit, *, title, oid, source, opaque):
    """Record title / opaque id / source on the circuit (data only); rename to the opaque id when `opaque`."""
    c.title = title
    c.meta.setdefault("source", source)
    c.meta["opaque_id"] = oid
    if opaque and c.name != oid:
        c.meta["r2_name"] = c.name
        c.name = oid


# ----------------------------------------------------------------------------------------------- AnalogGenie
def declare_ag_ground(c: Circuit, ground: str = AG_GROUND) -> Circuit:
    """Dataset ground declaration for AnalogGenie (plan §2.5 #21, I2 D1(b)): VSS is the declared global ground of every
    AG circuit (`Interface.ground_alias`, a 'declared' RailDecl, `globals`). Geometry and the round-2 engine are
    unaffected (they do not read the interface)."""
    g = ground if ground in c.nets() else next((n for n in c.nets() if n.lower() == ground.lower()), None)
    if g is None:
        return c
    c.interface.rails[g] = RailDecl(net=g, kind="ground", source="declared", domain=None)
    c.interface.ground_alias = g
    c.globals = set(c.globals) | {g}
    c.meta["ground_decl"] = g
    return c


def analoggenie(exclude_subckt=True):
    out = []
    for i, cap, c in load_analoggenie_jsonl(str(AG_PATH)):
        if exclude_subckt and any(d.kind == "subckt" for d in c.devices):
            continue
        c.meta.setdefault("source", "AnalogGenie")
        c.meta["opaque_id"] = c.name
        declare_ag_ground(c)
        out.append({"id": c.name, "circuit": c, "caption": cap, "source": "AnalogGenie"})
    return out


def stratified(items, per_tier: int, seed: int = 0):
    rng = random.Random(seed)
    tiers = {}
    for it in items:
        tiers.setdefault(size_tier(len(it["circuit"].devices)), []).append(it)
    out = []
    for t in sorted(tiers):
        pool = tiers[t]
        rng.shuffle(pool)
        out += pool[:per_tier]
    return out


def load_spice_top(text: str, name: str, *, profile: str | None = None, **parse_kw) -> Circuit:
    """Return the flattened top with its interface, cards, hierarchy and completeness ledger.

    The strict parser's top-selection helper preserves the enclosing deck. Reconstructing a Circuit from only the
    chosen subcircuit's devices loses its model cards and input audit. Explicit profile='r2' retains the archived
    loader, including underscore-flattened names, for reproduction of the round-2 benchmark.
    """
    if profile != "r2":
        return parse_top(text, name, profile=profile, **parse_kw)
    c = parse_netlist(text, name=name, profile="r2", **parse_kw)
    if c.devices and not c.subckts:
        return c
    if not c.devices and c.subckts:
        used = {d.model for s in c.subckts.values() for d in s.devices if d.kind == "subckt"}
        tops = [s for n, s in c.subckts.items() if n not in used]
        if not tops:
            tops = list(c.subckts.values())
        # prefer the one named like the file, else the last defined
        top = next((s for s in tops if s.name.lower() == name.lower()), tops[-1])
        holder = Circuit(name=name, devices=list(top.devices), ports=list(top.ports), subckts=c.subckts)
        flat = flatten_circuit(holder, sep="_")
        flat.ports = list(top.ports)
        return _norm_bulk_kinds(flat)
    return flatten_circuit(c, sep="_") if c.subckts else c


def _norm_bulk_kinds(c: Circuit) -> Circuit:
    return c


# ----------------------------------------------------------------------------------------------- ALIGN
def align(*, opaque: bool | None = None, with_rejects: bool = False, profile: str | None = None):
    """ALIGN-public example designs. Items keep the round-2 id `al_<stem>`; the opaque id `al<NNN>` (index in the sorted
    file list) and the title `<stem>` are recorded; the circuit is renamed to the opaque id only under `opaque`
    (default: N2S_PROFILE=r3). Rejected files (parse error, no device, unresolved hierarchy) are reported."""
    opaque = _r3_default() if opaque is None else opaque
    profile = profile or ("r3" if _r3_default() else "r2")
    out, rej = [], []
    for k, p in enumerate(sorted(ALIGN_DIR.glob("*.sp")), 1):
        cid, oid = f"al_{p.stem}", f"al{k:03d}"
        text = p.read_text(errors="ignore")
        try:
            c = load_spice_top(text, p.stem, profile=profile,
                               **({"dialect": "hspice", "base_dir": p.parent, "file": str(p)}
                                  if profile == "r3" else {}))
        except Exception as e:  # noqa: BLE001
            rej.append({"id": cid, "path": str(p), "reason": f"parse error: {type(e).__name__}: {e}"})
            continue
        if not c.devices:
            rej.append({"id": cid, "path": str(p), "reason": "no devices after flattening"})
            continue
        unresolved = sorted({d.model for d in c.devices if d.kind == "subckt"})
        if unresolved:
            rej.append({"id": cid, "path": str(p), "reason": f"unresolved subcircuit instance(s): {unresolved[:8]}"})
            continue
        _tag(c, title=p.stem, oid=oid, source="ALIGN", opaque=opaque)
        out.append({"id": cid, "circuit": c, "caption": None, "source": "ALIGN", "title": p.stem, "opaque_id": oid,
                    "path": str(p), "sha256": _sha256_bytes(p.read_bytes()), "requires": sorted(c.requires)})
    return (out, rej) if with_rejects else out


HANDMADE = {
    "hm_ota5t": """* 5T OTA
M1 out1 vinp tail 0 nmos
M2 vout vinn tail 0 nmos
M3 out1 out1 vdd vdd pmos
M4 vout out1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.end""",
    "hm_twostage": """* two-stage Miller op-amp
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
Cc n2 vout 1p
CL vout 0 2p
.end""",
}


def handmade():
    return [{"id": k, "circuit": parse_netlist(v, k), "caption": None, "source": "handmade"} for k, v in HANDMADE.items()]


# ----------------------------------------------------------------------------------------------- LTspice
LT_DIR = DATA / "raw" / "circuits_ltspice"
_K_RE = re.compile(r"^K[^\s]*\s", re.I)
_FUNC_RE = re.compile(r"^\.func(tion)?\b", re.I)


def asc_directives(text: str) -> list:
    """SPICE directives of an LTspice drawing: every TEXT item whose text starts with '!' (one directive per line of
    the item; LTspice stores line breaks as a literal '\\n')."""
    out = []
    for ln in text.splitlines():
        t = ln.split(None, 5)
        if len(t) == 6 and t[0] == "TEXT" and t[5].startswith("!"):
            for part in t[5][1:].split("\\n"):
                part = part.strip()
                if part:
                    out.append(part)
    return out


def _flag_asc(c: Circuit, text: str) -> list:
    """K couplings and .function definitions of an LTspice drawing: kept verbatim in Circuit.directives (K lines,
    .function text; C2) and flagged in Circuit.requires ({'K'}, {'func'}; plan §2.2, §2.5 #3) so the attribute-claim
    core can exclude them; every '!' directive is kept in meta['asc_directives']."""
    dirs = asc_directives(text)
    c.meta["asc_directives"] = dirs
    for d in dirs:
        if _K_RE.match(d + " "):
            c.directives.append(d)
            c.requires.add("K")
        elif _FUNC_RE.match(d):
            c.directives.append(d)
            c.requires.add("func")
    return dirs


def fix_asc_mirror(sch):
    """Undo the double mirror of baselines.weave.asc_to_schematic on a human LTspice drawing: for a mirrored symbol
    (rotation code M0/M90/M180/M270) it stores pins and artwork already mirrored *and* sets Inst.flipH, so pin_xy and
    the renderer mirror a second time (the pins then miss the wires: the round-2 loader rejects all 14 such drawings
    with 'unattached pins'). Clearing flipH on those device instances makes pin_xy equal the drawn geometry; the
    original flag is kept in inst.attrs['asc_mirrored']. Returns sch."""
    for inst in sch.insts.values():
        if inst.role == "device" and inst.flipH:
            inst.attrs = dict(inst.attrs or {}, asc_mirrored=True)
            inst.flipH = False
    return sch


def asc_reference(text: str, name: str = "asc"):
    """Human LTspice drawing as a reference Schematic with true pin geometry (weave reader + fix_asc_mirror)."""
    from .baselines.weave import asc_to_schematic
    return fix_asc_mirror(asc_to_schematic(text, name))


def _read_asc_available() -> bool:
    try:
        from .eda.ltspice import read_asc
        read_asc("Version 4\nSHEET 1 880 680\n", "probe")
        return True
    except NotImplementedError:
        return False
    except Exception:  # noqa: BLE001  (implemented; the probe text itself may be rejected)
        return True


def circuits_ltspice(*, opaque: bool | None = None, with_rejects: bool = False, reader: str | None = None):
    """Human-drawn LTspice schematics (github.com/mick001/Circuits-LTSpice; Schemato/Weave test set).
    Keep circuits drawn only with basic symbols; the netlist is extracted from the human drawing,
    which also serves as the human reference layout ('ref_schematic').

    reader: 'r2' (round-2 Weave-symbol reader + extract; default under profile r2), 'weave_fixed' (the same reader
    with mirrored symbols read with their true pin geometry, fix_asc_mirror: the round-2 reader rejects every drawing
    that uses a mirrored symbol) or 'read_asc' (WP-E's eda.ltspice.read_asc with values, K and directives). Default
    under N2S_PROFILE=r3: 'read_asc' once it is implemented, else 'weave_fixed'.
    K couplings and .function definitions are flagged (`requires`), never dropped silently."""
    opaque = _r3_default() if opaque is None else opaque
    if reader is None:
        reader = ("read_asc" if _read_asc_available() else "weave_fixed") if _r3_default() else "r2"
    from .baselines.weave import asc_to_schematic
    from .extract import extract
    out, rej = [], []
    seen_ids = set()
    for k, p in enumerate(sorted(LT_DIR.rglob("*.asc")), 1):
        oid = f"lt{k:03d}"
        cid = "lt_" + "".join(ch if ch.isalnum() else "_" for ch in p.stem)[:40]
        try:
            if reader == "read_asc":
                from .eda.ltspice import decode_asc, read_asc
                text = decode_asc(p.read_bytes())
                c, sch = read_asc(text, cid)
            else:
                text = p.read_text(errors="ignore")
                sch = asc_to_schematic(text, p.stem)
                if reader == "weave_fixed":
                    fix_asc_mirror(sch)
        except Exception as e:  # noqa: BLE001
            rej.append({"id": cid, "path": str(p), "reason": f"read error: {type(e).__name__}: {e}"})
            continue
        if reader != "read_asc":
            if sch.meta.get("unsupported"):
                rej.append({"id": cid, "path": str(p),
                            "reason": f"unsupported symbols: {sorted(set(sch.meta['unsupported']))[:8]}"})
                continue
            c, stats = extract(sch, name="lt_" + p.stem)
            if not c.devices:
                rej.append({"id": cid, "path": str(p), "reason": "no devices"})
                continue
            if stats.get("unattached_pins", 0) > 0:
                rej.append({"id": cid, "path": str(p), "reason": f"{stats['unattached_pins']} unattached pins"})
                continue
            # drop duplicate device names (rare in hand drawings)
            if len({d.name for d in c.devices}) != len(c.devices):
                rej.append({"id": cid, "path": str(p), "reason": "duplicate device names"})
                continue
            c.name = cid
            # LTspice shows a junction dot wherever 3+ wire arms meet; our .asc reader drops them (same rule as for Weave)
            from .baselines.annotate import add_ltspice_dots
            add_ltspice_dots(sch)
        if cid in seen_ids:     # kept as in round 2 (ids are unique on the pinned snapshot); recorded for the manifest
            c.meta["duplicate_id"] = True
        seen_ids.add(cid)
        _flag_asc(c, text)
        c.meta["reader"] = reader
        _tag(c, title=p.stem, oid=oid, source="Circuits-LTSpice", opaque=opaque)
        out.append({"id": cid, "circuit": c, "caption": None, "source": "Circuits-LTSpice", "ref_schematic": sch,
                    "path": str(p), "title": p.stem, "opaque_id": oid, "requires": sorted(c.requires),
                    "sha256": _sha256_bytes(p.read_bytes())})
    return (out, rej) if with_rejects else out


# ----------------------------------------------------------------------------------------------- manifests
def write_manifest(set_name: str, items: list, rejects: list, out_dir) -> dict:
    """Write `<set>.manifest.json` (one row per item: id, opaque id, title, source, devices, nets, requires, condition,
    sha256 of the source file) and `<set>.rejects.json` (id, path, reason) into out_dir. Returns the manifest."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for it in items:
        c = it["circuit"]
        rows.append({"id": it["id"], "opaque_id": it.get("opaque_id") or c.meta.get("opaque_id"),
                     "title": it.get("title"), "source": it.get("source"), "condition": it.get("condition"),
                     "n_dev": len(c.devices), "n_net": len(c.nets()), "tier": size_tier(len(c.devices)),
                     "requires": sorted(it.get("requires") or c.requires or ()), "sha256": it.get("sha256"),
                     "path": it.get("path")})
    man = {"set": set_name, "n_items": len(rows), "n_rejects": len(rejects), "items": rows}
    (out_dir / f"{set_name}.manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n",
                                                        encoding="utf-8")
    (out_dir / f"{set_name}.rejects.json").write_text(json.dumps(list(rejects), indent=1, sort_keys=True) + "\n",
                                                       encoding="utf-8")
    return man


def load(name: str, **kw) -> tuple:
    """`(items, rejects)` for the WP-I sets: 'ag' (AnalogGenie, subckt-free), 'ag_all', 'align', 'ltspice',
    'handmade', 'nsx_dev'. Composite benchmark sets (ag_main, ag_test, ...) stay in scripts/run_bench.load_set (WP-K)."""
    if name in ("ag", "ag_all"):
        return analoggenie(exclude_subckt=(name == "ag")), []
    if name == "align":
        return align(with_rejects=True, **kw)
    if name == "ltspice":
        return circuits_ltspice(with_rejects=True, **kw)
    if name == "handmade":
        return handmade(), []
    if name == "nsx_dev":
        return nsx_dev(with_rejects=True, **kw)
    raise ValueError(f"unknown WP-I set {name!r}")


# ----------------------------------------------------------------------------------------------- port declarations
_PIN_DIR = {"ipin": "in", "opin": "out", "iopin": "inout"}
_PININFO_DIR = {"I": "in", "O": "out", "B": "inout"}


def _role_of(net: str) -> str:
    if is_ground(net):
        return "ground"
    if is_supply(net):
        return "supply"
    return "signal"


def spice_ports(text: str, top: str | None = None) -> list:
    """Declared top-level ports of a netlist text, in declaration order, as PortDecl(direction, role, 'declared'):
    xschem `*.ipin/*.opin/*.iopin` comments and the `**.subckt <cell> <ports>` comment, `*.PININFO a:I b:O`, or the
    `.subckt` line of the top cell (`top`, else the only uninstantiated one). Directions only where declared."""
    order, dirs = [], {}
    sub_re = re.compile(r"^\*{1,2}\s*\.subckt\s+(\S+)\s*(.*)$", re.I)
    # round 7 (hierarchical cells): xschem writes each sub-cell's definition after the top cell, with its own pin
    # comments; a real `.subckt` that is not the top (named `top`, or after xschem's commented top line) opens such a
    # definition, whose pin comments up to its `.ends` are the sub-cell's pins, not the top cell's ports
    in_def, seen_commented_top = False, False
    for ln in text.splitlines():
        s = ln.strip()
        md = re.match(r"^\.subckt\s+(\S+)", s, re.I)
        if md and (md.group(1).lower() != str(top).lower() if top is not None else seen_commented_top):
            in_def = True
        elif in_def and re.match(r"^\.ends\b", s, re.I):
            in_def = False
            continue
        if sub_re.match(s):
            seen_commented_top = True
        if in_def:
            continue
        m = re.match(r"^\*\s*\.(ipin|opin|iopin)\s+(.+)$", s, re.I)
        if m:
            # round 7 (generality): xschem writes a bus pin as one comma-joined list (ctl[15],ctl[14],...,ctl[0])
            for n in m.group(2).replace(",", " ").split():
                dirs.setdefault(n, _PIN_DIR[m.group(1).lower()])
                if n not in order:
                    order.append(n)
            continue
        m = re.match(r"^\*\s*\.pininfo\s+(.+)$", s, re.I)
        if m:
            for tok in m.group(1).split():
                if ":" in tok:
                    n, d = tok.rsplit(":", 1)
                    dirs.setdefault(n, _PININFO_DIR.get(d.upper()))
                    if n not in order:
                        order.append(n)
            continue
        m = sub_re.match(s) or re.match(r"^\.subckt\s+(\S+)\s*(.*)$", s, re.I)
        if m and (s.startswith("*") or (top is not None and m.group(1).lower() == str(top).lower())):
            # round 7 (generality, sample-1 re-run): a bus pin on xschem's `**.subckt` line is one comma-joined list as in
            # the pin comments (vbiasSF: VPWR VGND bias[2],bias[1],bias[0] Vbias): one port per bit, never the joined name
            names = [n for t in m.group(2).split() if "=" not in t and t.lower() != "params:" for n in t.split(",") if n]
            # round 7 (generality): a net the designer declared as several pins (track_hold: nCLK nCLK nCLK) is one port
            names = list(dict.fromkeys(names))
            order = names + [n for n in order if n not in names]
    if not order:
        defs, used = {}, set()
        for ln in text.splitlines():
            t = ln.split()
            if t and t[0].lower() == ".subckt" and len(t) > 1:
                defs[t[1]] = [x for x in t[2:] if "=" not in x and x.lower() != "params:"]
            elif t and t[0][:1] in "Xx" and len(t) > 1:
                used.add(next((x for x in reversed(t[1:]) if "=" not in x), "").lower())
        cand = [n for n in defs if n.lower() not in used]
        pick = top if top in defs else (cand[0] if len(cand) == 1 else None)
        if pick:
            order = list(defs[pick])
    return [PortDecl(name=n, index=i, direction=dirs.get(n), role=_role_of(n), source="declared")
            for i, n in enumerate(order)]


def _item_ports(item: dict) -> list:
    """Declared ports of an item: item['top_ports'], else the circuit interface, else the source text, else the
    round-2 port names (no direction)."""
    if item.get("top_ports"):
        return list(item["top_ports"])
    c = item["circuit"]
    if getattr(c, "interface", None) is not None and c.interface.ports:
        return list(c.interface.ports)
    for key in ("spice_text", "source_text"):
        if item.get(key):
            ps = spice_ports(item[key], top=item.get("title"))
            if ps:
                return ps
    return [PortDecl(name=n, index=i, direction=None, role=_role_of(n), source="declared")
            for i, n in enumerate(c.ports or [])]


# ----------------------------------------------------------------------------------------------- conditions
_AUTO_RE = re.compile(r"^([A-Za-z]+)(\d+)((?:\[[^\]]*\])*)$")
_KIND_LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L", "diode": "D",
                "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H", "subckt": "X",
                "coupling": "K", "blackbox": "X"}
_GND_NAMES = ("vss", "gnd", "agnd", "dgnd", "avss", "dvss", "vgnd", "vssa", "gnda")
_NEG_NAMES = ("vee", "vneg")


def _rng(condition: str, seed: int, item_id: str) -> random.Random:
    # str seeds are hashed with SHA-512 by random.seed: independent of PYTHONHASHSEED
    return random.Random(f"n2s-condition|{condition}|{seed}|{item_id}")


def renumber_auto_names(names, rng: random.Random) -> dict:
    """Seeded renumbering of auto-numbered instance names (`^[A-Za-z]+\\d+` plus bus suffixes) by a random permutation
    of the numbers within each letter class (I8 §4.4 C-raw). Semantic names are kept. Returns {old: new} for every
    renamed name; the set of names in a class is preserved for names without bus suffixes."""
    groups: dict = {}
    for n in names:
        m = _AUTO_RE.match(n)
        if m:
            groups.setdefault(m.group(1), {}).setdefault(m.group(2), []).append(n)
    ren = {}
    for pre in sorted(groups):
        nums = sorted(groups[pre], key=lambda s: (int(s), s))
        perm = nums[:]
        rng.shuffle(perm)
        mp = dict(zip(nums, perm))
        for num, members in groups[pre].items():
            for n in members:
                new = f"{pre}{mp[num]}{_AUTO_RE.match(n).group(3)}"
                if new != n:
                    ren[n] = new
    return ren


def _rename_tokens(text: str, ren: dict) -> str:
    low = {k.lower(): v for k, v in ren.items()}
    return " ".join(low.get(t.lower(), t) for t in str(text).split())


def _apply_device_renames(c: Circuit, ren: dict):
    """Rename devices and every reference to them (F/H control sources, typed refs, K directives, hierarchy keys)."""
    if not ren:
        return
    low = {k.lower(): v for k, v in ren.items()}
    for d in c.devices:
        old = d.name
        d.name = ren.get(old, old)
        if d.path:
            d.path = tuple(d.path[:-1]) + (ren.get(d.path[-1], d.path[-1]),)
        ctrl = d.params.get("ctrl")
        if isinstance(ctrl, str) and ctrl.lower() in low:
            d.params["ctrl"] = low[ctrl.lower()]
        if d.refs:
            refs = {}
            for k, v in d.refs.items():
                if isinstance(v, str):
                    refs[k] = low.get(v.lower(), v)
                elif isinstance(v, tuple) and v and isinstance(v[-1], str):
                    refs[k] = tuple(v[:-1]) + (low.get(v[-1].lower(), v[-1]),)
                elif isinstance(v, list):
                    refs[k] = [low.get(x.lower(), x) if isinstance(x, str) else x for x in v]
                else:
                    refs[k] = v
            d.refs = refs
    c.directives = [_rename_tokens(x, ren) if isinstance(x, str) else x for x in c.directives]
    if c.hierarchy:
        c.hierarchy = {(tuple([ren.get(p[0], p[0])]) + tuple(p[1:]) if p else p): h for p, h in c.hierarchy.items()}


def _apply_net_renames(c: Circuit, ren: dict):
    if not ren:
        return
    for d in c.devices:
        d.pins = {r: ren.get(n, n) for r, n in d.pins.items()}
        if d.refs and isinstance(d.refs.get("v_nodes"), list):
            d.refs["v_nodes"] = [ren.get(n, n) for n in d.refs["v_nodes"]]
    c.ports = [ren.get(n, n) for n in c.ports]
    c.globals = {ren.get(n, n) for n in c.globals}
    c.net_origin = {ren.get(n, n): v for n, v in c.net_origin.items()}
    iface = c.interface
    iface.rails = {ren.get(n, n): RailDecl(net=ren.get(rd.net, rd.net), kind=rd.kind, source=rd.source,
                                           domain=rd.domain) for n, rd in iface.rails.items()}
    iface.ports = [PortDecl(name=ren.get(p.name, p.name), index=p.index, direction=p.direction, role=p.role,
                            source=p.source) for p in iface.ports]
    if iface.ground_alias:
        iface.ground_alias = ren.get(iface.ground_alias, iface.ground_alias)
    if iface.supply_alias:
        iface.supply_alias = ren.get(iface.supply_alias, iface.supply_alias)


def _rename_cells(c: Circuit, rng: random.Random) -> dict:
    """Subcircuit cell names -> cell_<k> (random order): X-instance models, c.subckts keys, hierarchy cells."""
    cells = sorted({d.model for d in c.devices if d.kind in ("subckt", "blackbox") and d.model} |
                   set(c.subckts or {}))
    if not cells:
        return {}
    order = cells[:]
    rng.shuffle(order)
    ren = {name: f"cell_{k + 1}" for k, name in enumerate(order)}
    for d in c.devices:
        if d.kind in ("subckt", "blackbox") and d.model in ren:
            d.model = ren[d.model]
    if c.subckts:
        new = {}
        for n, s in c.subckts.items():
            if hasattr(s, "name"):
                s.name = ren.get(n, n)
            new[ren.get(n, n)] = s
        c.subckts = new
    for h in (c.hierarchy or {}).values():
        if getattr(h, "cell", None) in ren:
            h.cell = ren[h.cell]
    return ren


def _rail_class(c: Circuit, n: str) -> str:
    rd = c.interface.rails.get(n) if c.interface else None
    if rd is not None and rd.kind in ("ground", "supply", "negsupply"):
        return rd.kind
    if is_ground(n):
        return "negsupply" if (n.lower() in _NEG_NAMES or n.lower().startswith(("vee", "vneg"))) else "ground"
    return "supply"


def _rail_renames(c: Circuit, rails: set) -> dict:
    """Typed rails kept typed under C-anon: supplies -> vdd, vdd2, ...; ground '0' kept; other grounds -> vss, gnd, ...;
    negative supplies -> vee, vneg (class preserved, domains numbered; names carry no design identity). The class comes
    from the declared interface rail, else from the typed-rail name rule."""
    ren = {}
    cls = {n: _rail_class(c, n) for n in rails if n != "0"}
    sup = sorted(n for n, k in cls.items() if k == "supply")
    for k, n in enumerate(sup):
        ren[n] = "vdd" if k == 0 else f"vdd{k + 1}"
    gnd = sorted(n for n, k in cls.items() if k == "ground")
    neg = sorted(n for n, k in cls.items() if k == "negsupply")
    pool = [x for x in _GND_NAMES]
    for n in gnd:
        ren[n] = pool.pop(0) if pool else n
    npool = list(_NEG_NAMES)
    for n in neg:
        ren[n] = npool.pop(0) if npool else n
    if "0" in rails:
        ren["0"] = "0"
    return ren


def _is_rail(c: Circuit, n: str) -> bool:
    if is_ground(n) or is_supply(n):
        return True
    rd = c.interface.rails.get(n) if c.interface else None
    return rd is not None and rd.kind in ("ground", "supply", "negsupply")


def make_condition(item: dict, condition: str, seed: int = 0) -> dict:
    """Evaluation condition of a benchmark item (plan §4.2, I8 §4.4). Returns a new item; the input is not modified.

      raw   C-raw: no caption, no title, no comments/paths (the circuit is rebuilt from the IR; the prompt sees only
            `* top` and device lines); top cell `top`, subckts `cell_<k>`; device lines shuffled (seeded); auto-numbered
            instance names renumbered within their letter class; semantic instance names and net names kept; declared
            port directions move into structured `top_ports`.
      anon  C-anon: C-raw, then every non-rail net (ports included) -> n<k> in random order, typed rails kept typed
            (vdd, vdd2, ..., 0/vss), every device -> <letter><k> (type-preserving, random index); rename maps stored.
      desc  C-raw + the blind one-sentence description `item['desc']` as caption (ValueError if absent).
      title C-raw + the original title, kept in `item['title_line']` and `circuit.meta['prompt_title']` for the prompt
            renderer (the circuit name stays opaque).
      hier  hierarchical input (`item['spice_text']`) re-parsed and flattened with the hierarchy kept, then C-raw.
      anon_keepdesc  the round-2 `anonymize` (captions kept, device names kept), for continuity with round-2 T5 only.

    Added keys: condition, top_ports (list[PortDecl]), net_rename / dev_rename (original -> new), dev_name_map (new ->
    original, the `name_map` for designer metrics), order_seed, orig_circuit, rename (= net_rename, round-2 key)."""
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}; known: {CONDITIONS}")
    if condition == "anon_keepdesc":
        return anonymize_r2(item, seed)
    src = item["circuit"]
    if condition == "hier":
        text = item.get("spice_text")
        if not text:
            raise ValueError(f"{item.get('id')}: C-hier needs item['spice_text'] (hierarchical source)")
        base = load_spice_top(text, item.get("title") or src.name)
    else:
        base = src
    if condition == "desc" and not item.get("desc"):
        raise ValueError(f"{item.get('id')}: C-desc needs a blind description in item['desc']")
    rng = _rng(condition, seed, str(item.get("id")))
    c = copy.deepcopy(base)
    ports = _item_ports(item)
    # ---- C-raw
    title = item.get("title") or src.title or src.meta.get("title")
    c.name = "top"
    c.title = None
    for k in ("title", "r2_name", "opaque_id", "asc_directives"):
        c.meta.pop(k, None)
    _rename_cells(c, rng)
    devs = list(c.devices)
    rng.shuffle(devs)
    c.devices = devs
    dev_ren = renumber_auto_names([d.name for d in c.devices], rng)
    _apply_device_renames(c, dev_ren)
    net_ren: dict = {}
    if condition == "anon":
        # ---- C-anon: nets
        nets = c.nets()
        rails = {n for n in nets if _is_rail(c, n)}
        nonrail = [n for n in nets if n not in rails]
        rng.shuffle(nonrail)
        net_ren = {n: f"n{k + 1}" for k, n in enumerate(nonrail)}
        net_ren.update(_rail_renames(c, rails))
        _apply_net_renames(c, net_ren)
        # ---- C-anon: devices <letter><k>, random index within the letter class
        by_letter: dict = {}
        for d in c.devices:
            letter = _KIND_LETTER.get(d.kind) or (d.letter or d.name[:1] or "B").upper()
            by_letter.setdefault(letter, []).append(d.name)
        anon_ren = {}
        for letter in sorted(by_letter):
            idx = list(range(1, len(by_letter[letter]) + 1))
            rng.shuffle(idx)
            for name, k in zip(by_letter[letter], idx):
                anon_ren[name] = f"{letter}{k}"
        _apply_device_renames(c, anon_ren)
        dev_ren = {o: anon_ren.get(dev_ren.get(o, o), dev_ren.get(o, o)) for o in [d.name for d in base.devices]}
        ports = [PortDecl(name=net_ren.get(p.name, p.name), index=p.index, direction=p.direction, role=p.role,
                          source=p.source) for p in ports]
    else:
        dev_ren = {o: dev_ren.get(o, o) for o in [d.name for d in base.devices]}
    c.interface.ports = list(ports)
    if ports:
        c.interface.source = "declared"
    c.meta["condition"] = condition
    c.meta["order_seed"] = seed
    out = {k: v for k, v in item.items() if k not in ("circuit", "caption", "spice_text", "source_text", "desc",
                                                       "top_ports", "orig_circuit", "rename")}
    out.update({"circuit": c, "caption": None, "condition": condition, "top_ports": list(ports),
                "net_rename": net_ren, "dev_rename": dev_ren,
                "dev_name_map": {v: k for k, v in dev_ren.items()}, "order_seed": seed,
                "orig_circuit": src, "title": title})
    if condition == "anon":
        out["id"] = f"{item['id']}_anon"
        out["source"] = f"{item.get('source', '')}-anon"
        out["rename"] = dict(net_ren)
    elif condition == "desc":
        out["caption"] = item["desc"]
    elif condition == "title":
        out["title_line"] = title
        c.meta["prompt_title"] = title
    elif condition == "hier":
        out["hier"] = bool(c.hierarchy) or any(getattr(d, "path", ()) and len(d.path) > 1 for d in c.devices)
    return out


def anonymize(item, seed=0):
    """C-anon (I8 §4.4; plan §4.2): no description, every non-rail net -> n<k> (ports included), typed rails kept,
    device names type-only (<letter><k>), device lines shuffled; `dev_rename`/`net_rename` (and the round-2 keys
    `rename`, `orig_circuit`) are kept for scoring. The round-2 behaviour is `anonymize_r2` /
    make_condition(item, 'anon_keepdesc')."""
    return make_condition(item, "anon", seed)


def anonymize_r2(item, seed=0):
    """Round-2 name-robustness variant (continuity only): every net except ground renamed to n<k> (random order),
    ground -> 0, device lines shuffled. Captions are kept. 'orig_circuit' keeps the true names for scoring conventions."""
    c = item["circuit"]
    rng = random.Random(seed)
    nets = [n for n in c.nets() if not is_ground_by_name(n)]
    rng.shuffle(nets)
    ren = {n: f"n{k + 1}" for k, n in enumerate(nets)}
    for n in c.nets():
        if is_ground_by_name(n):
            ren[n] = "0"
    devs = [Device(d.name, d.kind, {r: ren[x] for r, x in d.pins.items()}, d.model, dict(d.params)) for d in c.devices]
    rng.shuffle(devs)
    c2 = Circuit(name=c.name + "_anon", devices=devs)
    return {"id": item["id"] + "_anon", "circuit": c2, "caption": item.get("caption"), "source": item["source"] + "-anon",
            "orig_circuit": c, "rename": ren, "condition": "anon_keepdesc"}


def anon_set(per_tier=15, seed=0):
    base = [it for it in stratified(analoggenie(), per_tier, seed) if size_tier(len(it["circuit"].devices)) != "XL(>45)"]
    return [anonymize(it, seed) for it in base]


def anon_set_r2(per_tier=15, seed=0):
    """The round-2 'anon' set (captions kept), for continuity with the round-2 T5 numbers."""
    base = [it for it in stratified(analoggenie(), per_tier, seed) if size_tier(len(it["circuit"].devices)) != "XL(>45)"]
    return [anonymize_r2(it, seed) for it in base]


# ----------------------------------------------------------------------------------------------- NSX (dev / locked)
P0_SPLIT_SALT = "m3-split|"     # METHOD_V3 §4.4: P0-T = int(sha256("m3-split|" + id)[:8], 16) % 3 == 0


def p0_split(cell_id: str) -> str:
    """'T' (tuning) or 'C' (decision) part of P0 (METHOD_V3 §4.4)."""
    return "T" if int(hashlib.sha256((P0_SPLIT_SALT + cell_id).encode()).hexdigest()[:8], 16) % 3 == 0 else "C"


def _nsx_cell_paths(cell: dict) -> dict:
    slug = cell["repo"].replace("/", "__")
    return {"sch": NSX_DIR / "stage1" / slug / cell["path"],
            "sim": NSX_DIR / "netlists" / "sim" / f"{cell['id']}.spice",
            "lvs": NSX_DIR / "netlists" / "lvs" / f"{cell['id']}.spice"}


def _nsx_item(cell: dict, k: int, pool: str, prefix: str, opaque: bool):
    """(item, None) or (None, reject) for one NSX cell: xschem sim-mode netlist -> PDK-to-primitive converter ->
    round-2 parser (the probe engine's path, METHOD_V3 §6.1)."""
    from .pdk import to_primitive_spice
    paths = _nsx_cell_paths(cell)
    cid = cell["id"]
    if not paths["sim"].exists():
        return None, {"id": cid, "path": str(paths["sim"]), "reason": "no xschem simulation netlist (stage 2)"}
    text = paths["sim"].read_text(errors="ignore")
    conv, rep = to_primitive_spice(text, cell.get("pdk"))
    title = Path(cell["path"]).stem
    try:
        c = load_spice_top(conv, title)
    except Exception as e:  # noqa: BLE001
        return None, {"id": cid, "path": str(paths["sim"]), "reason": f"parse error: {type(e).__name__}: {e}"}
    left = sorted({d.model for d in c.devices if d.kind == "subckt"})
    ok = rep["ok"] and bool(c.devices) and not left
    oid = f"{prefix}{k:03d}"
    _tag(c, title=title, oid=oid, source=f"NSX-dev-{pool}", opaque=opaque)
    c.meta.update(pdk=cell.get("pdk"), pool=pool, convert=rep)
    ports = spice_ports(text, top=title)
    c.interface.ports = ports
    if ports:
        c.interface.source = "declared"
    slug_root = NSX_DIR / "stage1" / cell["repo"].replace("/", "__")
    closure_dirs = sorted({str((slug_root / f["path"]).parent) for f in cell.get("closure") or []})
    item = {"id": cid, "circuit": c, "caption": None, "source": f"NSX-dev-{pool}", "title": title, "opaque_id": oid,
            "sym_dirs": [str(paths["sch"].parent)] + closure_dirs + [str(slug_root)],
            "pool": pool, "split": p0_split(cid) if pool == "P0" else "C", "pdk": cell.get("pdk"),
            "tier": cell.get("tier"), "hier": bool(cell.get("hier")), "mvp_stratum": cell.get("mvp_stratum"),
            "project": cell.get("project"), "author": cell.get("author"), "top_ports": ports,
            "spice_text": text, "convert_report": rep, "ingest_ok": ok, "unresolved_cells": left,
            "sch_path": str(paths["sch"]), "sim_path": str(paths["sim"]), "lvs_path": str(paths["lvs"]),
            "dev_name_map": {n: rep["name_map"].get(n, n) for n in (d.name for d in c.devices)},
            "provenance": {"repo": cell.get("repo"), "commit": cell.get("sha"), "path": cell.get("path"),
                           "license": cell.get("license"), "sha256": cell.get("sha256_sch"),
                           "xschem_version": cell.get("xschem_version"), "pool": pool},
            "requires": sorted(c.requires)}
    return item, None


def nsx_dev(*, pools=("P0", "B"), with_rejects: bool = False, opaque: bool | None = None, dev_split: str | None = None):
    """NSX-dev cells (METHOD_V3 §4.4): P0 = the PDK-collateral pool fixed by rule (data/locked/nsx_v1/nsx_dev_pool.json),
    usable now; B = NSX-dev-B, the whole projects drawn into the dev split by the drand beacon (file written by
    scripts/nsx_tools/dev_split.py; absent until that draw). Only cells of these pools are ever opened here; NSX-v1
    candidates are never touched (lock, ROUND3_DECISIONS §3.1). Items carry the P0 T/C split, provenance, declared
    ports, the converter report and `ingest_ok`."""
    opaque = _r3_default() if opaque is None else opaque
    out, rej = [], []
    if "P0" in pools:
        pool = json.loads((NSX_LOCK_DIR / "nsx_dev_pool.json").read_text(encoding="utf-8"))
        for k, cell in enumerate(sorted(pool["cells"], key=lambda c: c["id"]), 1):
            it, r = _nsx_item(cell, k, "P0", "nsd", opaque)
            (out.append(it) if it else rej.append(r))
    if "B" in pools:
        path = Path(dev_split) if dev_split else NSX_LOCK_DIR / "nsx_dev_b.json"
        if path.exists():
            split = json.loads(path.read_text(encoding="utf-8"))
            cand = json.loads((NSX_LOCK_DIR / "candidates.json").read_text(encoding="utf-8"))
            dev_projects = set(split["dev_projects"])
            cells = sorted((c for c in cand["candidates"] if c["project"] in dev_projects), key=lambda c: c["id"])
            for k, cell in enumerate(cells, 1):
                it, r = _nsx_item(cell, k, "B", "nsb", opaque)
                (out.append(it) if it else rej.append(r))
    return (out, rej) if with_rejects else out


def nsx_reference(item: dict, sym_dirs: list | None = None) -> dict:
    """Read the designer drawing of an NSX item (its .sch with the cell's own directories and the pinned PDK/xschem
    libraries) and apply the automatic reference-acceptance rule (METHOD_V3 §4.4) against xschem's own netlist of the
    same cell. Sets item['ref_schematic'] (accepted drawings only), item['ref_acceptance'] and item['ref_drawing'];
    returns the acceptance record (with 'mirror_pairs': the designer-mirrored pairs from pin geometry)."""
    from .designer_metrics import device_kinds, mirror_pairs_from_pins, pin_coords
    from .eda.xschem_read import accept_reference, default_sym_dirs, read_sch
    dirs = list(item.get("sym_dirs") or []) + list(sym_dirs or default_sym_dirs())
    sch = read_sch(item["sch_path"], dirs)
    rec = accept_reference(sch, item["spice_text"], item.get("pdk"))
    pairs = mirror_pairs_from_pins(pin_coords(sch), device_kinds(sch))
    rec["mirror_pairs"] = sorted(sorted(p) for p in pairs)
    item["ref_drawing"] = sch
    item["ref_acceptance"] = {k: v for k, v in rec.items() if k != "net_map"}
    item["ref_schematic"] = sch if rec["accepted"] else None
    return rec


FREEZE_TAGS = ("v3-method-freeze", "v3-io-freeze", "v3-eval-freeze")


def nsx_locked(manifest: str, *, allow_unfrozen: bool = False) -> list:
    """The sealed NSX-v1 sample (I8 E2/E9). Refuses unless (1) the draw manifest exists, (2) candidates.json matches
    candidates.sha256 and the manifest's candidates_sha256, (3) every freeze tag exists in the repository and HEAD is
    not before them (override `allow_unfrozen` is logged in each item). Items carry the provenance fields required by
    the protocol test (repo, commit, path, license, sha256, frozen_at). The sample is drawn only after the freezes
    (ROUND3_DECISIONS §3.1), so before then this raises."""
    import subprocess
    mpath = Path(manifest)
    if not mpath.exists():
        raise ValueError(f"NSX-v1 manifest {mpath} does not exist: the sample is drawn only after the freezes")
    cand_b = (NSX_LOCK_DIR / "candidates.json").read_bytes()
    want = (NSX_LOCK_DIR / "candidates.sha256").read_text(encoding="ascii").split()[0]
    if _sha256_bytes(cand_b) != want:
        raise ValueError("candidates.json does not match candidates.sha256")
    man = json.loads(mpath.read_text(encoding="utf-8"))
    if man.get("candidates_sha256") != want:
        raise ValueError("manifest candidates_sha256 does not match candidates.sha256")
    missing = []
    for t in FREEZE_TAGS:
        p = subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", f"refs/tags/{t}"],
                           capture_output=True, text=True)
        if p.returncode != 0:
            missing.append(t)
        else:
            anc = subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", f"refs/tags/{t}", "HEAD"])
            if anc.returncode != 0:
                missing.append(f"{t} (not an ancestor of HEAD)")
    if missing and not allow_unfrozen:
        raise ValueError(f"freeze guard: {missing}; NSX-v1 is loaded only after every freeze")
    cand = {c["id"]: c for c in json.loads(cand_b)["candidates"]}
    frozen_at = man.get("frozen_at") or man.get("round_test")
    items = []
    for k, s in enumerate(man["sample"], 1):
        cell = cand[s["id"]]
        it, r = _nsx_item(cell, k, "v1", "nsx", True)
        if it is None:
            items.append({"id": cell["id"], "circuit": Circuit(name=f"nsx{k:03d}", devices=[]), "reject": r,
                          "source": "NSX-v1", "provenance": {}})
            continue
        it["source"] = "NSX-v1"
        it["stratum"] = s.get("stratum")
        it["provenance"].update(license=",".join(cell.get("license") or []), frozen_at=str(frozen_at),
                                override=bool(missing))
        items.append(it)
    return items


# ----------------------------------------------------------------------------------------------- ALIGN gold
def _gold_group_members(cons: list) -> dict:
    return {c["instance_name"]: list(c.get("instances") or []) for c in cons
            if c.get("constraint") == "GroupBlocks" and c.get("instance_name")}


def align_const_pairs(cons: list) -> dict:
    """Symmetry gold of one ALIGN constraint list: {'pairs': [[a, b], ...] (device-level mirrored pairs),
    'self_symmetric': [device or group on the axis], 'groups': {group: members}, 'sources': {pair: [constraint
    kinds]}}. SymmetricBlocks [a, b] pairs devices; a pair of 2-member groups pairs their members by position; a single
    2-member group is a mirrored pair of its members; SymmetricNets pins pair their devices by index."""
    groups = _gold_group_members(cons)
    pairs: dict = {}
    selfsym = []

    def add(a, b, why):
        if a and b and a != b:
            key = tuple(sorted((a, b)))
            pairs.setdefault(key, set()).add(why)
    for c in cons:
        kind = c.get("constraint")
        if kind == "SymmetricBlocks":
            for p in c.get("pairs") or []:
                if len(p) == 1:
                    g = groups.get(p[0])
                    if g and len(g) == 2:
                        add(g[0], g[1], "SymmetricBlocks:group")
                    else:
                        selfsym.append(p[0])
                elif len(p) == 2:
                    ga, gb = groups.get(p[0]), groups.get(p[1])
                    if ga and gb and len(ga) == len(gb):
                        for a, b in zip(ga, gb):
                            add(a, b, "SymmetricBlocks:groups")
                    elif not ga and not gb:
                        add(p[0], p[1], "SymmetricBlocks")
        elif kind == "SymmetricNets":
            for a, b in zip(c.get("pins1") or [], c.get("pins2") or []):
                add(a.split("/")[0], b.split("/")[0], "SymmetricNets")
    return {"pairs": [list(k) for k in sorted(pairs)], "self_symmetric": sorted(set(selfsym)), "groups": groups,
            "sources": {f"{a}|{b}": sorted(v) for (a, b), v in sorted(pairs.items())}}


def align_gold(gold_dir=None) -> dict:
    """ALIGN-public designer constraints mirrored at the pinned SHA in data/raw/align_gold (see its README):
    {cell: {'file', 'example', 'constraints', 'pairs', 'self_symmetric', 'groups', 'power', 'ground', 'clock'}} for
    every `<cell>.const.json` (variants `<cell>.const.<k>.json` are under 'variants')."""
    root = Path(gold_dir) if gold_dir else ALIGN_GOLD_DIR
    man = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    out = {}
    for f in man["files"]:
        p = root / f["path"]
        cons = json.loads(p.read_text(encoding="utf-8"))
        name = Path(f["path"]).name
        cell = name.split(".const")[0]
        rec = {"file": f["path"], "example": f["example"], "constraints": cons, **align_const_pairs(cons),
               "power": [x for c in cons if c.get("constraint") == "PowerPorts" for x in c.get("ports", [])],
               "ground": [x for c in cons if c.get("constraint") == "GroundPorts" for x in c.get("ports", [])],
               "clock": [x for c in cons if c.get("constraint") == "ClockPorts" for x in c.get("ports", [])]}
        if re.search(r"\.const\.\d+\.json$", name):
            out.setdefault(cell, {}).setdefault("variants", []).append(rec)
        else:
            prev = out.get(cell, {})
            if "file" in prev and prev["example"] != rec["example"]:
                key = f"{rec['example']}/{cell}"
                out[key] = rec
            else:
                rec["variants"] = prev.get("variants", [])
                out[cell] = rec
    for rec in out.values():
        if "file" in rec and not rec["pairs"] and rec.get("variants"):
            # e.g. the finfet `comparator`: empty main file, symmetry declared in its numbered variants
            union = sorted({tuple(p) for v in rec["variants"] for p in v["pairs"]})
            rec["pairs"] = [list(p) for p in union]
            rec["self_symmetric"] = sorted({s for v in rec["variants"] for s in v["self_symmetric"]})
            rec["pairs_from"] = "variants"
    return out


def align_gold_pairs(item: dict, gold: dict | None = None) -> list:
    """Gold mirrored pairs of an ALIGN benchmark item mapped to its IR device names (case-insensitive; flattened
    names `<inst>_<dev>` match the constraint's leaf names only when unique). [] if the design declares none."""
    gold = align_gold() if gold is None else gold
    title = item.get("title") or str(item.get("id", "")).removeprefix("al_")
    rec = gold.get(title)
    if not rec or not rec.get("pairs"):
        return []
    names = {d.name.lower(): d.name for d in item["circuit"].devices}
    out = []
    for a, b in rec["pairs"]:
        na, nb = names.get(a.lower()), names.get(b.lower())
        if na and nb:
            out.append((na, nb))
    return out


__all__ = ["size_tier", "analoggenie", "declare_ag_ground", "stratified", "load_spice_top", "align", "handmade",
           "circuits_ltspice", "asc_directives", "fix_asc_mirror", "asc_reference", "write_manifest", "load", "spice_ports", "make_condition",
           "renumber_auto_names", "anonymize", "anonymize_r2", "anon_set", "anon_set_r2", "p0_split", "nsx_dev",
           "nsx_reference", "nsx_locked", "align_const_pairs", "align_gold", "align_gold_pairs", "designer_pairs",
           "CONDITIONS"]


def designer_pairs(item: dict, tol: float = 5.0) -> list:
    """Designer-mirrored device pairs of an item's reference drawing (LTspice `ref_schematic`, NSX accepted
    reference), from pin geometry (METHOD_V3 §7.1 WP-I MP gold; designer_metrics.mirror_pairs_from_pins), as sorted
    name pairs. [] without a reference."""
    from .designer_metrics import device_kinds, mirror_pairs_from_pins, pin_coords
    ref = item.get("ref_schematic")
    if ref is None:
        return []
    kinds = {d.name: d.kind for d in item["circuit"].devices} if item.get("circuit") is not None else None
    dk = device_kinds(ref)
    if kinds:
        dk.update({k: v for k, v in kinds.items() if k in dk})
    return sorted(sorted(p) for p in mirror_pairs_from_pins(pin_coords(ref), dk, tol))
