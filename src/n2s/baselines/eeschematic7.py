"""EEschematic (Liu & Chitnis, arXiv 2510.17002) on the round-7 harness: same input deck, same model access, same gate
and the same evaluation as our arms (EXPERIMENT_PROTOCOL.md, external baselines). The pipeline itself is the round-2
re-implementation n2s.baselines.eeschematic (README there: what is verbatim, what was adapted); this module only
connects it to round 7.

Model access (ModelChat). eeschematic._EE calls `chat(model, messages, temperature, max_tokens, sample_id, tag)`
once per model call: one user message, the images first (data: URLs) and then the prompt text. ModelChat has that
signature and return shape and sends the call through an n2s.model client (round 7: profile 'claude-code-opus',
wrapped in the replay cache and the ledger), so the call structure, prompts, images, temperatures and max_tokens of
the original stay as they are:
  * the message becomes one ModelRequest (model.request_from_chat): the images as BYTES in ordered parts before the
    prompt text, exactly as the chat path sends them. The Claude Code client writes them into its private work
    directory and names each one where it stands for its Read tool ("[Image: <file> - open it with the Read tool
    before answering]"); the request itself carries no path (the fingerprint hashes the image bytes) and no clock.
  * system text CLIENT_SYSTEM (one neutral line): the original sends none (its prompts carry their own "system:"
    text), but `claude -p` without --system-prompt would answer as the Claude Code agent.
  * json_output False: their own parsers (extract_code, the JSON fallbacks) read the reply, as before.
  * temperature (0.5 text / 1.0 image) and max_tokens (16000 / 8000) are hashed in the request; the Claude Code CLI
    cannot set them (the subscription model samples with its own settings) - the same holds for every model arm.
  * sample identity: sample = H(pair) * SAMPLE_STRIDE + call index + 1. Repeated identical prompts inside a run are
    distinct samples (the original's calls were stochastic), a re-run of the pair replays them from the cache, and
    two pairs never share a reply: the circuit-independent example-description calls (verify_examples,
    wire_examples[_gd]: fixed text + the released images) are fresh calls for every circuit, as in a run of the
    original (round 6b's fix).
  * ledger meta {baseline: 'eeschematic', step, call}; request tag 'ee_<step>:<pair>'.
  * infrastructure failures as run_direct / the studio drivers: a failed call (a provider error: timeout, usage or
    rate limit, a CLI process that failed, a read-only cache miss) is retried INFRA_RETRIES times with
    INFRA_BACKOFF_S backoff (a cache miss is not retried); when every attempt fails, ModelChat.infra_error names the
    step and the error, the pipeline is stopped (every later call raises without being sent) and the harness marks
    the record infra_error (re-run on --resume, never counted as a method failure). Every attempt is in
    ModelChat.calls (studio.drivers call-record shape: D.spent / D.step_costs give the cost per pair and per step).
  * model outcomes are not infrastructure (MODEL_OUTCOME_ERRORS: Claude Code's error_max_turns, i.e. the model spent
    its turns - one Read per image + 2 - without answering; plus D.MODEL_ERRORS): the call is answered (it counts
    against the call guard, record 'model_error'), it is not retried, and it raises eeschematic.ModelFailure, so the
    step fails as on any failed call and the pipeline goes on (its own error handling). Such a reply is not stored by
    the replay cache (a re-run of the pair sends it again).
  * renders: the VCoT pictures come from render_png (render.to_svg -> cairosvg; render.to_png without its draw.io
    fallback, so every picture comes from one renderer). A render that fails stops the pipeline like an
    infrastructure failure (infra_error 'render: ...'): the loops would otherwise go on without the current drawing,
    which is no longer EEschematic. run_eesch.py checks the renderer before the first pair (render_check).

Drawing -> gate (run). EEschematic's JSON -> eeschematic.to_schematic (round-2 IR, its own symbol geometry and wires
verbatim) -> drawing.from_schematic -> place_ports (engine7.ensure_ports with a connectivity guard: a port symbol for
every declared cell port, as run7's elk arm does) -> Session.from_drawing (xschem save x2, reopen, xschem netlist,
name-bound + isomorphism, drawcheck gate) -> finalize when deliverable. Nothing of our engine touches the placement or
the wires, and nothing repairs what EEschematic drew:
  * symbols: EEschematic's pin model differs from the house symbols (FET: gate 5 grid left of drain/source, drain and
    source 10 grid apart; two-terminal parts and sources 8 grid), and no uniform scale maps one onto the other, so the
    devices are written with generated xschem symbols of EEschematic's own geometry (n2s_dev_ee_<class>.sym,
    io.xschem.device_symbol; art from eeschematic._ART) and every pin stays where EEschematic put it. VDD / GND /
    port glyphs become the house supply / ground / net-label markers at the same connection point. The release has
    symbols for MOSFETs and V sources only; R/C/L/D/BJT use the round-2 extension's geometry (ours: two-terminal
    pins 8 grid apart, BJTs in FET geometry), a documented deviation from "house symbols where the original has
    none" (EEschematic's wiring is computed from that geometry).
  * device attributes (model, parameters) come from the deck by device name, as in the round-2 port (EEschematic's
    free-text 'value' field is not parsed); a device the model invented gets the kind of its symbol class and no
    attributes.
  * device type: a deck device drawn with another class (an nFET glyph for a PMOS, a FET for a resistor) is written
    as EEschematic drew it - the class's kind, no deck attributes - so the gate reports the wrong device type on a
    staged file (ee.kind_mismatches) instead of failing to write it.
  * duplicates: two or more glyphs that map to one deck device (the same name twice, a case variant, 'MXM3' and
    'XM3', a V source placed by the model and again by the source column) stay separate devices: the last one keeps
    the deck name (EEschematic's terminal table and wiring use the last), every earlier one is drawn as
    '<name>~ee<k>' with its class kind and no attributes, so the gate reports the extra device (ee.duplicate_devices)
    instead of the drawing silently losing a glyph. Wires whose start terminal cannot be resolved cannot be drawn and
    are counted (ee.unresolved_wires).
  * wire nets: EEschematic's netName is the hub terminal of the wire ('D_M2', 'VDD'), so each wire is given the net
    its geometry reaches (drawcheck.resolve_nets: the pins and markers its wire group touches; none when it touches
    several nets or none). xschem reads a wire's lab= as display only, so this changes no connectivity.
  * ports: EEschematic draws a port only for a net driven by a V source; the round-7 decks are cells with declared
    ports and usually no source, so every port symbol of this arm is placed by our heuristic (engine7.ensure_ports:
    a name-joined pin when the net already shows a name, else a stub from one of its pins), never by EEschematic's
    place_port; DF-X's port_side and label_f1 terms measure that heuristic for this arm (run_eesch records DF-X
    without them too). The wires carry the net their pins reach, so two pieces of a net EEschematic left apart carry
    the same label; place_ports therefore checks every stub geometrically (port_guard: it may touch only objects of
    its own pin's connected group - wires, pins, labels as xschem joins them), so a stub never closes an open net
    or shorts two nets; with no such stub the port is name-joined and the gate reports the split.

Hierarchical decks. The original reads one flat netlist of transistors and sources, so EEschematic gets the deck
flattened (bench7.load_design(flatten=True)): it draws every device of every sub-circuit instance on one sheet, and
the gate compares the drawing with the deck flattened (verify: both sides are compared flattened; a flat drawing
keeps no definition, so only the flattened top is compared). Flattened names: a card inside an instance is drawn as
<inst>.<card> (X1.XM10); a card whose own name does not start with X gets its SPICE element letter in front
(LX1.LP for the inductor LP of X1) - without it xschem would netlist X1.LP as a sub-circuit call; verify matches a
name with the element letter added. Consequences for the hierarchy metrics: no cell is kept (the record's
hierarchy.cells_kept is 0; the gate writes a drawing that instantiates no sub-circuit of the deck flat, so no cell
schematic is drawn, written or delivered), and DF-X's name-bound map covers the top-level devices only (the official
drawing shows the instance as one block X1, which has no counterpart in the flat drawing; the flattened devices have
none in the official one): run_eesch records the pair as hierarchical_flat with the scored share of the reference
and of the drawing (df_scope), and analyze7 reports hierarchical and flat pairs apart. Round 6b drew such decks cell
by cell (one EEschematic run per definition); the ELK arm keeps the instance as a block. Sub-circuits that stay
opaque after flattening (behavioural or empty definitions), kinds without a device model (E/G/F/H, switches, JFETs)
and I sources (EEschematic's prompt drops them; eeschematic.cannot_express) cannot be expressed: the pair is the
baseline's failure without a model call.

K cards. EEschematic's input netlist carries no K card (it has no coupling model, and its netlist parser would read
`K1 L1 L2 0.9` as a component on nets L1, L2, 0.9). The gate's writer completes every K card of the drawn top as a
connectivity-neutral annotation, as for every arm; K cards inside flattened sub-circuits are completed the same way
here, before the gate (couplings_flattened), since the flat drawing is their only scope. run_eesch's couplings_added
counts both (the framework completed them).

    run(deck_text, out_dir, client, name, *, max_calls=MAX_CALLS, render=True, time_limit=5.0, render_fn=None) -> dict
"""
from __future__ import annotations

