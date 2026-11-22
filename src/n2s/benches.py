"""Benchmark registry (round 8): pair directories and manifests of every benchmark the harnesses run on.

  r7      data/external/r7_bench/<id>       data/r7_bench/manifest.json   splits dev / val / test (round 7)
  core40  data/external/r8_core40/<id>      data/r8_core40/manifest.json  split core40 (AMSchem Core40, B1)

Pair ids are unique across benchmarks, so a pair's directory follows from its id (`BENCH / pid`), and `manifest()`
is the union of the manifests (each record carries its own split). The knowledge built from dev official drawings
(learned conventions, the layout prior, the exemplar pool: n2s.topo_sim) stays the r7 dev split's.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCHES = {"r7": (ROOT / "data/external/r7_bench", ROOT / "data/r7_bench/manifest.json"),
           "core40": (ROOT / "data/external/r8_core40", ROOT / "data/r8_core40/manifest.json")}


@lru_cache(maxsize=1)
def _owner() -> dict:
    out = {}
    for name, (_d, man) in BENCHES.items():
        if man.exists():
            for r in json.loads(man.read_text())["pairs"]:
                out.setdefault(r["id"], name)
    return out


def pair_dir(pid: str) -> Path:
    return BENCHES[_owner().get(pid, "r7")][0] / pid


class _Bench:
    """`BENCH / pid` -> the pair's directory in whichever benchmark holds it (r7 when unknown)."""

    def __truediv__(self, pid) -> Path:
        return pair_dir(str(pid))

    def __fspath__(self) -> str:                 # the r7 root, for code that lists the directory
        return str(BENCHES["r7"][0])

    def __str__(self) -> str:
        return str(BENCHES["r7"][0])


BENCH = _Bench()
# splits locked until the freeze: our test split and AMSchem Core40 (an external test benchmark: no method or
# constant is chosen on it; the harnesses refuse it without --i-am-frozen)
LOCKED = ("test", "core40")


def manifest() -> dict:
    """{"pairs": [...]} over every benchmark (the r7 summary is not merged)."""
    pairs = []
    for _name, (_d, man) in BENCHES.items():
        if man.exists():
            pairs += json.loads(man.read_text())["pairs"]
    return {"pairs": pairs}
