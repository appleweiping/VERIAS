"""Pack the files needed downstream for NSX candidate and NSX-dev cells (standalone; imports nothing from n2s).

The tarball contains, per repository directory <owner>__<repo>/ (paths as in the repository at the pinned SHA):
 - the closure of every listed cell: its .sch, the .sch of local subcells, their .sym and every repo-local .sym the
   closure references (from the `closure` field written by enumerate.py);
 - committed netlists (.spice/.spi/.cir) whose file stem equals the stem of a closure schematic (<= 5 MB each);
 - xschemrc files of the repository (library-path configuration for netlisting);
 - the root licence files, the licence files that apply to packed cells, LICENSES/*, REUSE.toml, .reuse/dep5
   and *.license sidecars of packed files.
All bytes are read from the git object store at the pinned SHA (not from the Windows working tree).
Top level: MANIFEST.tsv (sha256, bytes, path) and the stage-1 JSON lists.

Every closure file's sha256 is re-checked against the JSON lists before it is packed.

usage: python pack.py --mirror E:\\DAC_ANCHOR\\nsx_mirror --lists <data/locked/nsx_v1> --out nsx_stage1.tar.gz
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import os
import posixpath
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402

NETLIST_EXT = (".spice", ".spi", ".cir")
MAX_NETLIST = 5 * 1024 * 1024
LISTS = ("candidates_stage1.json", "nsx_dev_pool.json", "repos_stage1.json", "projects_stage1.json",
         "ceiling_pool_stage1.json", "excluded_stage1.json", "summary_stage1.json", "SHA256SUMS", "README.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mirror", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cells = []
    for fn, key in (("candidates_stage1.json", "candidates"), ("nsx_dev_pool.json", "cells")):
        with open(os.path.join(a.lists, fn), encoding="utf-8") as f:
            cells += json.load(f)[key]
    # ceiling-pool cells are packed too (needed for the human-human ceiling)
    with open(os.path.join(a.lists, "ceiling_pool_stage1.json"), encoding="utf-8") as f:
        cells += [c for p in json.load(f)["pairs"] for c in p["cells"]]
    want = collections.defaultdict(dict)  # repo -> {path: expected sha256}
    lic_want = collections.defaultdict(set)
    sha_of = {}
    for c in cells:
        sha_of.setdefault(c["repo"], c["sha"])
        if sha_of[c["repo"]] != c["sha"]:
            raise SystemExit(f"two pinned SHAs for {c['repo']}")
        for d in c["closure"]:
            want[c["repo"]][d["path"]] = d["sha256"]
        lic_want[c["repo"]].update(c.get("license_files") or [])
    manifest = []
    skipped = []
    total = 0
    with tarfile.open(a.out, "w:gz", compresslevel=9) as tar:
        for repo in sorted(want, key=str.lower):
            root = os.path.join(a.mirror, C.slug(repo))
            tree = C.GitTree(root, sha_of[repo])  # bytes from the git object store at the pinned SHA
            files = set(tree.blobs)
            stems = {posixpath.splitext(posixpath.basename(p))[0].lower() for p in want[repo] if p.endswith(".sch")}
            extra = []
            for f in sorted(files):
                low = f.lower()
                base = posixpath.basename(f)
                root_lic = "/" not in f and C.is_license_path(f)
                if root_lic or f in lic_want[repo] or f.startswith("LICENSES/") or \
                        f in ("REUSE.toml", ".reuse/dep5") or base in ("xschemrc", ".xschemrc"):
                    extra.append(f)
                elif low.endswith(NETLIST_EXT) and posixpath.splitext(base)[0].lower() in stems:
                    extra.append(f)
            for f in list(want[repo]):
                if f + ".license" in files:
                    extra.append(f + ".license")
            for f in sorted(set(want[repo]) | set(extra)):
                data = tree.read(f)
                if f not in want[repo] and f.lower().endswith(NETLIST_EXT) and len(data) > MAX_NETLIST:
                    skipped.append(f"{repo}/{f}")
                    continue
                h = C.sha256_bytes(data)
                exp = want[repo].get(f)
                if exp and exp != h:
                    raise SystemExit(f"sha256 mismatch for {repo}/{f}")
                arc = C.slug(repo) + "/" + f
                ti = tarfile.TarInfo(arc)
                ti.size = len(data)
                ti.mtime = 0
                ti.mode = 0o644
                tar.addfile(ti, io.BytesIO(data))
                manifest.append(f"{h}\t{len(data)}\t{arc}")
                total += len(data)
            tree.close()
        for fn in LISTS:
            p = os.path.join(a.lists, fn)
            if os.path.exists(p):
                tar.add(p, arcname="lists/" + fn)
        mdata = ("\n".join(manifest) + "\n").encode()
        ti = tarfile.TarInfo("MANIFEST.tsv")
        ti.size = len(mdata)
        ti.mtime = 0
        tar.addfile(ti, io.BytesIO(mdata))
    print(f"skipped {len(skipped)} committed netlists larger than {MAX_NETLIST} bytes")
    print(f"packed {len(manifest)} files, {total} bytes uncompressed, {len(want)} repos -> {a.out} "
          f"({os.path.getsize(a.out)} bytes); sha256 {C.sha256_file(a.out)}")


if __name__ == "__main__":
    main()
