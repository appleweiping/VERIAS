"""Collect the ALIGN-public "netlist + designer schematic" pairs into data/align_pairs/.

Sources (ALIGN-public, pinned commit in the manifest):
  * examples/<design>/  that ship a schematic image (6 designs)
  * CircuitsDatabase/Sized_Netlists/<category>/<circuit>/  (netlist next to Schematic.* image)
  * CircuitsDatabase/Generalized_Testbenches/.../dut/  (<name>.sp next to <name>.png)

Every pair gets a folder with the original files copied byte for byte, plus manifest.json at the top
(source paths, git blob ids, sha256, the netlist chosen as primary and why). Nothing is edited.

  python scripts/align_pairs_build.py --align E:/DAC_ANCHOR/refs/ALIGN-public --out data/align_pairs
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

NET_EXT = {".sp", ".cir", ".spice", ".scs", ".cdl", ".txt", ""}
IMG_EXT = {".png", ".jpg", ".jpeg", ".pdf", ".svg"}
NOT_SCHEMATIC = re.compile(r"layout|ac_response|transient|falling|rising|block_diagram|concept|constraints_picture|"
                           r"circuit_database_structure|^image\.", re.I)
TB = re.compile(r"testbench|_tb\b|^tb_|\btb\.|_TB\.", re.I)
NETLIST_NAMES = re.compile(r"^(netlist.*|.*\.(sp|cir|spice|scs|cdl))$", re.I)


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def blob(repo, rel):
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", f"HEAD:{rel}"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError:
        return None


def is_netlist(p):
    if p.suffix.lower() in IMG_EXT or p.name.lower() in ("readme.md",):
        return False
    if p.suffix.lower() in (".sp", ".cir", ".spice", ".scs", ".cdl"):
        return True
    # extensionless / .txt files named Netlist* (CircuitsDatabase convention)
    return bool(re.match(r"^netlist", p.name, re.I))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def pairs_from_folder(d, repo, id_prefix, rule_note):
    files = [p for p in sorted(d.iterdir()) if p.is_file()]
    imgs = [p for p in files if p.suffix.lower() in IMG_EXT and not NOT_SCHEMATIC.search(p.name)]
    nets = [p for p in files if is_netlist(p)]
    if not imgs or not nets:
        return []
    # one image named like a netlist -> one pair per (image, netlist) name match (Generalized_Testbenches/dut)
    out = []
    by_stem = {p.stem.lower(): p for p in nets}
    if len(imgs) > 1 and all(i.stem.lower() in by_stem for i in imgs):
        for i in imgs:
            out.append((f"{id_prefix}_{slug(i.stem)}", [i], [by_stem[i.stem.lower()]], by_stem[i.stem.lower()],
                        "image and netlist share the file stem"))
        return out
    non_tb = [p for p in nets if not TB.search(p.name) and p.suffix.lower() != ".scs"]
    primary = non_tb[0] if len(non_tb) == 1 else None
    why = rule_note
    if primary is None and len(non_tb) > 1:
        why = f"AMBIGUOUS: {len(non_tb)} non-testbench netlists ({', '.join(p.name for p in non_tb)}); first taken"
        primary = non_tb[0]
    if primary is None:
        primary = nets[0]
        why = "only a testbench netlist is available (contains the DUT plus sources)"
    return [(id_prefix, imgs, nets, primary, why)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--align", default="E:/DAC_ANCHOR/refs/ALIGN-public")
    ap.add_argument("--out", default="data/align_pairs")
    a = ap.parse_args()
    repo, out = Path(a.align), Path(a.out)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    found = []
    ex = repo / "examples"
    for d in sorted(p for p in ex.iterdir() if p.is_dir()):
        found += pairs_from_folder(d, repo, f"ex_{slug(d.name)}", "the design's netlist in examples/")
    cdb = repo / "CircuitsDatabase"
    for d in sorted(p for p in cdb.rglob("*") if p.is_dir()):
        rel = d.relative_to(cdb).as_posix()
        if rel.startswith("Unsized"):
            continue
        parts = rel.split("/")
        if len(parts) < 3:
            continue
        cat = {"Low_frequency_analog": "lfa", "Power_management": "pm", "Wireless-Radio_frequency": "rf",
               "Wireline": "wl"}.get(parts[1] if len(parts) > 1 else "", "x")
        prefix = f"cdb_{cat}_{slug(parts[-1])}" if parts[0] == "Sized_Netlists" else f"cdb_tb_{slug(parts[-2])}"
        found += pairs_from_folder(d, repo, prefix, "the only non-testbench netlist in the folder")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"source_repo": "https://github.com/ALIGN-analoglayout/ALIGN-public", "commit": head,
                "license": "BSD-3-Clause (ALIGN-public)", "pairs": []}
    for pid, imgs, nets, primary, why in found:
        dst = out / pid
        dst.mkdir(exist_ok=True)
        rec = {"id": pid, "source_dir": imgs[0].parent.relative_to(repo).as_posix(), "primary_netlist": primary.name,
               "primary_reason": why, "images": [], "netlists": []}
        for p in imgs + nets:
            shutil.copy2(p, dst / p.name)
            entry = {"file": p.name, "source": p.relative_to(repo).as_posix(), "blob": blob(repo, p.relative_to(repo).as_posix()),
                     "sha256": sha256(p)}
            rec["images" if p in imgs else "netlists"].append(entry)
        manifest["pairs"].append(rec)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in manifest["pairs"]:
        print(f"{r['id']:<58} net={r['primary_netlist']:<45} img={','.join(i['file'] for i in r['images'])}  [{r['primary_reason']}]")
    print(len(manifest["pairs"]), "pairs; commit", head)


if __name__ == "__main__":
    main()
