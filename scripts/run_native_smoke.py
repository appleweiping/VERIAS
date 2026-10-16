"""Actual draw.io -> xschem -> native netlist, Netgen and ngspice acceptance.

This uses a supplied level-1 MOS model, not a PDK and not a Virtuoso simulation.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from n2s.netlist import parse_top
from n2s.config import profile
from n2s.pipeline import generate, evaluate
from n2s.drawio import to_drawio
from n2s.eda.spice_out import write_spice, read_spice
from n2s.eda.xschem import write_bundle, renetlist, sch_stats
from n2s.graph import verify
from n2s.reverify import reverify
from n2s.simcheck import sim_agree
from oracles.netgen_lvs import lvs, write_lvs_spice, setup_file

DECK = """* complete divider and sized transistor
.subckt native_smoke vin vout
V1 vin 0 DC 1.8 AC 1
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.ends native_smoke
.model nch nmos level=1
.end
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    c = parse_top(DECK, "native_smoke", profile="r3", title=False)
    sch, _, _ = generate(c, cfg=profile("r3"), time_limit=1, seed=0)
    ev = evaluate(c, sch, cfg=profile("r3"))
    (out / "source.sp").write_text(DECK)
    (out / "native_smoke.drawio").write_text(to_drawio(sch))
    sp = write_spice(c)
    (out / "export.sp").write_text(sp)
    sp_verdict = verify(c, read_spice(sp, profile="r3", title=True))
    native = write_bundle(sch, c, out / "bundle")
    extracted = renetlist(native.read_text())
    (out / "xschem_actual.sp").write_text(extracted.meta["xschem_netlist"])
    native_verdict = verify(c, extracted)
    edit_verdict = reverify(native, source=c)
    ports = [p.name for p in c.interface.ports]
    (out / "lvs_source.sp").write_text(write_lvs_spice(c, "native_smoke", ports))
    (out / "lvs_extracted.sp").write_text(write_lvs_spice(extracted, "native_smoke", ports))
    oracle = lvs(out / "lvs_source.sp", "native_smoke", out / "lvs_extracted.sp", "native_smoke",
                 setup=setup_file("bound"), prefix=out / "lvs_report")
    simulation = sim_agree(sp, extracted.meta["xschem_netlist"], rename=extracted.meta.get("net_rename"))
    changed = sp.replace("2k", "2.1k")
    mutation = sim_agree(sp, changed)
    report = dict(drawio_verified=ev["verified"], drawio_visible=ev["visible_full"],
                  drawio_issues=ev["issues"], spice_verified=sp_verdict.verified,
                  spice_exact_attr=sp_verdict.exact_attr, xschem_verified=native_verdict.verified,
                  xschem_exact_attr=native_verdict.exact_attr, reverify_sch=edit_verdict.verified,
                  reverify_issues=[i.code for i in edit_verdict.issues], netgen_verdict=oracle["verdict"],
                  symbol_stats=sch_stats(sch, c), source_ports=ports,
                  native_ports=[p.name for p in extracted.interface.ports],
                  ngspice=simulation, ngspice_changed_resistor=mutation,
                  scope="explicit level-1 model; no real PDK or Virtuoso validation")
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report, indent=2, default=str))
    ok = (ev["verified"] and sp_verdict.verified and native_verdict.verified and edit_verdict.verified
          and oracle["verdict"] == "MATCH" and simulation["agree"] and not mutation["agree"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
