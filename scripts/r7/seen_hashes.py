"""Topology hashes of every circuit used in earlier rounds (development or evaluation), for the round-7 split.

Round-7 test families must never contain a circuit that shaped the engine, the house rules or the knowledge base
in rounds 2-6. This collects the exact and skeleton topology hashes (n2s.bench7.topo_hash) of:
  * round-2 sets: AnalogGenie ag_main (dev, 107) and ag_test (held-out, 90), ALIGN (39), Circuits-LTSpice (52);
  * round-6 benchmark r6_bench (213 pairs: dev, test, test2, test3 - all were read during round-6 work).
Writes data/r7_bench/seen_hashes.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from n2s.bench7 import load_design, topo_hash  # noqa: E402


def main() -> int:
    import run_bench  # round-2 set definitions (load_set)

    seen: dict[str, dict] = {}

    def add(origin: str, cid: str, circ):
        try:
            seen[f"{origin}:{cid}"] = {"origin": origin, "topo": topo_hash(circ), "skeleton": topo_hash(circ, skeleton=True),
                                       "n_dev": len(circ.devices)}
        except Exception as e:  # noqa: BLE001
            seen[f"{origin}:{cid}"] = {"origin": origin, "error": str(e)[:200]}

    for name in ("ag_main", "ag_test", "align", "ltspice"):
        try:
            items = run_bench.load_set(name, 30, 0)
        except Exception as e:  # noqa: BLE001
            print(f"{name}: cannot load ({e})")
            continue
        for it in items:
            add(f"r2_{name}", it["id"], it["circuit"])
        print(f"{name}: {len(items)}")
    n6 = 0
    for p in sorted((ROOT / "data/r6_bench").glob("*/input.sp")):
        try:
            add("r6_bench", p.parent.name, load_design(p.read_text(errors="ignore"), p.parent.name))
            n6 += 1
        except Exception as e:  # noqa: BLE001
            seen[f"r6_bench:{p.parent.name}"] = {"origin": "r6_bench", "error": str(e)[:200]}
    print(f"r6_bench: {n6}")
    out = ROOT / "data/r7_bench/seen_hashes.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(seen, indent=0))
    print(f"{len(seen)} seen circuits -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