import hashlib
import json
import time
from functools import lru_cache
from pathlib import Path

from . import eeschematic as EE

MODEL_OUTCOME_ERRORS = ("claude CLI: error_max_turns",)   # provider errors that are the model's doing (no retry)
MAX_PLACE_ITERS = 10            # placement VCoT rounds (paper / round-6 port)
MAX_WIRE_ITERS = 20             # wiring VCoT rounds, run as 4 restarts of a 5-round loop (wire_chunk)
WIRE_CHUNK = 5
MAX_CALLS = 150                 # our guard (round 6b's value; round 6b mean 24 live calls per pair, max 112). The arm
#                                 is exempt from the protocol's 5-call cap: the published call structure needs more
SAMPLE_STRIDE = 1000            # call indices per pair in the sample number (MAX_CALLS must stay below it)
CLIENT_SYSTEM = "You are a helpful assistant."
ARM = "eeschematic"


class EEInfraError(RuntimeError):
    """A model call that failed for infrastructure reasons after every retry (the pipeline stops)."""


def sample_base(key: str) -> int:
    """H(key) * SAMPLE_STRIDE: the sample numbers of one pair's calls (0 without a key)."""
    if not key:
        return 0
    return int(hashlib.sha256(str(key).encode()).hexdigest()[:12], 16) * SAMPLE_STRIDE


