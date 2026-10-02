"""Replay a saved intent on an AnalogGenie circuit and report exactness + extraction diff."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.netlist import load_analoggenie_jsonl  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

idx = int(sys.argv[1])
intent = json.loads(Path(sys.argv[2]).read_text())["intent"]
for i, cap, c in load_analoggenie_jsonl("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl"):
    if i == idx:
        break
st = recognize(c)
sch, ev = realize_intent(c, st, intent)
print("exact", ev["exact_strict"], "labels", ev["n_labels"], "crossings", ev["crossings"], "meta", {k: v for k, v in sch.meta.items() if k != "placement"})
if not ev["exact_strict"]:
    ext, stats = extract(read_drawio(to_drawio(sch)))
    orig = {d.name: d.pins for d in c.devices}
    for d in ext.devices:
        o = orig.get(d.name)
        print(d.name, "orig", o, "\n      got ", d.pins)
