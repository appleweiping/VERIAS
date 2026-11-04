"""Drawing-side mutants and benign edits for the file check (WP-V; I1 §7 X1; operator ids of
refine-logs/round3/I5_E3_operators.md §3-§4, §2 P1-P4, §5 N1-N9).

Operators act on the draw.io XML text the way an editor or a user would (never through our IR). Each returns the
mutated text, or None when the operator does not apply to this file (e.g. no stored value to edit before the r3
attribute layer exists); non-applicable operators are recorded, never silently skipped.
  semantic: M1 M2a M2b M2c M3 M4a..M4e M5 M6 M7 M8 M9 M10 P2 P3 P4 N1 N2 N6 N7 N8 N9
  benign:   B1 (draw.io desktop re-save; needs the app) B2 B3 B4 B5 B6 B7 B8 B9 P1(T without dot)
  python scripts/i1_mutate.py drawing.drawio --out mutants/ [--ops M1,M6,B2] [--seed 0]
writes mutants/<stem>__<op>.drawio and mutants/manifest.jsonl ({artifact, op, class, applicable, path, note}).
"""
from __future__ import annotations

import argparse
import base64
import copy
import json
import random
import re
import sys
import zlib
from pathlib import Path
from urllib.parse import quote

try:
    import defusedxml.ElementTree as SafeET
except ImportError:  # pragma: no cover
    SafeET = None
import xml.etree.ElementTree as ET

SEMANTIC = ("M1", "M2a", "M2b", "M2c", "M3", "M4a", "M4b", "M4c", "M4d", "M4e", "M5", "M6", "M7", "M8", "M9", "M10",
            "P2", "P3", "P4", "N1", "N2", "N6", "N7", "N8", "N9")