class ModelChat:
    """llm.chat's signature and return shape over an n2s.model client (module docstring). `key` is the pair id (sample
    identity, request tag). Attributes: calls (every attempt, studio.drivers call-record shape plus step / call /
    sample / fingerprint; 'model_error' marks a model outcome), infra_error (None, or '<step>: <error>' once a call
    failed for infrastructure reasons, or 'render: <error>' after halt)."""

    def __init__(self, client, key: str = "", system: str = CLIENT_SYSTEM):
        self.client, self.key, self.system = client, str(key or ""), system
        self.base = sample_base(self.key)
        self.calls: list = []
        self.infra_error: str | None = None
        self.model = getattr(client, "model", "") or ""

    def halt(self, why: str):
        """Stop the pipeline for a harness reason (a failed render): every later call raises without being sent, and
        the record carries infra_error (the first reason wins)."""
        if self.infra_error is None:
            self.infra_error = str(why)[:300]

    def request(self, messages, temperature=0.0, max_tokens=4096, sample_id=0, what="call"):
        from ..model import request_from_chat

        k = int(sample_id or 0)
        if not 0 <= k < SAMPLE_STRIDE - 1:
            raise ValueError(f"call index {k} outside 0..{SAMPLE_STRIDE - 2} (raise SAMPLE_STRIDE)")
        req = request_from_chat(messages, temperature=temperature, max_tokens=max_tokens, json_output=False)
        req.system = req.system or self.system
        req.sample = self.base + k + 1
        req.tag = f"ee_{what}:{self.key}" if self.key else f"ee_{what}"
        req.meta = {"baseline": ARM, "step": what, "call": k}
        return req

    def __call__(self, model, messages, temperature=0.0, max_tokens=4096, sample_id=0, tag="", **_kw) -> dict:
        from ..model import ModelResponse, chat_result
        from ..studio import drivers as D

        what = (str(tag).rsplit(":", 1)[-1] or "call") if tag else "call"
        if self.infra_error is not None:
            raise EEInfraError(f"not sent: an earlier call failed for infrastructure reasons ({self.infra_error})")
        req = self.request(messages, temperature, max_tokens, sample_id, what)
        fp = req.fingerprint()[:16]
        e = None
        for attempt in range(D.INFRA_RETRIES + 1):
            try:
                r = self.client.complete(req)
            except Exception as x:  # noqa: BLE001 - a client that raises is a failed call, never a crashed job
                r = ModelResponse("", getattr(self.client, "provider", "?"), self.model,
                                  error=f"client raised {type(x).__name__}: {str(x)[:300]}")
            e = D.infra_error(r)
            if e is not None and any(e.startswith(m) for m in MODEL_OUTCOME_ERRORS):
                e = None                                   # the model's doing (module docstring): not retried
            rec = {"tag": what, "step": what, "call": int(sample_id or 0), "attempt": attempt, "ok": r.ok,
                   "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
                   "latency_s": round(float(r.latency_s or 0.0), 3), "provider": r.provider, "model": r.model,
                   "cached": bool(r.cached), "sample": req.sample, "fingerprint": fp, "n_images": req.n_images()}
            if e is not None:
                rec.update({"infra_error": True, "infra_try": attempt})
            elif r.error:
                rec["model_error"] = True
            self.calls.append(rec)
            if e is None:
                if r.error:
                    raise EE.ModelFailure(f"{what}: {str(r.error)[:300]}")
                return chat_result(r)
            if attempt == D.INFRA_RETRIES or any(e.startswith(m) for m in D.NO_RETRY_ERRORS):
                break
            D._sleep(D.INFRA_BACKOFF_S[min(attempt, len(D.INFRA_BACKOFF_S) - 1)])
        self.infra_error = f"{what}: {(e or '')[:300]}"
        raise EEInfraError(f"model call failed for infrastructure reasons ({self.infra_error})")


