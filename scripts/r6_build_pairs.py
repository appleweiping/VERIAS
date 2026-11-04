"""Round 6: add the easier ALIGN pairs (simple primitives, medium circuits) to data/align_pairs.

Every pair is an OFFICIAL drawing plus the OFFICIAL netlist it depicts, both read from the ALIGN-public git history
(a local clone given with --align; read only, nothing in it is executed). Files are copied byte for byte (git blob ids
checked); a drawing that is one cell of a larger figure is stored as the crop of that cell (crop box recorded); the
generation input is built from a recipe (scripts/align_pairs_inputs.py) and every edit is listed with its reason.

The correspondence of each pair (devices and every connection) was traced by two independent agents and adversarially
checked; refine-logs/round6/PAIRS.md records the verdicts and the notes repeated in the recipes below.

usage: python scripts/r6_build_pairs.py --align /path/to/ALIGN-public [--align2019 /path/to/2019-01-ALIGN] [--dry-run]
Then: python scripts/align_pairs_inputs.py (builds data/align_pairs/inputs/<id>.sp for every pair).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "data/align_pairs"

HEAD = "8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18"          # the dataset commit of every round-5 pair
OLD = "b143b125feaf28bec8b5c5b7e44613190744d10c"           # 2020-11-19: primitive names as printed in the figure
FIG = "docs/sphinx_docs/source/images/primitives.png"     # added at d68c801b (2021-11-16), unchanged at HEAD
TPL = "align/config/basic_template.sp"
VLOG = "examples/cascode_current_mirror_ota/cascode_current_mirror_ota.v"

PRIM_WHY = ("one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by "
            "docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template")

# (id, figure row label, crop box [x0, y0, x1, y1) in primitives.png, (commit, file), cell, notes)
PRIMITIVES = [
    ("prim_switch", "Switch", [299, 56, 406, 171], (HEAD, TPL), "NMOS_S",
     "single NMOS, bulk tied to its source; the figure draws a three-terminal symbol without a polarity mark"),
    ("prim_dcl", "Diode-connected load (DCL)", [299, 175, 406, 290], (HEAD, TPL), "DCL_NMOS_S",
     "gate tied to drain, bulk to source"),
    ("prim_dp", "Differential pair (DP)", [265, 295, 508, 407], (HEAD, TPL), "DP_NMOS",
     "common source S is the bottom wire (no outgoing lead in the figure)"),
    ("prim_ccp_s", "Cross-coupled pair (CCP_S)", [288, 412, 489, 527], (HEAD, TPL), "CCP_NMOS",
     "joined sources; the figure uses the pre-2021 template names (_S = shared source: 2020 CCP_NMOS_S = today's CCP_NMOS)"),
    ("prim_ccp", "Cross-coupled pair1 (CCP)", [288, 531, 488, 646], (OLD, TPL), "CCP_NMOS",
     "separate sources, each bulk on its own source: the 2020 template CCP_NMOS, named as the figure names it "
     "(today's only separate-source variant, CCP_S_NMOS_B, adds a bulk pin the figure does not draw)"),
    ("prim_cm", "Current mirror (CM)", [288, 657, 488, 765], (HEAD, TPL), "SCM_NMOS", ""),
    ("prim_cmfb", "Current mirror1 (CMFB)", [288, 770, 488, 881], (HEAD, VLOG), "CMFB_NMOS",
     "no active SPICE template exists (a commented-out one with a floating bulk is in the 2020-2021 history); the "
     "official definition used is the structural Verilog module CMFB_NMOS of the "
     "cascode current-mirror OTA example, its primitives (DCL_NMOS, Switch_NMOS = today's DCL_NMOS_S, NMOS_S) "
     "expanded with their official template bodies"),
    ("prim_cmc", "Differential load (CMC)", [926, 56, 1121, 159], (HEAD, TPL), "CMC_S_NMOS",
     "separate sources; the figure uses the pre-2021 template names (2020 CMC_NMOS = today's CMC_S_NMOS)"),
    ("prim_cmc_s", "Current mirror load (CMC_S)", [926, 175, 1121, 274], (HEAD, TPL), "CMC_NMOS",
     "joined sources; the figure uses the pre-2021 template names (_S = shared source: 2020 CMC_NMOS_S = today's "
     "CMC_NMOS)"),
    ("prim_ls", "Level shifter (LS)", [924, 414, 1119, 518], (OLD, TPL), "LS_NMOS",
     "the 2020 template LS_NMOS, named as the figure names it (today's LS_S_NMOS_B adds a bulk pin the figure does "
     "not draw)"),
    ("prim_dummy", "Dummy", [950, 532, 1050, 624], (HEAD, TPL), "DUMMY1_NMOS_S",
     "every terminal on one net; the figure joins the gate lead to the drain-source loop by a crossing WITHOUT a "
     "junction dot (the figure draws no junction dots at all; read as a non-connection the drawing equals the decap "
     "row): an ambiguity of the official drawing. The rows Dummy / Dummy1 correspond to DUMMY1_NMOS_S / DUMMY_NMOS_S"),
    ("prim_dummy1", "Dummy1", [943, 650, 1043, 756], (HEAD, TPL), "DUMMY_NMOS_S",
     "gate tied to source, drain free (row Dummy1 = template DUMMY_NMOS_S)"),
    ("prim_decap", "Decoupling cap (decap)", [919, 768, 1050, 869], (HEAD, TPL), "DCAP_NMOS",
     "drain and source joined, gate free"),
]
# Primitives of the figure WITHOUT an official netlist (reported, not added): the cascode pair (CP) - no template
# with two series MOS and separate gates exists in any ALIGN-public revision.

# medium: a second official drawing of a netlist that is already a pair (its generation recipe reused unchanged)
# (id, existing pair, image path at HEAD, notes)
MEDIUM = [
    ("cdb_lfa_comparator_clocked_alt", "cdb_lfa_comparator_clocked",
     "CircuitsDatabase/Sized_Netlists/Low_frequency_analog/Comparator_clocked/image.PNG",
     "the folder's README illustration: a clean redraw of the same 12 MOS + 2 NOR cell (the other official drawing, "
     "Schematic.PNG, is a Virtuoso screenshot)"),
]
# Not added (the drawing does not depict its netlist): Comparator_not_clocked/image.PNG omits M20 (the latch tail),
# leaves M9 not diode-connected and breaks net13 (the M12/M13 drains never reach the M18/M19 gates).

# medium, from the 2019 ALIGN design database (github.com/ALIGN-analoglayout/2019-01-ALIGN, BSD-3-Clause), given with
# --align2019: the telescopic OTA (subckt cascode_current_mirror_ota) of the 2018 switched-capacitor-filter testcase,
# drawn twice (a Visio figure, shipped as a PDF whose crop box selects the OTA; a Virtuoso screenshot)
A2019 = "931263cec2efc05d58657af9ecca88ae0040c3a5"
SCF = "Design Database/Testcases/Switched Capacitor Filter/switched_capacitor_filter_2018_10_09"
OTA_RECIPE = {"kind": "cell", "cell": "cascode_current_mirror_ota", "name": "cascode_current_mirror_ota",
              "ports": ["vbiasn", "vbiasp1", "vbiasp2", "vinn", "vinp", "voutn", "voutp"], "globals": ["vdd!"],
              "official_kind": "transistor-level",
              "why": "the OTA subckt of the testcase netlist (the testbench around it is not drawn); vdd! global, "
                     "node 0 ground; the bias current I3 = idc (a testbench .PARAM, kept as written)"}
MEDIUM_2019 = [
    ("a2019_telescopic_ota_visio",
     "Design Database/Testcases/OTA/ota_2018_12_06/Circuit Description/Switched_capacitor_filter_ota.pdf",
     "the Visio figure of the testcase description (rendered from the PDF crop box). The same drawing is the official "
     "drawing of pair cdb_lfa_fully_differential_telescopic_ota, whose ALIGN-public netlist differs from it (tail gate, "
     "extra c2 / c3, no current source); this netlist matches it exactly"),
    ("a2019_telescopic_ota_virtuoso", f"{SCF}/Telescopic OTA/schematic_ota.PNG",
     "a Virtuoso screenshot (4-terminal symbols, explicit bulk ties; the M2 bulk-to-ground connection is drawn only "
     "as a flight line)"),
]


def git(align: Path, *args) -> bytes:
    return subprocess.run(["git", "-C", str(align), *args], check=True, capture_output=True).stdout


def blob(align: Path, commit: str, path: str) -> tuple:
    oid = git(align, "rev-parse", f"{commit}:{path}").decode().strip()
    data = git(align, "cat-file", "blob", oid)
    return oid, data


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--align", required=True, help="local clone of ALIGN-public (read only)")
    ap.add_argument("--align2019", default="", help="local clone of 2019-01-ALIGN (read only), for the medium OTA pairs")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    align = Path(a.align)
    from PIL import Image
    man = json.loads((PAIRS / "manifest.json").read_text(encoding="utf-8"))
    rec = json.loads((PAIRS / "inputs.json").read_text(encoding="utf-8"))
    have_m = {p["id"] for p in man["pairs"]}
    have_r = {p["id"] for p in rec["pairs"]}
    fig_oid, fig = blob(align, HEAD, FIG)
    img = Image.open(io.BytesIO(fig))
    for cid, label, crop, (commit, path), cell, notes in PRIMITIVES:
        d = PAIRS / cid
        oid, data = blob(align, commit, path)
        stem = Path(path).stem + ("" if commit == HEAD else f"_{commit[:8]}") + Path(path).suffix
        cut = img.crop(tuple(crop))
        buf = io.BytesIO()
        cut.save(buf, format="PNG")
        png = buf.getvalue()
        entry = {
            "id": cid, "tier": "simple", "source_dir": str(Path(path).parent),
            "primary_netlist": stem, "primary_reason": f"official template of the primitive '{label}'",
            "label": label,
            "images": [{"file": "official.png", "source": FIG, "commit": HEAD, "blob": fig_oid, "sha256": sha(fig),
                        "crop": crop, "crop_sha256": sha(png)}],
            "netlists": [{"file": stem, "source": path, "commit": commit, "blob": oid, "sha256": sha(data)}],
        }
        recipe = {"id": cid, "tier": "simple", "source": stem,
                  "kind": "verilog_module" if path.endswith(".v") else "template", "cell": cell,
                  "official": "official.png", "official_kind": "transistor-level (primitive)",
                  "why": PRIM_WHY, "notes": f"figure row '{label}'" + (f"; {notes}" if notes else "")}
        if path.endswith(".v"):
            # the module's primitives by their 2021 names -> today's template of the same body (basic_template.sp)
            recipe.update(templates="basic_template.sp",
                          rename={"DCL_NMOS": "DCL_NMOS_S", "Switch_NMOS": "NMOS_S"})
            t_oid, t_data = blob(align, HEAD, TPL)
            entry["netlists"].append({"file": "basic_template.sp", "source": TPL, "commit": HEAD, "blob": t_oid,
                                      "sha256": sha(t_data)})
        print(cid, cell, path, commit[:8], oid[:8], crop)
        if a.dry_run:
            continue
        d.mkdir(parents=True, exist_ok=True)
        (d / stem).write_bytes(data)
        (d / "official.png").write_bytes(png)
        if path.endswith(".v"):
            (d / "basic_template.sp").write_bytes(t_data)
        if cid in have_m:
            man["pairs"] = [entry if p["id"] == cid else p for p in man["pairs"]]
        else:
            man["pairs"].append(entry)
        if cid in have_r:
            rec["pairs"] = [recipe if p["id"] == cid else p for p in rec["pairs"]]
        else:
            rec["pairs"].append(recipe)
    for cid, base, img_path, notes in MEDIUM:
        b_man = next(p for p in man["pairs"] if p["id"] == base)
        b_rec = next(p for p in rec["pairs"] if p["id"] == base)
        n0 = b_man["netlists"][0]
        oid, data = blob(align, HEAD, n0["source"])
        assert oid == n0["blob"], (cid, oid, n0["blob"])
        i_oid, img_bytes = blob(align, HEAD, img_path)
        entry = {"id": cid, "tier": "medium", "source_dir": b_man["source_dir"], "primary_netlist": n0["file"],
                 "primary_reason": f"the netlist of pair {base}", "alt_of": base,
                 "images": [{"file": Path(img_path).name, "source": img_path, "commit": HEAD, "blob": i_oid,
                             "sha256": sha(img_bytes)}],
                 "netlists": [dict(n0, commit=HEAD, sha256=sha(data))]}      # the git blob as written here
        recipe = dict(b_rec, id=cid, tier="medium", official=Path(img_path).name,
                      notes=(b_rec.get("notes", "") + "; " if b_rec.get("notes") else "") + notes)
        print(cid, base, img_path, i_oid[:8])
        if a.dry_run:
            continue
        d = PAIRS / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / n0["file"]).write_bytes(data)
        (d / Path(img_path).name).write_bytes(img_bytes)
        man["pairs"] = [p for p in man["pairs"] if p["id"] != cid] + [entry]
        rec["pairs"] = [p for p in rec["pairs"] if p["id"] != cid] + [recipe]
    if a.align2019:
        a19 = Path(a.align2019)
        n_path = f"{SCF}/Netlist/netlist"
        n_oid, n_data = blob(a19, A2019, n_path)
        for cid, img_path, notes in MEDIUM_2019:
            i_oid, img_bytes = blob(a19, A2019, img_path)
            files = {"netlist": n_data}
            images = [{"file": Path(img_path).name, "source": img_path, "commit": A2019, "blob": i_oid,
                       "sha256": sha(img_bytes), "repo": "https://github.com/ALIGN-analoglayout/2019-01-ALIGN"}]
            official = Path(img_path).name
            if img_path.endswith(".pdf"):
                import tempfile
                with tempfile.TemporaryDirectory() as td:
                    (Path(td) / "f.pdf").write_bytes(img_bytes)
                    subprocess.run(["pdftoppm", "-cropbox", "-r", "150", "-png", "-singlefile", str(Path(td) / "f.pdf"),
                                    str(Path(td) / "page")], check=True)
                    png = (Path(td) / "page.png").read_bytes()
                files["official.png"] = png
                images[0]["render"] = "pdftoppm -cropbox -r 150 -png -singlefile (page 1)"
                images[0]["render_sha256"] = sha(png)
                official = "official.png"
            entry = {"id": cid, "tier": "medium", "source_dir": SCF, "primary_netlist": "netlist",
                     "primary_reason": "the testcase netlist that defines the drawn OTA cell",
                     "repo": "https://github.com/ALIGN-analoglayout/2019-01-ALIGN", "images": images,
                     "netlists": [{"file": "netlist", "source": n_path, "commit": A2019, "blob": n_oid,
                                   "sha256": sha(n_data), "repo": "https://github.com/ALIGN-analoglayout/2019-01-ALIGN"}]}
            recipe = dict(OTA_RECIPE, id=cid, tier="medium", source="netlist", official=official, notes=notes)
            print(cid, img_path[-50:], i_oid[:8])
            if a.dry_run:
                continue
            d = PAIRS / cid
            d.mkdir(parents=True, exist_ok=True)
            (d / "netlist").write_bytes(n_data)
            (d / Path(img_path).name).write_bytes(img_bytes)
            if "official.png" in files:
                (d / "official.png").write_bytes(files["official.png"])
            man["pairs"] = [p for p in man["pairs"] if p["id"] != cid] + [entry]
            rec["pairs"] = [p for p in rec["pairs"] if p["id"] != cid] + [recipe]
    if not a.dry_run:
        (PAIRS / "manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
        (PAIRS / "inputs.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
