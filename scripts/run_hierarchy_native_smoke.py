"""Repeated, parameterized hierarchy through actual xschem, Netgen and ngspice."""
import argparse
import json
from pathlib import Path
import re

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import render_hierarchy, verify_hierarchy_drawio
from n2s.eda.hierarchy_xschem import write_hierarchy_bundle, verify_native_hierarchy
from n2s.simcheck import sim_agree
from oracles.netgen_lvs import lvs, setup_file, write_lvs_spice
from n2s.semantics import effective_params
import shutil

SOURCE = """* Repeated three-level cells, local names and parameter overrides
.model nch nmos level=1
.subckt leaf vin vout vss rval=1k
R1 vin internal {rval}
R2 internal vout 2k
R3 vin drain 5k
R4 vout vss 3k
C1 vout vss 1p
M1 drain internal vss vss nch W=1u L=0.18u m=2
.ends leaf
.subckt middle vin vout vss scale=1k
Xsame vin vout vss leaf rval={scale}
.ends middle
.subckt top vin out1 out2 vss
Xleft vin out1 vss middle scale=1k
Xright vin out2 vss middle scale=1.5k
.ends top
.end
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "source.sp").write_text(SOURCE)
    design = parse_design(SOURCE, "top", top="top", dialect="spice")
    bundle = render_hierarchy(design, time_limit=2, bulk_rule="bulk4")
    drawing = bundle.write(out / "drawing")
    draw_report = verify_hierarchy_drawio(design, drawing.read_text())
    (out / "drawing_certificate.json").write_text(json.dumps(draw_report, indent=2))
    top, manifest = write_hierarchy_bundle(bundle, out / "native")
    extracted, actual, native_certificate = verify_native_hierarchy(top, design)
    (out / "xschem_actual.sp").write_text(actual)
    (out / "lvs_source.sp").write_text(SOURCE)
    setup = setup_file("bound")
    shutil.copyfile(setup, out / "netgen_setup.tcl")
    raw_oracle = lvs(out / "lvs_source.sp", "top", out / "xschem_actual.sp", "top",
                     setup=setup, prefix=out / "raw_hierarchy_lvs")
    reference = design.flatten()
    for dev in reference.devices:
        dev.params_raw = effective_params(dev)
        dev.params = dict(dev.params_raw)
    (out / "lvs_resolved_reference.sp").write_text(write_lvs_spice(reference, "top", design.root.ordered_ports))
    oracle = lvs(out / "lvs_resolved_reference.sp", "top", out / "xschem_actual.sp", "top",
                 setup=setup, prefix=out / "resolved_reference_lvs")
    def bench(deck):
        body = re.sub(r"(?im)^\s*\.end\s*$", "", deck)
        return body + "\nVdrive vin 0 DC 1.8 AC 1\nXdut vin out1 out2 0 top\n.end\n"
    simulation = sim_agree(bench(SOURCE), bench(actual), models=".model nch nmos level=1")
    negatives = {}
    for change in ('resistor', 'remove_port'):
        directory = out / ('negative_' + change)
        shutil.copytree(out / 'native', directory)
        if change == 'resistor':
            leaf = next(row['key'] for row in manifest['cells'] if row['path'] == ['Xleft', 'Xsame'])
            path = directory / (leaf + '.sch')
            text = path.read_text()
            lines = text.splitlines()
            selected = next(i for i, line in enumerate(lines) if 'name=R1 ' in line)
            lines[selected] = re.sub(r'value=\S+', 'value=1.1k', lines[selected])
            path.write_text('\n'.join(lines) + '\n')
        else:
            path = directory / 'top.sch'
            lines = path.read_text().splitlines()
            selected = next(i for i, line in enumerate(lines) if 'devices/iopin.sym' in line and 'lab=out2 ' in line)
            del lines[selected]
            path.write_text('\n'.join(lines) + '\n')
        _, bad_text, bad = verify_native_hierarchy(directory / 'top.sch', design)
        (out / (change + '_actual.sp')).write_text(bad_text)
        negatives[change] = bad
        if change == 'resistor':
            negatives[change]['ngspice'] = sim_agree(bench(SOURCE), bench(bad_text), models='.model nch nmos level=1')
    report = {"drawio_verified": draw_report["verified"],
              "composed_output_verified": draw_report["composed_output_verified"],
              "native_cells": len(manifest["cells"]), "flat_devices": len(extracted.devices),
              "xschem_verified": native_certificate['verified'], "xschem_certificate": native_certificate,
              "netgen": oracle, "netgen_raw_hierarchy": raw_oracle, "ngspice": simulation,
              "negative_edits": negatives,
              "scope": "actual hierarchy schematics, explicit level-1 MOS; no PDK/Virtuoso claim"}
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps(report, indent=2, default=str))
    return 0 if (native_certificate['verified'] and oracle["verdict"] == "MATCH" and simulation["agree"]
                 and not any(n['verified'] for n in negatives.values())
                 and not negatives['resistor']['ngspice']['agree']) else 1


if __name__ == "__main__":
    raise SystemExit(main())
