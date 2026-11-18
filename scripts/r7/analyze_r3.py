"""R3 offline (LLM_SPEC; no model call): the reference-free arrangement findings (n2s.studio.arrangecheck.findings) on
saved drawings, and the selection term's calibration.

  (1) findings per pair on LLM-direct's 90 drafts (dev_confirm90; runs/r7/dev/llm_direct of the live checkout, read
      only: the scored version) and on the probe30 pilot candidates as the pipeline now draws them (A, B' + R4, C:
      R2's re-staged sessions runs/r2/pilot), with the hold-out prior (models/r7/layout_prior_devholdout.pkl) for
      prior_conflict. Each finding is also judged against the official drawing (evaluation only): a mirror finding by
      the facing the official gives the pair, a prior conflict by whether the official takes the prior's relation
      (x mirror-best, as DF-X), a strip by the official aspect.
  (2) the same checker on the official drawings of dev_confirm90: how often each finding fires on them.
  (3) the DF-X counterfactual of applying every mirror finding in place: the flipped devices mirrored about their own
      centre (positions unchanged; label_f1 and port_side kept from the drawing, as the lens's orientation
      counterfactual); on A (drafts) and C. B's is R2's B' (re-read from runs/r2).
  (4) the selection calibration: every candidate's reference-free score with the R3 parts (drivers.score_version on
      the saved sessions), the soft arrangement term weighted by w over a grid, the label-only term on / off; the
      picks of the A / B choice (llm_draft), of the learned choice over A, B, C, and of the final selection over every
      version of the pilot's own loop runs (runs/r7/dev/llm_draft_loop, pre-R2 B); mean DF-X of the picks and o2
      regret. Calibration set: the pilot sets (probe30, the prior as the runs used it); check: LLM-direct's dev90
      sets (runs/r2/noctx, no prior, as the -noprior replay arm).

Usage: python scripts/r7/analyze_r3.py [--jobs 2] [--out results/r7/r3_arrangement.json]
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "1")

import argparse
import concurrent.futures as cf
import copy
import json
import random
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))
LIVE = Path("/home/user/Netlist2Schematic")
BENCH = ROOT / "data/external/r7_bench"
MANIFEST = ROOT / "data/r7_bench/manifest.json"
SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"
DIRECT = LIVE / "runs/r7/dev/llm_direct"
LOOP = LIVE / "runs/r7/dev/llm_draft_loop"
PILOT = ROOT / "runs/r2/pilot"
NOCTX = ROOT / "runs/r2/noctx"
PRIOR = ROOT / "models/r7/layout_prior_devholdout.pkl"
W_GRID = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0)
TERMS = ("tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1")
_PR = {}


def prior():
    if "p" not in _PR:
        from n2s.studio.tools import load_prior
        _PR["p"] = load_prior(PRIOR)
    return _PR["p"]


class Saved:
    """A saved studio session read back for scoring (no writes): versions from versions.jsonl, drawings from
    <root>/v<k>/drawing.json; what drivers.score_version reads."""

    def __init__(self, root: Path, pid: str, deck: str):
        from n2s.bench7 import load_design
        from n2s.recognize import recognize
        from n2s.studio.session import Version

        self.root, self.name, self.out = Path(root), pid, Path(root)
        self.circuit = load_design(deck, pid, flatten=False)
        self.st = recognize(self.circuit)
        recs = {}
        for line in (self.root / "versions.jsonl").read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                recs[r["idx"]] = r
        fields = set(Version.__dataclass_fields__)
        self.versions = [Version(**{f: v for f, v in recs[k].items() if f in fields}) for k in range(len(recs))]

    def drawing(self, idx: int):
        from n2s.drawing import Drawing
        return Drawing.from_json((self.root / f"v{idx}" / "drawing.json").read_text())


def dfx(dr, ref) -> dict:
    from n2s import fidelity as F
    ident = {n: n for n in dr.devices if n in ref.devices}
    s = F.score(dr, ref, ident)
    return {"v2": s["DF_X"], **{t: s.get(t) for t in TERMS}}


def mirror_dev(dev) -> None:
    """Mirror a device about its own centre (the lens's orientation counterfactual: positions unchanged)."""
    cx, _cy = dev.center()
    for p in dev.pins.values():
        p.x = 2 * cx - p.x
    if dev.bbox:
        x0, y0, x1, y1 = dev.bbox
        dev.bbox = (2 * cx - x1, y0, 2 * cx - x0, y1)


def mirror_cf(dr, ref, flips: list, base: dict) -> dict:
    """DF-X with every device in `flips` mirrored in place; label_f1 and port_side kept from `base`."""
    from n2s import fidelity as F
    d2 = copy.deepcopy(dr)
    for n in flips:
        if n in d2.devices:
            mirror_dev(d2.devices[n])
    ident = {n: n for n in d2.devices if n in ref.devices}
    s = F.score(d2, ref, ident)
    for k in ("label_f1", "port_side"):
        s[k] = base.get(k)
    ts = [k for k in F.DF_TERMS if s.get(k) is not None]
    return {"v2": sum(s[k] for k in ts) / len(ts), **{t: s.get(t) for t in TERMS}}


def judge(fr: dict, dr, ref, circuit) -> dict:
    """Evaluation only: each finding of drawing `dr` against the official drawing."""
    from mirror_offline import official_facing
    from n2s.prior import reference_slots, rel_labels
    from n2s.studio.arrangecheck import XOPS, YOPS, _flip_x, aspect

    out = {"mirror": Counter(), "prior": Counter(), "strip": None}
    names = [d.name for d in circuit.devices]
    pd, pr = reference_slots(dr, names), reference_slots(ref, names)
    common = [(a, b) for a in pd for b in pd if a < b and a in pr and b in pr]
    agree = sum(1 for a, b in common if rel_labels(pd[a], pd[b])[0] == rel_labels(pr[a], pr[b])[0])
    flip = sum(1 for a, b in common if XOPS[rel_labels(pd[a], pd[b])[0]] ==
               _flip_x(XOPS[rel_labels(pr[a], pr[b])[0]])) > agree        # the official mirrored against the drawing
    for f in fr["findings"]:
        if f["code"] == "mirror_same_side":
            a, b = f["devices"]
            want = f["evidence"]["want"]
            off = official_facing(ref, a, b)
            out["mirror"]["as_rule" if off == want else off if off in ("not_row", "no_gate", "missing")
                          else "same" if off == "same" else "other_facing"] += 1
        elif f["code"] == "prior_conflict":
            a, b = f["devices"]
            if a not in pr or b not in pr:
                out["prior"]["missing"] += 1
                continue
            xc, yc = rel_labels(pr[a], pr[b])
            c = f["evidence"]
            if c["axis"] == "y":
                offr = YOPS[yc]
            else:
                offr = XOPS[xc]
                offr = _flip_x(offr) if flip else offr
            verdict = "prior_right" if offr == c["want"] else "drawing_right" if offr == c["drawn"] else "neither"
            out["prior"][verdict] += 1
            out["prior"][f"{verdict}@{c['axis']}"] += 1
            out["prior"][f"axis_{c['axis']}"] += 1
    if fr["summary"]["strip"]:
        a_ref = aspect(ref, circuit)
        out["strip"] = {"aspect": fr["summary"]["aspect"], "official": round(a_ref, 3) if a_ref else None,
                        "official_above_p90": bool(a_ref and a_ref > fr["summary"]["strip_p90"])}
    return {k: (dict(v) if isinstance(v, Counter) else v) for k, v in out.items()}


def check(dr, circuit, st_, pred, mode: str, conv: dict) -> dict:
    from n2s.studio.arrangecheck import findings
    return findings(dr, circuit, st=st_, conv=conv, mode=mode, pred=pred, rationale=False)


def counts(fr: dict) -> dict:
    c = Counter(f["code"] for f in fr["findings"])
    c["must_fix"] = int(fr["summary"]["must_fix"])
    return dict(c)


# ---------------------------------------------------------------------------------------------- per pair
def pair_direct(pid: str) -> dict:
    """(1) / (2) / (3) on LLM-direct's draft of the pair and its official drawing."""
    from n2s.bench7 import load_design
    from n2s.drawing import Drawing
    from n2s.recognize import recognize
    from n2s.studio.drivers import load_conventions

    conv = load_conventions()
    rec = next(json.loads(x) for x in (LIVE / "runs/r7/dev/llm_direct.jsonl").read_text().splitlines()
               if x.strip() and json.loads(x)["pair"] == pid)
    deck = (BENCH / pid / "input.sp").read_text()
    c = load_design(deck, pid, flatten=False)
    st_ = recognize(c)
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    pred = prior().predict_pairs(c, st_)
    out = {"pair": pid}
    vdir = DIRECT / pid / f"v{rec['scored_version']}"
    if rec.get("scored_version") is None or not (vdir / "drawing.json").exists():
        out["note"] = "no scored draft"
    else:
        dr = Drawing.from_json((vdir / "drawing.json").read_text())
        fr = check(dr, c, st_, pred, "draft", conv)
        out["A"] = {"counts": counts(fr), "summary": fr["summary"], "judge": judge(fr, dr, ref, c)}
        base = dfx(dr, ref)
        flips = [x["dev"] for f in fr["findings"] if f["code"] == "mirror_same_side" for x in f["ops"]]
        out["A"]["dfx"] = base
        out["A"]["mirror_cf"] = mirror_cf(dr, ref, flips, base) if flips else base
        out["A"]["n_flips"] = len(flips)
    fo = check(ref, c, st_, pred, "draft", conv)
    out["official"] = {"counts": counts(fo), "summary": fo["summary"]}
    return out


def pair_sets(pid: str, root: Path, row: dict, use_prior: bool, judge_too: bool) -> dict:
    """(1) / (3) / (4) on a re-staged candidate set (A, B' + R4, C) of R2's offline sessions."""
    from n2s.drawing import Drawing
    from n2s.studio import drivers as D
    from n2s.studio.drivers import load_conventions

    conv = load_conventions()
    deck = (BENCH / pid / "input.sp").read_text()
    s = Saved(root / pid, pid, deck)
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    pr = prior() if use_prior else None
    pred = prior().predict_pairs(s.circuit, s.st) if (use_prior or judge_too) else None
    out = {"pair": pid, "cands": {}}
    for key, tag, mode in (("A", "A", "draft"), ("B", "Bm4", "pinned"), ("C", "C4", "pinned")):
        i = (row.get("idx") or {}).get(tag)
        var = (row.get("variants") or {}).get(tag)
        if i is None or not var:
            continue
        v = s.versions[i]
        ent = {"idx": i, "deliverable": bool(v.deliverable)}
        if v.deliverable:
            dr = s.drawing(i)
            sv = D.score_version(s, v, prior=pr, conventions=conv)
            ent["parts"] = sv["parts"]
            ent["dfx"] = {k: var.get(k) for k in ("v2",) + TERMS}
            ent["readability"] = {k: var.get(k) for k in ("crossings", "bends")}
            fr = check(dr, s.circuit, s.st, pred, mode, conv)
            ent["counts"], ent["summary"] = counts(fr), fr["summary"]
            if judge_too:
                ent["judge"] = judge(fr, dr, ref, s.circuit)
            if key in ("A", "C"):
                flips = [x["dev"] for f in fr["findings"] if f["code"] == "mirror_same_side" for x in f["ops"]
                         if x.get("op") in ("flip", "orient")]
                ent["mirror_cf"] = mirror_cf(dr, ref, flips, dfx(dr, ref)) if flips else dict(ent["dfx"])
                ent["n_flips"] = len(flips)
        out["cands"][key] = ent
    b4 = (row.get("variants") or {}).get("B4")
    if b4 and b4.get("deliverable"):
        out["B_unmirrored_v2"] = b4.get("v2")
    return out


def pair_loop(pid: str) -> dict:
    """(4) on the pilot's own loop run: every deliverable version scored now (R3 parts), its DF-X; and the findings
    the loop's base had and whether the loop's look -> fix changed them (pre-R3: no findings shown)."""
    from n2s.drawing import Drawing
    from n2s.studio import drivers as D
    from n2s.studio.arrangecheck import plan_mode
    from n2s.studio.drivers import load_conventions

    conv = load_conventions()
    run = json.loads((LOOP / pid / "run.json").read_text())
    s = Saved(LOOP / pid, pid, (BENCH / pid / "input.sp").read_text())
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    pr = prior()
    pred = pr.predict_pairs(s.circuit, s.st)
    vers = []
    for v in s.versions:
        ent = {"idx": v.idx, "tag": v.tag, "deliverable": bool(v.deliverable), "parent": v.parent}
        if v.deliverable:
            ent["parts"] = D.score_version(s, v, prior=pr, conventions=conv)["parts"]
            ent["dfx"] = dfx(s.drawing(v.idx), ref)["v2"]
        vers.append(ent)
    base = run.get("loop_base")
    look = {"base": base, "rounds": len(run.get("rounds") or []), "n_ops": run.get("n_look_ops")}
    if base is not None:
        from n2s.studio.arrangecheck import findings
        mode = "draft" if s.versions[base].source != "engine" else \
            ("pinned" if (s.versions[base].plan or {}).get("pin") else "engine")
        fb = findings(s.drawing(base), s.circuit, st=s.st, conv=conv, mode=mode, pred=pred, rationale=False)
        last = max([r.get("version") for r in run.get("rounds") or [] if r.get("version") is not None] or [base])
        fl = findings(s.drawing(last), s.circuit, st=s.st, conv=conv, mode=mode, pred=pred, rationale=False) \
            if last != base else fb
        key = lambda f: (f["code"], tuple(f["devices"]) if f["code"] != "strip" else ())
        kb, kl = {key(f) for f in fb["findings"]}, {key(f) for f in fl["findings"]}
        look.update({"mode": mode, "last": last, "before": dict(Counter(f["code"] for f in fb["findings"])),
                     "after": dict(Counter(f["code"] for f in fl["findings"])),
                     "resolved": dict(Counter(k[0] for k in kb - kl)), "new": dict(Counter(k[0] for k in kl - kb)),
                     "ops": dict(Counter(o.get("op") for r in run.get("rounds") or [] for o in r.get("ops") or []))})
    return {"pair": pid, "versions": vers, "look": look,
            "final": run.get("selected"), "chosen_AB": (run.get("selection") or {}).get("version")}


# ---------------------------------------------------------------------------------------------- summaries
def boot(diffs: list, n: int = 2000, seed: int = 0) -> list:
    if not diffs:
        return [None, None]
    rng = random.Random(seed)
    ms = sorted(st.mean(rng.choice(diffs) for _ in diffs) for _ in range(n))
    return [round(ms[int(0.025 * n)], 4), round(ms[int(0.975 * n)], 4)]


def paired(a: list, b: list) -> dict:
    d = [x - y for x, y in zip(a, b)]
    return {"n": len(d), "mean": round(st.mean(d), 4) if d else None, "ci": boot(d),
            "w": sum(x > 1e-9 for x in d), "l": sum(x < -1e-9 for x in d)}


def total(parts: dict, w: float, lo: float = 1.0) -> float:
    from n2s.studio.drivers import WEIGHTS
    ws = {**WEIGHTS, "arrangement": w, "label_only": lo}
    return sum(ws[k] * p for k, p in parts.items() if p is not None and k in ws)


def pick(cands: dict, keys, w: float, lo: float = 1.0):
    ok = [(k, c) for k, c in cands.items() if k in keys and c.get("deliverable") and c.get("parts")]
    if not ok:
        return None
    return max(ok, key=lambda kc: (round(total(kc[1]["parts"], w, lo), 6), -kc[1]["idx"]))[0]


def calib(rows: list, man: dict) -> dict:
    """Mean DF-X of the picks per weight, for the A / B choice and the learned A / B / C choice; o2 over the set."""
    out = {}
    for pol, keys in (("AB", ("A", "B")), ("ABC", ("A", "B", "C"))):
        res = {}
        base_pick = {r["pair"]: pick(r["cands"], keys, 0.0) for r in rows}
        for lo in (0.0, 1.0):
            for w in W_GRID:
                vals, bases, picks = [], [], Counter()
                for r in rows:
                    k = pick(r["cands"], keys, w, lo)
                    k0 = pick(r["cands"], keys, 0.0, 0.0)
                    if k is None or k0 is None:
                        continue
                    vals.append(r["cands"][k]["dfx"]["v2"])
                    bases.append(r["cands"][k0]["dfx"]["v2"])
                    picks[k] += 1
                o2 = [max(r["cands"][k]["dfx"]["v2"] for k in keys if r["cands"].get(k, {}).get("dfx"))
                      for r in rows if pick(r["cands"], keys, w, lo) is not None]
                res[f"w={w}|label_only={'on' if lo else 'off'}"] = {
                    "mean": round(st.mean(vals), 4), "vs_old": paired(vals, bases), "picks": dict(picks),
                    "regret": round(st.mean(o2) - st.mean(vals), 4)}
        out[pol] = res
        out[pol + "_base_picks"] = dict(Counter(base_pick.values()))
    return out


def calib_loop(rows: list) -> dict:
    """The pilot loop runs: the final selection over every deliverable version, per weight."""
    res = {}
    for lo in (0.0, 1.0):
        for w in W_GRID:
            vals, bases, o2, changed = [], [], [], 0
            for r in rows:
                ok = [v for v in r["versions"] if v["deliverable"] and v.get("parts")]
                if not ok:
                    continue
                best = max(ok, key=lambda v: (round(total(v["parts"], w, lo), 6), -v["idx"]))
                b0 = max(ok, key=lambda v: (round(total(v["parts"], 0.0, 0.0), 6), -v["idx"]))
                vals.append(best["dfx"])
                bases.append(b0["dfx"])
                o2.append(max(v["dfx"] for v in ok))
                changed += best["idx"] != b0["idx"]
            res[f"w={w}|label_only={'on' if lo else 'off'}"] = {
                "mean": round(st.mean(vals), 4), "vs_old": paired(vals, bases), "changed": changed,
                "regret": round(st.mean(o2) - st.mean(vals), 4)}
    return res


def group(rows, man, get, keyf):
    g = defaultdict(list)
    for r in rows:
        x = get(r)
        if x is not None:
            g[keyf(man[r["pair"]])].append(x)
    return g


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default=str(ROOT / "results/r7/r3_arrangement.json"))
    a = ap.parse_args(argv)
    t0 = time.time()
    man = {p["id"]: p for p in json.loads(MANIFEST.read_text())["pairs"]}
    sub = json.loads(SUBSETS.read_text())
    dev90, probe = sub["dev_confirm90"], sub["dev_probe30"]
    assert all(man[p]["split"] == "dev" for p in dev90 + probe)
    pil = {json.loads(x)["pair"]: json.loads(x) for x in (PILOT / "mirror_offline.jsonl").read_text().splitlines()}
    noc = {json.loads(x)["pair"]: json.loads(x) for x in (NOCTX / "mirror_offline.jsonl").read_text().splitlines()}
    with cf.ProcessPoolExecutor(max_workers=max(1, min(2, a.jobs))) as ex:
        fd = {ex.submit(pair_direct, p): p for p in dev90}
        fp = {ex.submit(pair_sets, p, PILOT, pil[p], True, True): p for p in probe if p in pil}
        fn = {ex.submit(pair_sets, p, NOCTX, noc[p], False, False): p for p in dev90 if p in noc}
        fl = {ex.submit(pair_loop, p): p for p in probe if (LOOP / p / "run.json").exists()}
        res = {}
        for name, fs in (("direct", fd), ("pilot", fp), ("noctx", fn), ("loop", fl)):
            rows = []
            for f in cf.as_completed(fs):
                try:
                    rows.append(f.result())
                except Exception as e:  # noqa: BLE001 - reported, never silent
                    print(f"{name} {fs[f]}: {type(e).__name__}: {e}", file=sys.stderr)
                    rows.append({"pair": fs[f], "error": f"{type(e).__name__}: {str(e)[:300]}"})
            res[name] = sorted(rows, key=lambda r: r["pair"])
            print(f"{name}: {len(rows)} pairs ({sum('error' in r for r in rows)} errors), {time.time() - t0:.0f}s",
                  file=sys.stderr)
    summary = summarise(res, man)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"summary": summary, "rows": res}, separators=(",", ":"), default=str) + "\n")
    print(json.dumps(summary, indent=1, default=str))
    print(f"wrote {a.out} in {time.time() - t0:.0f}s", file=sys.stderr)
    return 0


