import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.netlist import load_analoggenie_jsonl  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

idx = int(sys.argv[1])
for i, cap, c in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl"):
    if i == idx:
        break
print("rails:", [n for n in c.nets() if n.upper() in ("VDD", "VSS", "GND", "0")], "all nets:", c.nets())
sch, ev = realize_intent(c, recognize(c), {})
ext, stats = extract(read_drawio(to_drawio(sch)))
e = {d.name: d.pins for d in ext.devices}
for d in c.devices:
    if d.kind in ("nmos", "pmos"):
        sym = sch.insts[f"dev_{d.name}"].sym.name
        if e[d.name].get("b") != d.pins["b"]:
            print(d.name, d.kind, sym, "orig b=", d.pins["b"], "s=", d.pins["s"], " extracted b=", e[d.name].get("b"))
