"""Weave `cli/verify.js` wrapper (WP-V; I1 X3 GUARD, I5 §2.4 F): Weave's own .asc reader and comparator.

  compare(netlist_text, asc_text) -> list of Weave's error strings ([] = MATCH; 'EXCEPTION ...' when Weave's parser
                                     cannot read the netlist, e.g. a kind it infers from the first letter)
  verify_files(netlist_path, asc_path) -> {'match', 'errors'}   (Weave's CLI: prints MATCH=True|False)
  convert(netlist_text) -> asc text   (`node weave.js convert`, used to build fixtures)
  ltspice_guard() -> {'comparable', 'disagree', 'skipped', 'n'}   the GUARD of
      test_I1_final_contract::test_GUARD_ltspice_reference_ir_matches_weave_reader: our LTspice reference IR vs
      Weave's reading of the same .asc, pin partition by pin partition (expected 53/54 comparable, 0 disagreements)
What Weave compares (I5 §2.4 F): an identical pin set for every netlist net, names only for FLAG nets, extra nets;
Value is parsed but never compared.

  python scripts/oracles/weave_verify.py guard
  python scripts/oracles/weave_verify.py verify x.net x.asc
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oracles import TOOLS, tool  # noqa: E402

WEAVE_DIR = tool("N2S_WEAVE_DIR", TOOLS / "weave" / "cli")
VERIFY = WEAVE_DIR / "verify.js"
LET = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I", "nmos": "M", "pmos": "M",
       "npn": "Q", "pnp": "Q", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H"}
VAL = {"nmos": "NMOS", "pmos": "PMOS", "npn": "NPN", "pnp": "PNP", "diode": "D", "cccs": "V1 1", "ccvs": "V1 1"}
_JS = ("const {compare}=require(%s);const fs=require('fs');let e;"
       "try{e=compare(fs.readFileSync(process.argv[2],'utf8'),fs.readFileSync(process.argv[3],'utf8'));}"
       "catch(x){e=['EXCEPTION '+x.message];}console.log(JSON.stringify(e));")


def available() -> bool:
    return VERIFY.exists() and shutil.which("node") is not None


def compare(netlist_text: str, asc_text: str | None = None, timeout: int = 60, asc_path=None) -> list:
    """Weave's compare(); the .asc is given as text or, to keep its bytes exactly (LTspice files are often Latin-1),
    as asc_path."""
    if not available():
        return ["UNAVAILABLE: node or Weave verify.js missing"]
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "cmp.js").write_text(_JS % json.dumps(str(VERIFY)))
        (d / "x.net").write_text(netlist_text)
        if asc_path is None:
            asc_path = d / "x.asc"
            asc_path.write_text(asc_text)
        out = subprocess.run(["node", str(d / "cmp.js"), str(d / "x.net"), str(asc_path)], capture_output=True,
                             text=True, timeout=timeout)
    lines = (out.stdout or "").strip().splitlines()
    if not lines:
        return [f"EXCEPTION no output: {(out.stderr or '')[-200:]}"]
    return json.loads(lines[-1])


def verify_files(netlist_path, asc_path, timeout: int = 60) -> dict:
    if not available():
        return {"match": None, "errors": ["UNAVAILABLE"]}
    p = subprocess.run(["node", str(VERIFY), str(netlist_path), str(asc_path)], capture_output=True, text=True,
                       timeout=timeout)
    lines = (p.stdout or "").strip().splitlines()
    return {"match": bool(lines) and lines[-1].strip() == "MATCH=True", "errors": lines[:-1]}


def convert(netlist_text: str, timeout: int = 300) -> str | None:
    if not available():
        return None
    with tempfile.TemporaryDirectory() as td:
        net, asc = Path(td) / "x.net", Path(td) / "x.asc"
        net.write_text(netlist_text)
        subprocess.run(["node", "weave.js", "convert", str(net), str(asc)], cwd=str(WEAVE_DIR), capture_output=True,
                       text=True, timeout=timeout)
        return asc.read_text() if asc.exists() else None


def reference_netlist(c, sch) -> str:
    """Our LTspice reference IR written in Weave's netlist grammar, pins in the symbol's pin order."""
    inst = {i.dev: i for i in sch.insts.values() if i.role == "device"}
    lines = [f"* {c.name}"] + [f"{d.name} {' '.join(d.pins[r] for r in inst[d.name].sym.pins if r in d.pins)} "
                               f"{VAL.get(d.kind, '1')}" for d in c.devices] + [".end"]
    return "\n".join(lines)


def ltspice_guard() -> dict:
    """Our reading of every LTspice benchmark .asc vs Weave's reading (pin partitions)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from n2s import datasets as D
    res = {"n": 0, "comparable": 0, "disagree": [], "skipped": []}
    for it in D.circuits_ltspice():
        res["n"] += 1
        errs = compare(reference_netlist(it["circuit"], it["ref_schematic"]), asc_path=it["path"])
        if any(e.startswith("EXCEPTION") for e in errs):
            res["skipped"].append((it["id"], errs[0][:80]))
            continue
        res["comparable"] += 1
        part = [e for e in errs if e.startswith(("missing net", "extra net"))]
        if part:
            res["disagree"].append((it["id"], part[:2]))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("action", choices=("guard", "verify"))
    ap.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    if a.action == "guard":
        r = ltspice_guard()
        print(f"GUARD Weave verify.js: {r['comparable']}/{r['n']} comparable, {len(r['disagree'])} disagreements, "
              f"skipped {r['skipped']}")
        for x in r["disagree"]:
            print("  disagree", x)
        return 0 if not r["disagree"] else 1
    r = verify_files(*a.files)
    print("MATCH" if r["match"] else "NO MATCH", *r["errors"][:5], sep="\n")
    return 0 if r["match"] else 1


if __name__ == "__main__":
    sys.exit(main())
