"""Incremental update / ECO (WP-E; I7 §4.11; ROUND3_DECISIONS.md amendment 8: parameter-only ECO as a measured
utility).

MVP stretch: update(prev_text, new_c) re-netlists the previous file, diffs it by identity and, when only attributes
changed, patches the device cells' stored attributes and regenerates the label text; geometry is untouched and
reverify runs automatically. Anything else raises NeedsRegeneration with the reason. Full fix (fixed= placement,
windowed CP-SAT, partial rip-up) is post-deadline.

Details:
  * identity of a drawn device: n2s_name, else the writer's 'dev_<name>' id, else its visible name (reverify._identity);
  * "only attributes changed" = same device set (by name) and kinds, and the drawing's connectivity is isomorphic to
    the new circuit with every device pinned to its name (the same check reverify uses);
  * the stored attribute layer is written on the <object>/<UserObject> wrapper when the cell has one; a legacy
    bare mxCell (round-2 writer) gets the n2s_* attributes on the mxCell itself (draw.io drops unknown mxCell
    attributes on re-save; the regenerated visible text still carries every value, so a re-saved file re-verifies
    through its visible text);
  * labels are regenerated for every device under the display policy 'dl' of the new circuit (the legend cell, when
    present, too), so S == render(D) holds for the whole file; placeholders on a patched wrapper are switched off.
"""
from __future__ import annotations

import html as _html


class NeedsRegeneration(Exception):
    """The change is not parameter-only (devices added/removed/rewired); carries the reason."""


def _txt(v):
    return "" if v is None else str(getattr(v, "text", v))


def _attrs_for(dev) -> dict:
    from . import semantics as S
    from .eda.spice_out import _raw_params
    out = {"n2s_name": dev.name, "n2s_kind": dev.kind}
    model = _txt(getattr(dev, "model", None)).strip()
    if model:
        out["n2s_model"] = model
    letter = getattr(dev, "letter", "") or ""
    if letter:
        out["n2s_letter"] = letter
    for k, v in _raw_params(dev).items():
        lk = k.lower()
        if lk in ("inst",):
            continue
        if lk == "ctrl":
            out["n2s_ref_ctrl"] = v
            continue
        out["n2s_p_" + lk] = v
        try:                                   # checked value cache for expressions (I1: n2s_v_<k>)
            cv = S.canon_value(v, getattr(dev, "dialect", None) or "spice", strict=False)
            if cv.value is not None and cv.kind == "expr":
                out["n2s_v_" + lk] = str(cv.value)
        except Exception:  # noqa: BLE001
            pass
    refs = getattr(dev, "refs", None) or {}
    if refs.get("ctrl") and "n2s_ref_ctrl" not in out:
        c = refs["ctrl"]
        out["n2s_ref_ctrl"] = "/".join(c) if isinstance(c, (tuple, list)) else str(c)
    return out


def update(prev_text: str, new_c) -> tuple:
    """(new_text, reverify.Report) for a parameter-only change of the circuit drawn in prev_text."""
    from . import display as DSP
    from .reverify import DrawioDoc, _fold, _identity, _name_pinned_verdict, reverify
    from .drawio import read_drawio
    from .extract import SYM_KIND, extract
    doc = DrawioDoc(prev_text)
    sch = read_drawio(doc.normalized(), name="eco")
    names = {_fold(d.name): d.name for d in new_c.devices}
    cells = {}
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        cell = doc.by_id.get(inst.id)
        lines = cell.lines() if cell is not None else []
        vis = lines[0].split()[0] if lines and lines[0].split() else None
        ident = _identity(cell, vis, names) if cell is not None else None
        if ident is None:
            raise NeedsRegeneration(f"drawn device cell {inst.id} ({vis!r}) is not a device of the new circuit")
        cells[ident] = (inst, cell)
        inst.label = inst.dev = ident
    drawn = set(cells)
    want = {d.name for d in new_c.devices if d.kind != "coupling"}
    if drawn != want:
        raise NeedsRegeneration(f"devices differ: added {sorted(want - drawn)}, removed {sorted(drawn - want)}")
    for d in new_c.devices:
        if d.kind == "coupling":
            continue
        inst, cell = cells[d.name]
        k = cell.attrs.get("n2s_kind") or ("subckt" if inst.sym.name.startswith("sub_") else SYM_KIND.get(inst.sym.name))
        if k != d.kind:
            raise NeedsRegeneration(f"{d.name}: kind {k} -> {d.kind}")
    # connectivity must be unchanged (devices pinned to their names)
    for iid in [i.id for i in sch.insts.values() if i.role == "netlabel"]:
        c = doc.by_id.get(iid)
        if c is not None and not c.role():
            sch.insts.pop(iid)
    ren, _ = extract(sch, name=new_c.name)
    from .netlist import Circuit
    topo_new = Circuit(new_c.name, [_bare(d) for d in new_c.devices if d.kind != "coupling"])
    probe = []
    if not _name_pinned_verdict(topo_new, ren, sch, probe, attrs=False):
        why = "; ".join(f"{i.code}: {i.detail}" for i in probe if i.code != "AttrMismatch") or "connectivity differs"
        raise NeedsRegeneration(f"not a parameter-only change: {why}")
    # patch the stored layer and regenerate every device label (policy 'dl' of the new circuit)
    plan = DSP.display_plan(new_c, "dl")
    for d in new_c.devices:
        if d.kind == "coupling":
            continue
        inst, cell = cells[d.name]
        holder = cell.holder if cell.holder is not None else cell.el
        for k in [k for k in holder.attrib if k.startswith(("n2s_p_", "n2s_v_", "n2s_ref_", "n2s_value", "n2s_area",
                                                              "n2s_model"))]:
            del holder.attrib[k]
        for k, v in _attrs_for(d).items():
            holder.set(k, v)
        cell.set_label("<br>".join(_html.escape(x) for x in DSP.render_text(d, new_c, "dl", plan)))
    legend = DSP.legend_lines(new_c, plan)
    for c in doc.cells:
        if c.page == 0 and c.role() == "legend":
            c.set_label("<br>".join(_html.escape(x) for x in legend))
    new_text = doc.to_text()
    return new_text, reverify(new_text, source=new_c)


def _bare(d):
    from .netlist import Device
    return Device(name=d.name, kind=d.kind, pins=dict(d.pins), model="", params={})


__all__ = ["NeedsRegeneration", "update"]
