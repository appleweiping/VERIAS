"""Harvest the analog-canvas Gallery's dataset comparisons (public, bulk download permitted).

For every comparison of each reference dataset (AnalogGenie, CircuitThink, AMS-Net, AnalogRetriever, Image2Net)
this downloads, through the documented public API (docs/specs/community-gallery.md of analog-canvas):

  * the redrawn project with its extracted SPICE netlist  GET /api/gallery/<id>?netlist=spice
  * the dataset's own netlist                              GET /api/gallery/sources/<key>/comparisons/<id>
  * the original figure                                    GET /api/gallery/sources/<key>/comparisons/<id>/figure?v=

Usage policy of the site: every public Gallery circuit is free to read, download in bulk and use for any purpose;
circuits from reference datasets keep their dataset's license (recorded per source in the manifest).

Files go to data/external/gallery/<key>/ (gitignored). Re-running resumes: a file is kept if it parses.
Writes data/external/gallery/manifest.json and a committed summary at data/gallery_manifest.json.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://analog-canvas.tokenzhang.com"
UA = "n2s-research-harvester/1.0"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external" / "gallery"


def get(url: str, *, binary: bool = False, tries: int = 4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "")
            return (data, ctype) if binary else json.loads(data)
        except urllib.error.HTTPError as e:  # 404 etc. are final
            if e.code in (400, 401, 403, 404, 410):
                raise
            last = e
        except Exception as e:  # network / parse: retry with backoff
            last = e
        time.sleep(2 ** i)
    raise RuntimeError(f"{url}: {last}")


def _write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _valid_gz_json(path: Path) -> bool:
    try:
        with gzip.open(path, "rt") as f:
            json.load(f)
        return True
    except Exception:
        return False


def fetch_one(key: str, row: dict) -> dict:
    cid = row["id"]
    d = OUT / key
    rec = {"id": cid, "verdict": row.get("verdict"), "errors": []}
    proj = d / "entries" / f"{cid}.json.gz"
    if not (proj.exists() and _valid_gz_json(proj)):
        try:
            obj = get(f"{BASE}/api/gallery/{cid}?netlist=spice")
            _write_atomic(proj, gzip.compress(json.dumps(obj).encode()))
        except Exception as e:
            rec["errors"].append(f"entry: {e}")
    src = d / "source_netlists" / f"{cid}.json"
    if not src.exists():
        try:
            obj = get(f"{BASE}/api/gallery/sources/{key}/comparisons/{cid}")
            _write_atomic(src, json.dumps(obj).encode())
        except Exception as e:
            rec["errors"].append(f"source: {e}")
    figs = list((d / "figures").glob(f"{cid}.*"))
    if not figs:
        try:
            v = row.get("figureRevision") or ""
            data, ctype = get(f"{BASE}/api/gallery/sources/{key}/comparisons/{cid}/figure?v={v}", binary=True)
            ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(ctype.split(";")[0].strip(), "bin")
            _write_atomic(d / "figures" / f"{cid}.{ext}", data)
        except Exception as e:
            rec["errors"].append(f"figure: {e}")
    return rec


def fetch_extra(key: str, cid: str) -> dict:
    rec = {"id": cid, "errors": []}
    proj = OUT / key / "entries" / f"{cid}.json.gz"
    if not (proj.exists() and _valid_gz_json(proj)):
        try:
            obj = get(f"{BASE}/api/gallery/{cid}?netlist=spice")
            _write_atomic(proj, gzip.compress(json.dumps(obj).encode()))
        except Exception as e:
            rec["errors"].append(f"entry: {e}")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="", help="comma list of source keys (default: all with comparisons)")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--max", type=int, default=0, help="per-source cap for a trial run (0 = all)")
    ap.add_argument("--extra-entries", action="store_true",
                    help="also fetch the source's redraws that have no comparison record (entry + netlist only)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sources = get(f"{BASE}/api/gallery/sources")["sources"]
    want = set(filter(None, a.sources.split(",")))
    manifest = {"base": BASE, "harvested_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sources": {}}
    old = OUT / "manifest.json"
    if old.exists():  # keep records of sources not processed in this run
        try:
            manifest["sources"].update(json.loads(old.read_text()).get("sources", {}))
        except Exception:
            pass
    total_err = 0
    for s in sources:
        key = s["key"]
        if not s.get("comparisons") or (want and key not in want):
            continue
        d = OUT / key
        for sub in ("entries", "source_netlists", "figures"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        cmp = get(f"{BASE}/api/gallery/sources/{key}/comparisons")
        (d / "comparisons.json").write_text(json.dumps(cmp, indent=1))
        rows = cmp["comparisons"][: a.max or None]
        recs = []
        with cf.ThreadPoolExecutor(a.concurrency) as ex:
            futs = [ex.submit(fetch_one, key, r) for r in rows]
            for i, f in enumerate(cf.as_completed(futs), 1):
                recs.append(f.result())
                if i % 200 == 0:
                    print(f"{key}: {i}/{len(rows)}", flush=True)
        errs = [r for r in recs if r["errors"]]
        total_err += len(errs)
        verdicts: dict[str, int] = {}
        for r in rows:
            verdicts[r.get("verdict") or "?"] = verdicts.get(r.get("verdict") or "?", 0) + 1
        extra = []
        if a.extra_entries:
            have = {r["id"] for r in rows}
            ids, cursor = [], None
            while True:
                url = f"{BASE}/api/gallery?source={key}&limit=60&order=oldest" + (f"&cursor={cursor}" if cursor else "")
                page = get(url)
                ids += [e["id"] for e in page.get("entries", [])]
                cursor = page.get("nextCursor")
                if not cursor:
                    break
            todo = [i for i in ids if i not in have]
            with cf.ThreadPoolExecutor(a.concurrency) as ex:
                extra = list(ex.map(lambda i: fetch_extra(key, i), todo))
            (d / "extra_entries.json").write_text(json.dumps({"ids": todo}, indent=0))
            print(f"{key}: {len(todo)} extra entries without comparison, "
                  f"{sum(1 for r in extra if r['errors'])} with errors", flush=True)
        manifest["sources"][key] = {
            "name": s.get("name"), "license": s.get("license"), "homepage": s.get("homepage"),
            "paper": s.get("paper"), "comparisons": len(rows), "verdicts": verdicts,
            "comparisons_sha256": hashlib.sha256((d / "comparisons.json").read_bytes()).hexdigest(),
            "failed": [{"id": r["id"], "errors": r["errors"]} for r in errs],
            "extra_entries": len(extra) if a.extra_entries else (
                len(json.loads((d / "extra_entries.json").read_text())["ids"]) if (d / "extra_entries.json").exists() else 0),
            "extra_failed": [{"id": r["id"], "errors": r["errors"]} for r in extra if r["errors"]],
        }
        print(f"{key}: {len(rows)} comparisons, {len(errs)} with errors, verdicts {verdicts}", flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (ROOT / "data" / "gallery_manifest.json").write_text(json.dumps(manifest, indent=1))
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
