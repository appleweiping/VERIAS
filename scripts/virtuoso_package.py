"""Compile an inspected native design using lab mapping, or audit its actual DB dump."""
import argparse
import json
from pathlib import Path

from n2s.eda.virtuoso import compare_native_dump, write_package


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
    args = parser.parse_args()
    if args.command == "compile":
        result = write_package(json.loads(args.design.read_text(encoding="utf-8")), args.output,
                               json.loads(args.mapping.read_text(encoding="utf-8")))
    else:
        result = compare_native_dump(json.loads(args.expected.read_text(encoding="utf-8")),
                                     args.actual.read_text(encoding="utf-8"))
        if args.output:
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if args.command == "audit-db" and not result["db_contract_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
