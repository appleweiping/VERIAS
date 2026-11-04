"""Actual saved-file SKY130 witness and mutation controls (separate from ALIGN).

Run after sourcing scripts/cloud/{env,eda-env,pdk-env}.sh. The output directory
must be new: failed attempts are evidence and must never be overwritten.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import sys
import platform

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src", ROOT / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from scripts import verify_align_ngspice as H

SOURCE = """* open_pdk_synthetic: explicit SKY130 CMOS inverter, not an ALIGN port
.subckt sky130_inverter vin vout vdd vss
XN vout vin vss vss sky130_fd_pr__nfet_01v8 w=1 l=0.15
XP vout vin vdd vdd sky130_fd_pr__pfet_01v8 w=2 l=0.15
.ends sky130_inverter
.end
"""
TOP = "sky130_inverter"
DEFAULT_MODEL = ROOT / "results/open_pdk_review_20261104/models/sky130/sky130_1v8_tt.spice"


def bench(model: Path) -> H.Testbench:
    return H.Testbench(
        label="Synthetic SKY130 1.8V TT CMOS inverter; 27C; explicit micron wrapper geometry",
        body="Vdd vdd 0 1.8\nVin vin 0 DC 0.9 AC 1 PULSE(0 1.8 10n 1n 1n 30n 60n)\n"
             "Cload vout 0 10f\nXdut vin vout vdd 0 {dut}\n.temp 27",
        models=f'.include "{model.resolve()}"')


def file_record(path: Path) -> dict:
    return {"path": str(path.resolve()), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def verify_model_closure(model: Path) -> dict:
    """Check every vendored original/derived file before using the default entry."""
    if model.resolve() != DEFAULT_MODEL.resolve():
        return {"scope": "operator_supplied_model_override", "entry": file_record(model)}
    manifest = model.parent / "PROVENANCE.json"
    provenance = json.loads(manifest.read_text())
    for item in provenance["files"]:
        path = model.parent / item["path"]
        actual = file_record(path)
        if actual["sha256"] != item["sha256"] or actual["bytes"] != item["bytes"]:
            raise ValueError(f"vendored model closure differs: {item['path']}")
    return {"scope": "vendored_exact_authenticated_closure", "manifest": file_record(manifest),
            "files_checked": len(provenance["files"]), "commit": provenance["commit"]}


def execution_receipt(out: Path, model: Path):
    from n2s.eda.xschem import find_xschem
    from n2s.simcheck import find_ngspice
    import os
    files = sorted((ROOT / "src/n2s").rglob("*.py"))
    files += [Path(__file__), ROOT / "scripts/verify_align_ngspice.py", ROOT / ".aris/aris-version.json"]
    symbol_root = Path(os.environ.get("PDK_ROOT", "")) / "sky130A/libs.tech/xschem"
    symbols = [symbol_root / "sky130_fd_pr" / f"{name}_01v8.sym" for name in ("nfet", "pfet")]
    receipt = {"started_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
               "platform": platform.platform(), "argv": sys.argv,
               "source_files": [file_record(p) for p in files if p.is_file()],
               "tool_binaries": {key: file_record(Path(exe)) if exe else None
                                 for key, exe in (("xschem", find_xschem()), ("ngspice", find_ngspice()))},
               "actual_symbols": [file_record(p) for p in symbols if p.is_file()],
               "model_closure": verify_model_closure(model),
               "scope": "Actual code/tool/model snapshot at start; no claim about original ALIGN PDK admission"}
    (out / "EXECUTION_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")


def annotate_geometry_units(sch):
    """Supply this synthetic fixture's authoritative wrapper unit context."""
    for inst in sch.insts.values():
        if inst.role == "legend":
            lines = inst.label.splitlines()
            lines.append("SKY130 wrapper W/L: micrometres; model scale=1u")
            inst.label = "\n".join(lines)
            for index, line in enumerate(lines, 1):
                inst.attrs[f"n2s_line_{index}"] = line
            from n2s.realize import _text_box_inst
            inst.sym = _text_box_inst(inst.id, inst.role, lines, inst.x, inst.y).sym


