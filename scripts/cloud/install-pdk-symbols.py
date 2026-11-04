#!/usr/bin/env python3
"""Install pinned, unmodified official Xschem files; no simulator/foundry models."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    scripts = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path,
                        default=Path(os.environ.get("N2S_CLOUD_PREFIX", "/workspace/n2s-cloud")) / "pdk")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((scripts / "pdk-sources.lock.json").read_text())
    args.prefix.mkdir(parents=True, exist_ok=True)
    for row in manifest["files"]:
        destination = args.prefix / row["path"]
        if not args.verify_only:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="pdk-symbols-") as directory:
                downloaded = Path(directory) / "download"
                subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                                "--retry", "2", "--connect-timeout", "20", "--max-time", "120",
                                "--proto", "=https", "--proto-redir", "=https", "--tlsv1.2",
                                row["url"], "--output", str(downloaded)], check=True)
                data = downloaded.read_bytes()
                if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                    raise ValueError(f"download checksum mismatch: {row['path']}")
                destination.write_bytes(data)
        data = destination.read_bytes()
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"installed checksum mismatch: {row['path']}")
    if not args.verify_only:
        (args.prefix / "SOURCES.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {len(manifest['files'])} original files: symbols only, no simulation models")


if __name__ == "__main__":
    main()
