"""Netlist NSX cells with xschem's own netlister, headless, against the pinned PDK (stage 2; imports nothing from n2s).

For every cell of the stage-1 lists (NSX-v1 candidates, the NSX-dev pool P0 and the stage-1 ceiling cells) this script
runs the pinned xschem twice, in simulation mode (ANCHOR's input, I8 section 4.2) and in LVS mode (for netgen), on the
packed stage-1 tree (`data/nsx/stage1/<owner>__<repo>/<path>`), and records the outcome of every run.

Library path of a run (written to `rc/<id>.tcl`, kept for reproducibility), in this order:
  1. everything the pinned PDK `xschemrc` sets (sky130A open_pdks 1.0.471, or IHP-Open-PDK v0.3.0 ihp-sg13g2);
  2. the PDK primitive library itself (`sky130_fd_pr` or `sg13g2_pr`), for references by bare symbol name
     (`sg13_lv_nmos.sym`), the PDK's `libs.tech` directory, for references written `xschem/<lib>/<sym>.sym`, and
     for sg13cmos5l cells an alias directory in which `sg13cmos5l_pr` points to the pinned `sg13g2_pr` (flagged per
     cell: `pdk_alias`; IHP-Open-PDK v0.3.0 has no sg13cmos5l library);
  3. the directories needed to resolve the cell's own closure as enumerated in stage 1: for every symbol reference
     `ref` in a closure schematic (and every `schematic=` attribute of a closure symbol) that matches a closure file
     `<dir>/<ref>`, the directory `<dir>` (nearest match first);
  4. xschem's generic `devices` directory (bare `lab_pin.sym`, `iopin.sym`, `res.sym`, ...).
xschem itself resolves `./` and `../` references relative to the schematic and falls back to the schematic's own
directory. PDK library symbols therefore come from the pinned PDK, not from copies inside a repository; a symbol
that the pinned PDK lacks (e.g. a device added to the PDK later) is a failure ('unresolved_symbols').

Each run gets its own HOME, PWD, cwd and XSCHEM_TMP_DIR (concurrent xschem runs crash otherwise; TOOLCHAIN.md 6.5),
no DISPLAY, the bespice listener disabled and a timeout. A run fails when xschem exits non-zero or times out, when the
netlist is missing or empty, when a symbol or schematic cannot be found ('IS MISSING' lines, 'Symbol not found',
'unable to open'), or when the netlist has no device line. gf180mcu cells are not attempted: that PDK is not
installed (ROUND3_DECISIONS U1 approves sky130A and IHP sg13g2 only).

Outputs under --out: `sim/<id>.spice`, `lvs/<id>.spice`, `logs/<id>.<mode>.log`, `rc/<id>.tcl` and
`netlist_results.json` (one record per cell; sha256 of every netlist). Only aggregate counts are printed.

usage (pw-server):
  python -I netlist.py --lists <dir with candidates_stage1.json, nsx_dev_pool.json, ceiling_pool_stage1.json>
      --tree /media/lenovo/data2/netlist2schematic/data/nsx/stage1
      --out  /media/lenovo/data2/netlist2schematic/data/nsx/netlists  [--jobs 12] [--only id ...]
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402
import nsx_spice as S  # noqa: E402

SCHEMA = "nsx-stage2-netlist/1"
N2S_ROOT = "/media/lenovo/data2/netlist2schematic"
PDKS = {
    # stage-1 pdk -> (PDK directory under PDK_ROOT, primitive symbol library)
    "sky130": ("sky130A", "sky130_fd_pr"),
    "sg13g2": ("ihp-sg13g2", "sg13g2_pr"),
}
NOT_INSTALLED = {"gf180mcu": "PDK gf180mcu not installed (ROUND3_DECISIONS U1 approves sky130A and IHP sg13g2 only)"}
MODES = ("sim", "lvs")
MISSING_SCHEMATIC = re.compile(r"unable to open file|can not open file|cannot open file|no such file or directory",
                               re.I)


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def tcl_quote(s):
    """A Tcl word for a path: {path} when it has no brace or backslash, else a backslash-escaped "..." word."""
    if ":" in s:
        raise ValueError(f"path contains ':' and cannot go into XSCHEM_LIBRARY_PATH: {s}")
    if not re.search(r"[{}\\]", s):
        return "{" + s + "}"
    return '"' + re.sub(r'([\\$\[\]"{}])', r"\\\1", s) + '"'


# ----------------------------------------------------------------------------------------------- library path


def closure_refs(base, cell):
    """(ref, referencing file) pairs: symbol references of the closure schematics and `schematic=` attributes of the
    closure symbols, read from the packed tree."""
    out = []
    for f in cell["closure"]:
        p = os.path.join(base, f["path"])
        try:
            with open(p, "rb") as fh:
                parsed = C.parse_xschem(fh.read().decode("utf-8", "replace"))
        except OSError:
            continue
        if f["path"].lower().endswith(".sch"):
            for inst in parsed["instances"]:
                out.append((inst["sym"].strip().replace("\\", "/"), f["path"]))
        else:
            for blk in (parsed.get("K", ""), parsed.get("G", "")):
                if blk:
                    a = C.parse_attrs(blk)
                    if a.get("schematic"):
                        out.append((a["schematic"].strip().replace("\\", "/"), f["path"]))
    return out


def nearest(paths, ref_dir):
    def score(p):
        a = posixpath.dirname(p).split("/")
        b = ref_dir.split("/") if ref_dir else []
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        return (-k, len(a), p)
    return sorted(paths, key=score)[0]


def derived_dirs(base, cell):
    """Directories that make xschem's library search find the closure files stage 1 resolved."""
    files = [f["path"] for f in cell["closure"]]
    dirs = []
    seen = set()
    for ref, src in closure_refs(base, cell):
        r = re.sub(r"^(\./)+", "", ref)
        if not r or r.startswith(("/", "~", "$", "../")) or re.match(r"^[A-Za-z]:/", r):
            continue
        if not r.lower().endswith((".sym", ".sch")):
            r = r + ".sym"
        hits = [f for f in files if f == r or f.endswith("/" + r)]
        if not hits:
            continue
        hit = nearest(hits, posixpath.dirname(src))
        d = hit[: len(hit) - len(r)].rstrip("/")
        full = os.path.normpath(os.path.join(base, d)) if d else os.path.normpath(base)
        if full not in seen:
            seen.add(full)
            dirs.append(full)
    return dirs


