"""Debug one benchmark item with the rules pipeline: placement meta, unresolved nets, extraction diff."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_bench import load_set  # noqa: E402
from n2s.agent import PITCH_LADDER, realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

items = {it["id"]: it for it in load_set(sys.argv[1], 25, 0)}
it = items[sys.argv[2]]
c = it["circuit"]
sch, ev = realize_intent(c, recognize(c), {})
print("exact", ev["exact_strict"], "ladder", ev.get("ladder"), "meta", {k: v for k, v in sch.meta.items() if k != "placement"})
ext, st = extract(read_drawio(to_drawio(sch)))
orig = {d.name: d.pins for d in c.devices}
bad = 0
for d in ext.devices:
    o = orig[d.name]
    # unattached pins show up as singleton nets; print devices whose pin multiset of degrees differs
    deg = {}
    for x in ext.devices:
        for n in x.pins.values():
            deg[n] = deg.get(n, 0) + 1
    if any(deg[n] == 1 for n in d.pins.values()):
        print("singleton pin:", d.name, d.kind, "orig", o, "got", d.pins)
        bad += 1
print("stats", st, "bad", bad)


def parts(circ, nobulk=False):
    m = {}
    for d in circ.devices:
        for r, n in d.pins.items():
            if nobulk and r == "b":
                continue
            rr = "ds" if (d.kind in ("nmos", "pmos") and r in ("d", "s")) else r
            m.setdefault(n, set()).add((d.name, rr))
    return {frozenset(v): k for k, v in m.items()}


po, pe = parts(c), parts(ext)
print("orig-only:", [(po[g], sorted(g)) for g in set(po) - set(pe)][:5])
print("ext-only:", [(pe[g], sorted(g)) for g in set(pe) - set(po)][:5])
