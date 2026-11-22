"""AMSchem (Shi et al., arXiv:2611.12333), re-implemented from the paper as a round-8 baseline arm. No code was
released; this follows the paper's description stage by stage, on our model layer, our symbol library and our gate.

Pipeline (paper Sec. III; levels L1-L3):
  Stage 1, DrawingIntent (L1).
    * Building-block matching: the paper's 18-entry library (Table I; BLOCKS below), matched on the circuit's typed
      device-net graph. The paper uses VF3 subgraph monomorphism with symmetry reduction, pruning and a per-reference
      cap; the 18 patterns are two- to four-transistor structures, matched here by their defining connections
      (shared gate / source / drain nets, diode connection, rail) with the same effect: each instance once (symmetry
      reduced), larger blocks first, a device in at most CAP blocks.
    * An LLM writes a coordinate-free plan: a Schematic Prototype (blocks and devices in rows, signal flow, symmetry)
      and Drawing Principles.
    * An L1 agent refines the intent against consistency criteria (every device exactly once, blocks as matched,
      symmetric pairs mirrored, supplies up and grounds down, inputs left and outputs right).
  Stage 2, SchematicIR (L2).
    * LLM geometry grounding: the LLM writes the complete SchematicIR - symbol instances with coordinates, Manhattan
      wires between terminal anchors, labels - as JSON. The symbols are our house symbols (the table the editor-
      scripting baselines get); anchors are computed from them.
    * A deterministic validator reports E_net (pins of one net not joined), E_short (nets joined), E_overlap
      (device overlap, wires through unrelated bodies) and E_rule (schema, symbol / terminal references, non-Manhattan
      segments, unknown nets).
    * Bounded LLM repair (MAX_REPAIR rounds) until no issue is left; the IR with the fewest issues is kept.
  Stage 3, visual feedback (L3).
    * The IR is rendered (our renderer of the drawing IR: AMSchem renders its own IR), and risk regions are
      proposed: building-block regions (R_BBL), patches around the validator's warnings (R_patch) and high-degree
      nets (R_highdeg).
    * A visual critic diagnoses the region crops with the netlist as context.
    * A bounded visual refinement revises the IR. It is re-validated and kept only when it passes the gate and adds
      no validator issue (MAX_VISUAL rounds).
  Then our gate (xschem save / reopen / netlist, name-bound compare + isomorphism) on the final IR as an xschem file:
  the same verdict as every arm.

Deviations (necessary or unspecified in the paper; recorded in every record's config):
  * The backbone is ours (Claude Opus 5.5, the subscription CLI), as for every model arm, so the comparison isolates
    the method.
  * SchematicIR uses our house symbols and xschem coordinates, so the output is an editable xschem file under the
    common gate.
  * Unspecified bounds are fixed here: MAX_REPAIR 3, MAX_VISUAL 2, TOP_REGIONS 6, CAP 2.
  * Hierarchy: the paper names it as future work. Here a sub-circuit instance is drawn as its block symbol, as in
    LLM-direct and our method, and the IR is validated against that circuit (the one the symbol table describes and
    the gate compares). The block matcher sees the top-level devices only.
  * Every model call is stateless, so the repair and visual-refinement prompts restate the netlist, the symbol
    table and the current IR (the paper's repair sees its IR and the validator's report).
  * Acceptance is the common gate, as for every arm: the validator steers repair and is recorded, but it does not
    veto an output that xschem netlists exactly. A visual refinement is kept when it passes the gate and does not
    add validator issues.
  * The building-block matcher is structural, not a VF3 library call; it has the same patterns and outcome.

Direct-IR (the paper's one-pass baseline) and Direct-IR + Few-shot are `run(..., mode="direct")` and
`mode="direct_fewshot"`: the grounding prompt alone (no blocks, plan, repair or visual stage); few-shot shows k dev
exemplars' official arrangements as SchematicIR (n2s.topo_sim, family-disjoint; each re-drawn on the house symbols by
the engine with the official placement pinned, since no official drawing fits our symbols exactly).

    run(deck_text, out_dir, client, name, *, mode="full", render=True, fewshot=None) -> dict
    match_blocks(circuit) -> [{"id", "type", "devices"}]
    ir_to_drawing(ir, circuit, symbols) -> (Drawing, [rule issues])
    validate(dr, circuit, rule_issues) -> {"net", "short", "overlap", "rule"}
"""
from __future__ import annotations

