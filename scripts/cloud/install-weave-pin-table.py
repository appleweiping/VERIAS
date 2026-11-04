#!/usr/bin/env python3
"""Install the original pinned LTspice pin table, without running the Weave baseline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def verify(data, row):
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if (len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]
            or blob != row["git_blob"]):
        raise ValueError(f"source checksum mismatch: {row['path']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path,
                        default=Path(os.environ.get("N2S_CLOUD_PREFIX", "/workspace/n2s-cloud")) / "weave")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    lock = Path(__file__).with_name("weave-sources.lock.json")
    manifest = json.loads(lock.read_text())
    for row in manifest["files"]:
        destination = args.prefix / row["path"]
        if not args.verify_only and not destination.exists():
            with tempfile.TemporaryDirectory(prefix="weave-pin-table-") as directory:
                downloaded = Path(directory) / "download"
                subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                                "--retry", "2", "--connect-timeout", "20", "--max-time", "120",
                                "--proto", "=https", "--proto-redir", "=https", "--tlsv1.2",
                                row["url"], "--output", str(downloaded)], check=True)
                data = downloaded.read_bytes()
                verify(data, row)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
        verify(destination.read_bytes(), row)
    if not args.verify_only:
        (args.prefix / "SOURCES.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {len(manifest['files'])} original Weave files: LTspice pin table and license statement only")


if __name__ == "__main__":
    main()
