"""Example gallery: input netlists + ANCHOR schematics (editable .drawio + PNG) next to Weave / ELK.

Run on the server from the dev dir:  python scripts/make_gallery.py --out ../examples_out
then export PNGs with draw.io itself:  bash scripts/drawio_export.sh ../examples_out/_drawio ../examples_out/_png png 1.5
and rerun with --readme to write README.md once the PNGs exist.
Examples are chosen by rule, not by hand: per AnalogGenie tier the circuit whose ANCHOR-vs-Weave crossing reduction
is the median of that tier (a typical case), plus fixed real ALIGN designs and one human-drawn LTspice circuit.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s import datasets  # noqa: E402
from n2s.drawio import to_drawio  # noqa: E402

RUNS = Path("../runs")
TIERS = ["S(<=10)", "M(11-25)", "L(26-45)", "XL(>45)"]
ALIGN_IDS = ["al_cascode_current_mirror_ota", "al_five_transistor_ota", "al_high_speed_comparator",
             "al_switched_capacitor_filter", "al_telescopic_ota_with_bias"]
OURS = "agent_labels"          # round 2 final configuration (refine-logs/SELECTION.md)
METHODS = [(OURS, "ANCHOR (ours)"), ("weave", "Weave"), ("elk", "ELK")]


def load(run):
    p = RUNS / run / "results_rescored.jsonl"
    if not p.exists():
        p = RUNS / run / "results.jsonl"
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    best = {}
    for r in rows:
        if r.get("model") not in ("-", "claude-sonnet-5", None):
            continue
        k = (r["id"], r["method"])
        if k not in best or "error" in best[k] or "error" not in r:
            best[k] = r
    return best


def pick_ag(best):
    out = []
    for t in TIERS:
        cand = []
        for (cid, m), r in best.items():
            if m != OURS or r.get("tier") != t or not r.get("exact_nobulk"):
                continue
            w = best.get((cid, "weave"))
            if w and w.get("exact_nobulk"):
                cand.append((w["crossings"] - r["crossings"], cid))
        cand.sort()
        if cand:
            out.append(cand[len(cand) // 2][1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../examples_out")
    ap.add_argument("--readme", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    (out / "_drawio").mkdir(parents=True, exist_ok=True)
    AG, AL, LT = load("A3_test"), load("A3_align"), load("D3_lt")      # held-out AG, ALIGN, LTspice (round 2)
    items = {it["id"]: it for it in datasets.analoggenie()}
    items.update({it["id"]: it for it in datasets.align()})
    lt_items = {it["id"]: it for it in datasets.circuits_ltspice()}
    plan = [("A3_test", AG, cid, "AnalogGenie (held-out)") for cid in pick_ag(AG)]
    plan += [("A3_align", AL, cid, "ALIGN (real design)") for cid in ALIGN_IDS if (cid, OURS) in AL]
    lt_ok = sorted(cid for (cid, m), r in LT.items() if m == OURS and r.get("exact_nobulk") and r.get("n_dev", 0) >= 6)
    if lt_ok:
        plan.append(("D3_lt", LT, lt_ok[len(lt_ok) // 2], "Circuits-LTSpice (human reference)"))
    manifest = []
    for run, best, cid, src in plan:
        d = out / cid
        d.mkdir(exist_ok=True)
        it = items.get(cid) or lt_items.get(cid)
        if it is not None:
            (d / "netlist.sp").write_text(it["circuit"].to_spice() + "\n", encoding="utf-8")
        if cid.startswith("al_"):
            orig = datasets.ALIGN_DIR / (cid[3:] + ".sp")
            if orig.exists():
                shutil.copy(orig, d / "netlist_original_hierarchical.sp")
        entry = {"id": cid, "source": src, "run": run, "methods": []}
        for m, lab in METHODS:
            r = best.get((cid, m))
            f = sorted((RUNS / run / "artifacts").glob(f"{cid}__{m}__*.drawio"))
            if not r or not f:
                continue
            tag = "anchor" if m == OURS else m
            shutil.copy(f[0], d / f"{tag}.drawio")
            shutil.copy(f[0], out / "_drawio" / f"{cid}__{tag}.drawio")
            entry["methods"].append({"method": lab, "file": tag, "n_dev": r.get("n_dev"), "exact": bool(r.get("exact_nobulk")),
                                     "crossings": r.get("crossings"), "bends": r.get("bends"),
                                     "labels": r.get("label_wire_syms")})
        if run == "D3_lt" and it is not None:
            (d / "human.drawio").write_text(to_drawio(it["ref_schematic"]), encoding="utf-8")
            shutil.copy(d / "human.drawio", out / "_drawio" / f"{cid}__human.drawio")
            entry["methods"].append({"method": "Human drawing (reference)", "file": "human"})
        manifest.append(entry)
        print(cid, [(x["method"], x.get("crossings")) for x in entry["methods"]])
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    if a.readme:
        write_readme(out, manifest)


def write_readme(out, manifest):
    for p in (out / "_png").glob("*.png"):     # draw.io export names: <cid>__<tag>.png
        cid, tag = p.stem.split("__", 1)
        if (out / cid).is_dir():
            shutil.copy(p, out / cid / f"{tag}.png")
    L = ["# Example gallery: SPICE netlist → schematic", "",
         "Each folder holds the **input netlist** (`netlist.sp`), the schematic generated by **ANCHOR** "
         "(`anchor.drawio`, an editable diagrams.net file, opens at https://app.diagrams.net via *File → Open from → Device*), "
         "a PNG exported by draw.io itself (`anchor.png`), and the same circuit drawn by the Weave and ELK baselines for comparison. "
         "Every ANCHOR drawing was re-read from the file and verified graph-isomorphic to the netlist, with every named port shown.", "",
         "Round 2 (final configuration): the LLM decides only which nets are drawn as labels; placement and routing are the "
         "rule-based engine. AnalogGenie examples come from the **held-out** set (never used for development), one per size "
         "tier, chosen by a fixed rule (the circuit with the median ANCHOR-vs-Weave crossing reduction of its tier, i.e. a "
         "typical case); ALIGN designs are fixed (the first is Fig. 1 of the paper). Weave outputs LTspice `.asc`; we convert "
         "it to draw.io without changing geometry, add the junction dots LTspice would show and one name label per port net "
         "(Weave draws none), so all methods are rendered by the same tool. Metrics: crossings = wire crossings without a "
         "junction dot; bends = wire bends; label symbols = labels on nets drawn with label pairs instead of a wire.", ""]
    for e in manifest:
        n = next((m["n_dev"] for m in e["methods"] if m.get("n_dev")), "?")
        L += [f"## `{e['id']}` — {e['source']}, {n} devices", "",
              f"Netlist: [`{e['id']}/netlist.sp`]({e['id']}/netlist.sp)", ""]
        L.append("| method | exact | crossings | bends | label symbols | files |")
        L.append("|---|---|---|---|---|---|")
        for m in e["methods"]:
            if "exact" in m:
                L.append(f"| {m['method']} | {'✓' if m['exact'] else '✗'} | {m['crossings']} | {m['bends']} | {m.get('labels', '')} | "
                         f"[drawio]({e['id']}/{m['file']}.drawio) · [png]({e['id']}/{m['file']}.png) |")
            else:
                L.append(f"| {m['method']} | — | — | — | — | [drawio]({e['id']}/{m['file']}.drawio) · [png]({e['id']}/{m['file']}.png) |")
        L.append("")
        L.append(f"**ANCHOR (ours):**\n\n<img src=\"{e['id']}/anchor.png\" width=\"720\">\n")
        others = [m for m in e["methods"] if m["file"] != "anchor"]
        if others:
            L.append("<details><summary>Baselines / reference</summary>\n")
            for m in others:
                L.append(f"**{m['method']}:**\n\n<img src=\"{e['id']}/{m['file']}.png\" width=\"720\">\n")
            L.append("</details>\n")
    (out / "README.md").write_text("\n".join(L), encoding="utf-8")
    print("wrote", out / "README.md")


if __name__ == "__main__":
    main()
