"""Engine readability gate (scripts/r7/engine_gate.py): compare / same / table on synthetic run records.

Offline and fast: no engine run, the records are written by hand into two run dirs."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("engine_gate", ROOT / "scripts" / "r7" / "engine_gate.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

TERMS0 = {k: 0.5 for k in G.TERMS}
# pair -> (tier, type); 'filter' is a singleton type
PAIRS = {"p1": ("simple", "amplifier"), "p2": ("simple", "filter"), "p3": ("medium", "amplifier"),
         "p4": ("medium", "power"), "p5": ("complex", "power"), "p6": ("complex", "power")}
META = {"harness": G.HARNESS, "time_limit": 5.0, "seed": 0, "tau": 0.7, "prior_sha": "abc", "dirty": False,
        "code_version": "c0", "pair_set": "synthetic", "pairs": sorted(PAIRS)}


def rec(pair, df=0.5, bends=40, cross=10, area=8.0, exact=True, rung=0, terms=None, **kw):
    tier, typ = PAIRS[pair]
    r = {"pair": pair, "arm": "x", "tier": tier, "type": typ, "exact": exact, "rung": rung, "DF_X": df,
         "bends": bends, "crossings": cross, "area_s2_dev": area, "wire_s_dev": 5.0, "labels": 3,
         "terms": dict(terms or TERMS0), "label_rollbacks": [], "port_labelled": [], "time": 1.0,
         "drawing_sha": f"{pair}-{df}-{bends}-{cross}-{area}"}
    r.update(kw)
    r["DF_X_all"] = G.df_all(r)
    return r


def write_run(d: Path, arms: dict, meta=None):
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps({**META, **(meta or {}), "arms": sorted(arms)}))
    for arm, rows in arms.items():
        (d / f"{arm}.jsonl").write_text("".join(json.dumps({**r, "arm": arm}) + "\n" for r in rows))


def base_rows(**kw):
    return [rec(p, **kw) for p in sorted(PAIRS)]


@pytest.fixture
def base(tmp_path):
    d = tmp_path / "base"
    write_run(d, {"rules": base_rows(), "oracle": base_rows(df=0.7, bends=30, cross=4)})
    return d


def test_identical_runs_tie_everywhere(base, tmp_path):
    new = tmp_path / "new"
    write_run(new, {"rules": base_rows(), "oracle": base_rows(df=0.7, bends=30, cross=4)})
    res = G.compare(base, new, targets=[])
    assert res["verdict"]["pass"], res["verdict"]
    r = res["arms"]["rules"]
    o = r["overall"]
    assert (o["n"], o["wins"], o["ties"], o["losses"]) == (6, 0, 6, 0)
    assert o["d_mean"] == 0 and o["ci_lo"] == 0 and o["ci_hi"] == 0
    assert r["drawings_changed"] == 0 and r["rung_changes"] == [] and r["review_pairs"] == []
    # a change that claims to target the arms must lower bends and crossings: identical runs fail that
    res_t = G.compare(base, new)                       # default: every arm targeted
    assert not res_t["verdict"]["pass"]
    assert {"rules:bends", "rules:crossings", "oracle:bends", "oracle:crossings"} <= set(res_t["verdict"]["failed"])
    assert G.same(base, new)["differ"] == 0


def test_targeted_improvement_passes_with_paired_stats(base, tmp_path):
    new = tmp_path / "new"
    dfs = {"p1": 0.52, "p2": 0.5, "p3": 0.55, "p4": 0.49, "p5": 0.6, "p6": 0.58}
    write_run(new, {"rules": [rec(p, df=dfs[p], bends=30, cross=6) for p in sorted(PAIRS)],
                    "oracle": base_rows(df=0.7, bends=30, cross=4)})
    res = G.compare(base, new, targets=["rules"])
    assert res["verdict"]["pass"], res["verdict"]
    r = res["arms"]["rules"]
    o = r["overall"]
    assert (o["wins"], o["ties"], o["losses"]) == (4, 1, 1)
    assert o["d_mean"] == pytest.approx(sum(dfs.values()) / 6 - 0.5)
    assert o["ci_lo"] <= o["d_mean"] <= o["ci_hi"]
    assert G.compare(base, new, targets=["rules"])["arms"]["rules"]["overall"]["ci_lo"] == o["ci_lo"]   # fixed seed
    assert r["worst_pairs"][0]["pair"] == "p4" and r["worst_pairs"][0]["delta"] == pytest.approx(-0.01)
    assert r["tiers"]["complex"]["d_mean"] == pytest.approx(0.09)
    assert r["types"]["power"]["n"] == 3
    assert r["checks"]["bends"]["groups"]["complex"]["ok"] and r["checks"]["crossings"]["pass"]
    assert r["drawings_changed"] == 6
    md = G.compare_markdown(res)
    assert "verdict: PASS" in md and "| complex | 2 | 2/2 |" in md


def test_type_loss_and_review_pairs(base, tmp_path):
    new = tmp_path / "new"
    # singleton type 'filter' loses 0.03 -> type check fails; power: p5 -0.06 offset by p4/p6 -> mean 0, review only
    dfs = {"p1": 0.5, "p2": 0.47, "p3": 0.5, "p4": 0.53, "p5": 0.44, "p6": 0.53}
    write_run(new, {"rules": [rec(p, df=dfs[p]) for p in sorted(PAIRS)]})
    res = G.compare(base, new, arms=["rules"], targets=[])
    r = res["arms"]["rules"]
    assert not r["checks"]["types"]["pass"]
    assert set(r["checks"]["types"]["failing"]) == {"filter"}
    assert r["types"]["power"]["delta"] == pytest.approx(0.0)
    assert r["review_pairs"] == ["p5"] and res["verdict"]["review_required"] == {"rules": ["p5"]}
    assert res["verdict"]["failed"] == ["rules:types"]
    # a loss of 0.015 is within the 0.02 tolerance
    write_run(new, {"rules": [rec(p, df=0.485 if p == "p2" else 0.5) for p in sorted(PAIRS)]})
    assert G.compare(base, new, arms=["rules"], targets=[])["verdict"]["pass"]


def test_inexact_pair_counts_zero_and_fails_exact(base, tmp_path):
    new = tmp_path / "new"
    rows = base_rows()
    rows[4] = rec("p5", exact=False, rung=6, df=0.9)          # the fallback drawing's DF-X does not count
    write_run(new, {"rules": rows})
    res = G.compare(base, new, arms=["rules"], targets=[])
    r = res["arms"]["rules"]
    assert not r["checks"]["exact"]["pass"] and r["exact"]["lost"] == ["p5"]
    assert r["worst_pairs"][0] == {"pair": "p5", "delta": -0.5, "base": 0.5, "new": 0.0, "tier": "complex",
                                   "type": "power"}
    assert r["rung_changes"] == [{"pair": "p5", "base": 0, "new": 6}]
    assert "rules:exact" in res["verdict"]["failed"]
    # an error record is not exact either
    rows[4] = rec("p5", error="RuntimeError: boom")
    write_run(new, {"rules": rows})
    assert not G.compare(base, new, arms=["rules"], targets=[])["arms"]["rules"]["checks"]["exact"]["pass"]


def test_noise_band_for_untargeted_arms(base, tmp_path):
    new = tmp_path / "new"
    write_run(new, {"rules": base_rows(bends=41, cross=10)})            # +2.5 %: noise
    assert G.compare(base, new, arms=["rules"], targets=[])["verdict"]["pass"]
    write_run(new, {"rules": base_rows(bends=42, cross=10)})            # +5 %: beyond noise
    res = G.compare(base, new, arms=["rules"], targets=[])
    assert res["verdict"]["failed"] == ["rules:bends"]
    # complex tier alone rising beyond noise also fails
    rows = base_rows()
    rows[4] = rec("p5", cross=11)                                        # complex +5 %, overall +1.7 %
    write_run(new, {"rules": rows})
    c = G.compare(base, new, arms=["rules"], targets=[])["arms"]["rules"]["checks"]["crossings"]
    assert not c["pass"] and not c["groups"]["complex"]["ok"] and c["groups"]["overall"]["ok"]


def test_area_rules(base, tmp_path):
    new = tmp_path / "new"
    rows = base_rows()
    rows[2] = rec("p3", area=9.0)                                        # medium +6 %: within +10 %
    write_run(new, {"rules": rows})
    assert G.compare(base, new, arms=["rules"], targets=[])["verdict"]["pass"]
    rows[3] = rec("p4", area=9.5)                                        # medium (9 + 9.5) / 2 = +15.6 %
    write_run(new, {"rules": rows})
    a = G.compare(base, new, arms=["rules"], targets=[])["arms"]["rules"]["checks"]["area"]
    assert not a["pass"] and not a["groups"]["medium"]["ok"] and a["groups"]["simple"]["ok"]
    # after compaction ('fall') every tier must shrink
    write_run(new, {"rules": base_rows(area=7.0)})
    assert G.compare(base, new, arms=["rules"], targets=[], area_rule="fall")["verdict"]["pass"]
    rows = base_rows(area=7.0)
    rows[0] = rec("p1", area=8.0)
    rows[1] = rec("p2", area=8.0)
    write_run(new, {"rules": rows})
    a = G.compare(base, new, arms=["rules"], targets=[], area_rule="fall")["arms"]["rules"]["checks"]["area"]
    assert not a["pass"] and not a["groups"]["simple"]["ok"] and a["groups"]["complex"]["ok"]


def test_harness_mismatch_and_pair_sets(base, tmp_path):
    new = tmp_path / "new"
    write_run(new, {"rules": base_rows()}, meta={"prior_sha": "other"})
    res = G.compare(base, new, arms=["rules"], targets=[])
    assert not res["verdict"]["pass"] and any(f.startswith("harness:prior_sha") for f in res["verdict"]["failed"])
    write_run(new, {"rules": base_rows()[:-1]}, meta={"pairs": sorted(PAIRS)})
    r = G.compare(base, new, arms=["rules"], targets=[])["arms"]["rules"]
    assert not r["checks"]["pairs"]["pass"] and r["pairs_only_base"] == ["p6"]
    write_run(new, {"rules": base_rows()}, meta={"dirty": True, "code_version": "c1+dirty.x"})
    res = G.compare(base, new, arms=["rules"], targets=[])
    assert res["verdict"]["pass"] and res["verdict"]["warnings"]        # a dirty run is a warning, not a failure


def test_terms_and_table(base, tmp_path):
    new = tmp_path / "new"
    t = dict(TERMS0, label_f1=0.8, port_side=0.4)
    write_run(new, {"rules": [rec(p, terms=t) for p in sorted(PAIRS)]})
    r = G.compare(base, new, arms=["rules"], targets=[])["arms"]["rules"]
    assert r["terms"]["label_f1"]["delta"] == pytest.approx(0.3)
    assert r["terms"]["port_side"]["delta"] == pytest.approx(-0.1) and r["terms"]["orient_inv"]["delta"] == 0
    tab = G.table(new)
    s = tab["arms"]["rules"]
    assert s["overall"]["exact"] == 6 and s["tiers"]["complex"]["n"] == 2
    assert "| rules | overall | 6 | 6/6 |" in G.table_markdown(tab)


def test_same_reports_drawing_and_field_differences(base, tmp_path):
    new = tmp_path / "new"
    rows = base_rows()
    rows[0] = rec("p1", time=99.0)                                       # wall time is volatile
    write_run(new, {"rules": rows, "oracle": base_rows(df=0.7, bends=30, cross=4)})
    assert G.same(base, new)["differ"] == 0
    rows[1] = rec("p2", bends=41)
    write_run(new, {"rules": rows, "oracle": base_rows(df=0.7, bends=30, cross=4)})
    s = G.same(base, new)
    assert s["differ"] == 1 and s["diffs"][0]["pair"] == "p2" and "bends" in s["diffs"][0]["keys"]
    (base / "dr").mkdir()
    (new / "dr").mkdir()
    (base / "dr" / "rules_p3.json").write_text("{}")
    (new / "dr" / "rules_p3.json").write_text('{"x": 1}')
    assert any("<drawing>" in d["keys"] for d in G.same(base, new)["diffs"] if d["pair"] == "p3")
    # --common: a run of a subset (one arm, fewer pairs) against a larger run
    full, sub = tmp_path / "full", tmp_path / "sub"
    write_run(full, {"rules": base_rows(), "oracle": base_rows(df=0.7)})
    write_run(sub, {"rules": base_rows()[:3]})
    assert G.same(full, sub)["differ"] == 9 and G.same(full, sub, common=True) == {
        "n": 3, "differ": 0, "diffs": [], "volatile": sorted(G.VOLATILE)}
    # two commits with one code tree: code_version may be ignored
    write_run(sub, {"rules": [rec(p, code_version="c1") for p in sorted(PAIRS)[:3]]})
    write_run(full, {"rules": [rec(p, code_version="c0") for p in sorted(PAIRS)]})
    assert G.same(full, sub, common=True)["differ"] == 3
    assert G.same(full, sub, common=True, ignore=["code_version"])["differ"] == 0


def test_pairs_refuse_non_dev(tmp_path):
    man = {"a": {"split": "dev"}, "b": {"split": "val"}, "c": {"split": "dev"}}
    f = tmp_path / "ids.txt"
    f.write_text("c a")
    assert G.resolve_pairs(str(f), man) == (str(f), ["a", "c"])
    f.write_text('["a", "b"]')
    with pytest.raises(SystemExit):
        G.resolve_pairs(str(f), man)


# ---------------------------------------------------------------------------- review fixes of the readability branch
def test_labels_check_against_the_official_count(base, tmp_path):
    """Labels beyond the official count are not a gain: mean |labels - official| may rise by at most 3 % (overall and
    complex) in every arm, targeted or not; moving toward the official count passes."""
    b = tmp_path / "b"
    write_run(b, {"rules": base_rows(labels=3, labels_ref=4)})
    new = tmp_path / "new"
    write_run(new, {"rules": base_rows(labels=4, labels_ref=4, bends=30, cross=5)})   # toward the official: pass
    assert G.compare(b, new, arms=["rules"], targets=["rules"])["verdict"]["pass"]
    write_run(new, {"rules": base_rows(labels=9, labels_ref=4, bends=30, cross=5)})   # fewer bends, labels x3
    res = G.compare(b, new, arms=["rules"], targets=["rules"])
    assert res["verdict"]["failed"] == ["rules:labels"]
    lab = res["arms"]["rules"]["checks"]["labels"]["groups"]["overall"]
    assert lab["base"] == 1 and lab["new"] == 5 and lab["official"] == 4
    assert "| 3 → 9 (4) |" in G.compare_markdown(res).replace(".0", "")


def test_area_fall_is_capped_below_the_official_area(base, tmp_path):
    """--area-rule fall: a group whose base area is already below the official drawings' only must not rise."""
    b = tmp_path / "b"
    write_run(b, {"rules": base_rows(area=8.0, ref_area_s2_dev=7.0)})
    new = tmp_path / "new"
    write_run(new, {"rules": base_rows(area=8.0, ref_area_s2_dev=7.0)})
    a = G.compare(b, new, arms=["rules"], targets=[], area_rule="fall")["arms"]["rules"]["checks"]["area"]
    assert not a["pass"] and a["groups"]["overall"]["rule"] == "fall"            # above the official: must fall
    write_run(b, {"rules": base_rows(area=6.0, ref_area_s2_dev=7.0)})
    write_run(new, {"rules": base_rows(area=6.0, ref_area_s2_dev=7.0)})
    a = G.compare(b, new, arms=["rules"], targets=[], area_rule="fall")["arms"]["rules"]["checks"]["area"]
    assert a["pass"] and a["groups"]["overall"]["rule"] == "no rise"
    write_run(new, {"rules": base_rows(area=6.1, ref_area_s2_dev=7.0)})
    assert not G.compare(b, new, arms=["rules"], targets=[], area_rule="fall")["verdict"]["pass"]


def test_split_makes_the_other_pairs_binding_and_hidden_rises(base, tmp_path, monkeypatch):
    """--split: the subset and the other pairs are compared on their own; a failure on the others fails the verdict.
    A pair whose DF-X rose while its crossings rose by 3 or more is listed under hidden_rises."""
    monkeypatch.setattr(G, "resolve_pairs", lambda spec, man=None: ("sub", ["p1", "p2", "p3"]))
    new = tmp_path / "new"
    rows = base_rows()
    rows[4] = rec("p5", df=0.6, cross=14)                  # complex, outside the subset: DF-X up, crossings +4
    write_run(new, {"rules": rows})
    res = G.compare(base, new, arms=["rules"], targets=[], split="sub")
    parts = res["split"]["parts"]
    assert parts["sub"]["rules"]["pass"] and not parts["others"]["rules"]["pass"]
    assert "others:rules:crossings" in res["verdict"]["failed"]
    assert res["verdict"]["hidden_rises"] == {"rules": ["p5"]}
    assert res["arms"]["rules"]["hidden_rises"][0]["crossings"] == [10, 14]
    assert "## split: `sub`" in G.compare_markdown(res)
