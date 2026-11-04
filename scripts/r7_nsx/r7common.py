"""Round 7 (NSX generality test): shared helpers of scripts/r7_nsx/ (paths, the blinding guard, the tcl-hook scan).

Blinding (hard rule, prereg/NSX_v1.md section 3.5, and the round-7 task rule "do not open, render, netlist or run
any cell listed in candidates.json or its closure files' contents"): every script of this directory takes its cells
from the NSX-dev pool P0 (`nsx_dev_pool.json`) and calls `require_p0()` first. Refused before anything is fetched or
read:
  - an id that is not a P0 cell;
  - an id that occurs ANYWHERE in the frame / ceiling lists (LISTED_FILES): not only the frame cells
    (`candidates`), but also the P0 drawings that `candidates.json` lists as partners of the human-human ceiling
    pairs (`ceiling_pool`, `excluded[].pair`) - four P0 cells are listed there;
  - a P0 cell whose drawing (top .sch path or sha256) is the drawing of any listed cell;
  - a P0 cell with a non-PDK closure file at the same (repo, path) as, or with the same CONTENT (sha256) as, a
    closure file of a listed candidate (frame, stage-1 or ceiling candidate). PDK primitive-library symbols (the
    pinned toolchain) and files shared only with a listed P0 partner (e.g. an identical .sym in the same course
    repository) do not count.
The guard reads the lists only as sets of ids / keys / hashes and never prints anything about a listed cell.
Result on nsx_dev_pool.json: exactly the four listed P0 partners are refused.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "data" / "locked" / "nsx_v1"
NSX = Path(os.environ.get("N2S_R7_NSX", "/tmp/claude-0/r7/nsx"))
P0_LIST = LOCK / "nsx_dev_pool.json"
FRAME_LISTS = ("candidates.json", "candidates_stage1.json")          # kept for callers of the old name
# every list whose cells are blinded: the frame (stage 2 and stage 1) and the human-human ceiling pools
LISTED_FILES = ("candidates.json", "candidates_stage1.json", "ceiling_pool.json", "ceiling_pool_stage1.json")
_CELL_ID = re.compile(r"\bc_[0-9a-f]{12}\b")

# the strings that mark a Tcl hook in an xschem file (task rule): any of them in a non-PDK closure file -> no xschem
TCL_HOOKS = ("tcleval", "tclcommand", "tcl(")
# closure files that are PDK primitive-library symbols (copies inside a PDK/library repository); stage-2 netlisting
# resolves these against the pinned PDK first (scripts/nsx_tools/netlist.py library path, step 1-2)
PDK_LIB_RE = re.compile(r"(^|/)(sky130_fd_pr|sky130_tests_pr|sg13g2_pr|sg13cmos5l_pr|gf180mcu_fd_pr)/[^/]+\.sym$")


def slug(repo: str) -> str:
    return repo.replace("/", "__")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def p0_cells() -> dict:
    return {c["id"]: c for c in load_json(P0_LIST)["cells"]}


def _records(o):
    """Every dict inside a list file that describes a cell (has an 'id' and a 'repo')."""
    if isinstance(o, dict):
        if isinstance(o.get("id"), str) and o.get("repo"):
            yield o
        for v in o.values():
            yield from _records(v)
    elif isinstance(o, list):
        for v in o:
            yield from _records(v)


def _frame_keys():
    """Keys of the cells listed in LISTED_FILES:
      ids         every cell id that occurs anywhere in those files (any section, any field), so a P0 drawing listed as
                  a ceiling partner is included;
      files, shas (repo, path) keys and sha256 of the closure files of the listed NON-P0 cells (frame, stage-1 and
                  ceiling candidates), PDK primitive-library symbols excluded (pinned toolchain, shared by all);
      tops        (repo, path) keys and sha256 of the top .sch of EVERY listed cell (P0 partners included): the same
                  drawing under another id is refused too."""
    p0 = set(p0_cells())
    ids, files, shas, tops = set(), set(), set(), set()
    for fn in LISTED_FILES:
        p = LOCK / fn
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        ids |= set(_CELL_ID.findall(text))
        for c in _records(json.loads(text)):
            if c.get("path"):
                tops.add((c["repo"], c["path"]))
            if c.get("sha256_sch"):
                tops.add(c["sha256_sch"])
            if c["id"] in p0:
                continue
            for f in c.get("closure") or []:
                if is_pdk_lib_file(c, f["path"]):
                    continue
                files.add((c["repo"], f["path"]))
                if f.get("sha256"):
                    shas.add(f["sha256"])
    return ids, files, shas, tops


SAMPLE_ENV = "N2S_R7_SAMPLE"


def sample_manifest():
    """Round 7 generality test (refine-logs/round7/GENERALITY_PROTOCOL.md): after the draw, the cells of the drawn
    sample may be processed. The manifest (written by scripts/r7_nsx/draw_r7.py) is named by $N2S_R7_SAMPLE and
    accepted only if the freeze tag it names exists and points at the freeze commit it records, and its
    candidates_sha256 equals the locked list's hash. Returns the manifest, or None (no sample mode)."""
    import subprocess
    path = os.environ.get(SAMPLE_ENV)
    if not path:
        return None
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    tag, commit = m.get("freeze_tag"), m.get("freeze_commit")
    got = subprocess.run(["git", "rev-list", "-n", "1", str(tag)], cwd=ROOT, capture_output=True, text=True)
    if got.returncode != 0 or got.stdout.strip() != commit:
        raise SystemExit(f"sample manifest refused: freeze tag {tag!r} missing or not at {commit}")
    cand = LOCK / "candidates.json"
    if hashlib.sha256(cand.read_bytes()).hexdigest() != m.get("candidates_sha256"):
        raise SystemExit("sample manifest refused: candidates.json does not match its candidates_sha256")
    return m