import json
import re
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

ARM = "amschem"
MAX_REPAIR = 3
MAX_VISUAL = 2
TOP_REGIONS = 6
CAP = 2
GRID = 10
MAX_TOKENS = 16000

# ------------------------------------------------------------------------------------------ building blocks (Table I)
BLOCKS = (
    ("nmos_mirror2", "Two-transistor NMOS current mirror"),
    ("nmos_cascode_mirror2", "Two-branch NMOS cascode current mirror"),
    ("pmos_mirror2", "Two-transistor PMOS current mirror"),
    ("pmos_cascode_mirror2", "Two-branch PMOS cascode current mirror"),
    ("nmos_cs", "Single NMOS common-source device"),
    ("pmos_cs", "Single PMOS common-source device"),
    ("nmos_mirror_pairs", "Two adjacent NMOS current-mirror pairs"),
    ("nmos_cascode_array4", "Four-branch NMOS cascode mirror array"),
    ("pmos_mirror_pairs", "Two adjacent PMOS current-mirror pairs"),
    ("pmos_cascode_array4", "Four-branch PMOS cascode mirror array"),
    ("nmos_shared_gate_pair", "NMOS pair with a shared gate and source rail, and separate drains"),
    ("pmos_shared_gate_pair", "PMOS pair with a shared gate and source rail, and separate drains"),
    ("nmos_diff_pair_tail", "NMOS differential pair with a tail device"),
    ("pmos_diff_pair_tail", "PMOS differential pair with an upper tail device"),
    ("nmos_cascode_pair", "Two NMOS cascode devices sharing a gate bias"),
    ("pmos_cascode_pair", "Two PMOS cascode devices sharing a gate bias"),
    ("nmos_cs_pair", "Two NMOS common-source devices tied to VSS"),
    ("pmos_cs_pair", "Two PMOS common-source devices tied to VDD"),
)
BLOCK_NAMES = dict(BLOCKS)


def _rail(net: str, pol: str) -> bool:
    from ..netlist import is_ground, is_supply

    return is_ground(net) if pol == "nmos" else is_supply(net)


def match_blocks(circuit) -> list:
    """Instances of the 18 blocks in the circuit (module docstring): [{"id": "B<k>", "type", "name", "devices"}],
    larger blocks first, each device in at most CAP blocks."""
    mos = {d.name: d for d in circuit.devices if d.kind in ("nmos", "pmos")}
    found = []

    def P(d, r):
        return d.pins.get(r)

    for pol in ("nmos", "pmos"):
        ds = sorted(n for n, d in mos.items() if d.kind == pol)
        diode = {n for n in ds if P(mos[n], "d") == P(mos[n], "g")}
        by_gs = defaultdict(list)
        for n in ds:
            by_gs[(P(mos[n], "g"), P(mos[n], "s"))].append(n)
        mirrors = []
        for (_g, _s), grp in by_gs.items():
            if len(grp) >= 2 and any(n in diode for n in grp):
                mirrors.append(sorted(grp))
        # cascode mirrors: an upper mirror whose sources are the lower mirror's drains, branch by branch
        for lo, up in combinations(mirrors, 2):
            for a, b in ((lo, up), (up, lo)):
                link = {x: y for x in a for y in b if P(mos[y], "s") == P(mos[x], "d")}
                if len(link) >= 2:
                    br = sorted(link)[:4]
                    devs = sorted(set(br) | {link[x] for x in br})
                    t = f"{pol}_cascode_array4" if len(br) >= 4 else f"{pol}_cascode_mirror2"
                    found.append((t, devs))
        for grp in mirrors:
            found.append((f"{pol}_mirror_pairs" if len(grp) >= 3 else f"{pol}_mirror2", grp))
        # differential pair with tail: two devices on one non-rail source net, different gates and drains, and a
        # same-polarity device whose drain is that net
        by_s = defaultdict(list)
        for n in ds:
            by_s[P(mos[n], "s")].append(n)
        for s_net, grp in by_s.items():
            if _rail(s_net, pol):
                continue
            tails = [n for n in ds if P(mos[n], "d") == s_net and n not in grp]
            for a, b in combinations(sorted(grp), 2):
                if P(mos[a], "g") != P(mos[b], "g") and P(mos[a], "d") != P(mos[b], "d") and tails:
                    found.append((f"{pol}_diff_pair_tail", sorted([a, b, tails[0]])))
        for a, b in combinations(ds, 2):
            da, db = mos[a], mos[b]
            same_g = P(da, "g") == P(db, "g")
            if same_g and P(da, "s") == P(db, "s") and _rail(P(da, "s"), pol) and P(da, "d") != P(db, "d") \
                    and a not in diode and b not in diode:
                found.append((f"{pol}_shared_gate_pair", [a, b]))
            elif same_g and P(da, "s") != P(db, "s") and P(da, "d") != P(db, "d") \
                    and not _rail(P(da, "s"), pol) and not _rail(P(db, "s"), pol):
                found.append((f"{pol}_cascode_pair", [a, b]))
            elif not same_g and _rail(P(da, "s"), pol) and _rail(P(db, "s"), pol) and P(da, "d") != P(db, "d"):
                found.append((f"{pol}_cs_pair", [a, b]))
        for n in ds:
            if _rail(P(mos[n], "s"), pol) and n not in diode:
                found.append((f"{pol}_cs", [n]))
    # symmetry reduction (one instance per device set and type), larger first, per-device cap
    seen, uses, out = set(), defaultdict(int), []
    for t, devs in sorted(found, key=lambda x: (-len(x[1]), x[0], x[1])):
        key = (t, tuple(devs))
        if key in seen or any(uses[d] >= CAP for d in devs):
            continue
        seen.add(key)
        for d in devs:
            uses[d] += 1
        out.append({"id": f"B{len(out) + 1}", "type": t, "name": BLOCK_NAMES[t], "devices": list(devs)})
    return out


