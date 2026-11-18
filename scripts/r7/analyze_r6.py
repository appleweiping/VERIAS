"""R6 / R8 / R9 (LLM_SPEC): the house-rule, brief and convention batch. Offline, no model calls.

Part 1 (norules): the live knob arm draft_only-norules (house rules removed from the draft request; dev_probe30, code
b0577d19, one live draft per pair) against draft_only, both DF-X versions (the re-scored records of
scripts/r7/rescore_dfx.py; analyze_r5.knobs: paired bootstrap 95% CI, W/T/L, Wilcoxon, per tier / type / source,
terms), and per house rule: how often each arm's scored drawing follows it, measured with the same code that fits the
rates on the official drawings (scripts/r7/learn_conventions.pair_stats on the draft instead of the reference),
pooled over the probe pairs, with a pair-cluster bootstrap CI of draft_only - norules.

Part 2 (conventions): every learned_conventions.json key that is new or moved against a saved copy (--old).

Part 3 (rules): the rendered house rules before (--old-rules, the file as it was) and after: characters, each rule's
placeholders and values; the whole draft request per tier (probe30, dev_confirm90) with the rules before / after.

Part 4 (brief, R8): what the candidate brief additions would add (pairs listed, lengths) and their dev precision.

Usage:
  python scripts/r7/analyze_r6.py --old-conv <copy of the previous learned_conventions.json> \
      --old-rules <copy of the previous house_rules.md> --out results/r7/r6_rules.json
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics as S
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import analyze_r5 as A5  # noqa: E402
import learn_conventions as LC  # noqa: E402

ARMS = ["draft_only", "draft_only-norules", "draft_only-nobrief", "llm_direct"]
TIERS = ("simple", "medium", "complex")
# the measurable keys of each house rule (rates / cat:<name>=<value> / lab:<key>:<sub> / side:<class>=<side> /
# dist:<name>), in rule order; the report's table
RULE_KEYS = {
    "H1.1": ["structure_no_intruder"],
    "H1.2": ["inputs_left_of_outputs", "brief_signal_path_ltr_step"],
    "H1.4": ["current_flows_down", "pmos_above_nmos"],
    "H2.1": ["nmos_drain_up", "pmos_source_up", "mos_rail_consistent", "clocked_pass_horizontal", "mos_horizontal"],
    "H2.2": ["gate_faces_net"],
    "H2.3": ["vertical_twoterm@shunt", "twoterm_rail_end_outward", "horizontal_twoterm@series", "vertical_res",
             "vertical_cap"],
    "H3.1": ["diffpair_level_mirrored@high", "diffpair_level_mirrored@medium"],
    "H3.2": ["cat:diffpair_gates=outward"],
    "H3.3": ["tail_outside_pair@high", "tail_centred@high"],
    "H3.4": ["xcoupled_level_mirrored"],
    "H3.5": ["mirror_load_level", "mirror_load_ref_at_end"],
    "H3.6": ["cascode_same_col@series", "cascode_same_col@shared"],
    "H3.7": ["sym_mirrored@shared_gate", "sym_mirrored@shared_channel", "sym_inward@shared_gate",
             "sym_outward@shared_channel"],
    "H4.1": ["mirror_level@one_output", "mirror_level@distribution", "mirror_ref_at_end", "mirror_ref_left_given_end"],
    "H4.2": ["bias_diode_at_end", "cat:bias_diode_position=left"],
    "H5.2": ["brief_feedback_outside", "bridge1_beside_stage"],
    "H6.1": ["lab:by_class:internal", "lab:by_class:in", "lab:by_class:out", "lab:by_class:bias", "lab:by_class:other"],
    "H6.2": ["lab:by_class_span:named|far", "lab:by_class_span:named|near"],
    "H6.3": ["lab:by_class:clk"],
    "H6.4": ["label_only_over_half"],
    "H6.5": ["lab:by_class:rail_ground", "lab:by_class:rail_supply"],
    "H7.1": ["side:port_in=L", "side:port_out=R", "gate_port_nearest_edge", "gate_port_inside"],
    "H7.2": ["cat:diffpair_inputs_sides=opposite_LR"],
    "H7.3": ["side:marker_supply=T", "side:marker_ground=B"],
    "H5.3/H8": ["dist:crossings_per_device", "dist:bends_per_device", "dist:util", "dist:strip"],
}


# ============================================================================ part 1: rules on the drafts
def measures(pid: str, row: dict, drawing) -> dict:
    """{metric: (k, n)} (or a float for dist:) of one drawing, by learn_conventions.pair_stats."""
    R, C, D = LC.Rates(), LC.Cats(), LC.Dists()
    L: dict = defaultdict(lambda: defaultdict(list))
    P: dict = defaultdict(lambda: defaultdict(Counter))
    LC.pair_stats(pid, row, R, C, D, L, P, ref=drawing)
    out: dict = {}
    for name in R.n:
        out[name] = (R.k[name]["*"], R.n[name]["*"])
    for name, g in C.c.items():
        tot = sum(g["*"].values())
        for cat, k in g["*"].items():
            out[f"cat:{name}={cat}"] = (k, tot)
        for cat in ("outward", "left", "opposite_LR"):
            out.setdefault(f"cat:{name}={cat}", (0, tot))
    for key, g in L.items():
        for sub, v in g.items():
            out[f"lab:{key}:{sub}"] = (sum(v), len(v))
    for cls, cnt in P["by_class"].items():
        tot = sum(cnt.values())
        for side in "LRTBI":
            out[f"side:{cls}={side}"] = (cnt.get(side, 0), tot)
    for name, g in D.v.items():
        if g["*"]:
            out[f"dist:{name}"] = S.fmean(g["*"])
    return out


def pooled(rows: dict, pairs: list, key: str):
    vals = [rows[p].get(key) for p in pairs if p in rows and rows[p].get(key) is not None]
    if not vals:
        return None, 0
    if isinstance(vals[0], tuple):
        k, n = sum(v[0] for v in vals), sum(v[1] for v in vals)
        return (k / n if n else None), n
    return S.fmean(vals), len(vals)


def boot_diff(a: dict, b: dict, pairs: list, key: str, B: int = 2000, seed: int = 0):
    """Pair-cluster bootstrap 95% CI of pooled(b) - pooled(a) over the pairs both have."""
    common = [p for p in pairs if key in a.get(p, {}) and key in b.get(p, {})]
    if len(common) < 3:
        return None
    rng = random.Random(seed)
    ds = []
    for _ in range(B):
        s = [rng.choice(common) for _ in common]
        x, _ = pooled(a, s, key)
        y, _ = pooled(b, s, key)
        if x is not None and y is not None:
            ds.append(y - x)
    ds.sort()
    return [ds[int(0.025 * len(ds))], ds[int(0.975 * len(ds)) - 1]] if ds else None


def rules_on_drafts(main_runs: Path, root: Path, man: dict, pairs: list) -> dict:
    recs = {a: A5.load(root / f"dev/{a}.jsonl") for a in ARMS}
    M: dict = {"official": {}}
    for a in ARMS:
        M[a] = {}
    for p in pairs:
        M["official"][p] = measures(p, man[p], None)
        for a in ARMS:
            if p in recs[a]:
                d = A5.scored_drawing(main_runs, a, p, recs[a][p])
                if d is not None:
                    M[a][p] = measures(p, man[p], d)
    keys = [k for ks in RULE_KEYS.values() for k in ks]
    table = {}
    for rule, ks in RULE_KEYS.items():
        for k in ks:
            e = {}
            for a in ["official"] + ARMS:
                r, n = pooled(M[a], pairs, k)
                e[a] = {"rate": r, "n": n}
            e["norules_minus_draft_only_ci"] = boot_diff(M["draft_only"], M["draft_only-norules"], pairs, k)
            table[k] = {"rule": rule, **e}
    return {"pairs": len(pairs), "drawings": {a: len(M[a]) for a in M}, "keys": keys, "table": table}


# ============================================================================ part 2: conventions that moved
def _flat(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(_flat(v, f"{pre}/{k}" if pre else k))
    else:
        out[pre] = d
    return out


def conventions_diff(old: dict, new: dict) -> dict:
    fo = _flat({k: v for k, v in old.items() if k != "meta"})
    fn = _flat({k: v for k, v in new.items() if k != "meta"})
    moved = {k: [fo[k], fn[k]] for k in fo if k in fn and fo[k] != fn[k]}
    gone = [k for k in fo if k not in fn]
    added_keys = sorted({"/".join(k.split("/")[:2]) for k in fn if k not in fo})
    added = {}
    for k in added_keys:
        sec, name = k.split("/", 1)
        v = new[sec][name]
        if sec == "rates":
            added[k] = {"k": v["k"], "n": v["n"], "rate": v["rate"],
                        "by_dataset": {d: [x["k"], x["n"]] for d, x in v["by_dataset"].items()}}
        elif sec == "categorical":
            added[k] = {"n": v["n"], "rates": v["rates"],
                        "by_dataset": {d: {"n": x["n"], "rates": x["rates"]} for d, x in v["by_dataset"].items()}}
        elif sec == "labels":
            added[k] = v
        else:
            added[k] = {a: b for a, b in v.items() if a not in ("by_dataset", "by_complexity")}
    return {"moved": moved, "gone": gone, "added": added}


# ============================================================================ part 3: the rules text
_PH = re.compile(r"\{\{(pct|n|num|num1):([A-Za-z0-9_.|+@\-]+)\}\}")


def rules_report(old_rules: Path, conv_old: dict, conv_new: dict) -> dict:
    from n2s.studio.brief import HOUSE_RULES, _fmt, _lookup, house_rules
    before = house_rules(conv_old, path=old_rules)
    after = house_rules(conv_new)
    raw = HOUSE_RULES.read_text()
    rules = {}
    for which, text in (("chars_before", before), ("chars", after)):
        for line in text.splitlines():
            m = re.match(r"- (H\d+\.\d+) ", line)
            if m:
                rules.setdefault(m.group(1), {})[which] = len(line)
    cur = None
    for line in raw.splitlines():
        m = re.match(r"- (H\d+\.\d+) ", line)
        if m:
            cur = m.group(1)
        if cur:
            for kind, path in _PH.findall(line):
                rules.setdefault(cur, {}).setdefault("values", []).append(
                    {"key": path, "kind": kind, "value": _fmt(kind, _lookup(conv_new, path))})
    old_ids = set(re.findall(r"^- (H\d+\.\d+) ", before, re.M))
    new_ids = set(re.findall(r"^- (H\d+\.\d+) ", after, re.M))
    return {"chars_before": len(before), "chars_after": len(after), "rules_before": len(old_ids),
            "rules_after": len(new_ids), "dropped": sorted(old_ids - new_ids), "added": sorted(new_ids - old_ids),
            "n_a": after.count("n/a"), "per_rule": rules, "text_after": after}


def request_lengths(man: dict, pairs: list, old_rules: Path, conv_old: dict) -> dict:
    """The default draft request (brief v2, confident hints, sharpened exemplars) and the LLM-direct request, before
    (the R5 state: the rules as they were, the brief without the R8 additions) and after, per tier (characters of
    the user message)."""
    from n2s.baselines.llm_direct7 import XSCHEM_FORMAT, instance_attributes, symbol_table
    from n2s.studio import brief as B
    from n2s.studio import brief2 as B2
    from n2s.studio.tools import load_prior
    prior = load_prior(A5.PRIOR)
    rules_old, rules_new = B.house_rules(conv_old, path=old_rules), B.house_rules()
    rows = []
    for p in pairs:
        s = A5.session_of(p)
        u2, _ = A5.build_request(s, 2, prior)
        b_new, b_old = B2.brief(s), B2.brief(s, r8=False)
        assert u2.count(rules_new) == 1 and u2.count(b_new) == 1
        u_old = u2.replace(rules_new, rules_old).replace(b_new, b_old)
        from n2s.studio.prompts import draft_request
        d_new, _ = draft_request(s.deck_text, symbol_table(s.circuit), instance_attributes(s.circuit),
                                 XSCHEM_FORMAT, rules=rules_new)                     # llm_direct7.run's symbol table
        d_old, _ = draft_request(s.deck_text, symbol_table(s.circuit), instance_attributes(s.circuit),
                                 XSCHEM_FORMAT, rules=rules_old)
        rows.append({"pair": p, "tier": man[p]["complexity"], "draft_after": len(u2), "draft_before": len(u_old),
                     "direct_after": len(d_new), "direct_before": len(d_old)})
    out = {"n": len(rows), "rules_before": len(rules_old), "rules_after": len(rules_new), "by_tier": {}}
    for t in TIERS:
        R = [r for r in rows if r["tier"] == t]
        if R:
            out["by_tier"][t] = {k: S.fmean(r[k] for r in R) for k in ("draft_before", "draft_after",
                                                                          "direct_before", "direct_after")}
            out["by_tier"][t]["n"] = len(R)
    return out


# ============================================================================ part 4: the brief (R8)
def brief_additions(man: dict, pairs: list, conv: dict) -> dict:
    """Per pair: the R8 items the brief lists (symmetric pairs by relation, bridging passives, converter trains)
    and the brief's length with / without them."""
    from n2s.studio import brief2 as B2
    from n2s.studio.brief import brief_data
    rows = []
    for p in pairs:
        s = A5.session_of(p)
        D = brief_data(s)
        sp = B2.symmetric_pairs(s.circuit, D["structures"])
        rows.append({"pair": p, "tier": man[p]["complexity"],
                     "sympairs": Counter(e["relation"] for e in sp),
                     "listed": len(B2.r8_items(s.circuit, D, conv)),
                     "bridging": len(B2.bridging_passives(s.circuit, D)),
                     "trains": len(B2.converter_trains(s.circuit)),
                     "chars_with": len(B2.brief(s, conv)), "chars_without": len(B2.brief(s, conv, r8=False))})
    out = {"n": len(rows), "by_tier": {}}
    for t in TIERS:
        R = [r for r in rows if r["tier"] == t]
        if R:
            out["by_tier"][t] = {"n": len(R), "pairs_with_items": sum(r["listed"] > 0 for r in R),
                                 "items": S.fmean(r["listed"] for r in R),
                                 "chars_without": S.fmean(r["chars_without"] for r in R),
                                 "chars_with": S.fmean(r["chars_with"] for r in R)}
    out["per_pair"] = [{**r, "sympairs": dict(r["sympairs"])} for r in rows]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--main", default="/home/user/Netlist2Schematic", help="checkout whose runs/r7 holds the live "
                                                                          "knob runs (read only)")
    ap.add_argument("--root", default=str(ROOT / "runs/r5_dfx2"), help="re-scored records (rescore_dfx --out)")
    ap.add_argument("--old-conv", required=True, help="learned_conventions.json before the R9 keys")
    ap.add_argument("--old-rules", required=True, help="house_rules.md before the R6 batch")
    ap.add_argument("--out", default=str(ROOT / "results/r7/r6_rules.json"))
    ap.add_argument("--skip-drafts", action="store_true", help="leave out part 1's per-rule measurement")
    a = ap.parse_args(argv)
    man, pairs = A5.manifest(), A5.probe()
    sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
    root, main_runs = Path(a.root), Path(a.main) / "runs/r7/dev"
    from n2s.studio.brief import conventions
    conv_new = conventions()
    conv_old = json.loads(Path(a.old_conv).read_text())
    res: dict = {"knobs_norules": A5.knobs(root, man, pairs)["arms"]["draft_only-norules"]}
    if not a.skip_drafts:
        res["rules_on_drafts"] = rules_on_drafts(main_runs, root, man, pairs)
    res["conventions"] = conventions_diff(conv_old, conv_new)
    res["rules"] = rules_report(Path(a.old_rules), conv_old, conv_new)
    res["requests_probe30"] = request_lengths(man, pairs, Path(a.old_rules), conv_old)
    res["requests_dev90"] = request_lengths(man, sub["dev_confirm90"], Path(a.old_rules), conv_old)
    if hasattr(__import__("n2s.studio.brief2", fromlist=["r8_items"]), "r8_items"):
        res["brief_probe30"] = brief_additions(man, pairs, conv_new)
        res["brief_dev90"] = brief_additions(man, sub["dev_confirm90"], conv_new)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    k = res["knobs_norules"]
    for v in ("v2", "v1"):
        x = k[v]["all"]
        print(f"norules {v}: {x['mean_base']:.4f} -> {x['mean_arm']:.4f} diff {x['diff']:+.4f} "
              f"[{x['ci'][0]:+.4f}, {x['ci'][1]:+.4f}] {x['w']}/{x['t']}/{x['l']} p={x['wilcoxon_p']}")
    if "rules_on_drafts" in res:
        print(f"{'key':40s} {'official':>14s} {'draft_only':>14s} {'norules':>14s} {'nobrief':>14s} "
              f"{'llm_direct':>14s}  CI(norules-draft_only)")
        for key, e in res["rules_on_drafts"]["table"].items():
            cells = []
            for arm in ["official"] + ARMS:
                r = e[arm]
                cells.append(f"{r['rate']:.3f} ({r['n']:4d})" if r["rate"] is not None else f"{'-':>14s}")
            ci = e["norules_minus_draft_only_ci"]
            print(f"{e['rule']:6s} {key:33s} " + " ".join(f"{c:>14s}" for c in cells)
                  + (f"  [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else ""))
    r = res["rules"]
    print(f"house rules: {r['chars_before']} -> {r['chars_after']} characters, {r['rules_before']} -> "
          f"{r['rules_after']} rules, dropped {r['dropped']}, added {r['added']}, n/a {r['n_a']}")
    for key in ("requests_probe30", "requests_dev90"):
        print(key, {t: {kk: round(vv) for kk, vv in v.items()} for t, v in res[key]["by_tier"].items()})
    for key in ("brief_probe30", "brief_dev90"):
        if key in res:
            print(key, {t: {kk: round(vv, 1) for kk, vv in v.items()} for t, v in res[key]["by_tier"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