def wrong_gate_mutation(sch):
    """Connect the actual XN gate to existing vdd, keeping vin on XP."""
    from n2s.realize import _netlabel_symbol
    from n2s.schematic import Inst
    dev = next(i for i in sch.insts.values() if i.attrs.get("n2s_name") == "XN")
    gate = dev.pin_xy(next(r for r in dev.sym.pins if dev.pin_map.get(r, r) == "g"))
    index = next(i for i, w in enumerate(sch.wires) if w.net == "vin" and gate in w.pts)
    del sch.wires[index]
    sym = _netlabel_symbol("vdd")
    sch.add(Inst("mutation_gate_vdd", sym, gate[0], gate[1] - sym.h,
                 role="netlabel", net="vdd", label="vdd"))


def response_metrics(directory: Path) -> dict:
    """Read actual raw output, including internal PDK vectors, without filtering it."""
    from n2s import simcheck
    metrics = {}
    for analysis in ("op", "ac", "tran"):
        plots = simcheck.parse_raw_ascii((directory / f"{analysis}.raw").read_text())
        if len(plots) != 1:
            raise ValueError(f"missing unique {analysis} plot")
        p = plots[0]
        simcheck._validate_plot(p, analysis)
        index = p["vars"].index("v(vout)")
        values = [complex(point[index]) for point in p["points"]]
        item = {"points": len(values), "vectors": p["vars"]}
        if analysis == "op":
            item["output_v"] = values[0].real
        elif analysis == "ac":
            item["max_output_magnitude"] = max(map(abs, values))
        else:
            item.update(output_min_v=min(v.real for v in values), output_max_v=max(v.real for v in values))
            item["output_span_v"] = item["output_max_v"] - item["output_min_v"]
        metrics[analysis] = item
    metrics["nontrivial"] = (metrics["ac"]["max_output_magnitude"] > 0.01
                             and metrics["tran"]["output_span_v"] > 1.0)
    return metrics


def numerical_control(source_deck: str, actual_sim_file: Path, testbench: H.Testbench, out: Path) -> dict:
    """Run a rejected native mutation numerically as a separately labelled control.

    This does not certify its structure: the strict rejection is retained. It
    independently asks whether the real altered native electrical response differs.
    """
    from n2s import simcheck
    import re
    text, adapter = H._simulation_subcircuit(actual_sim_file.read_text())
    tops = re.findall(r"(?im)^\s*\.subckt\s+(\S+)", text)
    if len(tops) != 1:
        return {"agree": False, "errors": ["ambiguous actual native top"]}
    return dict(simcheck.sim_agree(H._bench_deck(source_deck, TOP, testbench),
                                  H._bench_deck(text, tops[0], testbench),
                                  models=testbench.models, analyses=testbench.analyses,
                                  evidence_dir=out), boundary_adapter=adapter,
                scope="all_actual_raw_vectors; rejected-structure mutation numerical control")