def summarise(res: dict, man: dict) -> dict:
    out: dict = {}
    codes = ("label_only_device", "must_fix", "mirror_same_side", "prior_conflict", "strip")

    def fired(rows, get):
        tot, pairs = Counter(), Counter()
        n = 0
        for r in rows:
            c = get(r)
            if c is None:
                continue
            n += 1
            for k in codes:
                tot[k] += c.get(k, 0)
                pairs[k] += 1 if c.get(k, 0) else 0
        return {"n": n, "findings": dict(tot), "pairs_flagged": dict(pairs),
                "per_pair": {k: round(tot[k] / n, 2) for k in codes} if n else {}}

    D = [r for r in res["direct"] if "error" not in r]
    out["direct_A"] = fired(D, lambda r: (r.get("A") or {}).get("counts"))
    out["official_dev90"] = fired(D, lambda r: r["official"]["counts"])
    for key, get in (("direct_A", lambda r: (r.get("A") or {}).get("summary")),
                     ("official_dev90", lambda r: r["official"]["summary"])):
        ss = [get(r) for r in D if get(r)]
        out[key]["prior_conflicts_per_confident"] = round(sum(x["prior_conflicts"] for x in ss) /
                                                          max(1, sum(x["prior_confident"] for x in ss)), 4)
        out[key]["mirror_per_ruled"] = round(sum(x["mirror"] for x in ss) / max(1, sum(x["ruled"] for x in ss)), 4)
        out[key]["label_only_devices"] = sum(x["label_only_devices"] for x in ss)
    for src in sorted({man[r["pair"]]["source"] for r in D}):
        out[f"direct_A@{src}"] = fired([r for r in D if man[r["pair"]]["source"] == src],
                                       lambda r: (r.get("A") or {}).get("counts"))
        out[f"official@{src}"] = fired([r for r in D if man[r["pair"]]["source"] == src],
                                       lambda r: r["official"]["counts"])
    for tier in ("simple", "medium", "complex"):
        out[f"direct_A@{tier}"] = fired([r for r in D if man[r["pair"]]["complexity"] == tier],
                                        lambda r: (r.get("A") or {}).get("counts"))
        out[f"official@{tier}"] = fired([r for r in D if man[r["pair"]]["complexity"] == tier],
                                        lambda r: r["official"]["counts"])
    # judged against the official
    J = defaultdict(Counter)
    strips = []
    for r in D:
        j = (r.get("A") or {}).get("judge") or {}
        for k in ("mirror", "prior"):
            J["direct_" + k].update(j.get(k) or {})
            J[f"direct_{k}@{man[r['pair']]['complexity']}"].update(j.get(k) or {})
        if j.get("strip"):
            strips.append(j["strip"])
    P = [r for r in res["pilot"] if "error" not in r]
    for r in P:
        for key, c in r["cands"].items():
            j = c.get("judge") or {}
            for k in ("mirror", "prior"):
                J[f"pilot_{key}_{k}"].update(j.get(k) or {})
    out["judged"] = {k: dict(v) for k, v in J.items()}
    out["direct_strips"] = {"n": len(strips), "official_above_p90": sum(s["official_above_p90"] for s in strips),
                            "median_official": st.median([s["official"] for s in strips if s["official"]])
                            if strips else None}
    out["label_only_direct"] = [{"pair": r["pair"], "share": r["A"]["summary"]["label_only_share"],
                                 "n": r["A"]["summary"]["eligible"]} for r in D
                                if r.get("A") and r["A"]["summary"]["label_only_share"] > 0]
    out["label_only_official_dev90_max"] = max(r["official"]["summary"]["label_only_share"] for r in D)
    # pilot candidates
    for key in ("A", "B", "C"):
        out[f"pilot_{key}"] = fired(P, lambda r, k=key: (r["cands"].get(k) or {}).get("counts"))
    # counterfactuals
    cfs = {}
    for name, rows, get in (("direct_A", D, lambda r: r.get("A")),
                            ("pilot_A", P, lambda r: r["cands"].get("A")),
                            ("pilot_C", P, lambda r: r["cands"].get("C")),
                            ("noctx_C", [r for r in res["noctx"] if "error" not in r], lambda r: r["cands"].get("C"))):
        a_, b_, terms = [], [], defaultdict(list)
        tiers = defaultdict(lambda: ([], []))
        for r in rows:
            e = get(r)
            if not e or "mirror_cf" not in e:
                continue
            a_.append(e["mirror_cf"]["v2"])
            b_.append(e["dfx"]["v2"])
            t = man[r["pair"]]["complexity"]
            tiers[t][0].append(e["mirror_cf"]["v2"])
            tiers[t][1].append(e["dfx"]["v2"])
            for k in ("orient_inv", "pair_recall"):
                if e["mirror_cf"].get(k) is not None and e["dfx"].get(k) is not None:
                    terms[k].append(e["mirror_cf"][k] - e["dfx"][k])
        cfs[name] = {"all": paired(a_, b_), "by_tier": {t: paired(*v) for t, v in tiers.items()},
                     "terms": {k: round(st.mean(v), 4) for k, v in terms.items()},
                     "pairs_changed": sum(1 for x, y in zip(a_, b_) if abs(x - y) > 1e-9)}
    for name, rows in (("pilot_B", P), ("noctx_B", [r for r in res["noctx"] if "error" not in r])):
        a_, b_ = [], []
        for r in rows:
            e = r["cands"].get("B")
            if e and e.get("dfx") and r.get("B_unmirrored_v2") is not None:
                a_.append(e["dfx"]["v2"])
                b_.append(r["B_unmirrored_v2"])
        cfs[name + "_prime_vs_B4 (R2)"] = paired(a_, b_)
    out["mirror_counterfactual"] = cfs
    # by source / type on direct A counterfactual
    for key in ("source", "type"):
        g = defaultdict(lambda: ([], []))
        for r in D:
            e = r.get("A")
            if e and "mirror_cf" in e:
                g[man[r["pair"]][key]][0].append(e["mirror_cf"]["v2"])
                g[man[r["pair"]][key]][1].append(e["dfx"]["v2"])
        out[f"direct_A_cf_by_{key}"] = {k: paired(*v) for k, v in sorted(g.items())}
    # selection calibration
    out["calibration_pilot"] = calib(P, man)
    out["check_noctx"] = calib([r for r in res["noctx"] if "error" not in r], man)
    L = [r for r in res["loop"] if "error" not in r]
    out["check_pilot_loop"] = calib_loop(L)
    lk = Counter()
    for r in L:
        lk["pairs"] += 1
        for k, v in (r["look"].get("before") or {}).items():
            lk["before_" + k] += v
        for k, v in (r["look"].get("resolved") or {}).items():
            lk["resolved_" + k] += v
        for k, v in (r["look"].get("new") or {}).items():
            lk["new_" + k] += v
    out["pilot_loop_findings"] = dict(lk)
    return out


if __name__ == "__main__":
    sys.exit(main())
