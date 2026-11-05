"""Round 4: export the selected drawings of one arm as named, verified deliverables.

For every circuit, the selected drawing of the job (<run>/<cid>__<arm-tag>__s<seed>) goes through the production
display copy `n2s.junctions.write_presentation` (verified common-source bus cleanup, junction dots, junction name
labels and node names for every other internal net), is re-verified from its saved bytes by `n2s.reverify` against
the original deck (including the node-name check), and is checked independently by `scripts/r4_native_lvs.py`
(xschem + Netgen vs the original deck + name-bound comparison). Writes <out>/<circuit>.{drawio,svg,png,json} and
<out>/MANIFEST.json.

usage: python scripts/r4_export_deliverables.py --run RUN --arm-suffix rules --seed 0 --out DIR
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def read_selected(jd: Path, row: dict, circuit):
    """Read the final drawing, or explicitly reconstruct and recheck a legacy selection.

    Electrical equivalence alone cannot establish which of two reflected drawings was selected. Check the saved
    final geometry against the candidate and the recorded normalization decision as well.
    """
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.pipeline import evaluate
    from probe.m3.drawing import _visibility_regressions, mirror_schematic

    if type(row.get("dir_mirrored")) is not bool or type(row.get("dir_ok")) is not bool:
        raise ValueError("Selection lacks an explicit direction-normalization decision")
    mirrored = row["dir_mirrored"]
    if mirrored and not row["dir_ok"]:
        raise ValueError("Selection records a mirror without successful direction normalization")
    candidate_path = jd / f"cand_{row['selected_idx']:03d}.drawio"
    candidate = read_drawio(candidate_path.read_text(encoding="utf-8"), row["cid"])
    expected = mirror_schematic(candidate) if mirrored else candidate
    # The writer keeps annotation text upright, so compare the actual emitted representation of the transform.
    expected = read_drawio(to_drawio(expected, cfg=profile("r3")), row["cid"])
    artifact = row.get("selected_artifact")
    body_report = None
    normalized_path = None
    resolved = row.get("direction_frame") == "resolved_actual"
    resolved_provenance = {}
    def same(a, b):
        return all(getattr(a, field) == getattr(b, field)
                   for field in ("insts", "wires", "dots", "containers", "hports", "header"))
    if "selected_artifact" in row:
        base = {"file": "selected.drawio", "candidate_idx": row["selected_idx"],
                "candidate_file": candidate_path.name, "direction_mirrored": mirrored}
        additional = {"normalized_file", "normalized_sha256"}
        if resolved:
            additional |= {"direction_frame", "final_sha256", "DCO_artifact_sha256"}
        if not isinstance(artifact, dict) or any(artifact.get(k) != v for k, v in base.items()) or \
                set(artifact) - set(base) - additional:
            raise ValueError("Selected-artifact provenance disagrees with the selected candidate or direction")
        if resolved:
            if (type(row.get("selected_idx")) is not int or row["selected_idx"] < 0 or
                    type(artifact.get("candidate_idx")) is not int or
                    type(artifact.get("direction_mirrored")) is not bool):
                raise ValueError("Resolved selection has an invalid candidate index/direction")
            execution = row.get("execution_config")
            if not isinstance(execution, dict):
                raise ValueError("Resolved selection lacks its execution context")
            if (artifact.get("direction_frame") != "resolved_actual" or
                    any(execution.get(k) != v for k, v in
                        {"profile": "r3", "writer": "object", "gate": "cert"}.items())):
                raise ValueError("Resolved selection lacks its supported execution/frame binding")
            # These are the actual fields emitted by persist_selection. Bind
            # every physical frame, rather than merely accepting new keys.
            def checked_hash(path, expected_hashes, label):
                data = path.read_bytes()
                actual_hash = hashlib.sha256(data).hexdigest()
                if any(value != actual_hash for value in expected_hashes):
                    raise ValueError(f"Resolved {label} artifact hash disagrees with provenance")
                return data, actual_hash

            manifest = json.loads((jd / "candidates.json").read_text(encoding="utf-8"))
            if (not isinstance(manifest, list) or
                    any(not isinstance(c, dict) or type(c.get("idx")) is not int for c in manifest) or
                    len({c["idx"] for c in manifest}) != len(manifest)):
                raise ValueError("Resolved candidate inventory is invalid or ambiguous")
            matches = [c for c in manifest if c["idx"] == row["selected_idx"]]
            if len(matches) != 1:
                raise ValueError("Resolved selected candidate record is missing")
            selected = matches[0]
            metrics = selected.get("accepted_metrics")
            if (selected.get("direction_frame") != "resolved_actual" or
                    selected.get("DCO_frame") != "selection_accepted" or not isinstance(metrics, dict) or
                    metrics.get("verified") is not True):
                raise ValueError("Resolved candidate lacks a verified accepted-frame record")
            checked_hash(candidate_path, [row.get("raw_candidate_sha256"), selected.get("sha256"),
                                          selected.get("raw_sha256")], "raw")
            accepted_file = f"cand_{row['selected_idx']:03d}.accepted.drawio"
            if selected.get("accepted_file") != accepted_file or artifact.get("normalized_file") != "selected_normalized.drawio":
                raise ValueError("Resolved accepted/normalized artifact path disagrees with candidate")
            accepted, accepted_hash = checked_hash(jd / accepted_file,
                [selected.get("DCO_artifact_sha256"), row.get("DCO_artifact_sha256"),
                 row.get("selection_artifact_sha256"), artifact.get("DCO_artifact_sha256"),
                 artifact.get("normalized_sha256")], "accepted")
            normalized, _ = checked_hash(jd / artifact["normalized_file"], [accepted_hash], "normalized")
            if normalized != accepted:
                raise ValueError("Resolved normalized bytes differ from the accepted view")
            _, final_hash = checked_hash(jd / artifact["file"],
                [artifact.get("final_sha256"), row.get("final_artifact_sha256")], "final")
            direction = selected.get("accepted_direction") or {}
            if (not isinstance(direction, dict) or type(direction.get("mirrored")) is not bool or type(direction.get("norm_ok")) is not bool or
                    type(direction.get("applied")) is not bool or direction["mirrored"] != mirrored or
                    direction["norm_ok"] != row["dir_ok"] or direction["applied"] != mirrored):
                raise ValueError("Resolved accepted direction disagrees with the selected flags")
            if mirrored and direction.get("requested") is not True:
                raise ValueError("Resolved applied reflection was not requested")
            if direction.get("before_sha256") is not None:
                checked_hash(candidate_path, [direction["before_sha256"]], "direction parent")
            if mirrored and direction.get("after_sha256") != accepted_hash:
                raise ValueError("Resolved applied reflection hash disagrees with the accepted view")
            resolved_provenance = {"direction_frame": "resolved_actual", "accepted_sha256": accepted_hash,
                                   "final_sha256": final_hash, "source_accepted_drawing": str(jd / accepted_file)}
        src = jd / artifact["file"]
        sch = read_drawio(src.read_text(encoding="utf-8"), row["cid"])
        normalized = expected
        if "normalized_file" in artifact or "normalized_sha256" in artifact:
            if artifact.get("normalized_file") != "selected_normalized.drawio":
                raise ValueError("Invalid selected normalization snapshot path")
            normalized_path = jd / artifact["normalized_file"]
            data = normalized_path.read_bytes()
            if hashlib.sha256(data).hexdigest() != artifact.get("normalized_sha256"):
                raise ValueError("Saved normalization snapshot hash disagrees with provenance")
            normalized = read_drawio(data.decode("utf-8"), row["cid"])
            if not same(normalized, expected):
                raise ValueError("Saved normalization snapshot differs from candidate and authorized mirror")
        if (row.get("body_tie_final") or {}).get("applied"):
            if normalized_path is None:
                raise ValueError("Body final transform lacks an independently saved normalization snapshot")
            from probe.m3.designer_search import validate_body_transform
            from verify_align_ngspice import compare_pin_fidelity
            from n2s.extract import extract
            body_report = validate_body_transform(circuit, normalized, sch)
            for saved in (normalized, sch):
                extracted, _ = extract(saved, circuit.name, naming="r3", ir="canon",
                                       **({"net_aliases": circuit.interface.aliases, "net_alias_dialect": circuit.dialect}
                                          if circuit.interface.aliases else {}))
                fidelity = compare_pin_fidelity(circuit, extracted)
                if fidelity["status"] != "passed":
                    raise ValueError("Body final saved-file literal pin/attribute fidelity failed: " + str(fidelity["issues"]))
            before = evaluate(circuit, normalized, cfg=profile("r3"))
            after = evaluate(circuit, sch, cfg=profile("r3"))
            if not before["verified"] or not after["verified"] or _visibility_regressions(before, after):
                raise ValueError("Saved body final transform failed production or visibility gate")
        elif not same(sch, normalized):
            raise ValueError("Saved final drawing does not match the selected candidate and direction decision")
        origin = "saved_final"
    else:
        if resolved:
            raise ValueError("Resolved selection lacks actual saved-artifact provenance")
        if (row.get("body_tie_final") or {}).get("applied"):
            raise ValueError("Legacy body final has no saved selection/normalization binding")
        src, sch = candidate_path, expected
        origin = "legacy_mirror_reconstruction" if mirrored else "legacy_candidate"
    actual = evaluate(circuit, sch, cfg=profile("r3"))
    if not actual["verified"]:
        raise ValueError("Final selected drawing failed saved-file electrical verification")
    if mirrored:
        before = evaluate(circuit, candidate, cfg=profile("r3"))
        if _visibility_regressions(before, evaluate(circuit, expected, cfg=profile("r3"))):
            raise ValueError("Final selected mirror introduces a saved-file visibility regression")
    return sch, {"source_drawing": str(src), "source_candidate_drawing": str(candidate_path),
                 "source_selection": origin, "selected_idx": row["selected_idx"],
                 "direction_mirrored": mirrored, **resolved_provenance, **({"body_transform": body_report,
                 "source_normalized_drawing": str(normalized_path)} if body_report is not None else {})}


def main():
    import cairosvg
    from n2s.junctions import write_presentation
    from n2s.reverify import reverify
    from r4_native_lvs import check
    from run_align_deepseek import load_item
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arm-suffix", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--inputs", default=str(FV4 / "inputs"), help="folder of the original decks (<circuit>.sp)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for jd in sorted(p for p in Path(a.run).iterdir() if (p / "row.json").exists()):
        row = json.loads((jd / "row.json").read_text(encoding="utf-8"))
        if not str(row.get("arm", "")).endswith(a.arm_suffix) or int(row["seed"]) != a.seed:
            continue
        cid = row["cid"]
        name = cid.removeprefix("al_")
        deck = Path(a.inputs) / f"{name}.sp"
        c = load_item(deck)["circuit"]
        provenance = {"source_drawing": str(jd / "selected.drawio" if "selected_artifact" in row else
                                           jd / f"cand_{row['selected_idx']:03d}.drawio"),
                      "selected_idx": row["selected_idx"]}
        dst = out / f"{name}.drawio"
        try:
            sch, provenance = read_selected(jd, row, c)
            rep = write_presentation(c, sch, dst)
        except (ValueError, OSError) as e:  # missing/inconsistent/uncertified selection: no deliverable, recorded
            rec = {"circuit": name, "arm": row["arm"], "seed": a.seed, **provenance,
                   "n_devices": len(c.devices), "presentation_ok": False, "verified": False,
                   "reverify_verified": False, "native_name_bound": False, "error": f"{type(e).__name__}: {e}",
                   "selected_verified": row.get("verified")}
            manifest.append(rec)
            print(json.dumps(rec), flush=True)
            continue
        rv = reverify(str(dst), source=str(deck))
        svg = dst.with_suffix(".svg")
        cairosvg.svg2png(url=str(svg), write_to=str(dst.with_suffix(".png")), output_width=1400,
                         background_color="white")
        try:
            nat = check(str(dst), cid, out / "native", deck=deck)
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            nat = {"xschem": "EXCEPTION", "error": f"{type(e).__name__}: {e}"}
        strict_native = None
        if provenance.get("body_transform") is not None:
            from verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed
            try:
                strict_native = verify_saved_drawing(c, dst, source_deck=deck.read_text(encoding="utf-8"),
                                                    top=c.name, out_dir=out / "native_strict" / name)
                strict_ok = (strict_native["drawing"]["status"] == "passed" and
                             required_structural_checks_passed(strict_native))
            except Exception as e:
                strict_native = {"error": f"{type(e).__name__}: {e}"}
                strict_ok = False
        else:
            strict_ok = True
        rec = {"circuit": name, "arm": row["arm"], "seed": a.seed, **provenance,
               "n_devices": len(c.devices),
               "presentation_ok": bool(rep["presentation_ok"] and strict_ok),
               "verified": bool(rep["after"]["verified"] and strict_ok),
               "body_final_native": strict_native,
               "visible_full": rep["after"]["visible_full"],
               "node_names": len((rep.get("node_names") or {}).get("placed", {})),
               "node_names_unplaced": (rep.get("node_names") or {}).get("unplaced", []),
               "junction_names": len((rep.get("annotation") or {}).get("added_names", [])),
               "reverify_verified": rv.verified, "reverify_issues": sorted({i.code for i in rv.issues}),
               "native_netgen": nat.get("verdict_original_deck"), "native_name_bound": nat.get("name_bound_ok"),
               "sha256": hashlib.sha256(dst.read_bytes()).hexdigest()}
        manifest.append(rec)
        print(json.dumps(rec), flush=True)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    ok = sum(bool(r["presentation_ok"] and r["reverify_verified"] and r["native_name_bound"]) for r in manifest)
    ok2 = sum(bool(r["presentation_ok"] and r["reverify_verified"]) for r in manifest)
    print(f"{ok2}/{len(manifest)} deliverables verified and reverified; {ok} also independently name-bound "
          f"(the independent check needs xschem + Netgen)")


if __name__ == "__main__":
    main()
