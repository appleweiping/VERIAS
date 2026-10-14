"""Benchmark sets for the probe engine (round-2 loaders, same definitions as `scripts/run_bench.load_set`, without
importing the round-2 runner and its baselines).  The data live under `n2s.datasets.DATA` (pw-server)."""
from __future__ import annotations

from functools import lru_cache


def _D():
    from n2s import datasets as D
    return D


def tier(it) -> str:
    return _D().size_tier(len(it["circuit"].devices))


@lru_cache(maxsize=1)
def ag_main():
    D = _D()
    return D.stratified(D.analoggenie(), 30, 0)


def ag_dev_sl():
    return [it for it in ag_main() if tier(it) != "XL(>45)"]


def ag_dev_xl():
    return [it for it in ag_main() if tier(it) == "XL(>45)"]


@lru_cache(maxsize=1)
def ag_test():
    D = _D()
    main_ids = {it["id"] for it in ag_main()}
    pool = [it for it in D.analoggenie() if it["id"] not in main_ids]
    return [it for it in D.stratified(pool, 30, 1) if tier(it) != "XL(>45)"]


@lru_cache(maxsize=1)
def align_main():
    return [it for it in _D().align() if len(it["circuit"].devices) <= 500]


@lru_cache(maxsize=1)
def ltspice():
    """LTspice circuits, one per id: the round-2 loader yields 54 items but two ids occur twice
    (lt_BJT_for_simple_current_regulation, lt_Cockcroft_walton_multiplier: the same .asc in two folders, netlists
    strictly equivalent); the first occurrence (path order) is kept -> 52 circuits (E21's '52/54')."""
    out, seen = [], set()
    for it in _D().circuits_ltspice():
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        out.append(it)
    return out


@lru_cache(maxsize=1)
def anon_raw():
    return _D().anon_set(15, 0)


@lru_cache(maxsize=1)
def analoggenie_all():
    return _D().analoggenie()


def by_id(ids):
    """Items for a list of ids across AG (all), ALIGN, LTspice and the anon set (anon ids end in '_anon')."""
    want = set(ids)
    out = {}
    for src in (ag_main, align_main, ltspice, anon_raw):
        for it in src():
            if it["id"] in want:
                out[it["id"]] = it
    missing = want - set(out)
    if missing:
        for it in analoggenie_all():
            if it["id"] in missing:
                out[it["id"]] = it
    return [out[i] for i in ids if i in out]


SMOKE12 = ["ag2390", "ag2504", "ag0469", "ag0205", "al_five_transistor_ota", "al_telescopic_ota",
           "al_double_tail_sense_amplifier", "al_switched_capacitor_filter", "lt_A_class_amplifier_bjt",
           "lt_Example_of_mutually_coupled_inductors", "lt_Double_stage_common_emitter_amplifier",
           "lt_Common_emitter_amplifier_design"]


__all__ = ["tier", "ag_main", "ag_dev_sl", "ag_dev_xl", "ag_test", "align_main", "ltspice", "anon_raw",
           "analoggenie_all", "by_id", "SMOKE12"]