def uses_sg13cmos5l(base, cell):
    return any(re.search(r"(^|/)sg13cmos5l_pr/", ref) for ref, _ in closure_refs(base, cell))


# ----------------------------------------------------------------------------------------------- one run


def run_xschem(args, cell, mode, rc_path, pdk_dir, out_path, log_path):
    """Run xschem once; return dict(status, reason, detail, exit, seconds, sha256, bytes)."""
    tmp = tempfile.mkdtemp(prefix=f"nsx_{cell['id']}_{mode}_", dir=args.tmp)
    try:
        sch = os.path.join(args.tree, C.slug(cell["repo"]), cell["path"])
        tcl = "set bespice_listen_port {}" + ("; set lvs_netlist 1" if mode == "lvs" else "")
        name = cell["id"] + ".spice"
        cmd = [args.xschem, "-n", "-s", "-q", "-x", "-r", "--preinit", f"set XSCHEM_TMP_DIR {tmp}",
               "--rcfile", rc_path, "--tcl", tcl, "-o", tmp, "-N", name, sch]
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "XSCHEM_LIBRARY_PATH",
                                                                "XSCHEM_USER_LIBRARY_PATH", "PYTHONPATH")}
        env.update(HOME=tmp, PWD=tmp, PDK=pdk_dir, PDK_ROOT=args.pdk_root)
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, timeout=args.timeout)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            rc, so, se = "timeout", e.stdout or b"", e.stderr or b""
        dt = round(time.time() - t0, 3)
        log = (so or b"").decode("utf-8", "replace") + (se or b"").decode("utf-8", "replace")
        with open(log_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# cmd: {' '.join(cmd)}\n# exit: {rc}  seconds: {dt}\n")
            f.write(log)
        res = dict(exit=rc, seconds=dt, status="ok", reason=None, detail=[], sha256=None, bytes=0)
        produced = os.path.join(tmp, name)
        text = ""
        if os.path.isfile(produced) and os.path.getsize(produced) > 0:
            with open(produced, "rb") as f:
                data = f.read()
            text = data.decode("utf-8", "replace")
            res["sha256"] = hashlib.sha256(data).hexdigest()
            res["bytes"] = len(data)
            shutil.move(produced, out_path)
        elif os.path.exists(out_path):
            os.remove(out_path)
        reasons = []
        if rc == "timeout":
            reasons.append("timeout")
        elif rc != 0:
            reasons.append(f"xschem_exit_{rc}")
        if not text:
            reasons.append("no_netlist")
        missing = sorted({m.group(1) for m in re.finditer(r"^\*\s*\S+\s+-\s+(\S+)\s+IS MISSING", text, re.M)})
        notfound = sorted({m.group(1) for m in re.finditer(r"Symbol not found:\s*(\S+)", log)})
        if missing or notfound:
            refs = sorted(set(missing) | set(notfound))
            cats = set()
            for x in notfound or missing:
                if x.startswith("/") or re.match(r"^[A-Za-z]:[/\\]", x):
                    cats.add("absolute_path")  # a path on the author's machine (not portable)
                elif re.match(r"^(xschem/)?(sky130_fd_pr|sky130_tests|sg13g2_pr|sg13cmos5l_pr|sg13g2_tests\w*|"
                              r"sg13g2_stdcells|sky130_stdcells)/", x):
                    cats.add("not_in_pinned_pdk")
                elif "/" in x or x.endswith((".sym", ".sch")):
                    cats.add("other")
            reasons.append("unresolved_symbols:" + "+".join(sorted(cats or {"other"})))
            res["detail"] += refs[:20]
        hits = [ln.strip()[:200] for ln in log.splitlines() if MISSING_SCHEMATIC.search(ln)]
        if hits:
            reasons.append("missing_schematic")
            res["detail"] += hits[:5]
        if text and not reasons:
            nl = S.parse_netlist(text, top_hint=os.path.splitext(os.path.basename(cell["path"]))[0])
            n_dev = len(nl["top"]["devices"]) + sum(len(s["devices"]) for s in nl["subckts"].values())
            if n_dev == 0:
                reasons.append("no_device_lines")
        warn = [ln.strip()[:200] for ln in log.splitlines()
                if re.search(r"warning|error", ln, re.I) and not re.search(r"Symbol not found", ln)]
        res["warnings"] = warn[:10]
        res["n_warnings"] = len(warn)
        if reasons:
            res["status"] = "failed"
            res["reason"] = reasons[0]
            res["reasons"] = reasons
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def process(args, cell, pool):
    rec = dict(id=cell["id"], pool=pool, repo=cell["repo"], path=cell["path"], pdk=cell["pdk"],
               closure_sha256=cell["closure_sha256"], sha256_sch=cell["sha256_sch"])
    if cell["pdk"] in NOT_INSTALLED:
        rec.update(status="not_attempted", reason="pdk_not_installed", detail=NOT_INSTALLED[cell["pdk"]])
        return rec
    if cell["pdk"] not in PDKS:
        rec.update(status="not_attempted", reason="pdk_unknown:" + str(cell["pdk"]))
        return rec
    pdk_dir, prlib = PDKS[cell["pdk"]]
    base = os.path.join(args.tree, C.slug(cell["repo"]))
    dirs = derived_dirs(base, cell)
    alias = None
    pdk_libs = [os.path.join(args.pdk_root, pdk_dir, "libs.tech", "xschem", prlib),
                os.path.join(args.pdk_root, pdk_dir, "libs.tech")]
    if cell["pdk"] == "sg13g2" and uses_sg13cmos5l(base, cell):
        alias = "sg13cmos5l_pr->sg13g2_pr"
        pdk_libs.append(args.alias_dir)
    tail = [os.path.join(args.xschem_share, "xschem_library", "devices")]
    pdk_rc = os.path.join(args.pdk_root, pdk_dir, "libs.tech", "xschem", "xschemrc")
    rc_lines = [
        f"# NSX stage-2 netlisting rc for {cell['id']} (generated by scripts/nsx_tools/netlist.py)",
        f"source {tcl_quote(pdk_rc)}",
        "set XSCHEM_LIBRARY_PATH [join [list $XSCHEM_LIBRARY_PATH " +
        " ".join(tcl_quote(d) for d in pdk_libs + dirs + tail) + "] :]",
        "",
    ]
    rc_path = os.path.join(args.out, "rc", cell["id"] + ".tcl")
    with open(rc_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rc_lines))
    rec.update(pdk_dir=pdk_dir, pdk_alias=alias, n_lib_dirs=len(dirs),
               lib_dirs=[os.path.relpath(d, args.tree) for d in dirs])
    modes = {}
    for mode in MODES:
        modes[mode] = run_xschem(args, cell, mode, rc_path, pdk_dir,
                                 os.path.join(args.out, mode, cell["id"] + ".spice"),
                                 os.path.join(args.out, "logs", f"{cell['id']}.{mode}.log"))
    rec["modes"] = modes
    bad = [m for m in MODES if modes[m]["status"] != "ok"]
    rec["status"] = "ok" if not bad else "failed"
    rec["reason"] = None if not bad else modes[bad[0]]["reason"]
    rec["failed_modes"] = bad
    return rec