# ------------------------------------------------------------------------------------------------------------ prompts
SYSTEM = ("You are an expert analog IC designer who draws clean, readable transistor-level schematics. Answer with "
          "one JSON object only.")

PLAN = """Netlist:
```spice
{deck}
```

Building blocks matched in the netlist (structural library of analog drawing blocks):
{blocks}

Write a coordinate-free drawing plan (DrawingIntent) as JSON:
{{"prototype": {{"rows": [[<block id or device name>, ...], ...]   (top row first, left to right; every device appears once, through its block or by name),
               "signal_flow": "<input -> ... -> output>",
               "symmetry": [["<device a>", "<device b>"], ...]   (pairs to draw as mirror images),
               "port_sides": {{"<port net>": "L|R|T|B"}}}},
 "principles": ["<drawing principle you will follow>", ...]}}
Follow analog drawing conventions: supplies at the top, ground at the bottom, current flowing down, inputs on the left,
outputs on the right, differential and mirror structures symmetric, blocks drawn together."""

REFINE = """Netlist:
```spice
{deck}
```

Building blocks: {blocks}

Draft DrawingIntent:
{plan}

Check the intent against these consistency criteria and return the corrected DrawingIntent (same JSON format):
1. every device of the netlist appears exactly once (directly or through one block);
2. each matched block is kept together in one row or in adjacent rows;
3. every symmetry pair is drawn in one row as mirror images;
4. PMOS / supply side above NMOS / ground side; current flows down;
5. inputs on the left, outputs on the right, bias on the side;
6. the rows follow the signal flow.
Return the full corrected JSON."""

IR_FORMAT = """SchematicIR (JSON; coordinates in xschem units, multiples of 10, y grows DOWN):
{{"instances": [{{"id": "<device name exactly as in the netlist>", "symbol": "<symbol file>", "x": <int>, "y": <int>,
                "rot": 0|1|2|3, "flip": 0|1}}, ...],
 "wires": [{{"net": "<net>", "points": [[x, y], [x, y], ...]}}, ...],
 "labels": [{{"net": "<net>", "x": <int>, "y": <int>, "kind": "net|power|ground|port"}}, ...]}}
* every device exactly once; a pin's position = instance (x, y) + its offset from the symbol table, transformed by
  flip (x -> -x) then rot (quarter turns clockwise: (x, y) -> (-y, x) per turn);
* wires are Manhattan polylines (consecutive points share x or y) whose ends lie on the pins of their net or on other
  wires of the same net; wires of different nets may cross but never touch;
* a "power" / "ground" label at a pin or wire end connects it to that rail; a "net" label joins all points labelled
  with the same net; every port net gets one "port" label;
* no wire runs through a device's symbol box unless it is that device's own net; devices do not overlap."""