def run(out: Path, model: Path = DEFAULT_MODEL) -> dict:
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.netlist import parse_top
    from n2s.pdk import lookup
    from n2s.pipeline import generate
    from n2s.render import to_svg

    out.mkdir(parents=True, exist_ok=False)
    execution_receipt(out, model)
    (out / "source.sp").write_text(SOURCE)
    model_binding = out / "model_binding.sp"
    model_binding.write_text(f'.include "{model.resolve()}"\n')
    testbench = bench(model_binding)
    (out / "testbench.json").write_text(json.dumps(H.asdict(testbench), indent=2) + "\n")
    source = parse_top(SOURCE, TOP, top=TOP, title=False, profile="r3", registry=lookup)
    cfg = profile("r3")
    cfg = replace(cfg, representation=replace(cfg.representation, size_text=True))
    sch, _, _ = generate(source, cfg=cfg, time_limit=1, seed=0)
    annotate_geometry_units(sch)
    drawing = out / "inverter.drawio"
    drawing.write_text(to_drawio(sch))
    # All presentation and export start from these actual saved bytes.
    saved = read_drawio(drawing.read_text(), TOP)
    (out / "inverter.svg").write_text(to_svg(saved))
    try:
        import cairosvg
        cairosvg.svg2png(url=str(out / "inverter.svg"), write_to=str(out / "inverter.png"), scale=2)
    except ImportError:
        pass
    positive = H.verify_saved_drawing(source, drawing, source_deck=SOURCE, top=TOP,
                                      out_dir=out / "positive", testbench=testbench, registry=lookup)
    accepted = (positive["drawing"]["status"] == "passed"
                and H.required_structural_checks_passed(positive)
                and positive["simulation"]["status"] == "passed")
    result = {"schema": "n2s.open-pdk-review.v1", "scope": "open_pdk_synthetic",
              "claim": "Saved inverter electrical consistency at SKY130 TT 27C under this bench; no ALIGN admission or PDK signoff",
              "source": file_record(out / "source.sp"), "drawing": file_record(drawing),
              "model_entry": file_record(model), "geometry": "X-call D/G/S/B; W=1/2 L=0.15 upstream micron scale=1u",
              "model_binding": file_record(model_binding),
              "presentation_context": "Fixture-specific legend explains authentic SKY130 wrapper micron units before saving; electrical geometry/attributes unchanged",
              "positive": {"accepted": accepted, "report": str(out / "positive/report.json")}, "mutations": {}}
    if not accepted:
        result["passed"] = False
        (out / "RESULT.json").write_text(json.dumps(result, indent=2) + "\n")
        return result
    result["response"] = {side: response_metrics(out / "positive/ngspice" / side)
                          for side in ("source", "other")}
    for change in ("width", "nf_added", "model", "missing_model", "wrong_gate", "geometry", "connection"):
        mutated = copy.deepcopy(saved)
        dev = next(i for i in mutated.insts.values() if i.attrs.get("n2s_name") == "XN")
        if change == "width":
            dev.attrs["n2s_p_w"] = dev.attrs["n2s_v_w"] = "2"
        elif change == "nf_added":
            dev.attrs["n2s_p_nf"] = dev.attrs["n2s_v_nf"] = "2"
        elif change == "model":
            dev.attrs["n2s_model"] = "sky130_fd_pr__pfet_01v8"
        elif change == "missing_model":
            del dev.attrs["n2s_model"]
        elif change == "geometry":
            dev.x += 200
        elif change == "wrong_gate":
            wrong_gate_mutation(mutated)
        else:
            index = next(i for i, w in enumerate(mutated.wires) if w.net == "vin")
            del mutated.wires[index]
        path = out / f"mutation_{change}.drawio"
        path.write_text(to_drawio(mutated))
        report = H.verify_saved_drawing(source, path, source_deck=SOURCE, top=TOP,
                                        out_dir=out / change,
                                        testbench=testbench if change in ("width", "missing_model") else None,
                                        registry=lookup)
        rejected = (report["drawing"]["status"] != "passed" or not H.required_structural_checks_passed(report))
        item = {"rejected": rejected, "file": file_record(path), "report": str(out / change / "report.json"),
                "drawing_status": report["drawing"]["status"], "structure_status": report["structure"]["status"],
                "simulation_status": report["simulation"]["status"]}
        actual = out / change / "xschem_simulation_actual.sp"
        if change in ("width", "missing_model") and actual.exists():
            item["numerical"] = report["simulation"].get("comparison") or numerical_control(
                SOURCE, actual, testbench, out / change / "numerical_control")
            if change == "width" and not item["numerical"].get("errors"):
                actual_response = response_metrics(out / change / "ngspice/other")
                item["op_output_difference_v"] = abs(actual_response["op"]["output_v"]
                                                      - result["response"]["source"]["op"]["output_v"])
        result["mutations"][change] = item
    # Remove the actual external model include in a copied saved native bundle.
    # This is a native-file mutation of the explicit model integration, not an edit
    # to the installed official library or to source transistor parameters.
    bundle = out / "missing_include/bundle"
    shutil.copytree(out / "positive/bundle", bundle)
    # Copy the exact accepted saved model binding, then delete its actual include.
    models_file = bundle / "models.sp"
    shutil.copy2(model_binding, models_file)
    include_before = file_record(models_file)
    models_file.write_text("* MUTATION: required authentic model include deleted\n")
    missing_bench = replace(testbench, models=f'.include "{models_file.resolve()}"')
    report = H.verify_native_bundle(source, bundle, source_deck=SOURCE, top=TOP,
                                    out_dir=out / "missing_include/verify", testbench=missing_bench,
                                    boundary_drawing=drawing, registry=lookup)
    result["mutations"]["missing_include"] = {
        "rejected": report["simulation"]["status"] == "failed",
        "before": include_before,
        "file": file_record(models_file), "report": str(out / "missing_include/verify/report.json"),
        "simulation_status": report["simulation"]["status"]}
    # Independent explicit nf/m fixture exercises real inherited symbol formats
    # and multiplicity rather than accepting unspecified symbol defaults.
    mult_dir = out / "multiplicity"
    mult_dir.mkdir()
    mult_source = SOURCE.replace("l=0.15", "l=0.15 nf=2 m=3")
    (mult_dir / "source.sp").write_text(mult_source)
    mult_circuit = parse_top(mult_source, TOP, top=TOP, title=False, profile="r3", registry=lookup)
    mult_sch, _, _ = generate(mult_circuit, cfg=cfg, time_limit=1, seed=0)
    annotate_geometry_units(mult_sch)
    mult_path = mult_dir / "saved.drawio"
    mult_path.write_text(to_drawio(mult_sch))
    mult_report = H.verify_saved_drawing(mult_circuit, mult_path, source_deck=mult_source, top=TOP,
                                          out_dir=mult_dir / "positive", testbench=testbench, registry=lookup)
    mult_ok = (mult_report["drawing"]["status"] == "passed"
               and H.required_structural_checks_passed(mult_report)
               and mult_report["simulation"]["status"] == "passed")
    result["multiplicity"] = {"accepted": mult_ok, "report": str(mult_dir / "positive/report.json"),
                              "source": file_record(mult_dir / "source.sp")}
    for change in ("nf_missing", "nf_changed"):
        mutated = read_drawio(mult_path.read_text(), TOP)
        dev = next(i for i in mutated.insts.values() if i.attrs.get("n2s_name") == "XN")
        if change == "nf_missing":
            del dev.attrs["n2s_p_nf"]
            dev.attrs.pop("n2s_v_nf", None)
        else:
            dev.attrs["n2s_p_nf"] = dev.attrs["n2s_v_nf"] = "3"
        path = mult_dir / f"{change}.drawio"
        path.write_text(to_drawio(mutated))
        report = H.verify_saved_drawing(mult_circuit, path, source_deck=mult_source, top=TOP,
                                        out_dir=mult_dir / change, registry=lookup)
        result["mutations"][change] = {"rejected": not H.required_structural_checks_passed(report),
                                      "report": str(mult_dir / change / "report.json"), "file": file_record(path)}
    term_dir = out / "terminal_attributes"
    term_dir.mkdir()
    term_source = mult_source.replace("m=3", "m=3 ad=0.2 as=0.3 pd=1 ps=2")
    (term_dir / "source.sp").write_text(term_source)
    term_circuit = parse_top(term_source, TOP, top=TOP, title=False, profile="r3", registry=lookup)
    term_sch, _, _ = generate(term_circuit, cfg=cfg, time_limit=1, seed=0)
    annotate_geometry_units(term_sch)
    term_path = term_dir / "saved.drawio"
    term_path.write_text(to_drawio(term_sch))
    # OP also exercises actual simulation mode; the main witness independently
    # requires complete OP/AC/TRAN under its fixed bench.
    term_bench = replace(testbench, analyses=("op",))
    term_report = H.verify_saved_drawing(term_circuit, term_path, source_deck=term_source, top=TOP,
                                          out_dir=term_dir / "positive", testbench=term_bench, registry=lookup)
    term_ok = (term_report["drawing"]["status"] == "passed"
               and H.required_structural_checks_passed(term_report)
               and term_report["simulation"]["status"] == "passed")
    result["terminal_attributes"] = {"accepted": term_ok, "report": str(term_dir / "positive/report.json"),
                                     "source": file_record(term_dir / "source.sp"), "analyses": ["op"]}
    for change in ("ad_missing", "ad_changed"):
        mutated = read_drawio(term_path.read_text(), TOP)
        dev = next(i for i in mutated.insts.values() if i.attrs.get("n2s_name") == "XN")
        if change == "ad_missing":
            del dev.attrs["n2s_p_ad"]
            dev.attrs.pop("n2s_v_ad", None)
        else:
            dev.attrs["n2s_p_ad"] = dev.attrs["n2s_v_ad"] = "0.4"
        path = term_dir / f"{change}.drawio"
        path.write_text(to_drawio(mutated))
        report = H.verify_saved_drawing(term_circuit, path, source_deck=term_source, top=TOP,
                                        out_dir=term_dir / change, registry=lookup)
        result["mutations"][change] = {"rejected": not H.required_structural_checks_passed(report),
                                      "report": str(term_dir / change / "report.json"), "file": file_record(path)}
    width = result["mutations"]["width"].get("numerical", {})
    result["passed"] = (all(v["rejected"] for v in result["mutations"].values())
                        and all(v["nontrivial"] for v in result["response"].values())
                        and mult_ok and term_ok and width.get("agree") is False and not width.get("errors"))
    (out / "RESULT.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args(argv)
    result = run(args.out, args.model)
    print(json.dumps(result, indent=2, default=str))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
