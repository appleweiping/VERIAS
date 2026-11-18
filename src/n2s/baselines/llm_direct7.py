"""LLM-direct baseline (round 7): the model writes the xschem schematic itself - no placement engine, no plan.

This is the editor-scripting approach of "Analog Schematic Synthesis with Claude" (house rules + the model writes
the editor file + tools check it + the model fixes it), run on exactly the same footing as our framework:
same house symbols, same house rules, same gate (n2s.studio.session: xschem save x2, reopen, xschem netlist,
name-bound + isomorphism), same number of fix rounds, same model and budget accounting.

    run(deck_text, out_dir, client, house_rules_text, rounds=2) -> dict
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from ..model.base import Message, ModelRequest
from ..studio.session import Session

SYSTEM = """You are an analog design engineer drawing a professional, readable schematic of a netlist in the xschem
editor. You write the complete xschem .sch file yourself. Draw it the way the circuit would appear in a textbook or a
designer's schematic: follow the house rules. The drawing must be electrically identical to the netlist: every
device (same instance name, model and parameters), every connection, and every declared port.

Return ONE JSON object: {"sch": "<the complete .sch file text>", "notes": "<one line>"}."""

XSCHEM_FORMAT = """xschem .sch format (one record per line; coordinates in xschem units, 10 = one grid step; y grows DOWN):
  v {xschem version=3.4.4 file_version=1.2}
  G {}
  K {}
  V {}
  S {}
  E {}
  N x1 y1 x2 y2 {lab=<net>}            a wire segment (horizontal or vertical); wires connect at shared end points and
                                      where an end point lies on another wire; crossings do NOT connect
  C {<symbol file>} x y rot flip {name=<instance> model=<model> value=<value> <param>=<value> ...}
                                      a symbol instance; rot in 0..3 (90 degrees clockwise steps), flip 0/1 (mirror x)