GROUND = """Netlist:
```spice
{deck}
```

{symbols}

{intent}{fewshot}Write the complete SchematicIR of this circuit.

{ir_format}"""

REPAIR = """Netlist:
```spice
{deck}
```

{symbols}

Your SchematicIR:
{ir}

It has these issues (deterministic validator):
{issues}

Return the complete corrected SchematicIR (same JSON format). Keep everything that is not involved in an issue.

{ir_format}"""

CRITIC = """Netlist:
```spice
{deck}
```

The images are crops of the rendered schematic, one per risk region:
{regions}

For each region, say what makes it hard to read (crossings, detours, crowding, a broken mirror / differential
symmetry, a misplaced device or port, a bias or feedback path drawn against convention) and how to fix it in the
geometry. Answer as JSON {{"issues": [{{"region": "R1", "problem": "...", "fix": "..."}}, ...]}}; an empty list when a
region is fine."""

VREFINE = """Netlist:
```spice
{deck}
```

{symbols}

Current SchematicIR:
{ir}

A visual review of the rendered schematic found:
{issues}

Revise the SchematicIR to fix these issues, changing only the devices, wires and labels involved (bounded repair).
Return the complete SchematicIR.

{ir_format}"""


# ------------------------------------------------------------------------------------------------------ model calls
class Calls:
    """Model calls of one pair: ModelRequest with JSON output, infrastructure retries as the draft arms', one record
    per attempt (studio.drivers call-record shape)."""

    def __init__(self, client, key: str):
        self.client, self.key = client, key
        self.calls: list = []
        self.infra_error = None
        self.n = 0

    def ask(self, step: str, text: str, images=()) -> dict | None:
        from ..model import Message, ModelRequest, ModelResponse
        from ..studio import drivers as D

        if self.infra_error:
            return None
        self.n += 1
        req = ModelRequest(system=SYSTEM, messages=[Message("user", text, images=list(images))],
                           max_tokens=MAX_TOKENS, json_output=True, tag=f"amschem_{step}:{self.key}",
                           meta={"baseline": ARM, "step": step, "call": self.n})
        for attempt in range(D.INFRA_RETRIES + 1):
            try:
                r = self.client.complete(req)
            except Exception as x:  # noqa: BLE001
                r = ModelResponse("", getattr(self.client, "provider", "?"), getattr(self.client, "model", ""),
                                  error=f"client raised {type(x).__name__}: {str(x)[:300]}")
            e = D.infra_error(r)
            self.calls.append({"tag": step, "step": step, "call": self.n, "attempt": attempt, "ok": r.ok,
                               "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
                               "latency_s": round(float(r.latency_s or 0.0), 3), "provider": r.provider,
                               "model": r.model, "cached": bool(r.cached), "n_images": req.n_images(),
                               "fingerprint": req.fingerprint()[:16], **({"infra_error": True} if e else {})})
            if e is None:
                return r.data if isinstance(r.data, dict) else None
            if attempt == D.INFRA_RETRIES or any(e.startswith(m) for m in D.NO_RETRY_ERRORS):
                self.infra_error = f"{step}: {e}"
                return None
            time.sleep(D.INFRA_BACKOFF_S[min(attempt, len(D.INFRA_BACKOFF_S) - 1)] if isinstance(
                getattr(D, "INFRA_BACKOFF_S", None), (list, tuple)) else float(getattr(D, "INFRA_BACKOFF_S", 5.0)))
        return None


# ------------------------------------------------------------------------------------------------- IR <-> drawing
def symbol_lookup(session) -> dict:
    from ..io import xschem as XS

    out = dict(XS.HOUSE)
    for h in (getattr(session, "blocks", None) or {}).values():
        out[h.file] = h
    return out


