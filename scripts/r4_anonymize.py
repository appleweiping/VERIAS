"""Round 4 / H4: name-anonymized copies of the fixed ALIGN twelve.

Every net except the rails (names a PDK/interface would declare: vdd, vss, gnd, 0, vcc, ...) becomes n<k>, every
device instance becomes <letter><k> (M, C, R, X kept), subcircuit definitions become sub<k>; device kinds, models,
sizes and connectivity are unchanged. Line order is kept (the engine shuffles it anyway). The mapping is written next
to each deck so scores can be computed in the reference's names.
Writes <out>/<circuit>.sp and <out>/<circuit>.map.json {"devices": {anon: orig}, "nets": {anon: orig}}.

usage: python scripts/r4_anonymize.py --out results/round4_llm/anon_inputs
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FV4 = ROOT / "results/round3b_final/formal_v4"
RAILS = {"0", "gnd", "vss", "vdd", "vcc", "avdd", "avss", "dvdd", "dvss", "agnd", "vssa", "vdda", "vnw", "vpw"}
KEYWORDS = re.compile(r"^\s*[.*+]")
sys.path.insert(0, str(ROOT / "src"))


def is_rail_name(n: str) -> bool:
    """Rail names by the project's own name rule (what a PDK/interface would declare)."""
    from n2s.netlist import is_ground, is_supply
    return is_ground(n) or is_supply(n)


def anonymize(text: str):
    lines = text.splitlines()
    sub_names, ports_of = {}, {}
    for ln in lines:
        m = re.match(r"(?i)^\s*\.subckt\s+(\S+)\s*(.*)$", ln)
        if m:
            sub_names[m.group(1).lower()] = f"sub{len(sub_names) + 1}"
    netmap, devmap, counters = {}, {}, {}

    def net(n):
        k = n.lower()
        if k in RAILS or "=" in n or is_rail_name(n):
            return n
        if k not in netmap:
            netmap[k] = f"n{len(netmap) + 1}"
        return netmap[k]

    out = []
    for ln in lines:
        m = re.match(r"(?i)^(\s*\.subckt\s+)(\S+)(\s*)(.*)$", ln)
        if m:
            toks = [t for t in m.group(4).split() if "=" not in t]
            params = [t for t in m.group(4).split() if "=" in t]
            out.append(f"{m.group(1)}{sub_names[m.group(2).lower()]} " + " ".join(net(t) for t in toks)
                       + (" " + " ".join(params) if params else ""))
            continue
        m = re.match(r"(?i)^(\s*\.ends)(\s+\S+)?\s*$", ln)
        if m:
            nm = (m.group(2) or "").strip().lower()
            out.append(m.group(1) + (" " + sub_names[nm] if nm in sub_names else ""))
            continue
        if not ln.strip() or KEYWORDS.match(ln):
            out.append(ln)
            continue
        toks = ln.split()
        name = toks[0]
        letter = name[0].upper()
        counters[letter] = counters.get(letter, 0) + 1
        new = f"{letter}{counters[letter]}"
        devmap[new.lower()] = name
        npins = {"M": 4, "C": 2, "R": 2, "L": 2, "D": 2, "Q": 3}.get(letter)
        if letter == "X":
            pins = [t for t in toks[1:] if "=" not in t]
            sub = pins[-1]
            body = [net(t) for t in pins[:-1]] + [sub_names.get(sub.lower(), sub)]
            rest = [t for t in toks[1:] if "=" in t]
        else:
            body = [net(t) for t in toks[1:1 + npins]] + toks[1 + npins:]
            rest = []
        out.append(" ".join([new] + body + rest))
    return "\n".join(out) + "\n", devmap, {v: k for k, v in netmap.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in sorted((FV4 / "inputs").glob("*.sp")):
        text, devmap, netmap = anonymize(p.read_text(encoding="utf-8"))
        (out / p.name).write_text(text, encoding="utf-8")
        (out / (p.stem + ".map.json")).write_text(json.dumps({"devices": devmap, "nets": netmap}, indent=1),
                                                  encoding="utf-8")
        print(p.stem, len(devmap), "devices", len(netmap), "nets")


if __name__ == "__main__":
    sys.exit(main())
