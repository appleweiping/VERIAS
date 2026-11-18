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
  * infrastructure failures exactly as run_direct / the studio drivers: a failed call (any provider error; with
    json_output off there is no model-format error) is retried INFRA_RETRIES times with INFRA_BACKOFF_S backoff (a
    read-only cache miss is not retried); when every attempt fails, ModelChat.infra_error names the step and the
    error, the pipeline is stopped (every later call raises without being sent) and the harness marks the record
    infra_error (re-run on --resume, never counted as a method failure). Every attempt is in ModelChat.calls
    (studio.drivers call-record shape: D.spent / D.step_costs give the cost per pair and per step).

Drawing -> gate (run). EEschematic's JSON -> eeschematic.to_schematic (round-2 IR, its own symbol geometry and wires
verbatim) -> drawing.from_schematic -> engine7.ensure_ports (a port symbol for every declared cell port, as run7's
elk arm does) -> Session.from_drawing (xschem save x2, reopen, xschem netlist, name-bound + isomorphism, drawcheck
gate) -> finalize when deliverable. Nothing of our engine touches the placement or the wires:
  * symbols: EEschematic's pin model differs from the house symbols (FET: gate 5 grid left of drain/source, drain and
    source 10 grid apart; two-terminal parts and sources 8 grid), and no uniform scale maps one onto the other, so the
    devices are written with generated xschem symbols of EEschematic's own geometry (n2s_dev_ee_<class>.sym,
    io.xschem.device_symbol; art from eeschematic._ART) and every pin stays where EEschematic put it. VDD / GND /
    port glyphs become the house supply / ground / net-label markers at the same connection point.
  * device attributes (model, parameters) come from the deck by device name, as in the round-2 port (EEschematic's
    free-text 'value' field is not parsed); a device the model invented keeps its kind and has no attributes.
  * wire nets: EEschematic's netName is the hub terminal of the wire ('D_M2', 'VDD'), so each wire is given the net
    its geometry reaches (drawcheck.resolve_nets: the pins and markers its wire group touches; none when it touches
    several nets or none). xschem reads a wire's lab= as display only, so this changes no connectivity.
  * ports: EEschematic draws a port only for a net driven by a V source; ensure_ports adds the cell's declared ports
    (a name-joined pin when the net already shows a name, else a stub from one of its pins), which annotates the
    interface and never joins two pieces of a net.

Hierarchical decks. The original reads one flat netlist of transistors and sources, so EEschematic gets the deck
flattened (bench7.load_design(flatten=True)): it draws every device of every sub-circuit instance on one sheet, and
the gate compares the drawing with the deck flattened (verify: both sides are compared flattened; a flat drawing
keeps no definition, so only the flattened top is compared). Flattened names: a card inside an instance is drawn as
<inst>.<card> (X1.XM10); a card whose own name does not start with X gets its SPICE element letter in front
(LX1.LP for the inductor LP of X1) - without it xschem would netlist X1.LP as a sub-circuit call; verify matches a
name with the element letter added. Consequences for the hierarchy metrics: no cell is kept (the record's
hierarchy.cells_kept is 0; the version's 'cells' marks every definition 'unused': the gate's hierarchical writer
still emits a cell schematic per drawable definition beside the top - drawn by our engine, never instantiated by
EEschematic's flat top, not evaluated, but copied to final/ with the delivered file), and DF-X's name-bound map
covers the top-level devices only (the official drawing
shows the instance as one block X1, which has no counterpart in the flat drawing; the flattened devices have none
in the official one). Sub-circuits that stay opaque after flattening (behavioural or empty definitions) and kinds
without a device model (E/G/F/H, switches, JFETs) cannot be expressed: cannot_express -> the pair is the baseline's
failure without a model call.

K cards. EEschematic's input netlist carries no K card (it has no coupling model, and its netlist parser would read
`K1 L1 L2 0.9` as a component on nets L1, L2, 0.9). The gate's writer completes every K card of the drawn top as a
connectivity-neutral annotation, as for every arm (couplings_added); K cards inside flattened sub-circuits are
completed the same way here (couplings_flattened), since the flat drawing is their only scope.

    run(deck_text, out_dir, client, name, *, max_calls=MAX_CALLS, render=True, time_limit=5.0) -> dict