# ===================================================================================================== renders
def render_png(sch) -> bytes:
    """The picture of one round-2 IR schematic for the VCoT loops: render.to_svg -> cairosvg at render.to_png's scale
    (to_png without its draw.io fallback: one renderer for every picture). Raises when it cannot render."""
    import cairosvg

    from ..render import to_svg
    png = cairosvg.svg2png(bytestring=to_svg(sch).encode(), scale=1.5)
    if not png:
        raise RuntimeError("cairosvg returned no image")
    return png


def render_check() -> str | None:
    """Why the VCoT renderer cannot run here (None when it can): run_eesch.py refuses to start without it."""
    try:
        from ..schematic import Schematic
        render_png(Schematic(name="render_check"))
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {str(e)[:200]}"
    return None


# ===================================================================================================== ports
class Groups:
    """Which objects of a drawing xschem joins (union-find), independent of the nets the objects are labelled with:
    device pins, wire segments (a vertex of one on another joins them; consecutive segments of a polyline are
    joined), labels and markers (at the same point as a pin or another label, on a wire, or by the same name).
    Junction dots join nothing by themselves (xschem joins wires at their vertices). Keys: ('P', device, role),
    ('S', wire, segment), ('L', label index)."""

    def __init__(self, dr, tol: float | None = None):
        from ..drawcheck import TOL, on_segment

        self.tol = (dr.unit or 10.0) * TOL if tol is None else tol
        self._on = on_segment
        self.parent: dict = {}
        self.points: list = []                                    # (key, point) of pins and labels
        self.segs: list = []                                      # (key, a, b)
        self.names: dict = {}                                     # label net -> [label keys]
        for d in dr.devices.values():
            for r, q in d.pins.items():
                self.points.append((("P", d.name, r), (float(q.x), float(q.y))))
        for k, lab in enumerate(dr.labels):
            self.points.append((("L", k), (float(lab.x), float(lab.y))))
            if lab.net:
                self.names.setdefault(lab.net, []).append(("L", k))
        for i, w in enumerate(dr.wires):
            pts = [(float(x), float(y)) for x, y in w.pts]
            for j, (a, b) in enumerate(zip(pts, pts[1:])):
                self.segs.append((("S", i, j), a, b))
                if j:
                    self.union(("S", i, j - 1), ("S", i, j))
        for key, _p in self.points:
            self.find(key)
        for key, _a, _b in self.segs:
            self.find(key)
        t = self.tol
        for x, (ka, a0, a1) in enumerate(self.segs):             # wires: a vertex of one on the other
            for kb, b0, b1 in self.segs[x + 1:]:
                if min(a0[0], a1[0]) - t > max(b0[0], b1[0]) or min(b0[0], b1[0]) - t > max(a0[0], a1[0]) or \
                        min(a0[1], a1[1]) - t > max(b0[1], b1[1]) or min(b0[1], b1[1]) - t > max(a0[1], a1[1]):
                    continue
                if any(self._on(v, b0, b1, t) for v in (a0, a1)) or any(self._on(v, a0, a1, t) for v in (b0, b1)):
                    self.union(ka, kb)
        for key, pt in self.points:                               # pins and labels on wires
            for ks, a, b in self.segs:
                if self._on(pt, a, b, t):
                    self.union(key, ks)
        for x, (ka, pa) in enumerate(self.points):                # coincident pins / labels
            for kb, pb in self.points[x + 1:]:
                if abs(pa[0] - pb[0]) <= t and abs(pa[1] - pb[1]) <= t:
                    self.union(ka, kb)
        for keys in self.names.values():                          # labels of one name
            for kb in keys[1:]:
                self.union(keys[0], kb)

    def find(self, a):
        self.parent.setdefault(a, a)
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb

    def touched(self, a, b, net: str = "") -> set:
        """Keys of the objects a new wire a-b with a port label `net` at b would join: wires with a vertex on it or
        that it ends on, pins and labels lying on it, labels named `net`."""
        t = self.tol
        out = set()
        for ks, p, q in self.segs:
            if self._on(a, p, q, t) or self._on(b, p, q, t) or self._on(p, a, b, t) or self._on(q, a, b, t):
                out.add(ks)
        for key, pt in self.points:
            if self._on(pt, a, b, t):
                out.add(key)
        out.update(self.names.get(net, []) if net else [])
        return out

    def only_own(self, own, a, b, net: str = "") -> bool:
        """A new wire a-b (port label `net` at b) joins nothing outside the connected group of object `own`."""
        g = self.find(own)
        return all(self.find(k) == g for k in self.touched(a, b, net))


