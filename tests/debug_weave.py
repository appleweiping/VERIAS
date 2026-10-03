import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.baselines import weave as W  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

if sys.argv[1].startswith("ag:"):
    from n2s.netlist import load_analoggenie_jsonl
    k = int(sys.argv[1][3:])
    c = next(cc for i, _, cc in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl") if i == k)
    print(W.to_ltspice_netlist(c))
else:
    c = parse_netlist(open(sys.argv[1]).read(), "t")
sch, info = W.run(c)
print("weave says:", info["stdout"].strip()[-120:])
ext, stats = extract(sch)
print("stats", stats)
for d in sorted(ext.devices, key=lambda d: d.name):
    print("EXT", d.name, d.kind, d.pins)
for d in c.devices:
    print("ORG", d.name, d.kind, d.pins)
print("nobulk equal:", equivalent(c, ext, "nobulk"))
for i in list(sch.insts.values())[:6]:
    print(i.id, i.sym.name, i.role, i.label, (i.x, i.y), {r: i.pin_xy(r) for r in i.sym.pins})
print("wires", [w.pts for w in sch.wires[:8]])
