"""Try the framework's strict loader on the primary netlist of every ALIGN pair (data/align_pairs/manifest.json).

  python scripts/align_pairs_parse.py [--pairs data/align_pairs] [--netlist-key primary_netlist]
Prints one JSON line per pair: device count, kinds, ports, or the parser's rejection.
"""
import argparse
import json
import sys
import traceback
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default=str(ROOT / "data/align_pairs"))
    a = ap.parse_args()
    from run_align_deepseek import load_item
    man = json.loads((Path(a.pairs) / "manifest.json").read_text(encoding="utf-8"))
    ok = 0
    for r in man["pairs"]:
        f = Path(a.pairs) / r["id"] / r["primary_netlist"]
        try:
            c = load_item(f)["circuit"]
            kinds = Counter(d.kind for d in c.devices)
            rec = {"id": r["id"], "ok": True, "n_dev": len(c.devices), "kinds": dict(kinds),
                   "ports": [p.name for p in c.interface.ports][:20]}
            ok += 1
        except Exception as e:  # noqa: BLE001 - reported
            rec = {"id": r["id"], "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
        print(json.dumps(rec), flush=True)
    print(f"{ok}/{len(man['pairs'])} parsed")


if __name__ == "__main__":
    main()