BENIGN = ("B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "P1")
CLASS = {**{k: "S" for k in SEMANTIC}, **{k: "B" for k in BENIGN}}


def _parse(text: str):
    root = (SafeET or ET).fromstring(text)
    return root


def _dump(root) -> str:
    return ET.tostring(root, encoding="unicode")


def _style(s: str) -> dict:
    d = {}
    for part in (s or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            d[k] = v
        elif part:
            d[part] = None
    return d


def _unstyle(d: dict) -> str:
    return "".join(f"{k};" if v is None else f"{k}={v};" for k, v in d.items())


def _model(root):
    return root.find(".//mxGraphModel/root") if root.find(".//mxGraphModel/root") is not None else root.find(".//root")


def _cells(root):
    """(holder, cell) pairs: holder is the <object>/<UserObject> wrapper (or the cell itself)."""
    out = []
    for el in _model(root):
        if el.tag in ("object", "UserObject"):
            c = el.find("mxCell")
            if c is not None:
                out.append((el, c))
        elif el.tag == "mxCell":
            out.append((el, el))
    return out


def _role(cell):
    return _style(cell.get("style", "")).get("n2s")


def _label(holder, cell):
    return holder.get("label") if holder is not cell else cell.get("value", "")


def _set_label(holder, cell, text):
    if holder is not cell:
        holder.set("label", text)
    else:
        cell.set("value", text)


def _devices(root):
    return [(h, c) for h, c in _cells(root) if _role(c) == "device"]


def _kind(cell):
    """Symbol name of a device cell (from its inline stencil), else the shape style."""
    st = _style(cell.get("style", "")).get("shape") or ""
    if st.startswith("stencil("):
        try:
            from n2s.symbols import decode_stencil
            m = re.search(r'<shape[^>]*name="([^"]+)"', decode_stencil(st[len("stencil("):-1]))
            return m.group(1) if m else st
        except Exception:  # noqa: BLE001
            return st
    return st


def _geo(cell):
    return cell.find("mxGeometry")


def _edges(root):
    return [c for _, c in _cells(root) if c.get("edge") == "1"]


def _netlabels(root):
    return [(h, c) for h, c in _cells(root) if _role(c) == "netlabel"]


def _ports(root):
    return [(h, c) for h, c in _cells(root) if _role(c) == "port"]


# ----------------------------------------------------------------------------------------------- operators
def op_M1(root, rng):
    devs = _devices(root)
    by = {}
    for h, c in devs:
        by.setdefault(_kind(c), []).append((h, c))
    pairs = [v for v in by.values() if len(v) >= 2]
    if not pairs:
        return None
    (h1, c1), (h2, c2) = rng.sample(rng.choice(pairs), 2)
    l1, l2 = _label(h1, c1), _label(h2, c2)
    _set_label(h1, c1, l2)
    _set_label(h2, c2, l1)
    if h1 is not c1 and h2 is not c2:          # stored data travels with the text
        a1 = {k: v for k, v in h1.attrib.items() if k.startswith("n2s_")}
        a2 = {k: v for k, v in h2.attrib.items() if k.startswith("n2s_")}
        for k in a1:
            del h1.attrib[k]
        for k in a2:
            del h2.attrib[k]
        h1.attrib.update(a2)
        h2.attrib.update(a1)
    return f"{l1} <-> {l2}"


_NUM = re.compile(r"(?<![A-Za-z_])(\d+(?:\.\d+)?)(meg|[TGkmunpf])?(?![A-Za-z_\d])", re.I)


def _bump(text):
    m = _NUM.search(text or "")
    if not m:
        return None
    v = float(m.group(1)) * 2
    rep = (f"{v:g}") + (m.group(2) or "")
    return text[:m.start()] + rep + text[m.end():]


def op_M2a(root, rng):
    """The first number after the device name line of a visible label is doubled (needs a value line)."""
    devs = _devices(root)
    for h, c in rng.sample(devs, len(devs)):
        lab = _label(h, c) or ""
        m = re.search(r"<br\s*/?>|\n", lab)
        if not m:
            continue
        new = _bump(lab[m.end():])
        if new:
            _set_label(h, c, lab[:m.end()] + new)
            return f"visible value of {lab[:m.start()]}"
    return None


def _stored(h, c):
    return [k for k in h.attrib if re.match(r"n2s_(v|p)_", k)] if h is not c else []


def op_M2b(root, rng):
    for h, c in _devices(root):
        ks = _stored(h, c)
        for k in ks:
            new = _bump(h.get(k))
            if new:
                h.set(k, new)
                return f"stored {k}"
    return None


def op_M2c(root, rng):
    a = op_M2a(root, rng)
    b = op_M2b(root, rng)
    return f"{a}; {b}" if a and b else None


def op_M3(root, rng):
    h, c = rng.choice(_devices(root))
    g = _geo(c)
    off = g.find("mxPoint[@as='offset']")
    if off is None:
        off = ET.SubElement(g, "mxPoint", {"as": "offset"})
    off.set("x", str(float(off.get("x", 0)) + 160))
    return f"text of {_label(h, c)} moved 160 px"


def _hide(key, val):
    def op(root, rng):
        h, c = rng.choice(_devices(root))
        st = _style(c.get("style", ""))
        st[key] = val
        c.set("style", _unstyle(st))
        return f"{key}={val} on {_label(h, c)}"
    return op


def op_M5(root, rng):
    for h, c in _devices(root):
        if h is not c and h.get("label"):
            ks = _stored(h, c)
            if ks:
                h.set(ks[0], (h.get(ks[0]) or "") + "0")
                return f"data {ks[0]} differs from visible text"
    return None


def op_M6(root, rng):
    edges = [e for e in _edges(root) if e.get("source") and e.get("target")]
    devs = [c for _, c in _devices(root)]
    if not edges or len(devs) < 2:
        return None
    e = rng.choice(edges)
    cur = e.get("target")
    for c in rng.sample(devs, len(devs)):
        if c.get("id") != cur and c.get("id") != e.get("source"):
            e.set("target", c.get("id"))
            return f"edge {e.get('id')} target {cur} -> {c.get('id')}"
    return None


def op_M7(root, rng):
    for h, c in _cells(root):
        lab = _label(h, c) or ""
        if ".param" in lab or ".model" in lab or _role(c) == "directives":
            new = _bump(lab)
            if new:
                _set_label(h, c, new)
                return "directives edited"
    return None


def op_M8(root, rng):
    for h, c in _devices(root):
        if h is not c and h.get("n2s_ref_ctrl"):
            h.set("n2s_ref_ctrl", h.get("n2s_ref_ctrl") + "x")
            return "ctrl reference retargeted"
    return None


def op_M9(root, rng):
    h, c = rng.choice(_devices(root))
    model = _model(root)
    new = copy.deepcopy(h)
    cell = new if new.tag == "mxCell" else new.find("mxCell")
    nid = f"{c.get('id')}_dup"
    (new if new.tag != "mxCell" else cell).set("id", nid)
    if new.tag != "mxCell":
        cell.attrib.pop("id", None)
    g = cell.find("mxGeometry")
    g.set("x", str(float(g.get("x", 0)) + 400))
    model.append(new)
    return f"duplicate of {_label(h, c)}"


def op_M10(root, rng):
    for h, c in _devices(root):
        ks = [k for k in h.attrib if k.startswith("n2s_v_")] if h is not c else []
        if ks:
            h.set(ks[0], (_bump(h.get(ks[0])) or h.get(ks[0]) + "1"))
            return f"cache {ks[0]} edited"
    return None


def op_P2(root, rng):
    from n2s.drawio import read_drawio
    from n2s.metrics import _proper_cross, _segments
    sch = read_drawio(_dump(root))
    segs = _segments(sch)
    for a in range(len(segs)):
        for b in range(a + 1, len(segs)):
            if segs[a][0] != segs[b][0] and (segs[a][1] or "a") != (segs[b][1] or "b"):
                p = _proper_cross(segs[a], segs[b])
                if p is not None:
                    ET.SubElement(_model(root), "mxCell", {"id": "phantom_dot", "value": "", "vertex": "1", "parent": "1",
                                  "style": "ellipse;html=1;fillColor=#000000;strokeColor=none;n2s=dot;resizable=0;"})
                    cell = _model(root)[-1]
                    ET.SubElement(cell, "mxGeometry", {"x": str(p[0] - 3), "y": str(p[1] - 3), "width": "6",
                                                       "height": "6", "as": "geometry"})
                    return f"dot at {p}"
    return None


def op_P3(root, rng):
    labs = _netlabels(root)
    if not labs:
        return None
    h, c = rng.choice(labs)
    lab = _label(h, c) or ""
    _set_label(h, c, lab + "x")
    return f"label {lab} -> {lab}x"


def op_P4(root, rng):
    edges = [e for e in _edges(root) if e.get("target")]
    if not edges:
        return None
    e = rng.choice(edges)
    tp = e.find("mxGeometry/mxPoint[@as='targetPoint']")
    e.attrib.pop("target")
    st = _style(e.get("style", ""))
    for k in ("entryX", "entryY", "entryDx", "entryDy", "entryPerimeter"):
        st.pop(k, None)
    e.set("style", _unstyle(st))
    if tp is not None:
        tp.set("x", str(float(tp.get("x", 0)) + 4))
    return f"edge {e.get('id')} end 4 px short"


def op_N1(root, rng):
    ps = _ports(root)
    if len(ps) < 2:
        return None
    (h1, c1), (h2, c2) = rng.sample(ps, 2)
    l1, l2 = _label(h1, c1), _label(h2, c2)
    _set_label(h1, c1, l2)
    _set_label(h2, c2, l1)
    return f"ports {l1} <-> {l2}"


def op_N2(root, rng):
    ps = _ports(root)
    if not ps:
        return None
    h, c = rng.choice(ps)
    _set_label(h, c, "zz_unknown_port")
    return "port renamed"


def op_N6(root, rng):
    return op_M1(root, rng)


def op_N7(root, rng):
    h, c = rng.choice(_devices(root))
    lab = _label(h, c)
    _set_label(h, c, "QZ" + lab)
    return f"device {lab} renamed"


def op_N8(root, rng):
    h, c = rng.choice(_devices(root))
    lab = _label(h, c)
    _set_label(h, c, "")
    return f"device {lab} name erased"


def op_N9(root, rng):
    devs = _devices(root)
    if len(devs) < 2:
        return None
    (h1, c1), (h2, c2) = rng.sample(devs, 2)
    _set_label(h2, c2, _label(h1, c1))
    return "device name duplicated"


# benign
def op_B2(root, rng):
    model = _model(root)
    for i, el in enumerate(list(model)):
        if el.tag == "mxCell" and _role(el) == "device":
            obj = ET.Element("UserObject", {"label": el.get("value", ""), "id": el.get("id"), "note": "edit data"})
            el.attrib.pop("value", None)
            el.attrib.pop("id", None)
            model.remove(el)
            obj.append(el)
            model.insert(i, obj)
            return "device wrapped in UserObject"
    return None


def op_B3(root, rng):
    n = 0
    for h, c in _devices(root) + _ports(root):
        lab = _label(h, c)
        if lab:
            _set_label(h, c, f'<div><span style="font-weight:normal">{lab}</span></div>')
            # This operator promises a benign HTML rewrite. In a plain-text
            # port cell the same markup would instead become its literal name.
            style = c.get("style", "")
            if not re.search(r"(?:^|;)html=1(?:;|$)", style):
                style = re.sub(r"(^|;)html=[^;]*", r"\1html=1", style)
                if not re.search(r"(?:^|;)html=1(?:;|$)", style):
                    style += ";html=1;"
                c.set("style", style)
            n += 1
    return f"{n} labels rewritten as HTML" if n else None


def op_B4(root, rng):
    h, c = rng.choice(_devices(root))
    g = _geo(c)
    off = g.find("mxPoint[@as='offset']")
    if off is None:
        off = ET.SubElement(g, "mxPoint", {"as": "offset"})
    off.set("x", str(float(off.get("x", 0)) + 1))
    return "text moved 1 px"


def op_B5(root, rng):
    for _, c in _devices(root):
        st = _style(c.get("style", ""))
        st["fontFamily"] = "Courier New"
        c.set("style", _unstyle(st))
    return "font family changed"


def op_B6(root, rng):
    dx, dy = 37, 23
    for _, c in _cells(root):
        g = _geo(c)
        if g is None:
            continue
        if c.get("vertex") == "1":
            g.set("x", str(float(g.get("x", 0)) + dx))
            g.set("y", str(float(g.get("y", 0)) + dy))
        for p in g.iter("mxPoint"):
            if p.get("as") == "offset":
                continue
            p.set("x", str(float(p.get("x", 0)) + dx))
            p.set("y", str(float(p.get("y", 0)) + dy))
    return f"translated ({dx}, {dy})"


def op_B7(root, rng):
    model = _model(root)
    kids = list(model)
    body = kids[2:]
    rng.shuffle(body)
    for k in kids[2:]:
        model.remove(k)
    for k in body:
        model.append(k)
    return "cell order shuffled"


def op_B9(root, rng):
    """A symbol moved 10 px right together with its wire endpoints (attached ends follow the constraint; the
    waypoint next to each attached end moves with it)."""
    devs = _devices(root)
    h, c = rng.choice(devs)
    dx = 10.0
    g = _geo(c)
    g.set("x", str(float(g.get("x", 0)) + dx))
    cid = h.get("id") if h is not c else c.get("id")
    for e in _edges(root):
        eg = e.find("mxGeometry")
        arr = eg.find("Array") if eg is not None else None
        pts = list(arr.findall("mxPoint")) if arr is not None else []
        for end, idx, tag in (("source", 0, "sourcePoint"), ("target", -1, "targetPoint")):
            if e.get(end) == cid:
                tp = eg.find(f"mxPoint[@as='{tag}']")
                if tp is not None:
                    tp.set("x", str(float(tp.get("x", 0)) + dx))
                if pts:
                    pts[idx].set("x", str(float(pts[idx].get("x", 0)) + dx))
    return f"symbol {_label(h, c)} moved {dx} px with its wire ends"


def op_P1(root, rng):
    from n2s.drawio import read_drawio
    sch = read_drawio(_dump(root))
    for did, (x, y, _) in sch.dots.items():
        n = sum(1 for w in sch.wires for p in (w.pts[0], w.pts[-1]) if abs(p[0] - x) < 1 and abs(p[1] - y) < 1)
        if n == 1:                               # a T: one wire ends on the dot, the other passes through it
            for el in list(_model(root)):
                cell = el if el.tag == "mxCell" else el.find("mxCell")
                if cell is not None and (el.get("id") == did):
                    _model(root).remove(el)
                    for e in _edges(root):
                        for k in ("source", "target"):
                            if e.get(k) == did:
                                e.attrib.pop(k)
                    return f"dot {did} removed at a T"
    return None


OPS = {"M1": op_M1, "M2a": op_M2a, "M2b": op_M2b, "M2c": op_M2c, "M3": op_M3, "M4a": _hide("noLabel", "1"),
       "M4b": _hide("fontColor", "none"), "M4c": _hide("textOpacity", "0"), "M4d": _hide("fontSize", "4"),
       "M4e": _hide("visible", "0"), "M5": op_M5, "M6": op_M6, "M7": op_M7, "M8": op_M8, "M9": op_M9, "M10": op_M10,
       "P2": op_P2, "P3": op_P3, "P4": op_P4, "N1": op_N1, "N2": op_N2, "N6": op_N6, "N7": op_N7, "N8": op_N8,
       "N9": op_N9, "B2": op_B2, "B3": op_B3, "B4": op_B4, "B5": op_B5, "B6": op_B6, "B7": op_B7, "B9": op_B9,
       "P1": op_P1}


def compress(text: str) -> str:
    """draw.io compressed save: the <diagram> content as base64(deflate(urlencode(xml)))."""
    root = _parse(text)
    diag = root.find("diagram")
    model = diag.find("mxGraphModel")
    xml = ET.tostring(model, encoding="unicode")
    raw = zlib.compress(quote(xml, safe="").encode())[2:-4]
    diag.remove(model)
    diag.text = base64.b64encode(raw).decode()
    return _dump(root)


def mutate(text: str, op: str, seed: int = 0):
    """(mutated text | None, note). B1 needs the draw.io app (scripts/oracles/drawio_runner.py)."""
    rng = random.Random(seed)
    if op == "B8":
        return compress(text), "compressed save"
    if op == "B1":
        import tempfile
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from oracles import drawio_runner as DR
        with tempfile.TemporaryDirectory() as td:
            src, dst = Path(td) / "a.drawio", Path(td) / "b.xml"
            src.write_text(text, encoding="utf-8")
            r = DR.resave(src, dst)
            return (dst.read_text(encoding="utf-8"), "draw.io re-save") if r["ok"] else (None, r["log"][-200:])
    root = _parse(text)
    if not _devices(root) and op not in ("B6", "B7", "B8"):
        return None, "no n2s device cells"
    note = OPS[op](root, rng)
    return (_dump(root), note) if note else (None, "not applicable")


def main(argv=None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("drawio", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ops", default=",".join(list(OPS) + ["B1", "B8"]))
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "manifest.jsonl", "a") as fh:
        for f in a.drawio:
            text = Path(f).read_text(encoding="utf-8")
            for op in a.ops.split(","):
                new, note = mutate(text, op, a.seed)
                rec = {"artifact": f, "op": op, "class": CLASS.get(op, "B" if op in ("B1", "B8") else "?"),
                       "applicable": new is not None, "note": note}
                if new is not None:
                    p = out / f"{Path(f).stem}__{op}.drawio"
                    p.write_text(new, encoding="utf-8")
                    rec["path"] = str(p)
                fh.write(json.dumps(rec) + "\n")
    print(f"mutants written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
