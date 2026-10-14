"""Mirror the NSX repositories at pinned commits (standalone; imports nothing from n2s).

Pinning rule (pre-declared, I8 section 4.3 step 1): the pinned commit of a repository is the last commit on the
first-parent chain of its default branch whose committer date is before the cut-off (default 2026-10-14T00:00:00Z).

Per repository:
 1. Metadata clone: `git clone --bare --single-branch --filter=tree:0` (commits only, small) into <out>/_meta/<slug>.git.
    From it: default branch, pinned SHA, pinned commit dates, first-commit (root) date, commit count up to the pin.
 2. Working mirror <out>/<owner>__<repo>: `git init`, `git fetch --depth 1 --filter=blob:none origin <pinned SHA>`
    (a shallow clone at the pinned SHA), full file list of the pinned tree (from the fetched trees, no blobs),
    licence-file probe, then a sparse checkout (non-cone patterns below) of the pinned SHA only.
 3. A repository without any licence file at the pinned SHA is recorded as excluded ('no_license') and its working
    directory is deleted before any file content is downloaded.
 4. Optional GitHub metadata through the `gh` CLI if it is installed (fork/parent, created_at, GitHub licence key).

Everything is retried (GitHub access is intermittent). Results are merged into <out>/mirror_log.json, keyed by repo.
Re-running skips repositories already mirrored at the same pinned SHA unless --force.

usage: python mirror.py --repos repos_stage1.tsv --out E:\\DAC_ANCHOR\\nsx_mirror [--cutoff ...] [--jobs 4]
                        [--only owner/repo ...] [--force] [--no-gh]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import fnmatch
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402

DEFAULT_CUTOFF = "2026-10-14T00:00:00Z"

SPARSE_PATTERNS = C.SPARSE_PATTERNS

_LOCK = threading.Lock()


def log(msg):
    with _LOCK:
        print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def run(cmd, cwd=None, retries=1, timeout=900, check=True):
    """Run a git command (list form) with retries; return stdout text."""
    last = None
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    for attempt in range(retries):
        try:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout, env=env)
            if p.returncode == 0 or not check:
                return p.stdout.decode("utf-8", "replace")
            last = p.stderr.decode("utf-8", "replace").strip()
        except subprocess.TimeoutExpired:
            last = f"timeout after {timeout}s"
        if attempt + 1 < retries:
            time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError(f"{' '.join(cmd[:6])} ... failed: {last}")


def utc(iso):
    """ISO-8601 with offset -> UTC ISO string ending in Z (sortable)."""
    d = dt.datetime.fromisoformat(iso.strip())
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rm_readonly(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def rmtree(path):
    if os.path.exists(path):
        shutil.rmtree(path, onerror=_rm_readonly)


sparse_match = C.sparse_match


_WIN_BAD = set(':*?"<>|')


def win_ok(path):
    return not any(ch in _WIN_BAD or ord(ch) < 32 for ch in path) and \
        all(not seg.endswith((" ", ".")) or seg in (".", "..") for seg in path.split("/"))


def export_sparse(work, sha):
    """Write the sparse-selected blobs of commit `sha` into the work tree; return skipped (non-portable) paths."""
    out = run(["git", "ls-tree", "-r", "-z", sha], cwd=work)
    skipped = []
    for ent in out.split("\0"):
        if not ent:
            continue
        meta, path = ent.split("\t", 1)
        mode, typ, blob = meta.split()
        if typ != "blob" or not sparse_match(path):
            continue
        if not win_ok(path):
            skipped.append(path)
            continue
        p = subprocess.run(["git", "cat-file", "blob", blob], cwd=work, capture_output=True, timeout=600)
        if p.returncode != 0:
            raise RuntimeError(f"cat-file {blob} failed: {p.stderr.decode('utf-8', 'replace')[:200]}")
        dst = os.path.join(work, *path.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(p.stdout)
    return skipped


def gh_meta(repo):
    exe = shutil.which("gh")
    if not exe:
        return None
    try:
        p = subprocess.run([exe, "api", f"repos/{repo}"], capture_output=True, timeout=60)
        if p.returncode != 0:
            return {"error": p.stderr.decode("utf-8", "replace").strip()[:200]}
        d = json.loads(p.stdout.decode("utf-8", "replace"))
        lic = d.get("license") or {}
        return dict(full_name=d.get("full_name"), owner_type=(d.get("owner") or {}).get("type"), fork=d.get("fork"),
                    parent=(d.get("parent") or {}).get("full_name"),
                    parent_owner_type=((d.get("parent") or {}).get("owner") or {}).get("type"),
                    source_repo=(d.get("source") or {}).get("full_name"), created_at=d.get("created_at"),
                    pushed_at=d.get("pushed_at"), archived=d.get("archived"), default_branch=d.get("default_branch"),
                    github_license=lic.get("spdx_id"), description=d.get("description"), size_kb=d.get("size"))
    except Exception as e:  # metadata is optional
        return {"error": str(e)[:200]}


def dir_size(path):
    tot = 0
    for dp, dns, fns in os.walk(path):
        if ".git" in dp.split(os.sep):
            continue
        for fn in fns:
            try:
                tot += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return tot


def git_dir_size(path):
    tot = 0
    for dp, dns, fns in os.walk(path):
        for fn in fns:
            try:
                tot += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return tot


def mirror_one(row, out, cutoff, retries, use_gh, keep_meta):
    repo = row["repo"]
    sl = C.slug(repo)
    url = f"https://github.com/{repo}.git"
    meta_dir = os.path.join(out, "_meta", sl + ".git")
    work = os.path.join(out, sl)
    rec = dict(repo=repo, url=url, pool=row["pool"], source=row["source"], project_rule=row["project_rule"],
               note=row["note"], cutoff=cutoff, mirrored_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    t0 = time.time()
    # 1. metadata clone (commits only)
    rmtree(meta_dir)
    os.makedirs(os.path.dirname(meta_dir), exist_ok=True)
    run(["git", "clone", "--quiet", "--bare", "--single-branch", "--filter=tree:0", url, meta_dir],
        retries=retries, timeout=1800)
    branch = run(["git", "symbolic-ref", "--short", "HEAD"], cwd=meta_dir).strip()
    head = run(["git", "rev-parse", "HEAD"], cwd=meta_dir).strip()
    pinned = run(["git", "rev-list", "-1", "--first-parent", f"--before={cutoff}", "HEAD"], cwd=meta_dir).strip()
    rec.update(default_branch=branch, head_sha_at_mirror=head)
    if not pinned:
        rec.update(status="excluded", reason="no_commit_before_cutoff")
        return rec
    fmt = "%H%x09%aI%x09%cI"
    _, a_date, c_date = run(["git", "show", "-s", f"--format={fmt}", pinned], cwd=meta_dir).strip().split("\t")
    roots = run(["git", "rev-list", "--max-parents=0", pinned], cwd=meta_dir).split()
    root_dates = []
    for r in roots:
        root_dates.append(run(["git", "show", "-s", "--format=%aI%x09%cI", r], cwd=meta_dir).strip().split("\t"))
    n_commits = int(run(["git", "rev-list", "--count", pinned], cwd=meta_dir).strip())
    rec.update(pinned_sha=pinned, pinned_author_date=utc(a_date), pinned_commit_date=utc(c_date),
               first_commit_author_date=min(utc(d[0]) for d in root_dates),
               first_commit_commit_date=min(utc(d[1]) for d in root_dates),
               n_commits_to_pin=n_commits, head_moved_since_cutoff=(head != pinned))
    # 2. shallow fetch of the pinned commit, trees only
    rmtree(work)
    os.makedirs(work)
    run(["git", "init", "--quiet"], cwd=work)
    run(["git", "config", "core.autocrlf", "false"], cwd=work)
    run(["git", "config", "core.longpaths", "true"], cwd=work)
    run(["git", "remote", "add", "origin", url], cwd=work)
    run(["git", "-c", "protocol.version=2", "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin",
         pinned], cwd=work, retries=retries, timeout=1800)
    files = [f for f in run(["git", "ls-tree", "-r", "-z", "--name-only", pinned], cwd=work).split("\0") if f]
    lic_files = [f for f in files if C.is_license_path(f)]
    reuse = [f for f in files if f in ("REUSE.toml", ".reuse/dep5")]
    ext_count = {}
    for f in files:
        e = os.path.splitext(f)[1].lower()
        if e in (".sch", ".sym", ".spice", ".spi", ".cir", ".sp", ".gds", ".mag", ".asc"):
            ext_count[e] = ext_count.get(e, 0) + 1
    rec.update(n_files_tree=len(files), ext_count=ext_count, license_files=lic_files, reuse_files=reuse)
    filelist = os.path.join(out, "_meta", sl + ".files.txt")
    with open(filelist, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(files) + "\n")
    if not lic_files and not reuse:
        rec.update(status="excluded", reason="no_license")
        rmtree(work)
        return rec
    if ext_count.get(".sch", 0) == 0:
        rec.update(status="excluded", reason="no_sch_files")
        rmtree(work)
        return rec
    # 3. sparse checkout of the pinned SHA
    run(["git", "sparse-checkout", "init", "--no-cone"], cwd=work)
    with open(os.path.join(work, ".git", "info", "sparse-checkout"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(SPARSE_PATTERNS) + "\n")
    try:
        run(["git", "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", pinned], cwd=work,
            retries=retries, timeout=3600)
        got = run(["git", "rev-parse", "HEAD"], cwd=work).strip()
        if got != pinned:
            raise RuntimeError(f"checkout mismatch {got} != {pinned}")
        rec["checkout_mode"] = "sparse_checkout"
    except RuntimeError as e:
        if "invalid path" not in str(e):
            raise
        # the pinned tree holds paths that Windows cannot represent (e.g. "x:Zone.Identifier"); export the
        # sparse-selected blobs directly from the object store instead (no index, nothing else written)
        skipped = export_sparse(work, pinned)
        rec.update(checkout_mode="export_blobs", export_skipped_paths=skipped[:50])
    rec.update(status="mirrored", worktree_bytes=dir_size(work), git_bytes=git_dir_size(os.path.join(work, ".git")),
               sparse_patterns_sha256=C.sha256_bytes("\n".join(SPARSE_PATTERNS).encode()), seconds=round(time.time() - t0, 1))
    if use_gh:
        rec["github"] = gh_meta(repo)
    if not keep_meta:
        rmtree(meta_dir)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cutoff", default=DEFAULT_CUTOFF)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--retries", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-gh", action="store_true")
    ap.add_argument("--keep-meta", action="store_true", help="keep the commits-only metadata clones")
    ap.add_argument("--refresh-gh", action="store_true", help="only refresh the optional GitHub metadata")
    a = ap.parse_args()
    rows = C.read_repo_list(a.repos)
    if a.only:
        want = {x.lower() for x in a.only}
        rows = [r for r in rows if r["repo"].lower() in want]
    os.makedirs(a.out, exist_ok=True)
    log_path = os.path.join(a.out, "mirror_log.json")
    done = {}
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            done = {r["repo"]: r for r in json.load(f)}
    if a.refresh_gh:
        for r in rows:
            if r["repo"] in done:
                done[r["repo"]]["github"] = gh_meta(r["repo"])
        with open(log_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(sorted(done.values(), key=lambda x: x["repo"].lower()), f, indent=1)
        log("GitHub metadata refreshed")
        return
    todo = []
    for r in rows:
        prev = done.get(r["repo"])
        if prev and not a.force and prev.get("status") in ("mirrored", "excluded") and prev.get("cutoff") == a.cutoff:
            if prev.get("status") == "excluded" or os.path.isdir(os.path.join(a.out, C.slug(r["repo"]))):
                continue
        todo.append(r)
    log(f"{len(rows)} repos listed, {len(todo)} to mirror, cutoff {a.cutoff}")

    def work(r):
        try:
            rec = mirror_one(r, a.out, a.cutoff, a.retries, not a.no_gh, a.keep_meta)
        except Exception as e:
            rec = dict(repo=r["repo"], pool=r["pool"], source=r["source"], project_rule=r["project_rule"],
                       note=r["note"], cutoff=a.cutoff, status="error", error=str(e)[:500])
        log(f"{rec['repo']}: {rec.get('status')} {rec.get('reason', '')} {rec.get('pinned_sha', '')[:10]} "
            f"{rec.get('worktree_bytes', '')}")
        with _LOCK:
            done[rec["repo"]] = rec
            tmp = log_path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                json.dump(sorted(done.values(), key=lambda x: x["repo"].lower()), f, indent=1)
            os.replace(tmp, log_path)
        return rec

    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
        list(ex.map(work, todo))
    st = {}
    for r in done.values():
        st[r.get("status")] = st.get(r.get("status"), 0) + 1
    log(f"done: {st}")


if __name__ == "__main__":
    main()