def ir_to_drawing(ir: dict, circuit, symbols: dict):
    """(Drawing, rule issues) of a SchematicIR: devices with their pins at the anchors the symbols give."""
    from ..drawing import DDevice, DLabel, DPin, Drawing, DWire
    from ..io import xschem as XS

    rule: list = []
    dr = Drawing(name=getattr(circuit, "name", "amschem"), unit=10.0)
    devs = {d.name: d for d in circuit.devices}
    nets = {n for d in circuit.devices for n in d.pins.values()}
    if not isinstance(ir, dict):
        return dr, ["the reply is not a SchematicIR object"]
    for inst in ir.get("instances") or []:
        try:
            name, f = str(inst["id"]), str(inst["symbol"])
            x, y, rot, flip = int(inst.get("x", 0)), int(inst.get("y", 0)), int(inst.get("rot", 0)), \
                int(inst.get("flip", 0))
        except (KeyError, TypeError, ValueError):
            rule.append(f"malformed instance {str(inst)[:80]}")
            continue
        d = devs.get(name)
        if d is None:
            rule.append(f"instance {name} is not a netlist device")
            continue
        if name in dr.devices:
            rule.append(f"device {name} placed twice")
            continue
        h = symbols.get(f)
        if h is None:
            rule.append(f"{name}: unknown symbol {f}")
            continue
        if h.kind != d.kind and not (d.kind == "subckt" and h.kind == "subckt"):
            rule.append(f"{name}: symbol {f} is a {h.kind}, the device is a {d.kind}")
            continue
        if rot not in (0, 1, 2, 3) or flip not in (0, 1):
            rule.append(f"{name}: rot must be 0-3 and flip 0-1")
            continue
        roles = XS._port_roles([r for r, _x, _y in h.pins]) if d.kind == "subckt" else [r for r, _x, _y in h.pins]
        pins = {}
        for role, (_r, px, py) in zip(roles, h.pins):
            if role not in d.pins:
                continue
            dx, dy = XS.xs_xf((px, py), rot, flip)
            pins[role] = DPin(role, x + dx, y + dy, d.pins[role])
        missing = set(d.pins) - set(pins)
        if missing and not (d.kind in ("nmos", "pmos") and missing == {"b"} and d.pins.get("b") == d.pins.get("s")):
            rule.append(f"{name}: symbol {f} has no pin for {sorted(missing)}")
        corners = [XS.xs_xf(c, rot, flip) for c in ((0, 0), (h.w, 0), (0, h.h), (h.w, h.h))]
        xs, ys = [x + c[0] for c in corners], [y + c[1] for c in corners]
        rdeg, mirror = XS.xs_to_drawing_orient(rot, flip)
        dr.devices[name] = DDevice(name=name, kind=d.kind, x=x, y=y, rot=rdeg, mirror=mirror, pins=pins,
                                   bbox=(min(xs), min(ys), max(xs), max(ys)), model=d.model,
                                   params=dict(d.params or {}), symbol=f)
    for n in sorted(set(devs) - set(dr.devices)):
        rule.append(f"device {n} is not placed")
    for w in ir.get("wires") or []:
        net, pts = w.get("net") if isinstance(w, dict) else None, (w.get("points") if isinstance(w, dict) else None)
        if net not in nets:
            rule.append(f"wire of unknown net {net!r}")
            continue
        try:
            pts = [(float(p[0]), float(p[1])) for p in pts]
        except (TypeError, ValueError, IndexError):
            rule.append(f"wire of {net}: malformed points")
            continue
        if len(pts) < 2:
            rule.append(f"wire of {net}: fewer than two points")
            continue
        if any(a[0] != b[0] and a[1] != b[1] for a, b in zip(pts, pts[1:])):
            rule.append(f"wire of {net}: a segment is not Manhattan")
        dr.wires.append(DWire(net=net, pts=pts))
    for lab in ir.get("labels") or []:
        try:
            net, kind = str(lab["net"]), str(lab.get("kind", "net"))
            x, y = float(lab["x"]), float(lab["y"])
        except (KeyError, TypeError, ValueError):
            rule.append(f"malformed label {str(lab)[:80]}")
            continue
        if net not in nets:
            rule.append(f"label of unknown net {net!r}")
            continue
        if kind not in ("net", "power", "ground", "port"):
            kind = "net"
        dr.labels.append(DLabel(net=net, x=x, y=y, kind=kind, text=net))
    return dr, rule


OVERLAP_CODES = ("device_overlap", "wire_through_device")


def validate(dr, circuit, rule: list) -> dict:
    from ..drawcheck import check
    from ..io.gallery import geometric_connectivity

    iss = {"net": [], "short": [], "overlap": [], "rule": list(rule)}
    try:
        geo = geometric_connectivity(dr)
        iss["net"] = [f"net {n}: its pins form {k} unjoined groups" for n, k in sorted(geo["unreachable"].items())]
        iss["short"] = [f"nets {', '.join(map(str, s))} touch (short)" for s in geo["shorts"] + geo["label_shorts"]]
    except Exception as e:  # noqa: BLE001
        iss["rule"].append(f"connectivity check failed: {type(e).__name__}: {str(e)[:120]}")
    try:
        for f in check(dr):
            if f["code"] in OVERLAP_CODES and f["severity"] in ("error", "warning"):
                iss["overlap"].append(f"{f['code']}: {f['message'][:160]}")
    except Exception as e:  # noqa: BLE001
        iss["rule"].append(f"geometry check failed: {type(e).__name__}: {str(e)[:120]}")
    return iss