def port_guard(dr):
    """accept() for engine7.ensure_ports on EEschematic's drawing (module docstring): a stub from a pin may touch only
    objects of that pin's connected group. Groups are recomputed after every stub ensure_ports adds."""
    state: dict = {"key": None, "groups": None}

    def accept(net, dev, pin, a, b) -> bool:
        key = (len(dr.wires), len(dr.labels))
        if state["key"] != key:
            state["groups"], state["key"] = Groups(dr), key
        role = next((r for r, q in dev.pins.items() if q is pin), pin.role)
        return state["groups"].only_own(("P", dev.name, role), a, b, net)
    return accept


def place_ports(dr, declared: list) -> list:
    """engine7.ensure_ports with port_guard (module docstring). Returns the nets that got a port symbol."""
    from ..engine7 import ensure_ports

    return ensure_ports(dr, [p for p in declared if p], accept=port_guard(dr))


# ===================================================================================================== symbols
# EEschematic symbol class -> (netlist kind, generated xschem symbol file)
CLASSES = {"nfet": "nmos", "pfet": "pmos", "res": "res", "cap": "cap", "ind": "ind", "diode": "diode",
           "isrc": "isrc", "vdc": "vsrc", "npn": "npn", "pnp": "pnp"}


def symbol_file(cls: str) -> str:
    return f"n2s_dev_ee_{cls}.sym"


def _class_of(sym_name: str) -> str | None:
    """eeschematic._sym_name -> class ('nmos_ee' -> 'nfet', 'res_ee_v' -> 'res', 'vsrc_ee' -> 'vdc')."""
    base = str(sym_name or "").split("_ee")[0]
    cls = {"nmos": "nfet", "pmos": "pfet", "vsrc": "vdc"}.get(base, base)
    return cls if cls in CLASSES and str(sym_name).startswith(base + "_ee") else None


