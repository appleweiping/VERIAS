import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import datasets as D
from n2s.drawio import read_drawio
from n2s.extract import extract
from n2s.graph import equivalent
rows = [json.loads(l) for l in open("../runs/D_lt/results_rescored.jsonl")]
bad = [r["id"] for r in rows if r["method"] == "weave" and "error" not in r and not r.get("exact_nobulk")]
print(len(bad), bad[:5])
items = {it["id"]: it for it in D.circuits_ltspice()}
cid = bad[0]
c = items[cid]["circuit"]
sch = read_drawio(Path(f"../runs/D_lt/artifacts/{cid}__weave__weave.drawio").read_text())
ext, st = extract(sch)
def parts(circ):
    m = {}
    for d in circ.devices:
        for r, n in d.pins.items():
            if r == "b": continue
            m.setdefault(n, set()).add((d.name, r))
    return {frozenset(v): k for k, v in m.items()}
po, pe = parts(c), parts(ext)
print("stats", st)
print("orig-only", [(po[g], sorted(g)) for g in set(po) - set(pe)][:4])
print("ext-only", [(pe[g], sorted(g)) for g in set(pe) - set(po)][:4])
print("labels:", sorted({i.label for i in sch.insts.values() if i.role in ("netlabel", "gnd", "vdd")}))
