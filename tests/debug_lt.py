import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import datasets as D  # noqa: E402
from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

items = {it["id"]: it for it in D.circuits_ltspice()}
it = items[sys.argv[1]]
c = it["circuit"]
for d in c.devices:
    print("ORG", d.name, d.kind, d.pins)
sch, ev = realize_intent(c, recognize(c), {})
print("exact", ev["exact_strict"], "meta", {k: v for k, v in sch.meta.items() if k != "placement"})
ext, st = extract(read_drawio(to_drawio(sch)))
print("stats", st)
for d in ext.devices:
    print("EXT", d.name, d.kind, d.pins)