Pin position of an instance = (x, y) + the symbol pin offset, rotated by rot then mirrored by flip.
A pin connects to a wire end point or wire interior at the same coordinates. Labels: C {n2s_lab_pin.sym} x y 0 0
{name=l1 lab=<net>} joins its point to <net> by name; ground C {n2s_gnd.sym} x y 0 0 {name=g1 lab=0}; supply
C {n2s_vdd.sym} x y 0 0 {name=v1 lab=VDD}; ports C {n2s_ipin.sym|n2s_opin.sym|n2s_iopin.sym} x y 0 0 {name=p1 lab=<net>}.
Every declared port of the cell needs one ipin/opin/iopin. Same-named labels/ports/supplies are one net."""


COUPLING_NOTE = """\
  n2s_k.sym: a mutual inductance (K card) annotation; no pins, it connects nothing. C {n2s_k.sym} x y 0 0
    {name=K12 inductors="L1 L2" value=<coefficient>} is netlisted as `K12 L1 L2 <coefficient>` (2 or more inductors;
    a value in braces is written \\{k\\}). The framework adds every K card of the drawn cell that your file lacks, as
    an annotation below the drawing, so you need not write them; one you write must match its card (name,
    inductors, coefficient). K cards inside another .subckt definition are not part of this drawing."""


def _has_couplings(circuit) -> bool:
    if circuit is None:
        return False
    return bool(getattr(circuit, "couplings", None)) or any(
        getattr(sub, "couplings", None) for sub in (getattr(circuit, "subckts", None) or {}).values())


def symbol_table(circuit=None) -> str:
    """The house symbol table of the drafting prompts (LLM-direct and the draft arms: the same text). With a circuit
    whose deck has K cards (mutual inductance), the coupling annotation symbol is listed too; for every other circuit
    the text is unchanged."""
    from ..io import xschem as XS

    lines = ["House symbols (file: pins as role(x,y) offsets from the instance origin; text):"]
    for f, h in sorted(XS.HOUSE.items()):
        if f.startswith("n2s_sub") and not f.startswith(("n2s_sub2.", "n2s_sub3.", "n2s_sub4.", "n2s_sub5.",
                                                           "n2s_sub6.", "n2s_sub8.")):
            continue
        pins = " ".join(f"{r}({x:g},{y:g})" for r, x, y in h.pins)
        lines.append(f"  {f}: kind={h.kind} pins {pins}")
    lines.append("  n2s_sub<n>.sym (n = number of pins, up to 24): a sub-circuit block; pins p0..p<n-1> in the order of "
                 "the .subckt definition's ports, first half on the left edge (x=0, y=20,40,..), rest on the right "
                 "(x=60); attributes {name=X1 model=<subckt name>}")
    lines.append("  n2s_gnd.sym, n2s_vdd.sym, n2s_lab_pin.sym, n2s_ipin.sym, n2s_opin.sym, n2s_iopin.sym: pin at (0,0)")
    if _has_couplings(circuit):
        lines.append(COUPLING_NOTE)
    return "\n".join(lines)


ENGINE_SYM = {"nmos": "nmos4", "pmos": "pmos4", "npn": "npn", "pnp": "pnp", "njfet": "njfet", "pjfet": "pjfet",
              "res": "res_v", "cap": "cap_v", "ind": "ind_v", "diode": "diode_v", "vsrc": "vsrc", "isrc": "isrc",
              "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs", "switch": "switch"}


def instance_attributes(circuit) -> str:
    """For every device, the house symbol and the exact instance attribute string that netlists back to its card
    (name, model/value, parameters, and the `format` xschem needs to emit them). Mechanical, layout-free help: the
    same rules our own writer applies (n2s.io.xschem._device_record), so the baseline is not handicapped by xschem's
    attribute conventions."""
    from ..drawing import DDevice, DPin
    from ..io import xschem as XS

    lines = ["Instance attributes to use (symbol file, then the attribute block; copy them exactly):"]
    for d in circuit.devices:
        if d.kind == "subckt":
            sym = f"n2s_sub{len(d.pins)}.sym"
        else:
            eng = ENGINE_SYM.get(d.kind)
            if d.kind in ("nmos", "pmos") and "b" not in d.pins:
                eng = d.kind + "3"
            sym = XS.engine_to_house(eng) if eng else None
        if not sym or sym not in XS.HOUSE:
            lines.append(f"  {d.name}: no house symbol for kind {d.kind}; use n2s_sub{len(d.pins)}.sym")
            continue
        h = XS.HOUSE[sym]
        role_to_pin = {r: r for r in d.pins} if d.kind != "subckt" else \
            {r: f"p{i}" for i, r in enumerate(d.pins)}
        dev = DDevice(d.name, d.kind, pins={r: DPin(r, 0.0, 0.0, n) for r, n in d.pins.items()},
                      model=d.model, params=dict(d.params))
        try:
            rec = XS._device_record(dev, XS.Placement(sym, 0.0, 0.0, 0, 0, role_to_pin), None, circuit)
            props = XS._props(rec.props)
        except Exception as e:  # noqa: BLE001
            props = f"{{name={d.name}}}  (attribute generation failed: {type(e).__name__})"
        pins = ", ".join(f"{r}->{n}" for r, n in d.pins.items())
        lines.append(f"  {d.name} [{pins}]: C {{{sym}}} x y rot flip {props}")
    for k in getattr(circuit, "couplings", None) or []:          # K cards of the drawn cell (optional: completed)
        props = XS._props({"name": k.name, "inductors": " ".join(k.inductors), "value": k.value})
        lines.append(f"  {k.name} [couples {', '.join(k.inductors)}; optional, added by the framework if missing]: "
                     f"C {{{XS.COUPLING_SYM}}} x y 0 0 {props}")
    return "\n".join(lines)


def _extract_sch(resp) -> str | None:
    d = resp.data if isinstance(resp.data, dict) else None
    if d and isinstance(d.get("sch"), str):
        return d["sch"]
    t = resp.text or ""
    i = t.find("v {xschem")
    return t[i:] if i >= 0 else None


def _complete(client, req):
    """client.complete(req) with infrastructure failures retried exactly as the studio's draft arms do
    (n2s.studio.drivers: INFRA_RETRIES, INFRA_BACKOFF_S; a reply without the JSON object is the model's and is not
    retried here). Returns (response, retries made)."""
    from ..studio import drivers as D  # lazy: n2s.studio.prompts imports this module

    r = None
    for k in range(D.INFRA_RETRIES + 1):
        r = client.complete(req)
        e = D.infra_error(r)
        if e is None or k == D.INFRA_RETRIES or any(e.startswith(m) for m in D.NO_RETRY_ERRORS):
            return r, k
        D._sleep(D.INFRA_BACKOFF_S[min(k, len(D.INFRA_BACKOFF_S) - 1)])
    return r, D.INFRA_RETRIES


def run(deck_text: str, out_dir, client, house_rules_text: str, rounds: int = 2, name: str = "design",
        render: bool = True) -> dict:
    s = Session(deck_text, out_dir, name, render=render)
    user = (f"Netlist (SPICE; the cell is the last .subckt):\n{deck_text}\n\n{symbol_table(s.circuit)}\n\n"
            f"{instance_attributes(s.circuit)}\n\n{XSCHEM_FORMAT}\n\n"
            f"House rules:\n{house_rules_text}\n\nWrite the schematic.")
    msgs = [Message("user", user)]
    log = []
    t0 = time.time()
    for k in range(rounds + 1):
        resp, retried = _complete(client, ModelRequest(system=SYSTEM, messages=list(msgs), json_output=True,
                                                       tag=f"direct:{name}:{k}", max_tokens=32000))
        log.append({"round": k, "usage": resp.usage, "cost_usd": resp.cost_usd, "latency_s": resp.latency_s,
                    "error": resp.error, "infra_retries": retried})
        from ..studio.drivers import infra_error
        if infra_error(resp) is not None:            # not the model's mistake: no repair round is spent on it
            log[-1]["infra_error"] = True
            break
        sch = _extract_sch(resp)
        if not sch:
            msgs += [Message("assistant", resp.text or ""),
                     Message("user", "No .sch text found. Return the JSON object with the complete file in 'sch'.")]
            continue
        p = Path(out_dir) / f"direct{k}.sch"
        p.write_text(sch)
        try:
            v = s.from_sch(p, tag=f"direct{k}", parent=(len(s.versions) - 1) if s.versions else None, source="llm")
        except Exception as e:  # noqa: BLE001
            msgs += [Message("assistant", resp.text or ""),
                     Message("user", f"The file could not be read by xschem: {type(e).__name__}: {str(e)[:300]}. "
                                     "Return a corrected complete file.")]
            continue
        if v.deliverable or k == rounds:
            break
        fb = {"named_ok": v.checks.get("named_ok"), "isomorphic": v.checks.get("iso"),
              "differences": v.checks.get("diffs") or v.checks.get("error"), "findings": v.checks.get("findings")}
        imgs = [Path(v.png).read_bytes()] if v.png else []
        msgs += [Message("assistant", resp.text or ""),
                 Message("user", "The file was saved, reopened and netlisted by xschem. It is not yet correct:\n"
                                 f"{json.dumps(fb, default=str)[:4000]}\nThe picture shows what the file contains. "
                                 "Fix every difference and return the complete corrected file.", images=imgs)]
    deliv = s.deliverable()
    best = deliv[-1] if deliv else None
    if best is not None:
        s.finalize(best.idx)
    return {"deliverable": best is not None, "final": best.idx if best else None, "versions": len(s.versions),
            "rounds": log, "time_s": round(time.time() - t0, 1)}
