import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_bench import load_set  # noqa: E402
from n2s import realize as R  # noqa: E402
from n2s.place import place  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

items = {it["id"]: it for it in load_set("align", 25, 0)}
c = items["al_switched_capacitor_filter"]["circuit"]
st = recognize(c)
pl = place(c, st, time_limit=10)
orig = R._place_rail


def spy(sch, t, sym, net, nid, blocked, rails, avoid):
    res = orig(sch, t, sym, net, nid, blocked, rails, avoid)
    if res is None:
        ex, ey = R.DIRS[t.escape]
        cells = [(t.cell[0] + ex * k, t.cell[1] + ey * k) for k in (1, 2, 3)]
        who = []
        for cc in cells:
            owners = [i.id for i in sch.insts.values() if i.bbox()[0] // 10 <= cc[0] <= i.bbox()[2] // 10 and i.bbox()[1] // 10 <= cc[1] <= i.bbox()[3] // 10]
            lbl = [i.id for i in sch.insts.values() if R._label_box(i) and R._label_box(i)[0] // 10 <= cc[0] <= R._label_box(i)[2] // 10 and R._label_box(i)[1] // 10 <= cc[1] <= R._label_box(i)[3] // 10]
            who.append((cc, cc in blocked, cc in avoid, owners, lbl))
        print("RAIL FAIL", t.owner, t.escape, who)
    return res


R._place_rail = spy
sch = R.realize(c, pl, st, label_nets=getattr(pl, "auto_labels", set()))
print(sch.meta.get("unresolved"))
from n2s.render import to_png
Path("/media/lenovo/data2/netlist2schematic/runs/tmp/scf.png").write_bytes(to_png(sch, scale=1.0))
for d in c.devices:
    if d.name.startswith("xi0_m"):
        i = sch.insts[f"dev_{d.name}"]
        print(d.name, i.sym.name, "flip", i.flipH, "b at", i.pin_xy("b") if "b" in i.sym.pins else None)
