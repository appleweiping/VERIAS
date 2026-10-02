"""Smoke test: generate schematics for a few netlists, write draw.io, verify by re-extraction."""
import json
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.drawio import to_drawio  # noqa: E402
from n2s.netlist import load_analoggenie_jsonl, parse_netlist  # noqa: E402
from n2s.pipeline import evaluate, generate  # noqa: E402

OTA5T = """* 5T OTA
M1 out1 vinp tail 0 nmos
M2 vout vinn tail 0 nmos
M3 out1 out1 vdd vdd pmos
M4 vout out1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.end"""

TWO_STAGE = """* two-stage miller op-amp
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
Cc n2 vout 1p
CL vout 0 2p
.end"""

if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("runs/smoke")
    idx = [int(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, 1, 5, 17, 42, 100, 333, 777]
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = [("ota5t", parse_netlist(OTA5T, "ota5t")), ("twostage", parse_netlist(TWO_STAGE, "twostage"))]
    ag = Path("/media/lenovo/data2/netlist2schematic/data/raw/analoggenie.jsonl")
    if ag.exists():
        want = set(idx)
        for i, cap, c in load_analoggenie_jsonl(str(ag)):
            if i in want:
                cases.append((c.name, c))
    rows = []
    for name, c in cases:
        t = time.time()
        try:
            sch, st, pl = generate(c, time_limit=10)
            (out_dir / f"{name}.drawio").write_text(to_drawio(sch), encoding="utf-8")
            ev = evaluate(c, sch, st)
            ev.update(name=name, t=round(time.time() - t, 2), place=sch.meta.get("placement"),
                      route_failed=sch.meta.get("route_failed_nets"), labels=sch.meta.get("label_nets"))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            ev = {"name": name, "error": repr(e)}
        rows.append(ev)
        keys = ["name", "n_dev", "exact_strict", "exact_nobulk", "ged_sim", "crossings", "bends", "symbol_overlaps",
                "wire_through_symbol", "collinear_overlaps", "dangling_ends", "convention_score", "conv_symmetry", "t", "error"]
        print({k: (round(ev[k], 3) if isinstance(ev.get(k), float) else ev.get(k)) for k in keys if k in ev})
    (out_dir / "smoke.json").write_text(json.dumps(rows, indent=1, default=str))