# ----------------------------------------------------------------------------------------------- main


def load_cells(lists):
    def rd(fn):
        with open(os.path.join(lists, fn), encoding="utf-8") as f:
            return json.load(f)
    cells = []
    for c in rd("candidates_stage1.json")["candidates"]:
        cells.append((c, "candidate"))
    for c in rd("nsx_dev_pool.json")["cells"]:
        cells.append((c, "dev"))
    for pr in rd("ceiling_pool_stage1.json")["pairs"]:
        for c in pr["cells"]:
            cells.append((c, "ceiling_stage1"))
    return cells


def xschem_version(xschem, tmp_parent):
    tmp = tempfile.mkdtemp(prefix="nsx_version_", dir=tmp_parent)
    try:
        # private HOME: xschem creates ~/.xschem on start, which must not touch the shared account
        env = {k: v for k, v in os.environ.items() if k != "DISPLAY"}
        env.update(HOME=tmp, PWD=tmp)
        p = subprocess.run([xschem, "-v"], capture_output=True, timeout=30, cwd=tmp, env=env)
        txt = (p.stdout + p.stderr).decode("utf-8", "replace")
        m = re.search(r"XSCHEM V[\w.\-]+", txt)
        return m.group(0) if m else txt.strip()[:80]
    except Exception as e:  # pragma: no cover
        return f"unknown ({e})"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pdk-root", default=f"{N2S_ROOT}/pdk")
    ap.add_argument("--xschem", default=f"{N2S_ROOT}/envs/eda/bin/xschem")
    ap.add_argument("--xschem-share", default=f"{N2S_ROOT}/envs/eda/share/xschem")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--tmp", default=None, help="parent of the per-run temp dirs (default: <out>/tmp)")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--pools", nargs="*", default=None, help="restrict to pools (candidate, dev, ceiling_stage1)")
    a = ap.parse_args()
    a.tree = os.path.abspath(a.tree)
    a.out = os.path.abspath(a.out)
    for d in ("sim", "lvs", "logs", "rc", "tmp", "alias"):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    a.tmp = a.tmp or os.path.join(a.out, "tmp")
    # sg13cmos5l alias: <out>/alias/sg13cmos5l_pr -> <PDK_ROOT>/ihp-sg13g2/libs.tech/xschem/sg13g2_pr
    a.alias_dir = os.path.join(a.out, "alias")
    link = os.path.join(a.alias_dir, "sg13cmos5l_pr")
    target = os.path.join(a.pdk_root, "ihp-sg13g2", "libs.tech", "xschem", "sg13g2_pr")
    if not os.path.islink(link):
        os.symlink(target, link)
    cells = load_cells(a.lists)
    if a.only:
        cells = [(c, p) for c, p in cells if c["id"] in set(a.only)]
    if a.pools:
        cells = [(c, p) for c, p in cells if p in set(a.pools)]
    seen = set()
    uniq = []
    for c, p in cells:
        if (c["id"], p) not in seen:
            seen.add((c["id"], p))
            uniq.append((c, p))
    t0 = time.time()
    results = []
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(process, a, c, p) for c, p in uniq]
        for f in cf.as_completed(futs):
            results.append(f.result())
    results.sort(key=lambda r: (r["pool"], r["id"]))
    meta = dict(schema=SCHEMA, xschem=a.xschem, xschem_version=xschem_version(a.xschem, a.tmp),
                xschem_package="litex-hub xschem 3.4.4_558_g6405ac4c",
                pdks={"sky130": "open_pdks sky130A 1.0.471_0_g97d0844 (pdk/sky130A)",
                      "sg13g2": "IHP-Open-PDK v0.3.0 5cccb161f7492697cfa52eb14dc03beb00bdca9e (pdk/ihp-sg13g2)"},
                modes={"sim": "xschem -n -s -q -x -r (simulation mode)",
                       "lvs": "same plus 'set lvs_netlist 1' (LVS mode)"},
                library_path_rule=__doc__.split("Library path of a run")[1].split("Each run gets")[0].strip(),
                tool_sha256={fn: C.sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn))
                             for fn in ("netlist.py", "nsx_common.py", "nsx_spice.py")})
    with open(os.path.join(a.out, "netlist_results.json"), "w", encoding="ascii", newline="\n") as f:
        f.write(canon_json(dict(meta, n=len(results), cells=results)))
    shutil.rmtree(a.tmp, ignore_errors=True)
    # aggregate summary only
    tally = collections.Counter((r["pool"], r["pdk"], r["status"]) for r in results)
    reasons = collections.Counter((r["pool"], r["pdk"], r.get("reason")) for r in results if r["status"] != "ok")
    print(f"cells: {len(results)}  wall: {time.time() - t0:.1f}s")
    for k, v in sorted(tally.items()):
        print("  ", k, v)
    print("failure reasons:")
    for k, v in sorted(reasons.items(), key=lambda kv: (kv[0][0], kv[0][1], str(kv[0][2]))):
        print("  ", k, v)


if __name__ == "__main__":
    main()
