#!/usr/bin/env python3
"""Verify all retained EDA archives and installed package identities against the lock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit


def main():
    scripts = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, default=Path(os.environ.get("N2S_CLOUD_PREFIX", "/workspace/n2s-cloud")))
    args = parser.parse_args()
    base = args.prefix.resolve()
    locked = json.loads((scripts / "eda-packages.lock.json").read_text())["packages"]
    explicit = [line for line in (scripts / "eda-explicit.txt").read_text().splitlines() if line.startswith("https://")]
    expected = {row["url"] + "#" + row["md5"] for row in locked}
    if len(expected) != len(locked) or set(explicit) != expected or len(explicit) != len(locked):
        raise SystemExit("EDA explicit list and checksum lock disagree")
    installed = [json.loads(path.read_text()) for path in (base / "eda/conda-meta").glob("*.json")]
    if len(installed) != len(locked):
        raise SystemExit(f"Installed EDA package count mismatch: {len(installed)} vs {len(locked)}")
    identities = {row.get("fn") or Path(urlsplit(row["url"]).path).name for row in installed}
    if identities != {row["name"] for row in locked}:
        raise SystemExit("Installed EDA package identities differ from the lock")
    records = []
    for row in locked:
        candidates = list((base / "eda-cache").rglob(row["name"]))
        candidates = [path for path in candidates if path.is_file()]
        if not candidates:
            raise SystemExit(f"Missing retained EDA archive: {row['name']}; preserve eda-cache for verification")
        for path in candidates:
            data = path.read_bytes()
            if (len(data) != row["bytes"] or hashlib.md5(data).hexdigest() != row["md5"]
                    or hashlib.sha256(data).hexdigest() != row["sha256"]):
                raise SystemExit(f"EDA archive checksum mismatch: {path}")
        records.append(dict(row, path=str(candidates[0])))
    (base / "eda-packages-verified.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"{len(records)} EDA archives verified (MD5 + SHA256); installed identities match")


if __name__ == "__main__":
    main()
