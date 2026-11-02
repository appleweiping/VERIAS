"""Round 7 (NSX generality test), step 2: mirror exactly the closure files of given NSX-dev P0 cells at the pinned SHA.

For every repository of the requested cells a blob-less, depth-1 bare repository is fetched into
<nsx>/git/<owner>__<repo>.git (commit and trees only). Each needed file (every closure .sch/.sym of the cells and the
repository's licence files) is then located in the pinned tree (`git rev-parse <sha>:<path>`), its blob is fetched on
demand by its git blob id (`git cat-file blob <id>`, the partial clone's promisor fetch) and written to
<nsx>/tree/<owner>__<repo>/<path> (the stage-1 layout that scripts/nsx_tools/netlist.py expects).

Verification per file: the tree's blob id must equal the list's `git_blob_sha1`, the git blob id recomputed from the
written bytes must equal it too, and sha256(bytes) must equal the list's `sha256`. Licence files are not hashed in
the lists; they are verified against the pinned tree (blob id) and their sha256 is recorded. Only listed paths are
written (closure files and licence files: no code from the repositories lands on disk). After mirroring, every
cell's non-PDK closure files are scanned for Tcl hooks (r7common.TCL_HOOKS); a cell with a hook is marked `tcl_hook`
and later steps do not run xschem on it.

Blinding: ids are checked by r7common.require_p0 (NSX-dev P0 cells only) before anything is fetched.

usage: python -I scripts/r7_nsx/mirror_cells.py --ids c_x,c_y [--list data/locked/nsx_v1/nsx_dev_pool.json]
       [--nsx /tmp/claude-0/r7/nsx]
Writes <nsx>/tree/MIRROR.json (one record per cell and file); prints a one-line summary per cell.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7common as R  # noqa: E402


def git(*args, cwd=None, check=True, input_=None) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=cwd, capture_output=True, input=input_,
                       timeout=600)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: rc={p.returncode} {p.stderr.decode(errors='replace')[-400:]}")
    return p


def ensure_repo(gitdir: Path, repo: str, sha: str, retries: int = 4) -> None:
    """Blob-less depth-1 bare repository holding commit `sha` and its trees."""
    if not (gitdir / "HEAD").exists():
        gitdir.parent.mkdir(parents=True, exist_ok=True)
        git("init", "--quiet", "--bare", str(gitdir))
        git("--git-dir", str(gitdir), "remote", "add", "origin", f"https://github.com/{repo}.git")
        git("--git-dir", str(gitdir), "config", "remote.origin.promisor", "true")
        git("--git-dir", str(gitdir), "config", "remote.origin.partialclonefilter", "blob:none")
        git("--git-dir", str(gitdir), "config", "extensions.partialClone", "origin")
    have = git("--git-dir", str(gitdir), "cat-file", "-t", sha, check=False)
    if have.returncode == 0 and have.stdout.strip() == b"commit":
        return
    last = None
    for k in range(retries):
        p = git("--git-dir", str(gitdir), "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "--no-tags",
                "origin", sha, check=False)
        if p.returncode == 0:
            return
        last = p.stderr.decode(errors="replace")[-400:]
        time.sleep(5 * (k + 1))
    raise RuntimeError(f"fetch {repo}@{sha} failed: {last}")


def blob_of(gitdir: Path, sha: str, path: str) -> str | None:
    p = git("--git-dir", str(gitdir), "rev-parse", "--verify", "--quiet", f"{sha}:{path}", check=False)
    if p.returncode != 0:
        return None
    return p.stdout.decode().strip() or None


def read_blob(gitdir: Path, blob: str, retries: int = 4) -> bytes:
    last = None
    for k in range(retries):
        p = git("--git-dir", str(gitdir), "cat-file", "blob", blob, check=False)
        if p.returncode == 0:
            return p.stdout
        last = p.stderr.decode(errors="replace")[-300:]
        time.sleep(3 * (k + 1))
    raise RuntimeError(f"cat-file {blob}: {last}")


def mirror_file(gitdir: Path, tree: Path, repo: str, sha: str, path: str, want_blob: str | None,
                want_sha256: str | None) -> dict:
    rec = {"repo": repo, "path": path, "want_blob": want_blob, "want_sha256": want_sha256}
    blob = blob_of(gitdir, sha, path)
    rec["tree_blob"] = blob
    if blob is None:
        rec.update(ok=False, error="path not in the pinned tree")
        return rec
    if want_blob and blob != want_blob:
        rec.update(ok=False, error="tree blob id differs from the list")
        return rec
    data = read_blob(gitdir, blob)
    got_blob = R.git_blob_sha1(data)
    got_sha = R.sha256_bytes(data)
    rec.update(bytes=len(data), got_blob=got_blob, got_sha256=got_sha)
    ok = got_blob == blob and (want_sha256 is None or got_sha == want_sha256)
    if not ok:
        rec.update(ok=False, error="content hash mismatch")
        return rec
    dst = tree / R.slug(repo) / path
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    rec.update(ok=True, file=str(dst))
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--list", default=str(R.P0_LIST))
    ap.add_argument("--nsx", default=str(R.NSX))
    a = ap.parse_args()
    sample_mode = bool(R.sample_cells())     # round 7: after the draw, the frame list for the sampled cells
    allowed = {R.P0_LIST.resolve()} | ({(R.LOCK / "candidates.json").resolve()} if sample_mode else set())
    if Path(a.list).resolve() not in allowed:
        raise SystemExit("refused: only the NSX-dev pool list (nsx_dev_pool.json) may be mirrored (blinding rule)")
    ids = R.parse_ids(a.ids)
    cells = R.require_p0(ids)
    nsx = Path(a.nsx)
    tree, gitroot = nsx / "tree", nsx / "git"
    tree.mkdir(parents=True, exist_ok=True)
    repos = json.loads((R.LOCK / "repos_stage1.json").read_text(encoding="utf-8"))["repos"]
    lic_of = {r["repo"]: r.get("license_files") or [] for r in repos}
    man_p = tree / "MIRROR.json"
    man = json.loads(man_p.read_text(encoding="utf-8")) if man_p.exists() else {"cells": {}, "licences": {}}
    t0 = time.time()
    for cid in ids:
        c = cells[cid]
        repo, sha = c["repo"], c["sha"]
        gitdir = gitroot / (R.slug(repo) + ".git")
        ensure_repo(gitdir, repo, sha)
        files = [mirror_file(gitdir, tree, repo, sha, f["path"], f.get("git_blob_sha1"), f.get("sha256"))
                 for f in c["closure"]]
        # the cell's own licence files (stage-1 `license_files`, nearest licence up the tree) and the repository's
        lic = []
        for lp in sorted(set(c.get("license_files") or []) | set(lic_of.get(repo, []))):
            key = f"{repo}:{lp}"
            if key not in man["licences"]:
                man["licences"][key] = mirror_file(gitdir, tree, repo, sha, lp, None, None)
            lic.append(man["licences"][key])
        scan = R.tcl_scan(c, tree)
        ok = all(f["ok"] for f in files) and all(x["ok"] for x in lic)
        man["cells"][cid] = {"id": cid, "repo": repo, "sha": sha, "path": c["path"], "pdk": c["pdk"],
                             "license": c.get("license"), "files": files, "licence_files": [x["path"] for x in lic],
                             "verified": ok, "tcl_scan": scan, "tcl_hook": scan["hook"]}
        nbytes = sum(f.get("bytes", 0) for f in files)
        print(f"{cid} {repo}@{sha[:10]} {c['path']}: {sum(f['ok'] for f in files)}/{len(files)} closure files "
              f"verified ({nbytes} B), licences {sum(x['ok'] for x in lic)}/{len(lic)}, tcl hooks: "
              f"{len([h for h in scan['hits'] if not h['pdk']])} non-PDK / {len([h for h in scan['hits'] if h['pdk']])} "
              f"PDK-library -> {'tcl_hook (no xschem)' if scan['hook'] else 'ok'}", flush=True)
    man_p.write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    bad = [k for k, v in man["cells"].items() if k in ids and not v["verified"]]
    print(f"{len(ids) - len(bad)}/{len(ids)} cells fully verified in {time.time() - t0:.1f} s; manifest {man_p}")
    if bad:
        raise SystemExit(f"verification failed: {bad}")


if __name__ == "__main__":
    main()
