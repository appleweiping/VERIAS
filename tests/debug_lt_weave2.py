import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import datasets as D
from n2s.baselines.weave import asc_to_schematic
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
cid = sys.argv[1]
it = {i["id"]: i for i in D.circuits_ltspice()}[cid]
c = it["circuit"]
asc = Path(f"../runs/D_lt/artifacts/{cid}__weave.asc").read_text()
sch = asc_to_schematic(asc, cid)
for i in sch.insts.values():
    if i.role == "device":
        print(i.dev, i.sym.name, i.flipH, {r: i.pin_xy(r) for r in i.sym.pins})
print("IR:", equivalent(c, extract(sch)[0], "nobulk"))
print("fresh drawio:", equivalent(c, extract(read_drawio(to_drawio(sch)))[0], "nobulk"))
saved = read_drawio(Path(f"../runs/D_lt/artifacts/{cid}__weave__weave.drawio").read_text())
print("saved drawio:", equivalent(c, extract(saved)[0], "nobulk"))
for i in saved.insts.values():
    if i.role == "device":
        print("  saved", i.label, i.sym.name, i.flipH, {r: i.pin_xy(r) for r in i.sym.pins})