def sample_cells() -> dict:
    """{id: candidates.json record} for the cells of the accepted sample manifest ({} outside sample mode)."""
    m = sample_manifest()
    if m is None:
        return {}
    want = {c["id"] for c in m.get("sample", [])}
    recs = {c["id"]: c for c in load_json(LOCK / "candidates.json")["candidates"] if c["id"] in want}
    missing = want - set(recs)
    if missing:
        raise SystemExit(f"sample manifest refused: {len(missing)} sampled id(s) are not frame candidates")
    return recs


def blinding_refusal(ids) -> dict:
    """{id: reason} for every requested id the blinding rule refuses (empty dict: all allowed). Never names a listed
    cell other than the requested id itself. In sample mode (an accepted $N2S_R7_SAMPLE manifest, after the draw) the
    sampled cells are allowed too."""
    samp = sample_cells()
    if samp:
        rest = [i for i in ids if i not in samp]
        return blinding_refusal_p0(rest) if rest else {}
    return blinding_refusal_p0(ids)


def blinding_refusal_p0(ids) -> dict:
    """The P0-only rule (before the draw)."""
    p0 = p0_cells()
    listed_ids, listed_files, listed_shas, listed_tops = _frame_keys()
    out = {}
    for i in ids:
        if i not in p0:
            out[i] = "not an NSX-dev P0 cell"
            continue
        if i in listed_ids:
            out[i] = "listed in the frame / ceiling lists (e.g. a P0 partner of a ceiling pair in candidates.json)"
            continue
        c = p0[i]
        own = [f for f in c["closure"] if not is_pdk_lib_file(c, f["path"])]
        if (c["repo"], c["path"]) in listed_tops or c.get("sha256_sch") in listed_tops:
            out[i] = "its drawing (.sch path or content) is the drawing of a listed cell"
            continue
        shared = [f["path"] for f in own if (c["repo"], f["path"]) in listed_files]
        if shared:
            out[i] = f"{len(shared)} non-PDK closure file(s) at the same path as a listed candidate's closure file"
            continue
        same = [f["path"] for f in own if f.get("sha256") in listed_shas]
        if same:
            out[i] = f"{len(same)} non-PDK closure file(s) with the same content as a listed candidate's closure file"
    return out


def require_p0(ids) -> dict:
    """{id: P0 cell record} for the requested ids; raises before anything is fetched if one is not allowed."""
    bad = blinding_refusal(ids)
    if bad:
        raise SystemExit(f"refused (blinding rule): {len(bad)} id(s): " +
                         "; ".join(f"{i}: {why}" for i, why in bad.items()))
    recs = {**p0_cells(), **sample_cells()}        # sample cells only in sample mode (after the draw)
    return {i: recs[i] for i in ids}


def parse_ids(s) -> list:
    out = []
    for part in (s or "").replace(";", ",").split(","):
        part = part.strip()
        if part:
            out.append(part)
    return out


def is_pdk_lib_file(cell: dict, path: str) -> bool:
    """A closure file that is a PDK primitive-library symbol (resolved against the pinned PDK, not the repo copy)."""
    return bool(PDK_LIB_RE.search(path)) or (cell["repo"] == "IHP-GmbH/IHP-Open-PDK" and "/libs.tech/xschem/" in path)


def tcl_scan(cell: dict, tree: Path) -> dict:
    """Scan the cell's closure files (as mirrored under tree/<slug>/) for Tcl hooks. Returns
    {'hook': bool (in a non-PDK file), 'hits': [{file, token, line, pdk}], 'scanned': n}."""
    hits, n = [], 0
    base = Path(tree) / slug(cell["repo"])
    for f in cell["closure"]:
        p = base / f["path"]
        if not p.is_file():
            continue
        n += 1
        text = p.read_text(encoding="utf-8", errors="replace")
        for k, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            for tok in TCL_HOOKS:
                if tok in low:
                    hits.append({"file": f["path"], "token": tok, "line": k, "pdk": is_pdk_lib_file(cell, f["path"])})
    return {"hook": any(not h["pdk"] for h in hits), "hits": hits, "scanned": n}