def n_issues(iss: dict) -> int:
    return sum(len(v) for v in iss.values())


def issues_text(iss: dict, limit: int = 40) -> str:
    lines = [f"E_{k}: {m}" for k in ("rule", "net", "short", "overlap") for m in iss[k]]
    return "\n".join(lines[:limit]) + (f"\n... {len(lines) - limit} more" if len(lines) > limit else "")


# --------------------------------------------------------------------------------------------------- risk regions
def risk_regions(dr, blocks: list) -> list:
    """[(id, source, (x0, y0, x1, y1), what)]: R_highdeg (nets with >= 4 pins), R_BBL (block extents), R_patch
    (around the validator's warnings), at most TOP_REGIONS, in that order (the paper's most and least frequent
    sources first and last)."""
    from ..drawcheck import check

    pad = 3 * GRID
    out = []
    deg = defaultdict(list)
    for d in dr.devices.values():
        for p in d.pins.values():
            deg[p.net].append((p.x, p.y))
    for net, pts in sorted(deg.items(), key=lambda kv: -len(kv[1])):
        if len(pts) >= 4:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            out.append(("R_highdeg", (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad), f"net {net}"))
    for b in blocks:
        bx = [dr.devices[n].bbox for n in b["devices"] if n in dr.devices and dr.devices[n].bbox]
        if bx:
            out.append(("R_BBL", (min(x[0] for x in bx) - pad, min(x[1] for x in bx) - pad, max(x[2] for x in bx) + pad,
                                  max(x[3] for x in bx) + pad), f"{b['name']} ({', '.join(b['devices'])})"))
    try:
        for f in check(dr):
            if f["severity"] == "warning":
                x0, y0, x1, y1 = f["box"]
                out.append(("R_patch", (x0 - pad, y0 - pad, x1 + pad, y1 + pad), f["code"]))
    except Exception:  # noqa: BLE001
        pass
    # keep the order, drop near-duplicates, cap
    keep = []
    for src, box, what in out:
        if any(abs(box[0] - k[1][0]) < GRID and abs(box[1] - k[1][1]) < GRID and abs(box[2] - k[1][2]) < GRID
               for k in keep):
            continue
        keep.append((src, box, what))
    order = [k for k in keep if k[0] == "R_highdeg"][:3] + [k for k in keep if k[0] == "R_BBL"][:3] + \
        [k for k in keep if k[0] == "R_patch"]
    return [(f"R{i + 1}", src, box, what) for i, (src, box, what) in enumerate(order[:TOP_REGIONS])]


def crop_pngs(dr, regions: list, out_dir: Path) -> list:
    """One PNG per region: the drawing rendered by the IR renderer (n2s.io.render.drawing_to_svg) with its viewBox set
    to the region (the renderer works in drawing coordinates)."""
    from ..io.render import drawing_to_svg, svg_to_png

    out_dir.mkdir(parents=True, exist_ok=True)
    svg = drawing_to_svg(dr, scale=2.0)
    paths = []
    for rid, _src, (x0, y0, x1, y1), _what in regions:
        w, h = max(x1 - x0, 4 * GRID), max(y1 - y0, 4 * GRID)
        s = re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"',
                   f'width="{w * 2:.0f}" height="{h * 2:.0f}" viewBox="{x0:.2f} {y0:.2f} {w:.2f} {h:.2f}"', svg, count=1)
        p = out_dir / f"{rid}.png"
        svg_to_png(s, p)
        paths.append(p)
    return paths


def _complete_ports(dr, circuit) -> list:
    """Declared ports the IR gives no port label: completed by our heuristic (engine7.ensure_ports), as for
    EEschematic; the record lists them."""
    from ..engine7 import ensure_ports

    have = {lab.net for lab in dr.labels if lab.kind == "port"}
    declared = [p for p in (getattr(circuit, "ports", None) or []) if p]
    missing = [p for p in declared if p not in have]
    if missing:
        ensure_ports(dr, declared)
    return missing


