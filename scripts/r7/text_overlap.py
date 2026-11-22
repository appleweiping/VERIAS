"""Wires through text in saved xschem drawings (readability step s5, spec C8): the xschem-side check that the engine
keeps its wires off the texts xschem actually draws.

    count    .sch files (or a run7 root: ROOT/<split>/<arm>/<pair>/final/design.sch): for every instance text that
             xschem draws (device name / value / model, net-label, port and marker names; @attributes substituted,
             extents from n2s.textmetrics, turned with the instance) the wire segments that pass through it (the box
             shrunk by EPS on every side, so a wire that only touches its edge does not count). Per arm: texts hit and
             (text, segment) hits, split into device texts and label texts, and the pairs with a device text hit.
             --gate: ROOT (and BASE) are engine_gate run dirs; their drawings are written with the Session's xschem
             writer (house symbols) and counted the same way, without running xschem.
    validate .sch files: the modelled instance boxes (symbol ink and pin boxes, plus the texts) against xschem's own
             `instance_bbox` under a virtual X server (cairo text, the font the renders use); prints the largest
             difference per side. Needs xvfb-run.

Usage:
  python scripts/r7/text_overlap.py count --root runs/xs_s4 --arms rules,oracle_pin [--pairs dev_probe30] [--json F]
  python scripts/r7/text_overlap.py count --base-root runs/xs_s4 --root runs/xs_s5 --arms rules,oracle_pin
  python scripts/r7/text_overlap.py count --gate --base-root runs/gate/s4_probe --root runs/gate/s5_probe
  python scripts/r7/text_overlap.py validate runs/xs_s4/dev/rules/ag-1077/final/design.sch ...
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

EPS = 1.0               # a wire must enter the text box by more than this to count as through it
LABEL_TYPES = ("label", "ipin", "opin", "iopin")


def _hit(seg, box, eps=EPS) -> bool:
    (ax, ay), (bx, by) = seg
    x0, y0, x1, y1 = box[0] + eps, box[1] + eps, box[2] - eps, box[3] - eps
    if x0 >= x1 or y0 >= y1:
        return False
    if abs(ay - by) < 1e-9:                         # horizontal
        return y0 < ay < y1 and max(min(ax, bx), x0) < min(max(ax, bx), x1)
    if abs(ax - bx) < 1e-9:                         # vertical
        return x0 < ax < x1 and max(min(ay, by), y0) < min(max(ay, by), y1)
    # oblique (not drawn by the engine): sample
    for k in range(65):
        t = k / 64.0
        x, y = ax + t * (bx - ax), ay + t * (by - ay)
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def sch_texts(doc) -> list:
    """[(instance name, category, template, text, box)]: category 'device' or 'label' (net labels, ports, markers)."""
    from n2s.io.xschem import sinst_text_boxes
    out = []
    for inst in doc.insts:
        if inst.sd is None:
            continue
        cat = "label" if inst.sd.type in LABEL_TYPES else "device"
        name = str(inst.props.get("name", "") or "")
        for tmpl, s, box in sinst_text_boxes(inst):
            out.append((name, cat, tmpl, s, box))
    return out


def count_file(path) -> dict:
    from n2s.io.xschem import read_sch
    doc = read_sch(path)
    segs = [((w.x1, w.y1), (w.x2, w.y2)) for w in doc.wires]
    texts = sch_texts(doc)
    res = {"device_texts": 0, "label_texts": 0, "device_hit": 0, "label_hit": 0, "device_hits": 0, "label_hits": 0,
           "hits": []}
    for name, cat, tmpl, s, box in texts:
        res[f"{cat}_texts"] += 1
        n = sum(1 for sg in segs if _hit(sg, box))
        if n:
            res[f"{cat}_hit"] += 1
            res[f"{cat}_hits"] += n
            res["hits"].append({"inst": name, "cat": cat, "text": s, "field": tmpl, "segments": n,
                                "box": [round(v, 1) for v in box]})
    return res


def _boxes_overlap(a, b, eps=EPS) -> bool:
    """Two boxes overlap by more than eps on both axes (touching edges do not count)."""
    return min(a[2], b[2]) - max(a[0], b[0]) > eps and min(a[3], b[3]) - max(a[1], b[1]) > eps


def symbol_boxes(doc) -> dict:
    """{instance name: symbol ink box} of the device instances (lines, polygons, arcs and pin boxes; no text)."""
    out = {}
    for inst in doc.insts:
        if inst.sd is None or inst.sd.type in LABEL_TYPES:
            continue
        sd = inst.sd
        pts = []
        for x1, y1, x2, y2 in sd.lines:
            pts += [(x1, y1), (x2, y2)]
        for poly, _f in sd.polys:
            pts += list(poly)
        for cx, cy, r, *_ in sd.arcs:
            pts += [(cx - r, cy - r), (cx + r, cy + r)]
        for x, y in sd.pins.values():
            pts += [(x - 2.5, y - 2.5), (x + 2.5, y + 2.5)]
        if pts:
            sheet = [inst.t(p) for p in pts]
            out[str(inst.props.get("name", "") or "")] = (min(p[0] for p in sheet), min(p[1] for p in sheet),
                                                          max(p[0] for p in sheet), max(p[1] for p in sheet))
    return out


def text_measures(path) -> dict:
    """The xschem-text readings of a saved drawing (review fix of the readability branch): count_file's wires through
    text, plus
      text_text      pairs of texts of two different instances whose boxes overlap (e.g. a port name over a device
                     name), with examples;
      label_on_sym   net-label / port / marker texts over another instance's device symbol (its ink, not its text);
      area_text      the drawing's box over every instance with its texts (model_boxes) and every wire, per device in
                     units of s^2 (s = median device symbol size, max of width and height);
      area_ink       the same box over device symbols, wires and label anchor points only (as engine_gate's area)."""
    from n2s.io.xschem import read_sch
    doc = read_sch(path)
    res = count_file(path)
    texts = sch_texts(doc)
    tt, ex = 0, []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            a, b = texts[i], texts[j]
            if a[0] != b[0] and _boxes_overlap(a[4], b[4]):
                tt += 1
                if len(ex) < 12:
                    ex.append(f"{a[0]}:{a[3]} / {b[0]}:{b[3]}")
    syms = symbol_boxes(doc)
    los = sum(1 for name, cat, _t, _s, box in texts if cat == "label"
              for n2, sb in syms.items() if n2 != name and _boxes_overlap(box, sb))
    allb = list(model_boxes(doc).values())
    wpts = [(w.x1, w.y1) for w in doc.wires] + [(w.x2, w.y2) for w in doc.wires]
    anchors = [inst.t(next(iter(inst.sd.pins.values()))) for inst in doc.insts
               if inst.sd is not None and inst.sd.type in LABEL_TYPES and inst.sd.pins]

    def box(bs, pts):
        xs = [b[0] for b in bs] + [b[2] for b in bs] + [p[0] for p in pts]
        ys = [b[1] for b in bs] + [b[3] for b in bs] + [p[1] for p in pts]
        return (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs else 0.0
    sizes = sorted(max(b[2] - b[0], b[3] - b[1]) for b in syms.values())
    s = sizes[len(sizes) // 2] if sizes else 60.0
    n = max(1, len(syms))
    res.update({"text_text": tt, "text_text_examples": ex, "label_on_sym": los,
                "area_text": box(allb, wpts) / (s * s) / n, "area_ink": box(list(syms.values()), wpts + anchors)
                / (s * s) / n})
    return res


def _pairs(spec: str):
    if not spec:
        return None
    sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
    if spec in sub:
        v = sub[spec]
        return set(v["pairs"] if isinstance(v, dict) else v)
    return set(spec.split(","))


def count_root(root, arms, split="dev", pairs=None) -> dict:
    out = {}
    for arm in arms:
        rows = {}
        for d in sorted((Path(root) / split / arm).glob("*/final/design.sch")):
            pid = d.parent.parent.name
            if pairs is not None and pid not in pairs:
                continue
            rows[pid] = count_file(d)
        out[arm] = rows
    return out


def count_gate(d, arms, pairs=None, measures: bool = False) -> dict:
    """count_file (measures: text_measures) over an engine_gate run (DIR/dr/<arm>_<pair>.json): every drawing written
    with the xschem writer the Session uses (io.xschem.write_xschem, house symbols), without running xschem."""
    from n2s.bench7 import load_design
    from n2s.drawing import Drawing
    from n2s.io.xschem import write_xschem
    out = {}
    td = Path(tempfile.mkdtemp(prefix="n2s_to_"))
    try:
        for arm in arms:
            rows = {}
            for f in sorted((Path(d) / "dr").glob(f"{arm}_*.json")):
                pid = f.stem[len(arm) + 1:]
                if pid.startswith("pin_") and arm == "oracle":      # oracle_pin's drawings share the prefix
                    continue
                if pairs is not None and pid not in pairs:
                    continue
                deck = (ROOT / "data/external/r7_bench" / pid / "input.sp").read_text()
                c = load_design(deck, pid, flatten=False)
                sch = write_xschem(Drawing.from_json(f.read_text()), td / pid / "design.sch", c)
                rows[pid] = text_measures(sch) if measures else count_file(sch)
            out[arm] = rows
    finally:
        shutil.rmtree(td, ignore_errors=True)
    return out


def summary(rows: dict) -> dict:
    keys = ("device_texts", "device_hit", "device_hits", "label_texts", "label_hit", "label_hits")
    s = {k: sum(r[k] for r in rows.values()) for k in keys}
    s["files"] = len(rows)
    s["files_device_hit"] = sum(1 for r in rows.values() if r["device_hit"])
    s["files_label_hit"] = sum(1 for r in rows.values() if r["label_hit"])
    return s


def cmd_count(a) -> int:
    arms = [x for x in a.arms.split(",") if x]
    pairs = _pairs(a.pairs)
    if a.gate:
        new = count_gate(a.root, arms, pairs)
        base = count_gate(a.base_root, arms, pairs) if a.base_root else None
    else:
        new = count_root(a.root, arms, a.split, pairs)
        base = count_root(a.base_root, arms, a.split, pairs) if a.base_root else None
    lines = ["| arm | files | device texts hit (pairs) | device hits | label texts hit (pairs) | label hits |",
             "|---|---|---|---|---|---|"]
    for arm in arms:
        sn = summary(new[arm])
        if base is not None:
            common = sorted(set(base[arm]) & set(new[arm]))
            sb = summary({p: base[arm][p] for p in common})
            sn = summary({p: new[arm][p] for p in common})
            lines.append(f"| {arm} | {sn['files']} | {sb['device_hit']} ({sb['files_device_hit']}) -> "
                         f"{sn['device_hit']} ({sn['files_device_hit']}) | "
                         f"{sb['device_hits']} -> {sn['device_hits']} | "
                         f"{sb['label_hit']} ({sb['files_label_hit']}) -> "
                         f"{sn['label_hit']} ({sn['files_label_hit']}) | "
                         f"{sb['label_hits']} -> {sn['label_hits']} |")
        else:
            lines.append(f"| {arm} | {sn['files']} | {sn['device_hit']} ({sn['files_device_hit']}) | "
                         f"{sn['device_hits']} | {sn['label_hit']} ({sn['files_label_hit']}) | {sn['label_hits']} |")
    print("\n".join(lines))
    if a.verbose:
        for arm in arms:
            for pid, r in sorted(new[arm].items()):
                for h in r["hits"]:
                    if h["cat"] == "device" or a.verbose > 1:
                        print(f"  {arm} {pid} {h['cat']} {h['inst']} {h['field']}={h['text']!r} x{h['segments']}")
    if a.json:
        Path(a.json).write_text(json.dumps({"new": new, "base": base, "arms": arms}, indent=1))
    return 0


# ============================================================================ validation against xschem itself
def model_boxes(doc) -> dict:
    """{instance name: modelled bbox}: symbol ink (lines, polygons, arcs), pin boxes (2.5 half size; markers 1.25)
    and every drawn text, as xschem's instance bbox covers them."""
    from n2s.io.xschem import sinst_text_boxes
    out = {}
    for inst in doc.insts:
        if inst.sd is None:
            continue
        name = str(inst.props.get("name", "") or "")
        sd = inst.sd
        hp = 1.25 if sd.type in LABEL_TYPES else 2.5
        pts = []
        for x1, y1, x2, y2 in sd.lines:
            pts += [(x1, y1), (x2, y2)]
        for poly, _f in sd.polys:
            pts += list(poly)
        for cx, cy, r, *_ in sd.arcs:
            pts += [(cx - r, cy - r), (cx + r, cy + r)]
        for x, y in sd.pins.values():
            pts += [(x - hp, y - hp), (x + hp, y + hp)]
        sheet = [inst.t(p) for p in pts]
        xs = [p[0] for p in sheet]
        ys = [p[1] for p in sheet]
        for _t, _s, b in sinst_text_boxes(inst):
            xs += [b[0], b[2]]
            ys += [b[1], b[3]]
        if xs:
            out[name] = (min(xs), min(ys), max(xs), max(ys))
    return out


def xschem_boxes(path) -> dict:
    from n2s.io.xschem import _brace, read_sch, run_xschem
    path = Path(path).resolve()
    doc = read_sch(path)
    names = [str(i.props.get("name", "") or "") for i in doc.insts if i.sd is not None]
    td = Path(tempfile.mkdtemp(prefix="n2s_tb_"))
    try:
        out_f = td / "bbox.txt"
        tcl = [f"xschem load {_brace(path)}", f"set fh [open {_brace(out_f)} w]"]
        for n in names:
            tcl.append(f'puts $fh "{n} [xschem instance_bbox {{{n}}}]"')
        tcl += ["close $fh", "xschem exit closewindow force"]
        (td / "b.tcl").write_text("\n".join(tcl) + "\n")
        rc, log, td2 = run_xschem(["--script", str(td / "b.tcl")], path.parent, (), 120, xvfb=True)
        shutil.rmtree(td2, ignore_errors=True)
        got = {}
        for ln in out_f.read_text().splitlines() if out_f.exists() else []:
            m = re.match(r"(\S+) Instance: (\S+) (\S+) (\S+) (\S+)", ln)
            if m:
                got[m.group(1)] = tuple(float(v) for v in m.groups()[1:])
        return got
    finally:
        shutil.rmtree(td, ignore_errors=True)


def cmd_validate(a) -> int:
    from n2s.io.xschem import read_sch
    worst = [0.0, 0.0, 0.0, 0.0]
    n = 0
    big = []
    for f in a.files:
        doc = read_sch(f)
        mod = model_boxes(doc)
        xs = xschem_boxes(f)
        for name, b in xs.items():
            if name not in mod:
                continue
            n += 1
            d = [mod[name][k] - b[k] for k in range(4)]
            for k in range(4):
                worst[k] = max(worst[k], abs(d[k]))
            if max(abs(v) for v in d) > a.tol:
                big.append((Path(f).parent.parent.name, name, [round(v, 2) for v in d]))
    print(f"{n} instances; largest |model - xschem| per side (x0 y0 x1 y1): {[round(v, 2) for v in worst]}")
    for row in big[:40]:
        print("  over tol:", *row)
    print(f"{len(big)} instances differ by more than {a.tol}")
    return 0 if not big else 3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("count")
    c.add_argument("--root", required=True)
    c.add_argument("--base-root", default="")
    c.add_argument("--arms", default="rules,prior,oracle,oracle_pin")
    c.add_argument("--split", default="dev")
    c.add_argument("--pairs", default="")
    c.add_argument("--json", default="")
    c.add_argument("--gate", action="store_true",
                   help="ROOT / BASE are engine_gate run dirs (drawings written with the xschem writer here)")
    c.add_argument("-v", "--verbose", action="count", default=0)
    v = sub.add_parser("validate")
    v.add_argument("files", nargs="+")
    v.add_argument("--tol", type=float, default=1.5)
    a = ap.parse_args(argv)
    return {"count": cmd_count, "validate": cmd_validate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
