"""The dev hold-out (review r7-llm): anything fitted on dev official drawings and used in a dev evaluation leaves out
the dev_confirm90 families AND every dev pair that is a near duplicate (topology similarity >= NEAR_DUPLICATE_SIM) of
a dev_confirm90 pair, in another family. Before, isomorphic dev pairs in other families (ag-2533 ~ ag-2519, ...) stayed
in the hold-out prior's and the learned conventions' training data. Deterministic, offline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import topo_sim as T  # noqa: E402

KNOW = ROOT / "src/n2s/studio/knowledge"


def test_no_training_pair_is_a_near_duplicate_of_a_holdout_query():
    h = T.holdout_ids()
    sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    ids = set(h["ids"])
    assert set(h["families"]) == set(sub["holdout_families"])
    assert {p for p, r in man.items() if r["split"] == "dev" and r["family"] in h["families"]} <= ids
    assert set(sub["dev_confirm90"]) <= ids
    # the review's isomorphic pairs in other families are held out now, each with its dev_confirm90 query
    for dup, q in (("ag-1448", "ag-1446"), ("ag-1541", "ag-1525"), ("ag-2519", "ag-2533"), ("ag-3042", "ag-3030")):
        assert dup in ids and h["near_duplicates"][dup][0] in (q, "ag-3036") and h["near_duplicates"][dup][1] >= 0.99
        assert man[dup]["family"] not in h["families"]
    # nothing left in the training pool (every dev pair, any reference: the prior trains on all) is a near duplicate
    # of a hold-out query (signatures from the exemplar index, else from the pair's netlist)
    from n2s.bench7 import load_design
    sigs = {e["id"]: e["_sig"] for e in T.load_index()}
    for p, r in man.items():
        if r["split"] == "dev" and p not in sigs:
            try:
                sigs[p] = T.signature(load_design((T.BENCH / p / "input.sp").read_text(), p, flatten=False))
            except Exception:  # noqa: BLE001 - unreadable pairs are fitted on by nothing
                continue
    qs = [sigs[q] for q in sub["dev_confirm90"]]
    train = [p for p in sigs if p not in ids]
    assert len(qs) == 90 and len(train) > 2400
    assert max(T.topo_sim(q, sigs[p]) for p in train for q in qs) < T.NEAR_DUPLICATE_SIM


def test_the_conventions_and_the_hold_out_prior_were_fitted_without_them():
    h = T.holdout_ids()
    meta = json.loads((KNOW / "learned_conventions.json").read_text())["meta"]
    exact_dev = set(T.dev_ids())
    assert meta["holdout_pairs"] == len(set(h["ids"]) & exact_dev)
    assert meta["n_used"] + meta["holdout_pairs"] + meta["n_failed"] == meta["n_pairs"]
    assert set(meta["holdout_near_duplicates"]) == set(h["near_duplicates"]) & exact_dev
    ev = json.loads((ROOT / "results/r7/prior_eval_devholdout.json").read_text())["train"]
    assert ev["holdout_pairs"] == len(h["ids"]) and set(ev["holdout_near_duplicates"]) == set(h["near_duplicates"])
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    assert ev["circuits"] == sum(1 for r in man if r["split"] == "dev") - len(h["ids"])


def test_a_dev_evaluation_pair_sees_no_held_out_exemplar():
    """Merge review finding 16: the exemplar pool of a dev evaluation query kept the other evaluation pairs, so
    ag-2455 and ag-2456 (adjacent ids, other families, sim 0.92) were each other's transferred grid, ag-1047 /
    ag-1077 too, and ag-3257 got ag-3352. A held-out query now sees no held-out pair (as the prior and the
    conventions); a val / test query, a dev pair outside the hold-out and a user's netlist keep the whole dev pool."""
    from types import SimpleNamespace

    from n2s.bench7 import load_design

    held = T.holdout_set()
    assert held == frozenset(T.holdout_ids()["ids"])

    def q(pid, name=None):
        return SimpleNamespace(circuit=load_design((T.BENCH / pid / "input.sp").read_text(), pid, flatten=False),
                               name=name or pid)

    for pid, was in (("ag-2455", "ag-2456"), ("ag-2456", "ag-2455"), ("ag-1047", "ag-1077"), ("ag-3257", "ag-3352")):
        ex = T.exemplars(q(pid), 5, min_sim=0.6)
        assert not {e["id"] for e in ex} & held, pid
        old = T.exemplars(q(pid), 1, min_sim=0.6, exclude_holdout=False)
        assert old and old[0]["id"] == was                  # what the pool gave before
    assert [e["id"] for e in T.exemplars(q("ag-2455"), 1, min_sim=0.6)] == ["ag-2451"]
    # a user's own netlist of the same circuit keeps the evaluation pairs (not a benchmark query)
    assert "ag-2456" in {e["id"] for e in T.exemplars(q("ag-2455", "my_own_netlist"), 3, min_sim=0.6)}
