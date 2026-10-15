"""Command-line interface 'n2s' (WP-E; I7 §4.9).

  n2s reverify edited.drawio --against src.sp [--json r.json]   exit 0 verified, 1 not verified, 2 unreadable
  n2s renetlist edited.drawio -o new.sp [--against src.sp]      write_spice of the re-netlisted circuit + typed diff;
                                                                refuses files with VisibleTextMismatch / name conflicts
  n2s relabel edited.drawio [-o out.drawio]                     regenerate S from D
  n2s adopt-visible edited.drawio <cell> [-o out.drawio]        parse S into D, report the change
The same reverify / renetlist run on .sch with xschem as the re-netlister.
Run as `python -m n2s.cli ...` (no console-script entry point is installed by this package).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

COMMANDS = ("reverify", "renetlist", "relabel", "adopt-visible")
EXIT_VERIFIED, EXIT_NOT_VERIFIED, EXIT_UNREADABLE = 0, 1, 2
REFUSE_RENETLIST = frozenset({"VisibleTextMismatch", "LabelConflict", "NetNameConflict", "NetNameSplit",
                              "DuplicateInstance", "UnrecognizedElectricalCell"})


def build_parser():
    """argparse parser with the COMMANDS sub-commands."""
    p = argparse.ArgumentParser(prog="n2s", description="ANCHOR EDA utilities: re-verify / re-netlist edited files")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("reverify", help="re-verify an edited .drawio/.sch against its source netlist")
    r.add_argument("file")
    r.add_argument("--against", required=True, help="source netlist (SPICE deck)")
    r.add_argument("--json", help="write the report as JSON here")
    r.add_argument("--sim", action="store_true", help="also compare ngspice simulations (.sch path)")
    n = sub.add_parser("renetlist", help="netlist an edited file (write_spice) with the typed diff")
    n.add_argument("file")
    n.add_argument("-o", "--out", required=True)
    n.add_argument("--against", help="source netlist for the typed diff")
    n.add_argument("--force", action="store_true", help="write even when the file has refusing issues")
    lb = sub.add_parser("relabel", help="regenerate every visible device text from the stored data")
    lb.add_argument("file")
    lb.add_argument("-o", "--out", help="output file (default: in place)")
    a = sub.add_parser("adopt-visible", help="parse a cell's visible text into its stored data")
    a.add_argument("file")
    a.add_argument("cell")
    a.add_argument("-o", "--out", help="output file (default: in place)")
    return p


def _issues_json(rep) -> list:
    return [{"code": i.code, "severity": i.severity, "ref": i.ref, "cell": i.cell, "detail": i.detail}
            for i in rep.issues]


def _print_issues(rep, out=sys.stdout):
    for i in rep.issues:
        print(f"{i.severity:7s} {i.code:28s} {i.ref or '-':16s} {i.cell or '-':14s} {i.detail or ''}", file=out)
    if rep.diff is not None:
        for i in rep.diff.items:
            print(f"diff    {i.code:28s} {i.ref or '-':16s} {i.cell or '-':14s} {i.detail or ''}", file=out)


def main(argv: list | None = None) -> int:
    """Entry point; returns the process exit code."""
    args = build_parser().parse_args(argv)
    from . import reverify as RV
    try:
        if args.cmd == "reverify":
            rep = RV.reverify(args.file, source=args.against, sim=args.sim)
            if rep.renetlist is None:
                _print_issues(rep, sys.stderr)
                return EXIT_UNREADABLE
            _print_issues(rep)
            print("VERIFIED" if rep.verified else "NOT VERIFIED")
            if args.json:
                Path(args.json).write_text(json.dumps({"verified": rep.verified, "issues": _issues_json(rep),
                                                       "diff": [{"code": i.code, "ref": i.ref, "detail": i.detail}
                                                                for i in (rep.diff.items if rep.diff else [])],
                                                       "lint": {k: v for k, v in rep.lint.items() if k != "extract"}},
                                                      indent=1, default=str), encoding="utf-8")
            return EXIT_VERIFIED if rep.verified else EXIT_NOT_VERIFIED
        if args.cmd == "renetlist":
            from .eda.spice_out import write_spice
            rep = RV.reverify(args.file, source=args.against)
            if rep.renetlist is None:
                _print_issues(rep, sys.stderr)
                return EXIT_UNREADABLE
            refuse = sorted({i.code for i in rep.issues if i.code in REFUSE_RENETLIST})
            if refuse and not args.force:
                _print_issues(rep, sys.stderr)
                print(f"refused: the file has {refuse}; repair with relabel / adopt-visible or pass --force",
                      file=sys.stderr)
                return EXIT_NOT_VERIFIED
            c = rep.renetlist
            for d in c.devices:
                (d.params or {}).pop("inst", None)
            Path(args.out).write_text(write_spice(c) + "\n", encoding="utf-8")
            if rep.diff is not None:
                for i in rep.diff.items:
                    print(f"{i.code:14s} {i.ref or '-':16s} {i.detail or ''}")
            return EXIT_VERIFIED
        if args.cmd == "relabel":
            text = Path(args.file).read_text(encoding="utf-8")
            Path(args.out or args.file).write_text(RV.relabel(text), encoding="utf-8")
            return EXIT_VERIFIED
        if args.cmd == "adopt-visible":
            text = Path(args.file).read_text(encoding="utf-8")
            new, changes = RV.adopt_visible(text, args.cell)
            Path(args.out or args.file).write_text(new, encoding="utf-8")
            for k, old, val in changes:
                print(f"{args.cell}.{k}: {old!r} -> {val!r}")
            return EXIT_VERIFIED
    except (OSError, ValueError, KeyError) as e:
        print(f"n2s {args.cmd}: {e}", file=sys.stderr)
        return EXIT_UNREADABLE
    return EXIT_UNREADABLE


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())


__all__ = ["COMMANDS", "EXIT_VERIFIED", "EXIT_NOT_VERIFIED", "EXIT_UNREADABLE", "build_parser", "main"]
