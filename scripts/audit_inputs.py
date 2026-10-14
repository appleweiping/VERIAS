"""Input audit: is every input statement accounted for, and do we read decks like a simulator? (WP-V; I7 §7 E1/E2,
ROUND3_PLAN V1; I1 X3/X10.)

Per input deck: a physical-line disposition table built WITHOUT our parser (comment, blank, continuation, control
block, directive by keyword, element by letter) and, from our parser, the devices produced; element statements that
produced no device are 'dropped' (round 2 drops them silently -- the I7 user counterexample loses B1/S1/K1). When the
round-3 front end provides a ledger (Circuit.ledger, WP-A) its statement dispositions are reported too. With --ngspice
every deck ngspice accepts is also compared with ngspice's expanded listing (instances and node incidence, V1-lite,
scripts/oracles/ngspice_dump.py); disagreements are listed.

  python scripts/audit_inputs.py decks/*.sp --out audit.jsonl [--ngspice] [--behavior hsa] [--flatten]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def classify_lines(text: str) -> dict:
    """Physical-line disposition, parser-independent."""
    cnt, elems, ctl = Counter(), Counter(), False
    for raw in text.splitlines():
        s = raw.strip()
        low = s.lower()
        if ctl:
            cnt["control_block"] += 1
            if low.startswith(".endc"):
                ctl = False
            continue
        if not s:
            cnt["blank"] += 1
        elif s.startswith(("*", "//", ";", "$")):
            cnt["comment"] += 1
        elif s.startswith("+"):
            cnt["continuation"] += 1
        elif low.startswith(".control"):
            ctl = True
            cnt["control_block"] += 1
        elif s.startswith("."):
            cnt["directive"] += 1
            elems["." + low.split()[0][1:]] += 1
        elif re.match(r"[a-z]", low):
            cnt["element"] += 1
            elems[low[0]] += 1
        else:
            cnt["other"] += 1
    return {"lines": dict(cnt), "by_kind": dict(elems)}


def element_statements(text: str, title="auto"):
    """(name, statement, subckt depth) of every element statement: '+' and backslash continuations joined, '//'
    comment lines dropped (oracles.ngspice_dump.normalize, the same syntax normalization the ngspice oracle uses)."""
    from oracles.ngspice_dump import normalize
    _, lines = normalize(text, title)
    out, ctl, depth = [], False, 0
    for raw in lines:
        s = raw.strip()
        low = s.lower()
        if ctl:
            ctl = not low.startswith(".endc")
            continue
        if low.startswith(".control"):
            ctl = True
            continue
        if low.startswith(".subckt"):
            depth += 1
        elif low.startswith(".ends"):
            depth = max(0, depth - 1)
        elif s and re.match(r"[a-z]", low) and not s.startswith(("*", ".", "$", ";")):
            out.append((s.split()[0], s, depth))
    return out


def audit(text: str, name: str = "deck", flatten: bool = False) -> dict:
    from n2s.netlist import parse_netlist
    rec = {"name": name, **classify_lines(text)}
    try:
        c = parse_netlist(text, name=name, flatten=flatten)
    except Exception as e:  # noqa: BLE001 -- recorded
        rec["parse_error"] = repr(e)[:300]
        return rec
    have = Counter(re.sub(r"_\d+$", "", d.name).lower() for d in c.devices)
    for sc in (c.subckts or {}).values():
        have.update(d.name.lower() for d in sc.devices)
    dropped = []
    for nm, st, depth in element_statements(text):
        low = nm.lower()
        if have.get(low, 0) > 0:
            have[low] -= 1
        elif not flatten or depth == 0:
            dropped.append(st[:100])
    rec.update(devices=len(c.devices), dropped=len(dropped), dropped_statements=dropped[:20],
               kinds=dict(Counter(d.kind for d in c.devices)))
    led = getattr(c, "ledger", None)
    if led is not None:
        try:
            rec["ledger"] = dict(Counter(getattr(s, "disposition", "?") for s in getattr(led, "statements", [])))
        except Exception:  # noqa: BLE001
            rec["ledger"] = "unreadable"
    return rec


def _ng_name(nm: str) -> str:
    """ngspice expanded name ('m.xtop.xi1.mn3', node 'xtop.xi1.net1') -> our flattened spelling ('xi1_mn3')."""
    nm = re.sub(r"^[a-z]\.(?=x)", "", nm.lower())
    nm = re.sub(r"^xtop\.", "", nm)
    return nm.replace(".", "_")


def ngspice_agreement(text: str, behavior=None, name: str = "deck", drop_params=("nfin",)) -> dict:
    """Our flattened IR (datasets.load_spice_top: same top-cell rule as the oracle) vs ngspice's expanded listing:
    instance set and node incidence, names lower-cased; R/C/L ends and MOS d/s compared orientation-free. nfin is
    dropped from the oracle deck (BSIM surrogates reject it; reported separately, I1 decision 11)."""
    from oracles.ngspice_dump import ORIENTATION_FREE, dump
    from n2s.datasets import load_spice_top
    d = dump(text, behavior, name_hint=name, drop_params=drop_params)
    if not d.ok:
        return {"ngspice": "rejected", "error": d.error}
    c = load_spice_top(text, name)

    def canon(letter, nodes):
        if letter in ORIENTATION_FREE:
            return sorted(nodes)
        if letter == "m" and len(nodes) >= 3:
            return sorted([nodes[0], nodes[2]]) + [nodes[1]] + nodes[3:]
        return nodes
    letter_of = {"nmos": "m", "pmos": "m", "res": "r", "cap": "c", "ind": "l"}
    ours = {dev.name.lower().replace(".", "_"): canon(letter_of.get(dev.kind, ""), [n.lower() for n in dev.pins.values()])
            for dev in c.devices}
    theirs = {_ng_name(nm): canon(v.letter, [_ng_name(x) for x in v.nodes]) for nm, v in d.devices.items()}
    missing = sorted(set(theirs) - set(ours))
    extra = sorted(set(ours) - set(theirs))
    nodes = [k for k in set(ours) & set(theirs) if ours[k][:len(theirs[k])] != theirs[k]]
    return {"ngspice": "accepted", "agree": not (missing or extra or nodes), "missing_in_ours": missing[:10],
            "extra_in_ours": extra[:10], "node_mismatch": sorted(nodes)[:10]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("decks", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--flatten", action="store_true")
    ap.add_argument("--ngspice", action="store_true")
    ap.add_argument("--behavior", default=None)
    a = ap.parse_args(argv)
    tot = Counter()
    with open(a.out, "w") as fh:
        for f in a.decks:
            text = Path(f).read_text(errors="replace")
            rec = audit(text, Path(f).stem, a.flatten)
            if a.ngspice:
                rec["ngspice_agreement"] = ngspice_agreement(text, a.behavior, Path(f).stem)
                tot["ngspice_" + str(rec["ngspice_agreement"].get("agree", rec["ngspice_agreement"]["ngspice"]))] += 1
            tot["decks"] += 1
            tot["dropped_statements"] += rec.get("dropped", 0)
            tot["decks_with_drops"] += bool(rec.get("dropped"))
            fh.write(json.dumps(rec) + "\n")
    print(dict(tot))
    return 0


if __name__ == "__main__":
    sys.exit(main())