# -------------------------------------------------------------------------------------------------------- pipeline
def config(mode: str = "full") -> dict:
    return {"mode": mode, "max_repair": MAX_REPAIR if mode == "full" else 0,
            "max_visual": MAX_VISUAL if mode == "full" else 0, "top_regions": TOP_REGIONS, "block_cap": CAP,
            "blocks": len(BLOCKS), "symbols": "n2s house symbols (xschem)", "flatten_hierarchy": True}


def drawing_to_ir(dr) -> dict | None:
    """A drawing (an official dev drawing, for Direct-IR + Few-shot) as SchematicIR on the house symbols: each device
    placed by io.xschem.solve_placement; None when some device fits no house symbol."""
    from ..io import xschem as XS

    inst = []
    for d in dr.devices.values():
        try:
            pl = XS.solve_placement(d)
        except Exception:  # noqa: BLE001 - GeometryMismatch: not expressible on our symbols
            return None
        inst.append({"id": d.name, "symbol": pl.sym, "x": int(round(pl.x)), "y": int(round(pl.y)), "rot": pl.rot,
                     "flip": pl.flip})
    wires = [{"net": w.net, "points": [[int(round(x)), int(round(y))] for x, y in w.pts]} for w in dr.wires if w.net]
    labels = [{"net": lab.net, "x": int(round(lab.x)), "y": int(round(lab.y)), "kind": lab.kind}
              for lab in dr.labels if lab.net]
    return {"instances": inst, "wires": wires, "labels": labels}


def fewshot_examples(session, k: int = 2) -> list:
    """[(deck, SchematicIR)] of the k most similar dev official drawings expressible on the house symbols
    (n2s.topo_sim.exemplars: family-disjoint, near duplicates and the dev hold-out excluded as for every arm)."""
    from ..benches import BENCH
    from ..drawing import Drawing
    from .. import topo_sim

    from ..bench7 import load_design
    from ..engine7 import realize_plan
    from ..studio.draft import plan_from_drawing

    out = []
    for ex in topo_sim.exemplars(session, k=4 * k):
        try:
            deck = (BENCH / ex["id"] / "input.sp").read_text()
            ref = Drawing.from_json((BENCH / ex["id"] / "reference.json").read_text())
            # official drawings use other editors' symbols (none fits ours exactly): the example is the official
            # arrangement re-drawn on the house symbols by the engine with the official placement pinned (the
            # oracle_pin drawing; DF-X about 0.94 against the official on dev), so the IR is valid and faithful
            circ = load_design(deck, ex["id"], flatten=True)
            r = realize_plan(circ, plan_from_drawing(ref, circ, pin=True), time_limit=5.0)
            ir = drawing_to_ir(r.drawing)
        except Exception:  # noqa: BLE001
            ir = None
        if ir is not None:
            out.append((deck, ir))
        if len(out) == k:
            break
    return out


def _fewshot_text(fewshot) -> str:
    if not fewshot:
        return ""
    parts = ["Examples (netlist and the SchematicIR of its official drawing):"]
    for i, (deck, ir) in enumerate(fewshot, 1):
        parts.append(f"Example {i} netlist:\n```spice\n{deck.strip()}\n```\nExample {i} SchematicIR:\n{json.dumps(ir)}")
    return "\n\n".join(parts) + "\n\n"


