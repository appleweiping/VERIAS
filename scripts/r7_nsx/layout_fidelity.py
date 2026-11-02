"""Round 7 (NSX generality test): layout fidelity DF of our drawings against the designers' own xschem drawings.

A thin wrapper around the round-5 metric: scripts/r5_layout_fidelity.py hardcodes the ALIGN annotation directory,
pair list and input decks, so this script repeats its scoring loop (n2s.designer_fidelity.load_reference /
layout_from_drawio / score, the same TERMS and table) with an annotation directory (written by
scripts/r7_nsx/annotate_from_sch.py) and the matching generation inputs (net membership for port sides).

What DF uses from an annotation (n2s.designer_fidelity, for a drawing WITH pin geometry, i.e. every generated one):
devices[].netlist_name + center, symmetry[].pairs + axis, ports[] with drawn_as == "pin_stub" (+ the deck's net
membership), net_presentation + rails. devices[].gate_side and source_toward are loaded but never reach DF (the
metric uses them only for pin-less layouts). So that these annotated fields are not silently ignored, this wrapper
also reports, OUTSIDE DF (DF stays the ALIGN-comparable number):
  gate_side_agree   share of the common MOS whose gate pin is on the same side of the symbol centre as in the
                    designer's drawing (left / right / top / bottom, same rule as annotate_from_sch._side);
  source_dir_agree  share of the common MOS whose drain -> source direction agrees (up / down / left / right), with
                    drain and source taken as the INPUT's terminals (by net): the framework may draw a MOS with
                    drain and source exchanged (electrically the same device), so the drawn terminal that carries
                    the input's source net is the source; a MOS whose drain and source are one net (a MOS capacitor)
                    has no channel direction and is skipped;
both evaluated in the left/right orientation that DF chose (`mirror_chosen`: a mirrored drawing swaps left/right).

Cells that the blinding guard refuses (r7common.blinding_refusal: frame cells and P0 drawings listed in
candidates.json) are not scored, even if an old annotation file is present.

usage: python scripts/r7_nsx/layout_fidelity.py --drawings DIR [--annotations <nsx>/annotations]
       [--inputs <nsx>/inputs] [--json OUT.json] [--md OUT.md]
DIR is a deliverables directory (<id>.drawio) or a run directory (al_<id>__<arm>__s0/selected.drawio).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "src", ROOT, ROOT / "scripts", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import r7common as R  # noqa: E402
from annotate_from_sch import _dir, _side  # noqa: E402  (the annotation's own orientation rules)
from r5_layout_fidelity import TERMS, drawing_of, fmt  # noqa: E402  (same terms, lookup and number format)

ORIENT = ("gate_side_agree", "source_dir_agree")
_SWAP = {"left": "right", "right": "left"}


def mos_terminal_nets(circuit) -> dict:
    """{device (lower case): (drain net, source net)} of the MOS of a circuit (lower-case names)."""
    return {d.name.lower(): (str(d.pins.get("d", "")).lower(), str(d.pins.get("s", "")).lower())
            for d in circuit.devices if d.kind in ("nmos", "pmos")}


def orientation_terms(gen, ref, mirrored: bool, drawn_nets: dict | None = None, input_nets: dict | None = None) -> dict:
    """Gate-side and drain->source agreement of the generated MOS with the annotation (not part of DF).
    drawn_nets / input_nets: {device: (drain net, source net)} of the drawing as drawn and of the generation input;
    with them the drawn terminals are re-assigned to the input's drain / source by net (see the module docstring)."""
    gs_hit = gs_n = sd_hit = sd_n = sd_skip = 0
    for d, want in ref.layout.gate_side.items():
        p, c = gen.pins.get(d), gen.centers.get(d)
        if not p or c is None or "g" not in p:
            continue
        got = _side(p["g"][0] - c[0], p["g"][1] - c[1])
        got = _SWAP.get(got, got) if mirrored else got
        gs_n += 1
        gs_hit += got == want
    for d, want in ref.layout.source_toward.items():
        p = gen.pins.get(d)
        if not p or "s" not in p or "d" not in p:
            continue
        pd_, ps_ = p["d"], p["s"]
        if drawn_nets is not None and input_nets is not None:
            dn, inn = drawn_nets.get(d), input_nets.get(d)
            if not dn or not inn or inn[0] == inn[1]:
                sd_skip += 1                      # unknown nets, or drain = source (no channel direction)
                continue
            if dn == inn[::-1]:
                pd_, ps_ = ps_, pd_               # drawn with drain and source exchanged
            elif dn != inn:
                sd_skip += 1
                continue
        got = _dir(ps_[0] - pd_[0], ps_[1] - pd_[1])
        got = _SWAP.get(got, got) if mirrored else got
        sd_n += 1
        sd_hit += got == want
    return {"gate_side_agree": gs_hit / gs_n if gs_n else None, "n_gate_side": gs_n,
            "source_dir_agree": sd_hit / sd_n if sd_n else None, "n_source_dir": sd_n, "n_source_dir_skipped": sd_skip}