@lru_cache(maxsize=None)
def xschem_symbols() -> dict:
    """{class: HouseSym} of EEschematic's device symbols at rotation 0 (eeschematic._symbol: its pin model and art,
    1 grid = 10 units, origin at the top-left of the art), registered with the xschem writer; the writer finds each
    device's rotation / flip from its pins."""
    from ..io import xschem as XS
    from ..netlist import PIN_ROLES

    out = {}
    for cls, kind in CLASSES.items():
        sym, _box = EE._symbol(cls, 0)
        order = [r for r in PIN_ROLES[kind] if r in sym.pins]
        pins = tuple((r, float(sym.pins[r][0]), float(sym.pins[r][1])) for r in order)
        prims = tuple((k, tuple(tuple(float(v) for v in q) for q in data)) if k in ("line", "fill") else (k, data)
                      for k, data in sym.prims)
        h = XS.device_symbol(symbol_file(cls), kind, pins, sym.w, sym.h, prims)
        out[cls] = XS.register_device_symbol(h)
    return out


# ===================================================================================================== drawing
def flat_card_name(name: str, kind: str) -> str:
    """The drawn name of a flattened device (module docstring): <inst>.<card> keeps an X card (X1.XM10); any other
    card gets its element letter in front (X1.LP -> LX1.LP), so xschem does not netlist it as a sub-circuit call."""
    from ..io import xschem as XS

    if "." in name and name[:1].upper() == "X" and kind != "subckt":
        local = name.rsplit(".", 1)[-1]
        letter = XS.LETTER.get(kind, "")
        if letter and local[:1].upper() != "X":
            return letter + name
    return name


DUP = "~ee"                     # drawn name of an extra glyph of one deck device: <name>~ee<k>


def label_wires(dr) -> dict:
    """Wire nets (in place). EEschematic's netName is its hub terminal ('D_M2', 'VDD', 'GND'), not a net name: every
    wire gets the net its geometry reaches (drawcheck.resolve_nets: the pins and markers its group touches, as xschem
    joins them); a group touching several nets (EEschematic's own short) or none keeps no name. xschem never reads a
    wire's lab= (display only), so this changes no connectivity. Two pieces of one net that EEschematic left apart
    both get that net's name (hence port_guard). Returns resolve_nets' report."""
    from ..drawcheck import resolve_nets
    from ..drawing import DWire

    for w in dr.wires:
        w.net = ""
    res, rep = resolve_nets(dr)
    dr.wires = [DWire(w.net if (w.net and not str(w.net).startswith("?")) else "", list(w.pts)) for w in res.wires]
    dr.junctions = list(res.junctions)
    return rep


def to_drawing(sch, circuit):
    """Round-2 IR of EEschematic's schematic -> round-7 Drawing with its own symbols (module docstring). Extra glyphs
    of one deck device are renamed in `sch` itself (Inst.dev). Returns (drawing, {flattened name: drawn name});
    dr.meta carries ee_duplicate_devices {name: glyphs} and ee_kind_mismatches ['<name>: deck <kind>, drawn
    <kind>']."""
    from ..drawing import from_schematic

    xschem_symbols()
    glyphs: dict = {}
    for inst in sch.insts.values():
        if inst.role == "device":
            glyphs.setdefault(inst.dev, []).append(inst)
    dups = {name: len(v) for name, v in glyphs.items() if len(v) > 1}
    for name in dups:            # the last glyph keeps the name (EEschematic's terminals and wires use the last)
        for k, inst in enumerate(glyphs[name][:-1], 1):
            inst.dev = inst.label = f"{name}{DUP}{k}"
    dr = from_schematic(sch, circuit)
    known = {d.name for d in circuit.devices}
    devices, renamed, mismatched = {}, {}, []
    for name, d in dr.devices.items():
        cls = _class_of(d.symbol)
        if cls is not None:
            d.symbol = symbol_file(cls)
            if name not in known:                 # a device the model invented / an extra glyph: its class's kind
                d.kind, d.model, d.params = CLASSES[cls], "", {}
            elif d.kind != CLASSES[cls]:          # drawn as another device type: written as EEschematic drew it
                mismatched.append(f"{name}: deck {d.kind}, drawn {CLASSES[cls]}")
                d.kind, d.model, d.params = CLASSES[cls], "", {}
        new = flat_card_name(name, d.kind)
        if new != name:
            d.name = new
            renamed[name] = new
        devices[d.name] = d
    dr.devices = devices
    rep = label_wires(dr)
    dr.meta["source"] = "eeschematic"
    dr.meta["ee_duplicate_devices"] = dups
    dr.meta["ee_kind_mismatches"] = mismatched
    dr.meta["ee_wire_conflicts"] = len(rep.get("wire_conflicts") or [])
    dr.meta["ee_wires_unresolved"] = int(rep.get("wires_unresolved") or 0)
    return dr, renamed


