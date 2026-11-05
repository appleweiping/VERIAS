"""Six frozen A114 artifact mutation categories; no search or source edits."""
from copy import deepcopy
import re
import xml.etree.ElementTree as ET


def mutate(text, category, reference, output):
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio, decode_diagrams, cell_index
    from n2s.schematic import Inst
    from n2s.symbols import LIB, stencil_style
    sch = read_drawio(text, scene=True)
    detail = {"category": category, "source_changed": False}
    if category == "whole_scene_reflection":
        from probe.m3.drawing import mirror_schematic
        return to_drawio(mirror_schematic(sch), cfg=profile("r3")), dict(detail, transform="whole_scene_horizontal_reflection")
    _, model = decode_diagrams(text)[0]
    root = deepcopy(model)
    index = cell_index(root)
    parents = {child: parent for parent in root.iter() for child in parent}
    if category in ("gate_disconnect", "bulk_disconnect"):
        name, role = (output, "g") if category == "gate_disconnect" else (reference, "b")
        inst = sch.insts["dev_" + name]
        converted = False
        original_dgs = {r:inst.pin_xy(r) for r in ("d","g","s")}
        if role == "b" and role not in inst.sym.pins:
            symbol = LIB["pmos4" if inst.sym.name.startswith("pmos") else "nmos4"]
            if any(symbol.pins[r] != inst.sym.pins[r] for r in ("d", "g", "s")):
                raise ValueError("bulk mutation cannot preserve literal D/G/S locations")
            holder, cell = index[inst.id]
            cell.set("style", re.sub(r"shape=stencil\([^)]*\);", stencil_style(symbol), cell.get("style", ""), count=1))
            inst = Inst(inst.id, symbol, inst.x, inst.y, inst.flipH, inst.flipV, dev=inst.dev)
            converted = True
            assert original_dgs == {r:inst.pin_xy(r) for r in ("d","g","s")}
        point = inst.pin_xy(role)
        removed = []
        def on_segment(p, a, b):
            return ((a[0] == b[0] == p[0] and min(a[1],b[1]) <= p[1] <= max(a[1],b[1])) or
                    (a[1] == b[1] == p[1] and min(a[0],b[0]) <= p[0] <= max(a[0],b[0])))
        for wire, wid in zip(sch.wires, sch.meta["wire_ids"]):
            if any(on_segment(point,a,b) for a,b in zip(wire.pts,wire.pts[1:])):
                holder, _ = index[wid]; parents[holder].remove(holder); removed.append(wid)
        for label in sch.insts.values():
            if label.role in ("port","netlabel","gnd","vdd","vneg","body") and "t" in label.sym.pins and label.pin_xy("t") == point:
                holder, _ = index[label.id]; parents[holder].remove(holder); removed.append(label.id)
        if not removed and not converted:
            raise ValueError("frozen disconnect selector found no mutation; not_executed, no substitute")
        detail.update(device=name, role=role, point=point, removed_ids=removed, converted_to_bulk4=converted, dgs_preserved=original_dgs=={r:inst.pin_xy(r) for r in ("d","g","s")})
    elif category == "changed_model":
        holder, _ = index["dev_" + reference]
        detail.update(device=reference, original_model=holder.get("n2s_model"), mutated_model="A114_WRONG_MODEL", visible_text_equivalence_claim=False)
        holder.set("n2s_model", "A114_WRONG_MODEL")
    elif category == "changed_width":
        holder, _ = index["dev_" + reference]
        if "n2s_p_w" not in holder.attrib:
            raise ValueError("frozen source width field missing")
        if holder.get("n2s_p_w") == "123.456u":
            raise ValueError("frozen width mutation equals original; not_executed")
        detail.update(device=reference, original_width=holder.get("n2s_p_w"), original_numeric_width=holder.get("n2s_v_w"), mutated_width="123.456u", visible_text_equivalence_claim=False)
        holder.set("n2s_p_w", "123.456u")
        holder.set("n2s_v_w", "0.000123456")
        holder.attrib.pop("n2s_x_w", None)
    else:
        raise ValueError("not a saved-drawing mutation: " + category)
    changed = ET.tostring(root, encoding="unicode")
    if changed == text:
        raise ValueError("mutation did not change bytes")
    return changed, detail


def downgrade_formal(bundle, name="vout"):
    files = list(bundle.glob("*.sch"))
    if len(files) != 1:
        raise ValueError("expected one positive native top")
    text = files[0].read_text(); lines = text.splitlines()
    hits = [i for i,line in enumerate(lines) if "{devices/iopin.sym}" in line and re.search(r"\blab="+re.escape(name)+r"(?:\s|})",line)]
    if len(hits) != 1:
        raise ValueError("frozen formal selector is ambiguous or missing")
    lines[hits[0]] = lines[hits[0]].replace("{devices/iopin.sym}", "{devices/lab_pin.sym}")
    files[0].write_text("\n".join(lines)+"\n")
