"""Print original vs extracted netlist for one smoke case (draw.io round trip)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.drawio import read_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402

p = Path(sys.argv[1])
sch = read_drawio(p.read_text(encoding="utf-8"))
ext, stats = extract(sch)
print("stats", stats)
for d in sorted(ext.devices, key=lambda d: d.name):
    print(d.name, d.kind, d.pins)
print("ports/labels:", sorted({i.label for i in sch.insts.values() if i.role in ("port", "netlabel")}))
print("n wires", len(sch.wires), "dots", len(sch.dots))