def scoped_couplings(top, flat, dr, renamed) -> list:
    """K cards of flattened sub-circuit instances (in `flat`, not in the top cell `top`), as coupling annotations below
    the drawing (inductors by their drawn names); appended to dr.couplings. Returns their names."""
    from ..drawing import DCoupling
    from ..io import xschem as XS

    have = {k.name.lower() for k in (top.couplings or [])} | {k.name.lower() for k in dr.couplings}
    miss = [k for k in (flat.couplings or []) if k.name.lower() not in have]
    if not miss:
        return []
    slots = XS.coupling_slots(dr, len(miss), [(k.x, k.y) for k in dr.couplings])
    for k, (x, y) in zip(miss, slots):
        dr.couplings.append(DCoupling(k.name, [renamed.get(i, i) for i in k.inductors], str(k.value), x, y))
    return [k.name for k in miss]


INFO_KEYS = ("llm_calls", "llm_cached", "llm_failed", "calls_by_step", "budget_hit", "place_iters",
             "place_modifications", "place_check_passed", "wire_iters", "wire_corrections_applied",
             "wire_check_passed", "check_passed", "device_overlaps_initial", "json_fallbacks", "json_failures",
             "render_errors", "unsupported_devices", "extended_devices", "helper_supply", "extra_rails", "stage",
             "n_components", "n_wires")


def config(max_calls: int = MAX_CALLS) -> dict:
    """The arm's fixed configuration (recorded in every record)."""
    return {"max_place_iters": MAX_PLACE_ITERS, "max_wire_iters": MAX_WIRE_ITERS, "wire_chunk": WIRE_CHUNK,
            "max_calls": int(max_calls), "extend_devices": True, "isrc_expressible": False, "place_prompt": "new",
            "temperature_text": 0.5, "temperature_image": 1.0, "max_tokens_text": 16000, "max_tokens_image": 8000,
            "system": CLIENT_SYSTEM, "renderer": "render.to_svg + cairosvg (round-2 IR)", "port_offset": EE.PORT_OFFSET,
            "ports": "engine7.ensure_ports + port_guard", "model_outcome_errors": list(MODEL_OUTCOME_ERRORS),
            "seg_threshold": EE.SEG_THRESHOLD, "history": EE.HISTORY}


