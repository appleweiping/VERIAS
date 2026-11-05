"""Observe source-required reference geometry in actual serialized bytes.

No placement planner, report coordinates, score or expected connectivity repair.
"""
import re
from fractions import Fraction
import xml.etree.ElementTree as ET

from .layout_contracts import text_hash


def observe_saved_reference(contract, text):
    out = {"contract_hash": contract.hash, "text_sha256": text_hash(text),
           "status": "not_applicable", "source_status": contract.status, "observed": {}}
    if contract.status != "required":
        return out
    try:
        from .drawio import read_drawio
        from .symbols import LIB, decode_stencil, stencil_style
        from .route import G
        # The reader deliberately recognizes library pins independently of the
        # stencil ink. Inspect exact saved stencil content too, before that fast path.
        root = ET.fromstring(text)
        cells = {e.get("id"): e for e in root.iter() if e.tag in ("object", "UserObject")}
        ids = [e.get("id") for e in root.iter() if e.get("id") is not None]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate_saved_cell_id")
        physical = {}
        def supported_cell(cell, wrapper=None, ancestor=False):
            if wrapper is not None and wrapper.get("style", "").strip():
                raise ValueError("unsupported_wrapper_style")
            for node in (cell, wrapper):
                if node is not None and (node.get("visible") == "0" or node.get("collapsed") == "1"):
                    raise ValueError("hidden_or_collapsed_saved_geometry")
            raw_fields = [part.split("=",1) for part in cell.get("style","").split(";") if "=" in part]
            style = {key.strip():value.strip() for key,value in raw_fields}
            for key,value in raw_fields:
                if key.strip().lower() in ("fliph","flipv") and (key != key.strip() or value != value.strip()):
                    raise ValueError("unsupported_saved_transform_spelling")
            for key,value in style.items():
                lower=key.lower()
                if ("rotation" in lower or "scale" in lower or "skew" in lower or
                        (ancestor and lower in ("fliph","flipv"))):
                    raise ValueError("unsupported_ancestor_transform" if ancestor else "unsupported_saved_transform")
                if lower in ("fliph","flipv") and value not in ("0","1"):
                    raise ValueError("unsupported_saved_transform")
                if (lower in ("opacity","fillopacity","strokeopacity") and Fraction(value)<=0
                        or lower=="display" and value.lower()=="none" or lower=="visibility" and value.lower()=="hidden"):
                    raise ValueError("hidden_saved_geometry")
                if not ancestor and lower == "strokecolor" and value.lower() in ("none","transparent","#00000000"):
                    raise ValueError("invisible_symbol_stroke")
                if not ancestor and lower == "strokewidth" and Fraction(value)<=0:
                    raise ValueError("unsupported_symbol_stroke_width")
        def number(value):
            return Fraction(value or "0")
        def origin(cell, seen=()):
            parent = cell.get("parent")
            if not parent:
                return Fraction(0), Fraction(0)
            if parent in seen:
                raise ValueError("cyclic_saved_parent")
            wrap = cells.get(parent)
            pc = wrap.find("mxCell") if wrap is not None else next((e for e in root.iter("mxCell") if e.get("id")==parent),None)
            if pc is None:
                raise ValueError("unknown_saved_parent")
            supported_cell(pc,wrap,ancestor=True)
            pg = pc.find("mxGeometry")
            if pg is None:
                if parent not in ("0", "1"):
                    raise ValueError("unsupported_parent_geometry")
                return origin(pc,(*seen,parent))
            if pg.get("relative") == "1":
                raise ValueError("unsupported_parent_geometry")
            x,y=origin(pc,(*seen,parent))
            return x+number(pg.get("x")),y+number(pg.get("y"))
        sch = read_drawio(text, scene=True)
        devices = {}
        for i in sch.insts.values():
            if i.role != "device":
                continue
            if not i.dev or i.dev in devices or i.attrs.get("n2s_name") != i.dev:
                raise ValueError("missing_or_duplicate_device_identity")
            devices[i.dev] = i
        if set(devices) != set(contract.inventory):
            raise ValueError("source_identity_coverage")
        source_kinds = {d[0]:d[1] for d in __import__("json").loads(contract.source.circuit_snapshot)["devices"]}
        names = {d for r in contract.records for d in (r.reference, *r.outputs,
                 *(d for h in r.hosts for d in h))}
        for name in names:
            i = devices[name]
            if i.sym.name not in {k+s for k in ("nmos", "pmos") for s in ("3", "4", "_lt3")}:
                raise ValueError("unsupported_realized_glyph")
            sym = LIB[i.sym.name]
            if not sym.name.startswith(source_kinds[name]):
                raise ValueError("source_glyph_kind_mismatch")
            if (i.sym.w, i.sym.h, i.sym.pins) != (sym.w, sym.h, sym.pins):
                raise ValueError("altered_realized_glyph")
            wrapper = cells.get(i.id)
            cell = wrapper.find("mxCell") if wrapper is not None else next(
                (e for e in root.iter("mxCell") if e.get("id") == i.id), None)
            if cell is None:
                raise ValueError("missing_saved_cell")
            supported_cell(cell,wrapper)
            style = cell.get("style", "")
            actual = re.search(r"shape=stencil\(([^)]*)\)", style)
            expected = re.search(r"shape=stencil\(([^)]*)\)", stencil_style(sym))
            if actual is None or expected is None or decode_stencil(actual[1]) != decode_stencil(expected[1]):
                raise ValueError("unsupported_or_altered_stencil")
            if any(k in style for k in ("rotation=", "skew", "scale=")):
                raise ValueError("unsupported_saved_transform")
            pm = i.pin_map or {r:r for r in sym.pins}
            if len(set(pm.values())) != len(pm) or any(pm.get(r) != r for r in ("d", "g", "s")):
                raise ValueError("conflicting_actual_role_map")
            geometry=cell.find("mxGeometry")
            if geometry is None or geometry.get("relative")=="1":
                raise ValueError("unsupported_saved_geometry")
            if number(geometry.get("width")) != sym.w or number(geometry.get("height")) != sym.h:
                raise ValueError("altered_saved_dimensions")
            ox,oy=origin(cell)
            x,y=ox+number(geometry.get("x")),oy+number(geometry.get("y"))
            points={r:(x+Fraction(str(sym.w-px if i.flipH else px)),
                       y+Fraction(str(sym.h-py if i.flipV else py))) for r,(px,py) in sym.pins.items()}
            physical[name]={"pins":points,"body":(x,y,x+sym.w,y+sym.h),"symbol":sym.name}
            out["observed"][name]={"pins":{r:[str(v) for v in pt] for r,pt in points.items()},
                                   "body":[str(v) for v in physical[name]["body"]],"symbol":sym.name}
        for record in contract.records:
            observed = physical; ref = observed[record.reference]
            if not ref["symbol"].startswith(record.kind):
                raise ValueError("reference_polarity_mismatch")
            targets = set(record.outputs) | {d for h in record.hosts for d in h}
            if any(observed[d]["body"][0] - ref["body"][2] < G for d in targets):
                raise ValueError("reference_not_left_with_clearance")
            g = ref["pins"]["g"]
            if any(observed[d]["pins"]["g"][1] != g[1] for d in record.outputs):
                raise ValueError("different_rows")
            ranks = dict(record.ranks)
            near = min(record.outputs, key=lambda d:(abs(observed[d]["pins"]["g"][0]-g[0]),ranks[d]))
            other = observed[near]["pins"]
            if not (g[0] > ref["pins"]["d"][0] == ref["pins"]["s"][0]
                    and other["g"][0] < other["d"][0] == other["s"][0]):
                raise ValueError("orientation_conflict")
        out.update(status="passed", grid_margin=G)
    except Exception as exc:
        out.update(status="failed", reason=str(exc), error_type=type(exc).__name__)
    return out
