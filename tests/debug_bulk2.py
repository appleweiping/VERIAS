import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.netlist import load_analoggenie_jsonl  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

idx, dev = int(sys.argv[1]), sys.argv[2]
for i, cap, c in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl"):
    if i == idx:
        break
sch, ev = realize_intent(c, recognize(c), {})
inst = sch.insts[f"dev_{dev}"]
print("inst", inst.sym.name, inst.x, inst.y, "flipH", inst.flipH, "pins", {r: inst.pin_xy(r) for r in inst.sym.pins})
bp = inst.pin_xy("b")
for w in sch.wires:
    if any(abs(p[0] - bp[0]) < 11 and abs(p[1] - bp[1]) < 11 for p in w.pts):
        print("wire near bulk:", w.net, w.pts)
e1 = {d.name: d.pins for d in extract(sch)[0].devices}
e2 = {d.name: d.pins for d in extract(read_drawio(to_drawio(sch)))[0].devices}
print("IR extract:", e1[dev])
print("drawio extract:", e2[dev])
print("orig:", c.device(dev).pins)
print("meta:", {k: v for k, v in sch.meta.items() if k != "placement"})