def run(deck_text: str, out_dir, client, name: str = "design", *, max_calls: int = MAX_CALLS, render: bool = True,
        time_limit: float = 5.0, render_fn=None) -> dict:
    """EEschematic on one deck through the round-7 gate (module docstring). Returns {session, version (the staged
    Version or None), deliverable, final (index or None), calls (ModelChat.calls), infra_error, unsupported,
    no_drawing, ee (pipeline info), hierarchy, ports_added, couplings_flattened, renamed, pipeline_s, time_s}.
    Never raises for a model or drawing problem (a deck that cannot be parsed raises, as for every arm)."""
    from ..bench7 import load_design
    from ..studio.session import Session

    if max_calls >= SAMPLE_STRIDE - 1:
        raise ValueError(f"max_calls must be below {SAMPLE_STRIDE - 1}")
    t0 = time.time()
    out = Path(out_dir)
    s = Session(deck_text, out, name, render=render, time_limit=time_limit)
    flat = load_design(deck_text, name, flatten=True)
    top_subckts = [d.name for d in s.circuit.devices if d.kind == "subckt"]
    opaque = [d.name for d in flat.devices if d.kind == "subckt"]
    res = {"session": s, "version": None, "deliverable": False, "final": None, "calls": [], "infra_error": None,
           "unsupported": [], "no_drawing": None, "ee": {}, "ports_added": [], "couplings_flattened": [],
           "renamed": {}, "pipeline_s": 0.0,
           # hierarchy: instances of the top cell, those expanded for EEschematic, those left opaque (behavioural /
           # empty definitions: cannot_express); a flat drawing keeps no cell (cells_kept 0)
           "hierarchy": {"hierarchical": bool(top_subckts), "instances": top_subckts,
                         "flattened": [n for n in top_subckts if n not in opaque], "opaque": opaque,
                         "n_devices_top": len(s.circuit.devices), "n_devices_flat": len(flat.devices),
                         "cells_kept": 0}}
    cannot = EE.cannot_express(flat, True)
    if cannot:                                       # no device model: the baseline's failure, no model call
        res["unsupported"] = cannot
        res["time_s"] = round(time.time() - t0, 2)
        return res
    chat = ModelChat(client, key=name)
    base_render = render_fn or render_png

    def guarded_render(ir):
        """A failed render stops the pipeline as an infrastructure failure (module docstring)."""
        try:
            png = base_render(ir)
            if not png:
                raise RuntimeError("the renderer returned no image")
            return png
        except Exception as e:  # noqa: BLE001
            chat.halt(f"render: {type(e).__name__}: {str(e)[:200]}")
            raise
    t1 = time.time()
    opts = {"max_llm_calls": int(max_calls), "wire_chunk": WIRE_CHUNK, "chat_fn": chat, "extend_devices": True,
            "render_fn": guarded_render}
    sch, info = EE.run(flat, chat.model or "model", MAX_PLACE_ITERS, MAX_WIRE_ITERS, tag=name, **opts)
    res["pipeline_s"] = round(time.time() - t1, 2)
    res["calls"], res["infra_error"] = chat.calls, chat.infra_error
    schema, netlist = info.pop("schema", None), info.pop("netlist", None)
    (out / "eeschematic.json").write_text(json.dumps({"netlist": netlist, "schema": schema, "info": info}, indent=1,
                                                     default=str), encoding="utf-8")
    ee = {k: info.get(k) for k in INFO_KEYS}
    ee["errors"] = (info.get("errors") or [])[:30]
    drawn = {i.dev for i in sch.insts.values() if i.role == "device"}
    ee["undrawn_devices"] = sorted(d.name for d in flat.devices if d.name not in drawn)
    ee["unclassified_components"] = list(sch.meta.get("ee_unsupported", []))
    ee["unresolved_wires"] = sch.meta.get("ee_unresolved_wires", 0)
    res["ee"] = ee
    if not drawn:
        res["no_drawing"] = "EEschematic produced no placement: " + "; ".join(ee["errors"][:3])[:600]
        res["time_s"] = round(time.time() - t0, 2)
        return res
    dr, renamed = to_drawing(sch, flat)
    res["renamed"] = renamed
    ee["wire_conflicts"] = dr.meta.get("ee_wire_conflicts")          # wire groups touching several nets (shorts)
    ee["duplicate_devices"] = dr.meta.get("ee_duplicate_devices") or {}
    ee["kind_mismatches"] = dr.meta.get("ee_kind_mismatches") or []
    res["ports_added"] = place_ports(dr, list(s.circuit.ports or []))
    ee["ports_by_name"] = list(dr.meta.get("ports_by_name") or [])
    ee["ports_stubbed"] = list(dr.meta.get("ports_stubbed") or [])
    res["couplings_flattened"] = scoped_couplings(s.circuit, flat, dr, renamed)
    v = s.from_drawing(dr, tag=ARM, parent=None, source="baseline")
    res["version"] = v
    if v.deliverable:
        s.finalize(v.idx)
        res["deliverable"], res["final"] = True, v.idx
    res["time_s"] = round(time.time() - t0, 2)
    return res


__all__ = ["ModelChat", "EEInfraError", "run", "to_drawing", "flat_card_name", "scoped_couplings", "xschem_symbols",
           "symbol_file", "sample_base", "config", "render_png", "render_check", "Groups", "port_guard", "place_ports",
           "label_wires",
           "CLIENT_SYSTEM", "MAX_CALLS", "MAX_PLACE_ITERS", "MAX_WIRE_ITERS", "WIRE_CHUNK", "ARM", "DUP",
           "MODEL_OUTCOME_ERRORS"]
