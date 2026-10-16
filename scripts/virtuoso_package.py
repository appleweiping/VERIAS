"""Compile an inspected native design using lab mapping, or audit its actual DB dump."""
import argparse
import json
from pathlib import Path

from n2s.eda.virtuoso import compare_native_dump, write_package
from n2s.eda.virtuoso_mapping import apply_measurements, audit_netlist, measurement_script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compile_ = sub.add_parser("compile")
    compile_.add_argument("design", type=Path)
    compile_.add_argument("mapping", type=Path)
    compile_.add_argument("output", type=Path)
    audit = sub.add_parser("audit-db")
    audit.add_argument("expected", type=Path)
    audit.add_argument("actual", type=Path)
    audit.add_argument("--output", type=Path)
    measure = sub.add_parser("measure-script")
    measure.add_argument("mapping", type=Path)
    measure.add_argument("--dump", required=True)
    measure.add_argument("--support", required=True)
    measure.add_argument("--output", type=Path, required=True)
    apply = sub.add_parser("apply-measurements")
    apply.add_argument("mapping", type=Path)
    apply.add_argument("measurements", type=Path)
    apply.add_argument("--output", type=Path, required=True)
    netlist = sub.add_parser("audit-netlist")
    netlist.add_argument("reference", type=Path)
    netlist.add_argument("actual", type=Path)
    netlist.add_argument("--reference-top")
    netlist.add_argument("--actual-top")
    netlist.add_argument("--binding", type=Path)
    netlist.add_argument("--dialect", default="hspice")
    netlist.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compile":
        result = write_package(json.loads(args.design.read_text(encoding="utf-8")), args.output,
                               json.loads(args.mapping.read_text(encoding="utf-8")))
    elif args.command == "measure-script":
        args.output.write_text(measurement_script(json.loads(args.mapping.read_text(encoding="utf-8")),
                                                args.dump, args.support), encoding="utf-8")
        result = {"measurement_script": str(args.output), "native_execution": "not_run"}
    elif args.command == "apply-measurements":
        result = apply_measurements(json.loads(args.mapping.read_text(encoding="utf-8")),
                                    args.measurements.read_text(encoding="utf-8"))
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    elif args.command == "audit-netlist":
        binding = json.loads(args.binding.read_text(encoding="utf-8")) if args.binding else None
        result = audit_netlist(args.reference.read_text(encoding="utf-8"), args.actual.read_text(encoding="utf-8"),
                               reference_top=args.reference_top, actual_top=args.actual_top,
                               binding=binding, dialect=args.dialect,
                               reference_file=args.reference, actual_file=args.actual)
        args.output.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    else:
        result = compare_native_dump(json.loads(args.expected.read_text(encoding="utf-8")),
                                     args.actual.read_text(encoding="utf-8"))
        if args.output:
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if args.command == "audit-db" and not result["db_contract_ok"]:
        raise SystemExit(1)
    if args.command == "audit-netlist" and not result["netlist_contract_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