def run(deck_text: str, out_dir, client, name: str = "design", *, mode: str = "full", render: bool = True,
        fewshot=None, time_limit: float = 5.0) -> dict:
    """The pipeline on one deck. Returns {"session", "version" (the staged final IR or None), "deliverable",
    "stages", "calls", "infra_error", "blocks", "config"}."""
    from ..baselines.llm_direct7 import symbol_table
    from ..studio.session import Session

    out = Path(out_dir)
    s = Session(deck_text, out, name, render=render, time_limit=time_limit)
    circ = s.circuit            # sub-circuit instances as blocks: the circuit the symbol table and the gate use
    calls = Calls(client, name)
    res = {"session": s, "version": None, "deliverable": False, "stages": {}, "calls": calls.calls,
           "config": config(mode), "blocks": [], "infra_error": None}
    symbols = symbol_lookup(s)
    deck = deck_text.strip()
    intent = ""
    if mode == "full":
        blocks = match_blocks(circ)
        res["blocks"] = blocks
        btxt = "\n".join(f"  {b['id']} {b['name']}: {', '.join(b['devices'])}" for b in blocks) or "  (none)"
        plan = calls.ask("plan", PLAN.format(deck=deck, blocks=btxt))
        res["stages"]["plan"] = plan is not None
        if plan is not None:
            ref = calls.ask("refine", REFINE.format(deck=deck, blocks=btxt, plan=json.dumps(plan)))
            res["stages"]["refine"] = ref is not None
            plan = ref or plan
            intent = f"DrawingIntent (draw the schematic following it):\n{json.dumps(plan)}\n\n"
    if mode == "direct_fewshot" and fewshot is None:
        fewshot = fewshot_examples(s)
    res["fewshot_ids"] = len(fewshot or [])
    symtab = symbol_table(circ)
    ir_format = IR_FORMAT.replace("{{", "{").replace("}}", "}")
    ir = calls.ask("ground", GROUND.format(deck=deck, symbols=symtab, intent=intent,
                                           fewshot=_fewshot_text(fewshot) if mode == "direct_fewshot" else "",
                                           ir_format=ir_format))
    hist = []
    best = None
    for k in range(res["config"]["max_repair"] + 1):
        if ir is None:
            break
        dr, rule = ir_to_drawing(ir, circ, symbols)
        iss = validate(dr, circ, rule)
        hist.append(n_issues(iss))
        if best is None or n_issues(iss) < best[2]:
            best = (ir, dr, n_issues(iss), iss)
        if not n_issues(iss) or k == res["config"]["max_repair"]:
            break
        ir = calls.ask(f"repair{k + 1}", REPAIR.format(deck=deck, symbols=symtab, ir=json.dumps(ir),
                                                       issues=issues_text(iss), ir_format=ir_format))
    res["stages"]["validator_issues"] = hist
    if best is None:
        res["infra_error"] = calls.infra_error
        return res
    ir, dr, nb, iss = best
    res["stages"]["valid_ir"] = nb == 0
    res["stages"]["final_issues"] = {k: len(v) for k, v in iss.items()}
    res["ports_added"] = _complete_ports(dr, s.circuit)
    v = s.from_drawing(dr, tag="ir", parent=None, source="baseline")
    res["version"] = v
    if mode == "full" and v.deliverable:
        for r in range(res["config"]["max_visual"]):
            cur = s.drawing(v.idx)
            regions = risk_regions(cur, res["blocks"])
            if not regions:
                break
            try:
                imgs = crop_pngs(cur, regions, out / f"crops{r + 1}")
            except Exception as e:  # noqa: BLE001 - no picture: no visual stage
                res["stages"][f"visual{r + 1}"] = f"render failed: {type(e).__name__}: {str(e)[:120]}"
                break
            rtxt = "\n".join(f"  {rid} ({src}): {what}" for rid, src, _b, what in regions)
            crit = calls.ask(f"critic{r + 1}", CRITIC.format(deck=deck, regions=rtxt), images=imgs)
            found = (crit or {}).get("issues") or []
            res["stages"][f"visual{r + 1}"] = {"regions": [(rid, src) for rid, src, _b, _w in regions],
                                              "issues": len(found)}
            if not found:
                break
            new = calls.ask(f"vrefine{r + 1}", VREFINE.format(deck=deck, symbols=symtab, ir=json.dumps(ir),
                                                            issues=json.dumps(found)[:6000], ir_format=ir_format))
            if new is None:
                break
            ndr, nrule = ir_to_drawing(new, circ, symbols)
            n_new = n_issues(validate(ndr, circ, nrule))
            if n_new > nb:
                res["stages"][f"visual{r + 1}"]["accepted"] = False
                continue
            _complete_ports(ndr, s.circuit)
            nv = s.from_drawing(ndr, tag=f"visual{r + 1}", parent=v.idx, source="baseline")
            ok = bool(nv.deliverable)
            res["stages"][f"visual{r + 1}"]["accepted"] = ok
            if ok:
                ir, v, nb = new, nv, n_new
    res["version"] = v
    res["stages"]["final_validator_issues"] = nb
    # the common gate decides, as for every arm (module docstring)
    res["deliverable"] = bool(v.deliverable)
    if res["deliverable"]:
        s.finalize(v.idx)
    res["infra_error"] = calls.infra_error
    return res
