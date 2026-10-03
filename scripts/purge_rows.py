"""Remove rows of given methods from a results.jsonl (backup kept) so run_bench re-runs them.
Usage: python scripts/purge_rows.py runs/X/results.jsonl weave,human"""
import shutil
import sys
import time

path, methods = sys.argv[1], set(sys.argv[2].split(","))
shutil.copy(path, f"{path}.bak{int(time.time())}")
lines = open(path).read().splitlines()
import json  # noqa: E402
keep = [l for l in lines if json.loads(l).get("method") not in methods]
open(path, "w").write("\n".join(keep) + ("\n" if keep else ""))
print(f"{path}: kept {len(keep)} of {len(lines)} rows (removed {len(lines) - len(keep)})")