"""
from __future__ import annotations

import hashlib
import json
import time
from functools import lru_cache
from pathlib import Path

from . import eeschematic as EE

MAX_PLACE_ITERS = 10            # placement VCoT rounds (paper / round-6 port)
MAX_WIRE_ITERS = 20             # wiring VCoT rounds, run as 4 restarts of a 5-round loop (wire_chunk)
WIRE_CHUNK = 5
MAX_CALLS = 150                 # our guard (round 6b's value; round 6b mean 24 live calls per pair, max 112)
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
    sample / fingerprint), infra_error (None, or '<step>: <error>' once a call failed for infrastructure reasons)."""

    def __init__(self, client, key: str = "", system: str = CLIENT_SYSTEM):
        self.client, self.key, self.system = client, str(key or ""), system
        self.base = sample_base(self.key)
        self.calls: list = []
        self.infra_error: str | None = None
        self.model = getattr(client, "model", "") or ""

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
            rec = {"tag": what, "step": what, "call": int(sample_id or 0), "attempt": attempt, "ok": r.ok,
                   "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
                   "latency_s": round(float(r.latency_s or 0.0), 3), "provider": r.provider, "model": r.model,
                   "cached": bool(r.cached), "sample": req.sample, "fingerprint": fp, "n_images": req.n_images()}
            if e is not None:
                rec.update({"infra_error": True, "infra_try": attempt})
            self.calls.append(rec)
            if e is None:
                return chat_result(r)
            if attempt == D.INFRA_RETRIES or any(e.startswith(m) for m in D.NO_RETRY_ERRORS):
                break
            D._sleep(D.INFRA_BACKOFF_S[min(attempt, len(D.INFRA_BACKOFF_S) - 1)])
        self.infra_error = f"{what}: {(e or '')[:300]}"
        raise EEInfraError(f"model call failed for infrastructure reasons ({self.infra_error})")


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


def to_drawing(sch, circuit):
    """Round-2 IR of EEschematic's schematic -> round-7 Drawing with its own symbols (module docstring).
    Returns (drawing, {flattened name: drawn name})."""
    from ..drawcheck import resolve_nets
    from ..drawing import DWire, from_schematic

    xschem_symbols()
    dr = from_schematic(sch, circuit)
    known = {d.name for d in circuit.devices}
    devices, renamed = {}, {}
    for name, d in dr.devices.items():
        cls = _class_of(d.symbol)
        if cls is not None:
            d.symbol = symbol_file(cls)
            if name not in known:                 # a device the model invented: its kind from the symbol class
                d.kind = CLASSES[cls]
        new = flat_card_name(name, d.kind)
        if new != name:
            d.name = new
            renamed[name] = new
        devices[d.name] = d
    dr.devices = devices
    # wire nets: EEschematic's netName is its hub terminal ('D_M2', 'VDD', 'GND'), not a net name. Every wire gets the
    # net its geometry actually reaches (drawcheck.resolve_nets: the pins and markers its group touches, as xschem
    # joins them); a group touching several nets (EEschematic's own short) or none keeps no name. xschem never reads a
    # wire's lab= (display only), so this changes no connectivity; it lets ensure_ports see which wires are foreign.
    for w in dr.wires:
        w.net = ""
    res, rep = resolve_nets(dr)
    dr.wires = [DWire(w.net if (w.net and not str(w.net).startswith("?")) else "", list(w.pts)) for w in res.wires]
    dr.junctions = list(res.junctions)
    dr.meta["source"] = "eeschematic"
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
            "max_calls": int(max_calls), "extend_devices": True, "place_prompt": "new",
            "temperature_text": 0.5, "temperature_image": 1.0, "max_tokens_text": 16000, "max_tokens_image": 8000,
            "system": CLIENT_SYSTEM, "renderer": "render.to_png (round-2 IR)", "port_offset": EE.PORT_OFFSET,
            "seg_threshold": EE.SEG_THRESHOLD, "history": EE.HISTORY}


def run(deck_text: str, out_dir, client, name: str = "design", *, max_calls: int = MAX_CALLS, render: bool = True,
        time_limit: float = 5.0, render_fn=None) -> dict:
    """EEschematic on one deck through the round-7 gate (module docstring). Returns {session, version (the staged
    Version or None), deliverable, final (index or None), calls (ModelChat.calls), infra_error, unsupported,
    no_drawing, ee (pipeline info), hierarchy, ports_added, couplings_flattened, renamed, pipeline_s, time_s}.
    Never raises for a model or drawing problem (a deck that cannot be parsed raises, as for every arm)."""
    from ..bench7 import load_design
    from ..engine7 import ensure_ports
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
    t1 = time.time()
    opts = {"max_llm_calls": int(max_calls), "wire_chunk": WIRE_CHUNK, "chat_fn": chat, "extend_devices": True}
    if render_fn is not None:
        opts["render_fn"] = render_fn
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
    res["ports_added"] = ensure_ports(dr, [p for p in (s.circuit.ports or []) if p])
    res["couplings_flattened"] = scoped_couplings(s.circuit, flat, dr, renamed)
    v = s.from_drawing(dr, tag=ARM, parent=None, source="baseline")
    res["version"] = v
    if v.deliverable:
        s.finalize(v.idx)
        res["deliverable"], res["final"] = True, v.idx
    res["time_s"] = round(time.time() - t0, 2)
    return res


__all__ = ["ModelChat", "EEInfraError", "run", "to_drawing", "flat_card_name", "scoped_couplings", "xschem_symbols",
           "symbol_file", "sample_base", "config", "CLIENT_SYSTEM", "MAX_CALLS", "MAX_PLACE_ITERS", "MAX_WIRE_ITERS",
           "WIRE_CHUNK", "ARM"]
