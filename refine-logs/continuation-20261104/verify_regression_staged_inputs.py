"""Bind a completed unchanged-input regression to the actual staged Git blobs."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regression", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    repo = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    start = json.loads((args.regression / "START_SNAPSHOT.json").read_text())
    final = json.loads((args.regression / "FINAL.json").read_text())
    assert final["status"] == "passed" and final["same_source_snapshot"]
    assert not final["source_changes_during_run"]
    index = {}
    for row in subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=repo).split(b"\0"):
        if not row:
            continue
        header, path = row.split(b"\t", 1)
        mode, oid, stage = header.split()
        if stage != b"0":
            raise ValueError("Unmerged index cannot certify tested inputs")
        index[path.decode()] = (mode.decode(), oid.decode())
    missing = sorted(set(start["sha256"]) - set(index))
    assert not missing, {"tested_inputs_missing_from_index": missing}
    paths = sorted(start["sha256"])
    assert all(index[p][0] in ("100644", "100755") for p in paths)
    blob_ids = sorted({index[p][1] for p in paths})
    output = subprocess.check_output(
        ["git", "cat-file", "--batch"],
        input=("\n".join(blob_ids) + "\n").encode(), cwd=repo)
    offset, hashes = 0, {}
    for expected in blob_ids:
        end = output.index(b"\n", offset)
        oid, kind, size = output[offset:end].decode().split()
        assert oid == expected and kind == "blob"
        offset = end + 1
        size = int(size)
        data = output[offset:offset + size]
        assert len(data) == size and output[offset + size:offset + size + 1] == b"\n"
        hashes[oid] = hashlib.sha256(data).hexdigest()
        offset += size + 1
    assert offset == len(output)
    differences = {p: {"tested": start["sha256"][p], "staged": hashes[index[p][1]]}
                   for p in paths if start["sha256"][p] != hashes[index[p][1]]}
    report = {
        "checked_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "passed" if not differences else "failed",
        "regression": str(args.regression),
        "regression_snapshot_sha256": hashlib.sha256((args.regression / "START_SNAPSHOT.json").read_bytes()).hexdigest(),
        "regression_final_sha256": hashlib.sha256((args.regression / "FINAL.json").read_bytes()).hexdigest(),
        "staged_tree": subprocess.check_output(["git", "write-tree"], cwd=repo, text=True).strip(),
        "inputs_checked": len(paths),
        "scope": "All Python producer files and all regular test fixtures and ALIGN dataset/context files captured by the regression; actual staged Git blob bytes, not workspace copies.",
        "differences": differences,
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("status", "inputs_checked", "staged_tree", "differences")}))
    return 0 if not differences else 1


if __name__ == "__main__":
    raise SystemExit(main())
