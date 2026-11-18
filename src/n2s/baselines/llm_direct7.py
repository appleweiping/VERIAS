"""LLM-direct baseline (round 7): the model writes the xschem schematic itself - no placement engine, no plan.

This is the editor-scripting approach of "Analog Schematic Synthesis with Claude" (house rules + the model writes
the editor file + tools check it + the model fixes it), run on exactly the same footing as our framework:
same house symbols, same house rules, same gate (n2s.studio.session: xschem save x2, reopen, xschem netlist,
name-bound + isomorphism), same number of fix rounds, same model and budget accounting.

Sub-circuit instances: the symbol table and the instance attributes name each definition's role-sided named-pin
block <definition>.sym (pins named as the ports, inputs left, outputs right, supplies top, grounds bottom: the
engine's block geometry, io/xschem_hier.role_blocks), which the Session ships into the job directory; the generic
n2s_sub<n>.sym stays accepted. Decks without such instances get the same prompt as before.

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


# LLM_SPEC R3 (the draft arms apply the same rule, n2s.studio.drivers.run_draft): a file that passes the gate but
# reaches more than half of its wireable devices only through net labels (n2s.studio.arrangecheck.label_only, the
# label-only grids) is not delivered as it is while a repair round is left: it gets this message with the finding;
# a file that fails the gate and is label-only carries the finding in its feedback under "arrangement". It stays a
# deliverable version (not a gate failure): with no round left, the last deliverable file is delivered as before.
LABEL_ONLY_REPAIR = ("The file was saved, reopened and netlisted by xschem. It matches the netlist, but it is not yet "
                     "a schematic:\n{feedback}\nThe picture shows what the file contains. Draw the signal nets as "
                     "wires and return the complete corrected file.")
# The other repair messages of run(), as templates (the draft arms use the same objects: n2s.studio.prompts
# DRAFT_REPAIR, DRAFT_NO_SCH, DRAFT_UNREADABLE); {feedback} is the gate's JSON (cut at 4,000 characters), {error} the
# reader's exception.
REPAIR = ("The file was saved, reopened and netlisted by xschem. It is not yet correct:\n{feedback}\nThe picture "
          "shows what the file contains. Fix every difference and return the complete corrected file.")
NO_SCH = "No .sch text found. Return the JSON object with the complete file in 'sch'."
UNREADABLE = "The file could not be read by xschem: {error}. Return a corrected complete file."


def label_only_finding(session, v) -> str | None:
    """The must-fix label-only finding of version v (n2s.studio.arrangecheck.repair_finding), or None."""
    try:
        from ..studio.arrangecheck import repair_finding
        from ..studio.drivers import load_conventions

        return repair_finding(session.drawing(v.idx), session.circuit, load_conventions())
    except Exception:  # noqa: BLE001 - no drawing to read: no finding
        return None


COUPLING_NOTE = """\
  n2s_k.sym: a mutual inductance (K card) annotation; no pins, it connects nothing. C {n2s_k.sym} x y 0 0
    {name=K12 inductors="L1 L2" value=<coefficient>} is netlisted as `K12 L1 L2 <coefficient>` (2 or more inductors;
    a value in braces is written \\{k\\}). The framework adds every K card of the drawn cell that your file lacks, as
    an annotation below the drawing, so you need not write them; one you write must match its card (name,
    inductors, coefficient). K cards inside another .subckt definition are not part of this drawing."""


BLOCK_NOTE = """\
  Sub-circuit blocks of this netlist: one symbol per .subckt definition the cell instances, <definition>.sym,
    shipped with the job. Its pins are named exactly as the definition's ports and listed in port order (the
    instance card's terminal order); their sides follow their roles: inputs, bias and control pins on the left,
    outputs on the right, supplies on top, grounds at the bottom. Use it for the instances of that definition
    (attributes below); n2s_sub<n>.sym is still accepted. Draw every instance of one definition with the same
    symbol (all <definition>.sym or all n2s_sub<n>.sym; any rotation or flip): they share one cell symbol."""


def _blocks(circuit) -> dict:
    """{model: role block HouseSym} of the sub-circuits the drawn cell instances (io/xschem_hier.role_blocks; the
    files Session ships into the job directory); {} without a circuit or without such instances."""
    if circuit is None or not getattr(circuit, "subckts", None):
        return {}
    from ..io.xschem_hier import role_blocks

    return role_blocks(circuit)


def block_lines(blocks: dict) -> list:
    """The symbol table lines of the role blocks: BLOCK_NOTE, then per definition its file, pins (port order, as
    name(x,y) offsets) and sides."""
    from ..io import xschem as XS

    lines = [BLOCK_NOTE]
    for m, h in blocks.items():
        side = XS.role_block_sides(h)
        pins = " ".join(f"{r}({x:g},{y:g})" for r, x, y in h.pins)
        by = "; ".join(f"{s} " + " ".join(r for r, _x, _y in h.pins if side[r] == s)
                       for s in ("left", "right", "top", "bottom") if s in side.values())
        lines.append(f"  {h.file} (.subckt {m}): kind=subckt pins {pins}; {by}")
    return lines


def _has_couplings(circuit) -> bool:
    if circuit is None:
        return False
    return bool(getattr(circuit, "couplings", None)) or any(
        getattr(sub, "couplings", None) for sub in (getattr(circuit, "subckts", None) or {}).values())


def symbol_table(circuit=None) -> str:
    """The house symbol table of the drafting prompts (LLM-direct and the draft arms: the same text). With a circuit
    whose cell instances sub-circuits defined in the deck, their role-sided named-pin block symbols are listed
    (BLOCK_NOTE, block_lines); with a deck that has K cards (mutual inductance), the coupling annotation symbol; for
    every other circuit the text is unchanged."""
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
    blocks = _blocks(circuit)
    if blocks:
        lines += block_lines(blocks)
    if _has_couplings(circuit):
        lines.append(COUPLING_NOTE)
    return "\n".join(lines)


ENGINE_SYM = {"nmos": "nmos4", "pmos": "pmos4", "npn": "npn", "pnp": "pnp", "njfet": "njfet", "pjfet": "pjfet",
              "res": "res_v", "cap": "cap_v", "ind": "ind_v", "diode": "diode_v", "vsrc": "vsrc", "isrc": "isrc",
              "vcvs": "vcvs", "vccs": "vccs", "cccs": "cccs", "ccvs": "ccvs", "switch": "switch"}


def mechanics_text(circuit) -> str:
    """The drafting mechanics a model is shown for this circuit, in both arms (LLM-direct and the draft arms, the same
    objects): the system prompt, symbol_table(circuit), instance_attributes(circuit), the .sch format and the repair
    messages (REPAIR, NO_SCH, UNREADABLE and r7-llm's LABEL_ONLY_REPAIR), joined by NUL lines. The house rules are not
    part of it (rules_sha, analyze7's cross-arm check), nor the draft arms' context sections (knobs)."""
    return "\n\x00\n".join([SYSTEM, symbol_table(circuit), instance_attributes(circuit), XSCHEM_FORMAT, REPAIR, NO_SCH,
                             UNREADABLE, LABEL_ONLY_REPAIR])


def mechanics_sha(circuit) -> str:
    """sha256 (16 hex) of mechanics_text(circuit). Recorded per pair by run_direct.py and run_studio.py (model arms);
    analyze7 refuses to compare two arms on a pair whose records carry different values (one of them was shown
    another symbol table, attribute text, system prompt, file format or repair message). Since the merge of r7-llm
    it covers the repair messages too: records made before (symbol table + attributes only, and no label-only
    repair round) carry other values and are refused against records made after."""
    import hashlib

    return hashlib.sha256(mechanics_text(circuit).encode()).hexdigest()[:16]


def instance_attributes(circuit) -> str:
    """For every device, the house symbol and the exact instance attribute string that netlists back to its card
    (name, model/value, parameters, and the `format` xschem needs to emit them). Mechanical, layout-free help: the
    same rules our own writer applies (n2s.io.xschem._device_record), so the baseline is not handicapped by xschem's
    attribute conventions."""
    from ..drawing import DDevice, DPin
    from ..io import xschem as XS

    lines = ["Instance attributes to use (symbol file, then the attribute block; copy them exactly):"]
    blocks = _blocks(circuit)
    for d in circuit.devices:
        h = blocks.get(d.model) if d.kind == "subckt" else None
        if h is not None and list(d.pins) == XS._port_roles([q[0] for q in h.pins]):
            # the definition's role block: pins named as its ports, in port order
            side = XS.role_block_sides(h)
            props = {"name": d.name, "disp": XS.display_name(DDevice(d.name, d.kind)), "model": d.model}
            fmt = "@name @pinlist @symname"
            for k, v in (d.params or {}).items():          # instance parameters: as the hierarchical writer does
                an = XS._attr_name(k)
                props[an] = v
                fmt += f" {k}=@{an}"
            if fmt != "@name @pinlist @symname":
                props["format"] = fmt
            pins = ", ".join(f"{p}->{n} {side[p]}" for (p, _x, _y), n in zip(h.pins, d.pins.values()))
            lines.append(f"  {d.name} [{pins}]: C {{{h.file}}} x y rot flip {XS._props(props)}")
            continue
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
            msgs += [Message("assistant", resp.text or ""), Message("user", NO_SCH)]
            continue
        p = Path(out_dir) / f"direct{k}.sch"
        p.write_text(sch)
        try:
            v = s.from_sch(p, tag=f"direct{k}", parent=(len(s.versions) - 1) if s.versions else None, source="llm")
        except Exception as e:  # noqa: BLE001
            msgs += [Message("assistant", resp.text or ""),
                     Message("user", UNREADABLE.format(error=f"{type(e).__name__}: {str(e)[:300]}"))]
            continue
        lo = label_only_finding(s, v) if k < rounds else None           # R3: the label-only must-fix
        if (v.deliverable and lo is None) or k == rounds:
            break
        imgs = [Path(v.png).read_bytes()] if v.png else []
        if v.deliverable:
            msgs += [Message("assistant", resp.text or ""),
                     Message("user", LABEL_ONLY_REPAIR.format(feedback=lo), images=imgs)]
            log[-1]["label_only"] = True
            continue
        fb = {"named_ok": v.checks.get("named_ok"), "isomorphic": v.checks.get("iso"),
              "differences": v.checks.get("diffs") or v.checks.get("error"), "findings": v.checks.get("findings")}
        if lo is not None:
            fb["arrangement"] = [lo]
        msgs += [Message("assistant", resp.text or ""),
                 Message("user", REPAIR.format(feedback=json.dumps(fb, default=str)[:4000]), images=imgs)]
    deliv = s.deliverable()
    best = deliv[-1] if deliv else None
    if best is not None:
        s.finalize(best.idx)
    return {"deliverable": best is not None, "final": best.idx if best else None, "versions": len(s.versions),
            "rounds": log, "time_s": round(time.time() - t0, 1)}
