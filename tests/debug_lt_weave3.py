import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.baselines.weave import asc_to_schematic
from n2s.extract import _on_segment
asc = Path("../runs/D_lt/artifacts/lt_Single_phase_rectifier_constant_voltage___weave.asc").read_text()
sch = asc_to_schematic(asc, "x")
pins = [((i.id, i.role, i.label or i.dev, r), i.pin_xy(r)) for i in sch.insts.values() for r in i.sym.pins]
for k, w in enumerate(sch.wires):
    touch = [p[0] for p in pins if any(_on_segment(p[1], a, b) for a, b in zip(w.pts, w.pts[1:]))]
    print(k, w.pts, "->", touch)
for p in pins:
    print("PIN", p)
from n2s.extract import extract
from n2s import datasets as D
from n2s.graph import equivalent
ext, st = extract(sch)
it = {i["id"]: i for i in D.circuits_ltspice()}["lt_Single_phase_rectifier_constant_voltage_"]
c = it["circuit"]
print("ORIG:"); [print("  ", d.name, d.kind, d.pins) for d in c.devices]
print("EXT:"); [print("  ", d.name, d.kind, d.pins) for d in ext.devices]
print("equiv nobulk:", equivalent(c, ext, "nobulk"))
