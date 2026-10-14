"""Extract every example `.const.json` (designer constraint file) of ALIGN-public at the pinned commit into this
directory (WP-I; METHOD_V3 §4.1 MP gold, §7.1 "ALIGN-public .const.json mirrored and loaded by 10-20").

Usage (local; git required; standard library only):
    python extract_align_gold.py --repo E:\\DAC_ANCHOR\\refs\\ALIGN-public [--sha 8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18]

Every byte comes from the git object store at the pinned commit (`git cat-file blob <id>`), not from a working tree,
so a sparse or modified checkout cannot change the result. Selected paths: `examples/**/*.const*.json` and
`align/pdk/*/examples/**/*.const*.json`; for PDK examples (which are not part of the ALIGN benchmark netlists in
data/raw/align_examples) the `.sp` netlist next to the constraint file is copied too, so their device ids can be mapped.
Writes MANIFEST.json (pinned SHA, per-file sha256 / git blob id / constraint kinds / symmetry pairs) and LICENSE.
Re-running on the same commit reproduces every file byte for byte.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

PINNED = "8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18"     # ALIGN-public commit used for data/raw/align_examples (THIRD_PARTY.md)
HERE = Path(__file__).resolve().parent
SEL = re.compile(r"^(examples/.+|align/pdk/[^/]+/examples/.+)\.const(\.\d+)?\.json$")


def git(repo, *args, binary=False):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    return p.stdout if binary else p.stdout.decode()


def pairs_of(cons):
    sys.path.insert(0, str(HERE.parents[2] / "src"))
    from n2s.datasets import align_const_pairs   # same rule the loader uses (pure function, no engine import)
    return align_const_pairs(cons)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", default=PINNED)
    a = ap.parse_args()
    sha = git(a.repo, "rev-parse", a.sha).strip()
    if sha != PINNED:
        sys.exit(f"commit {sha} is not the pinned ALIGN-public commit {PINNED}")
    tree = [ln.split("\t", 1) for ln in git(a.repo, "ls-tree", "-r", sha).splitlines()]
    blobs = {path: meta.split()[2] for meta, path in tree}
    files = []
    for path in sorted(p for p in blobs if SEL.match(p)):
        data = git(a.repo, "cat-file", "blob", blobs[path], binary=True)
        out = HERE / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        cons = json.loads(data.decode())
        kinds = sorted({c.get("constraint") for c in cons if isinstance(c, dict)})
        pr = pairs_of(cons)
        files.append({"path": path, "example": path.split("/")[-2], "git_blob_sha1": blobs[path],
                      "sha256": hashlib.sha256(data).hexdigest(), "constraint_kinds": kinds,
                      "n_constraints": len(cons), "symmetry_pairs": pr["pairs"],
                      "self_symmetric": pr["self_symmetric"], "groups": pr["groups"]})
        if path.startswith("align/pdk/"):
            sp = path.rsplit("/", 1)[0] + "/" + path.split("/")[-1].split(".const")[0] + ".sp"
            if sp in blobs:
                d2 = git(a.repo, "cat-file", "blob", blobs[sp], binary=True)
                (HERE / sp).write_bytes(d2)
                files[-1]["netlist"] = {"path": sp, "git_blob_sha1": blobs[sp],
                                        "sha256": hashlib.sha256(d2).hexdigest()}
    lic = git(a.repo, "cat-file", "blob", blobs["LICENSE"], binary=True)
    (HERE / "LICENSE").write_bytes(lic)
    with_pairs = [f for f in files if f["symmetry_pairs"]]
    man = {"schema": "n2s-align-gold/1", "repo": "https://github.com/ALIGN-analoglayout/ALIGN-public",
           "commit": PINNED, "license": "BSD-3-Clause", "license_sha256": hashlib.sha256(lic).hexdigest(),
           "selection": SEL.pattern, "n_files": len(files),
           "n_files_with_symmetry_pairs": len(with_pairs),
           "n_symmetry_pairs": sum(len(f["symmetry_pairs"]) for f in files),
           "constraint_kind_counts": {k: sum(k in f["constraint_kinds"] for f in files)
                                      for k in sorted({k for f in files for k in f["constraint_kinds"]})},
           "files": files}
    (HERE / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(files)} constraint files; {len(with_pairs)} declare symmetry pairs "
          f"({man['n_symmetry_pairs']} pairs): {[f['path'] for f in with_pairs]}")


if __name__ == "__main__":
    main()