def score_dir(d: Path, ann_dir: Path, inputs: Path) -> dict:
    from n2s.designer_fidelity import layout_from_drawio, load_reference, score
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.netlist import parse_top
    out = {}
    anns = sorted(ann_dir.glob("*.json"))
    refused = R.blinding_refusal([a.stem for a in anns])
    for a in anns:
        cid = a.stem
        if cid in refused:
            print(f"{cid}: not scored (blinding rule: {refused[cid]})", file=sys.stderr)
            continue
        p = drawing_of(d, cid)
        if p is None:
            out[cid] = None
            continue
        ref = load_reference(a, netlist=inputs / f"{cid}.sp")
        gen = layout_from_drawio(p, rails=ref.rails)
        s = score(gen, ref)
        out[cid] = {k: s.get(k) for k in TERMS + ("coverage", "n_common", "n_ref", "mirror_chosen", "pair_precision",
                                                  "label_tp", "label_fp", "label_fn", "n_ports_ref", "DF_strict")}
        deck = inputs / f"{cid}.sp"
        inp = parse_top(deck.read_text(encoding="utf-8"), deck.stem, profile="r3", title=False, file=str(deck),
                        base_dir=deck.parent)
        drawn, _ = extract(read_drawio(Path(p).read_text(encoding="utf-8"), Path(p).stem))
        out[cid].update(orientation_terms(gen, ref, bool(s.get("mirror_chosen")), mos_terminal_nets(drawn),
                                          mos_terminal_nets(inp)))
        raw = json.loads(a.read_text(encoding="utf-8"))
        out[cid]["n_ports_unscored_supply"] = sum(1 for q in raw.get("ports", []) if q.get("drawn_as") != "pin_stub")
        # round 7: a reference the frozen accept screen rejected (e.g. a label-only drawing) is scored but kept out of
        # the mean: it is not a layout the designer drew
        out[cid]["reference_accepted"] = (raw.get("reference_acceptance") or {}).get("accepted")
        out[cid]["drawing"] = str(p)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drawings", required=True)
    ap.add_argument("--annotations", default=str(R.NSX / "annotations"))
    ap.add_argument("--inputs", default=str(R.NSX / "inputs"))
    ap.add_argument("--json", default="")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    cur = score_dir(Path(a.drawings), Path(a.annotations), Path(a.inputs))
    lines = ["| cell | DF | " + " | ".join(TERMS[1:]) + " | coverage | gate side (not in DF) | drain->source (not in DF) |",
             "|---|" + "---|" * (len(TERMS) + 3)]
    vals, orient = [], {k: [] for k in ORIENT}
    for cid, s in cur.items():
        if s is None:
            lines.append(f"| {cid} | no drawing |" + " |" * (len(TERMS) + 2))
            continue
        if s.get("reference_accepted") is not False:
            vals.append(s["DF"])
        for k in ORIENT:
            if s.get(k) is not None:
                orient[k].append(s[k])
        rej = " (reference not accepted: not in the mean)" if s.get("reference_accepted") is False else ""
        lines.append(f"| {cid}{rej} | {fmt(s['DF'])} | " + " | ".join(fmt(s[k]) for k in TERMS[1:]) +
                     f" | {s['n_common']}/{s['n_ref']} | {fmt(s['gate_side_agree'])} | {fmt(s['source_dir_agree'])} |")
    n = len([v for v in vals if v is not None])
    mean = sum(v for v in vals if v is not None) / max(1, n)
    om = {k: (sum(v) / len(v) if v else None) for k, v in orient.items()}
    n_rej = sum(1 for s in cur.values() if s and s.get("reference_accepted") is False)
    lines.append(f"\n{n} cells scored ({n_rej} more with a rejected reference, not in the mean); mean DF {mean:.3f}; "
                 f"outside DF: mean gate-side agreement "
                 f"{fmt(om['gate_side_agree'])}, mean drain->source agreement {fmt(om['source_dir_agree'])}")
    lines.append("port_side scores signal ports only (drawn_as pin_stub); supply / ground ports are kept out, as in "
                 "the ALIGN annotations.")
    text = "\n".join(lines)
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps({"current": cur}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
