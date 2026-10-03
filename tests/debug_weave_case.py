"""Compare Weave's own verdict with our extraction for one AnalogGenie id; print mismatching devices."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.baselines import weave as W
from n2s.extract import extract
from n2s.graph import equivalent, iso_net_mapping
from n2s.netlist import load_analoggenie_jsonl
k = int(sys.argv[1][2:])
c = next(cc for i, _, cc in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl") if i == k)
sch, info = W.run(c, timeout=600)
print("weave:", info["stdout"].strip()[-100:])
ext, st = extract(sch)
print("stats", st, "nobulk", equivalent(c, ext, "nobulk"))
# compare net partitions ignoring names: for each orig net, set of (dev,role) ; same for ext
def parts(circ, nobulk=True):
    m = {}
    for d in circ.devices:
        for r, n in d.pins.items():
            if nobulk and r == "b": continue
            rr = "ds" if (d.kind in ("nmos","pmos") and r in ("d","s")) else r
            m.setdefault(n, set()).add((d.name, r))
    return {frozenset(v) for v in m.values()}
po, pe = parts(c), parts(ext)
print("orig-only groups:", [sorted(g) for g in po - pe][:6])
print("ext-only groups:", [sorted(g) for g in pe - po][:6])
from n2s.drawio import read_drawio, to_drawio
sch2 = read_drawio(to_drawio(sch))
ext2, st2 = extract(sch2)
print("roundtrip stats", st2, "nobulk", equivalent(c, ext2, "nobulk"))
pe2 = parts(ext2)
print("rt orig-only:", [sorted(g) for g in po - pe2][:4])
print("rt ext-only:", [sorted(g) for g in pe2 - po][:4])
# instance-level pin comparison
for iid, inst in sch.insts.items():
    i2 = sch2.insts.get(iid)
    if i2 is None:
        print("missing inst after roundtrip:", iid, inst.role, inst.sym.name); continue
    for r in inst.sym.pins:
        a = inst.pin_xy(r); b = i2.pin_xy(r) if r in i2.sym.pins else None
        if b is None or abs(a[0]-b[0]) > 0.6 or abs(a[1]-b[1]) > 0.6:
            print("pin moved:", iid, inst.sym.name, r, a, b, "flip", inst.flipH, i2.flipH)
