"""Every version of the method's sessions, scored offline (round 8, dev only, no model call).

For each pair of a run root's `llm_draft_loop` sessions this reads every deliverable version back from its saved file
(the sha is checked against the verified one, as run_studio.evaluate does) and scores it against the reference:
DF-X (name-bound, the endpoint) and AMSchem's readability terms (crossings, bends, S_cross, S_bend). Versions are
grouped by role:
  A      the deliverable draft (the last llm draft, i.e. the repaired one when a repair ran)
  B      the engine realisation of A (draftB), B' its mirror post-pass (draftBm) when one was made
  base   the version the look -> fix loop started from (the learned selection's pick, `loop_base`)
  loop   the loop's versions (plan: re-realised plan ops; edit: xschem ops on the saved drawing)
  final  the delivered version (the final learned selection over all versions)
and the table answers: what the loop changes relative to its base, what the final selection keeps, and what fixed
policies (always A, always B/B', the best of B/B' by a reference-free rule) would deliver.

    python3 scripts/r8/versions_offline.py --root runs/r8_probe_83eefe70 [--ids-file F] [--out results/r8/versions_offline.md]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s import fidelity as F  # noqa: E402
from n2s.benches import BENCH  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402
from n2s.io import xschem as XS  # noqa: E402
from n2s.studio.session import sha256  # noqa: E402

LOOP = "llm_draft_loop"


def score(vdir: Path, v: dict, ref) -> dict | None:
    if not v.get("deliverable") or not v.get("sch") or not Path(v["sch"]).exists():
        return None
    if sha256(v["sch"]) != v.get("sha"):
        return {"error": "saved file changed after verification"}
    dr = XS.read_xschem(v["sch"], extra_dirs=[vdir])
    ident = {n: n for n in dr.devices if n in ref.devices}
    df = F.score(dr, ref, ident) if ident else {}
    am = AM.scores(dr, ref, deliverable=True)
    return {"DF_X": float(df.get("DF_X") or 0.0), "port_side": df.get("port_side"),
            "crossings": am.get("crossings"), "bends": am.get("bends"),
            "S_cross": am.get("S_cross") or 0.0, "S_bend": am.get("S_bend") or 0.0,
            "S_rel": am.get("S_rel") or 0.0, "S_orient": am.get("S_orient") or 0.0}


def pair_versions(sess: Path, ref) -> tuple:
    vs = [json.loads(l) for l in (sess / "versions.jsonl").read_text().splitlines() if l.strip()]
    rec = json.loads((sess / "record.json").read_text()) if (sess / "record.json").exists() else {}
    out = []
    for v in vs:
        s = score(Path(v["dir"]), v, ref)
        out.append({"idx": v["idx"], "tag": v["tag"], "source": v["source"], "parent": v.get("parent"),
                    "deliverable": bool(v.get("deliverable")), "s": s, "ops": len(v.get("ops") or [])})
    return out, rec


def mean(x):
    x = [v for v in x if v is not None]
    return st.mean(x) if x else None


def f3(x):
    return "–" if x is None else f"{x:.3f}"


def _m(v, k):
    return (v["s"].get(k) or 0) if v and v.get("s") else 0


def _ab(r):
    vs = r["versions"]
    llm = [v for v in vs if v["source"] == "llm" and v["s"]]
    A = llm[-1] if llm else None
    B = next((v for v in vs if v["tag"] == "draftB" and v["s"]), None)
    Bm = next((v for v in vs if v["tag"] == "draftBm" and v["s"]), None)
    return A, (Bm or B)


# reference-free delivery rules between the draft A and the fidelity candidate B' (every count is read on the
# candidates themselves: crossings and Manhattan bends, n2s.drawcheck)
POLICIES = {
    "always A": lambda A, Bp: A,
    "always B'": lambda A, Bp: Bp,
    "B' unless crossings > A + 1": lambda A, Bp: A if _m(Bp, "crossings") > _m(A, "crossings") + 1 else Bp,
    "B' unless crossings > A": lambda A, Bp: A if _m(Bp, "crossings") > _m(A, "crossings") else Bp,
    "B' unless bends > 1.5 A + 2": lambda A, Bp: A if _m(Bp, "bends") > 1.5 * _m(A, "bends") + 2 else Bp,
    "B' unless crossings > A or bends > 1.5 A + 2 (guard)":
        lambda A, Bp: A if (_m(Bp, "crossings") > _m(A, "crossings") or _m(Bp, "bends") > 1.5 * _m(A, "bends") + 2)
        else Bp,
}


def policy_study(dump) -> list:
    out = ["", "## Reference-free delivery rules between A and B' (offline; no loop)", "",
           "| rule | DF-X | crossings | bends | S_cross | S_bend | S_rel | S_orient | pairs given A |",
           "|---|---|---|---|---|---|---|---|---|"]
    for name, rule in POLICIES.items():
        picks, nA = [], 0
        for r in dump:
            A, Bp = _ab(r)
            v = A if Bp is None else (Bp if A is None else rule(A, Bp))
            nA += v is A and A is not None
            picks.append(v)
        row = [f3(mean([_m(v, k) for v in picks])) for k in ("DF_X", "crossings", "bends", "S_cross", "S_bend",
                                                             "S_rel", "S_orient")]
        out.append(f"| {name} | {' | '.join(row)} | {nA} |")
    return out


def loop_breakdown(dump) -> list:
    """Each look -> fix version against its parent, by the parent's role and the version's kind."""
    agg: dict = {}
    for r in dump:
        by = {v["idx"]: v for v in r["versions"]}
        for v in r["versions"]:
            if v["tag"] not in ("plan", "edit") or not v["s"]:
                continue
            par = by.get(v["parent"])
            if not par or not par["s"]:
                continue
            role = "B / B'" if par["tag"] in ("draftB", "draftBm") else ("A" if par["source"] == "llm" else "loop")
            dc, db = _m(v, "crossings") - _m(par, "crossings"), _m(v, "bends") - _m(par, "bends")
            read = ("better" if dc <= 0 and db <= 0 and (dc < 0 or db < 0) else
                    "same" if dc == 0 and db == 0 else "worse" if dc >= 0 and db >= 0 else "mixed")
            a = agg.setdefault((v["tag"], role), {"n": 0, "ddf": [], "dc": [], "db": [], "read": {}})
            a["n"] += 1
            a["ddf"].append(_m(v, "DF_X") - _m(par, "DF_X"))
            a["dc"].append(dc)
            a["db"].append(db)
            a["read"][read] = a["read"].get(read, 0) + 1
    out = ["", "## Look -> fix versions against their parent", "",
           "| version kind | parent | n | DF-X change | better / worse DF-X | crossings change | bends change | "
           "readability better / same / worse / mixed |", "|---|---|---|---|---|---|---|---|"]
    for (kind, role), a in sorted(agg.items()):
        rd = a["read"]
        out.append(f"| {kind} | {role} | {a['n']} | {mean(a['ddf']):+.4f} | "
                   f"{sum(x > 1e-9 for x in a['ddf'])} / {sum(x < -1e-9 for x in a['ddf'])} | {mean(a['dc']):+.2f} | "
                   f"{mean(a['db']):+.2f} | {rd.get('better', 0)} / {rd.get('same', 0)} / {rd.get('worse', 0)} / "
                   f"{rd.get('mixed', 0)} |")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--ids-file")
    ap.add_argument("--out")
    ap.add_argument("--dump", help="write the per-pair, per-version scores as JSON lines here")
    ap.add_argument("--from-dump", help="print only the rule study and the loop breakdown of an earlier --dump")
    a = ap.parse_args()
    if a.from_dump:
        dump = [json.loads(l) for l in Path(a.from_dump).read_text().splitlines() if l.strip()]
        print("\n".join(policy_study(dump) + loop_breakdown(dump)))
        return
    base_dir = Path(a.root) / a.split / LOOP
    recs = {json.loads(l)["pair"]: json.loads(l) for l in (Path(a.root) / a.split / f"{LOOP}.jsonl").open()}
    ids = sorted(recs)
    if a.ids_file:
        keep = set(Path(a.ids_file).read_text().split())
        ids = [p for p in ids if p in keep]
    roles = {k: [] for k in ("A", "B", "Bm", "Bbest_ref", "base", "final", "loop_last", "oracle_all", "oracle_AB")}
    rd = {k: [] for k in ("A", "B", "B'", "base", "final")}
    loop_delta, loop_read, loop_pairs = [], [], 0
    final_from = {"A": 0, "B": 0, "B'": 0, "loop": 0, "other": 0}
    dump = []
    for p in ids:
        ref = Drawing.from_json((BENCH / p / "reference.json").read_text())
        vs, rec = pair_versions(base_dir / p, ref)
        by = {v["idx"]: v for v in vs}
        llm = [v for v in vs if v["source"] == "llm" and v["s"]]
        A = llm[-1] if llm else None
        B = next((v for v in vs if v["tag"] == "draftB"), None)
        Bm = next((v for v in vs if v["tag"] == "draftBm"), None)
        Bp = Bm if (Bm and Bm["s"]) else B          # B' when the mirror pass made one, else B
        loop_v = [v for v in vs if v["tag"] in ("plan", "edit") and v["s"]]
        base = by.get(rec.get("loop_base"))
        fin = by.get(rec.get("scored_version"))

        def d(v):
            return v["s"]["DF_X"] if v and v["s"] and "DF_X" in v["s"] else 0.0
        roles["A"].append(d(A))
        roles["B"].append(d(B))
        roles["Bm"].append(d(Bp))
        roles["base"].append(d(base))
        roles["final"].append(d(fin))
        roles["loop_last"].append(d(loop_v[-1]) if loop_v else d(base))
        roles["oracle_all"].append(max([d(v) for v in vs if v["s"]] or [0.0]))
        roles["oracle_AB"].append(max(d(A), d(Bp)))
        for k, v in (("A", A), ("B", B), ("B'", Bp), ("base", base), ("final", fin)):
            rd[k].append(v["s"] if v and v["s"] else None)
        if loop_v and base and base["s"]:
            loop_pairs += 1
            loop_delta.append(d(loop_v[-1]) - d(base))
            loop_read.append(((loop_v[-1]["s"]["crossings"] or 0) - (base["s"]["crossings"] or 0),
                              (loop_v[-1]["s"]["bends"] or 0) - (base["s"]["bends"] or 0)))
        if fin is None:
            final_from["other"] += 1
        elif fin["tag"] in ("plan", "edit"):
            final_from["loop"] += 1
        elif fin is Bm:
            final_from["B'"] += 1
        elif fin is B:
            final_from["B"] += 1
        elif fin is A:
            final_from["A"] += 1
        else:
            final_from["other"] += 1
        dump.append({"pair": p, "loop_base": rec.get("loop_base"), "scored_version": rec.get("scored_version"),
                     "versions": vs})
    n = len(ids)
    out = [f"# Versions of the method's sessions, scored offline ({a.root}, {n} pairs)", "",
           "DF-X version 2 read back from each version's saved file; a role a pair lacks scores 0.", "",
           "## Fixed policies and the method's picks (DF-X, mean over the pairs)", "",
           "| policy | DF-X | crossings | bends | S_cross | S_bend | S_rel | S_orient |", "|---|---|---|---|---|---|---|---|"]
    names = {"A": "always A (the draft)", "B": "always B (engine realisation)", "B'": "always B' (B, mirrored when "
             "the post-pass applies)", "base": "the loop's base (pre-loop learned selection)",
             "final": "the delivered version (method)"}
    for k in ("A", "B", "B'", "base", "final"):
        ss = rd[k]

        def m(t):
            return mean([(s or {}).get(t) for s in ss])
        dfx = roles[{"A": "A", "B": "B", "B'": "Bm", "base": "base", "final": "final"}[k]]
        out.append(f"| {names[k]} | {f3(mean(dfx))} | {f3(m('crossings'))} | {f3(m('bends'))} | {f3(m('S_cross'))} | "
                   f"{f3(m('S_bend'))} | {f3(m('S_rel'))} | {f3(m('S_orient'))} |")
    out += [f"| oracle over A and B' (bound, uses the reference) | {f3(mean(roles['oracle_AB']))} | | | | | | |",
            f"| oracle over every version (bound) | {f3(mean(roles['oracle_all']))} | | | | | | |", "",
            "## The look -> fix loop", "",
            f"- Pairs where the loop made at least one deliverable version: {loop_pairs}/{n}.",
            f"- DF-X of the loop's last version minus its base, over those pairs: mean {f3(mean(loop_delta))}; "
            f"better {sum(x > 1e-9 for x in loop_delta)}, equal {sum(abs(x) <= 1e-9 for x in loop_delta)}, "
            f"worse {sum(x < -1e-9 for x in loop_delta)}.",
            f"- Crossings change {f3(mean([c for c, _ in loop_read]))}, bends change {f3(mean([b for _, b in loop_read]))}"
            " (last loop version minus base).", "",
            "## Where the delivered version comes from", "",
            "| source | pairs |", "|---|---|"] + [f"| {k} | {v} |" for k, v in final_from.items()]
    out += policy_study(dump) + loop_breakdown(dump)
    text = "\n".join(out) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    if a.dump:
        Path(a.dump).write_text("\n".join(json.dumps(r) for r in dump) + "\n")
    print(text)


if __name__ == "__main__":
    main()
