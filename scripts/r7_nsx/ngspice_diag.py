"""Round 7 (NSX generality test): DIAGNOSTIC re-run of scripts/r6_ngspice_check.py on PDK cells.

Two checker-level gaps show up on the NSX-dev cells (problems P2 and P5 in README.md). This script changes nothing in
r6_ngspice_check.py; it reproduces the check with each gap neutralised, so the rest of the comparison (simulation,
parameters, structure, mutation controls) can be seen. Its verdicts are diagnostic evidence, not the checker's.

  --gnd-alias        ngspice reads the node name `gnd` as node 0 (input fix-up before parsing); the framework's strict
                     front end does the same, so a designer port `gnd` becomes a drawn port `0`, while the original
                     C-raw deck still declares `.subckt top ... gnd` and r6's own reader keeps `gnd` as an ordinary
                     node: r6 stops at "ports differ ... 'gnd' vs '0'" before simulating. With this flag the original
                     deck is copied to <out>/decks/<id>.sp with the whitespace-delimited, case-insensitive token
                     `gnd` replaced by `0` (ngspice's own alias; device lines already use `0`; parameter values such
                     as `n2s_b=gnd` are untouched) and r6's `check_pair` runs on the copy.
  --sky130-lvs-keys  r6 netlists the drawing in LVS mode; the sky130 MOS symbols' `lvs_format` writes only
                     `L W nf m` and drops the simulation-mode template parameters `ad as pd ps nrd nrs sa sb sd mult`
                     (refine-logs/round3/TOOLCHAIN.md 6.9), which the original deck (an xschem simulation netlist)
                     carries, so every sky130 MOS gets "<key> only on the original" value issues. With this flag
                     exactly those keys, on devices whose model is `sky130_fd_pr__[np]fet*`, are not reported when
                     they are missing on the drawing side (r6's `param_issues` wrapped at run time); a key present
                     on both sides is still compared, and W/L/nf/m and every other check are unchanged.

usage: python scripts/r7_nsx/ngspice_diag.py --deliverables DEL --inputs <nsx>/inputs --out OUT
       [--gnd-alias] [--sky130-lvs-keys] [--ids c_x ...] [--mutations 12] [--keep] [--code CHECKOUT]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKY130_LVS_DROPPED = ("ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "mult")
SKY130_MOS = re.compile(r"^sky130_fd_pr__[np]fet", re.I)


def wrap_param_issues(orig):
    def param_issues(a, b):
        out = orig(a, b)
        if not (SKY130_MOS.match(a.model or "") and SKY130_MOS.match(b.model or "")):
            return out
        keep = []
        for s in out:
            m = re.match(r"^\S+\.(\w+) only on the original ", s)
            if m and m.group(1).lower() in SKY130_LVS_DROPPED:
                continue
            keep.append(s)
        return keep
    return param_issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--mutations", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--gnd-alias", action="store_true")
    ap.add_argument("--sky130-lvs-keys", action="store_true")
    ap.add_argument("--code", default=str(ROOT), help="framework checkout whose scripts/r6_ngspice_check.py is used")
    a = ap.parse_args()
    code = Path(a.code)
    for p in (code / "scripts", code / "src", code):
        sys.path.insert(0, str(p))
    import r6_ngspice_check as R6
    if a.sky130_lvs_keys:
        R6.param_issues = wrap_param_issues(R6.param_issues)
    out = Path(a.out)
    (out / "decks").mkdir(parents=True, exist_ok=True)
    dl = Path(a.deliverables)
    ids = a.ids or sorted(p.stem for p in dl.glob("*.drawio"))
    recs = []
    jl = out / "ngspice.jsonl"
    jl.write_text("", encoding="utf-8")
    for cid in ids:
        deck = Path(a.inputs) / f"{cid}.sp"
        text = deck.read_text(encoding="utf-8")
        use = deck
        aliased = re.sub(r"(?i)(?<!\S)gnd(?!\S)", "0", text) if a.gnd_alias else text   # node tokens only
        if aliased != text:
            use = out / "decks" / f"{cid}.sp"
            use.write_text(aliased, encoding="utf-8")
        work = out / "work" / cid
        try:
            r = R6.check_pair(cid, dl / f"{cid}.drawio", use, work, a.mutations, a.seed)
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            r = {"id": cid, "ok": False, "verdict": "ERROR", "error": f"{type(e).__name__}: {str(e)[:400]}"}
        r["gnd_alias_applied"] = aliased != text
        r["sky130_lvs_keys"] = bool(a.sky130_lvs_keys)
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)
        recs.append(r)
        with open(jl, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r, default=str) + "\n")
        mt = f" mutants {r.get('mutations_as_expected')}/{r.get('mutations_total')}" if a.mutations else ""
        print(f"{cid}: {r.get('verdict')} (gnd alias {'applied' if r['gnd_alias_applied'] else 'not applied'}"
              f"{', sky130 LVS keys ignored' if a.sky130_lvs_keys else ''}) devices {r.get('n_matched')}/"
              f"{r.get('n_devices')} checks {r.get('n_terminal_checks')}{mt} "
              f"{(r.get('issues') or r.get('value_issues') or [r.get('error', '')])[:2]}", flush=True)
    R6.write_md(recs, out / "NGSPICE.md", a.mutations)


if __name__ == "__main__":
    main()
