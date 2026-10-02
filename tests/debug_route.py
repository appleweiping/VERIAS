import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import realize as R  # noqa: E402
from n2s import route as RT  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.place import place  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_e2e import TWO_STAGE  # noqa: E402

c = parse_netlist(TWO_STAGE, "twostage")
st = recognize(c)
print("sym_pairs", st.sym_pairs, "self", st.self_sym, "dp", st.diff_pairs)
pl = place(c, st, time_limit=10)
print("rows", pl.row)
print("cols", pl.col)
print("flip", pl.flipH)

orig = RT.route_all
def spy(terms, blocked, bounds, **kw):
    res = orig(terms, blocked, bounds, **kw)
    for net, ts in terms.items():
        if net in res.failed:
            print("FAILED", net, [(t.cell, t.escape, t.owner) for t in ts], "left:", [(t.cell, t.escape) for t in res.failed[net]])
            for t in ts:
                ex, ey = RT.DIRS[t.escape]
                acc = (t.cell[0] + ex, t.cell[1] + ey)
                print("   access", acc, "blocked" if acc in blocked else "free")
    return res
R.route_all = spy
sch = R.realize(c, pl, st)
print(sch.meta)
