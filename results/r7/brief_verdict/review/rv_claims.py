"""Adversarial re-check: claim classification of brief-v2 statements, recomputed independently from the SAVED
request text (what the model saw), for a random sample of probe30 pairs (or all with --all).

Statements are parsed from the "# Analysis brief" section of runs/r7_594528a4/dev/draft_only/<pair>/draft_request.txt;
roles the text abbreviates (tail pair, bias-branch users) come from brief_data keyed by the S-id the text shows.
Drawings: v<scored_version>/drawing.json of each arm (not final/), official reference.json (dev pairs only).
Tests: briefclaims.check for structure kinds; own code for the R8 / path / io kinds.
Optional extra arms (other commits / runs) are scored with the same claims for the noise baseline.
Read-only on runs/. Writes only to this directory.
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path("/home/user/Netlist2Schematic")
sys.path.insert(0, str(ROOT / "src"))
OUT = Path(__file__).resolve().parent
BENCH = ROOT / "data/external/r7_bench"
RUNS = {"brief2": ROOT / "runs/r7_594528a4/dev/draft_only", "nobrief": ROOT / "runs/r7_594528a4/dev/draft_only-nobrief",
        "briefv1": ROOT / "runs/r7_594528a4/dev/draft_only-briefv1",
        # older commit b0577d19 (all had brief v1 except -nobrief); draft_only there = pilot drafts replayed
        "old_v1": ROOT / "runs/r7/dev/draft_only", "old_noprior": ROOT / "runs/r7/dev/draft_only-noprior",
        "old_noex": ROOT / "runs/r7/dev/draft_only-noex", "old_nobrief": ROOT / "runs/r7/dev/draft_only-nobrief",
        "old_norules": ROOT / "runs/r7/dev/draft_only-norules", "llmdirect": ROOT / "runs/r7/dev/llm_direct"}


def jl(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["pair"]] = r
    return out


def drawing_of(arm, pid):
    from n2s.drawing import Drawing
    d = RUNS[arm]
    rec = jl(str(d) + ".jsonl").get(pid)
    if rec is None:
        return None
    k = rec.get("scored_version")
    p = d / pid / f"v{k}" / "drawing.json"
    if not p.exists():
        p = d / pid / "final" / "drawing.json"
    if not p.exists():
        return None
    return Drawing.from_json(p.read_text())


def official(pid):
    from n2s.drawcheck import resolve_nets
    from n2s.drawing import Drawing
    return resolve_nets(Drawing.from_json((BENCH / pid / "reference.json").read_text()))[0]


def brief_text(pid):
    t = (RUNS["brief2"] / pid / "draft_request.txt").read_text()
    s = t.split("# Analysis brief\n", 1)[1]
    end = min([i for i in (s.find("\n# Hints:"), s.find("\n# Arrangement of a similar"), s.find("\n# Exemplars"),
                           s.find("\n# Other similar"), s.find("\nWrite the schematic")) if i >= 0] or [len(s)])
    return s[:end]


SROW = re.compile(r"^(S\d+) (\w+) (.*?) \[(high|medium|low)\]:")


def parse(pid, txt, data, circuit):
    """[(claim, meta)] from the text."""
    from n2s.studio import brief2 as B2
    from n2s.studio.briefclaims import claims as bc_claims
    lines = txt.splitlines()
    sid = {s["id"]: s for s in data["structures"]}
    legend = {}
    for ln in lines:
        m = re.match(r"^- (\w+): (.*)$", ln)
        if m:
            legend[m.group(1)] = m.group(2)
    out = []
    pins = B2._pin_count(circuit)
    for ln in lines:
        m = SROW.match(ln)
        if not m:
            continue
        s = sid[m.group(1)]
        assert s["type"] == m.group(2), (pid, ln)
        t = s["type"]
        sub = {"structures": [s] + ([sid[s["roles"]["pair"]]] if t == "tail" else []),
               "facts": {"devices": data["facts"]["devices"]}}
        for c in bc_claims(sub, circuit):
            if t == "tail" and c["kind"] not in ("tail", "tail_centred"):
                continue
            if c["kind"] == "mirror_ref_end" and c["qual"].endswith("|one"):
                continue
            rated = t in legend
            out.append((c, {"sid": s["id"], "conf": s["confidence"], "rated": rated, "group": "structure"}))
        if t in ("mirror", "mirror_load") and "mirror images" in legend.get(t, ""):
            q = B2._qual(s, "conf|outs" if t == "mirror" else "conf", pins)
            key = "mirror_mirrored" if t == "mirror" else "mirror_load_mirrored"
            r = B2._rate(CONV, key, q)
            if r and r[0] >= B2.R8_MIN_PRECISION:
                for o in s["roles"]["outputs"]:
                    out.append(({"kind": f"{t}_img", "ref": s["roles"]["reference"], "out": o, "qual": q},
                                {"sid": s["id"], "conf": s["confidence"], "rated": True, "group": "r8"}))
    # signal steps (deduplicated), feedback, bridge, converter, common-gate, rail-like, io
    steps, fwd = [], []
    for ln in lines:
        if ln.startswith("signal: "):
            devs = list(dict.fromkeys(re.findall(r"-\[(\S+) [^\]]*\]->", ln)))
            fwd += devs
            for a, b in zip(devs, devs[1:]):
                if (a, b) not in steps:
                    steps.append((a, b))
    for a, b in steps:
        out.append(({"kind": "signal_path", "devs": [a, b], "qual": "-"}, {"group": "path", "rated": True}))
    fwd = list(dict.fromkeys(fwd))
    for ln in lines:
        if ln.startswith("feedback: "):
            dev = ln.split()[1]
            out.append(({"kind": "feedback", "dev": dev, "fwd": fwd, "qual": "-"}, {"group": "path", "rated": True}))
        m = re.match(r"^stage bridge: (\w+) (\S+) joins the gate and the drain of (\S+) ", ln)
        if m:
            out.append(({"kind": "stage_bridge", "dev": m.group(2), "stage": m.group(3), "qual": m.group(1)},
                        {"group": "r8", "rated": True}))
        m = re.search(r"switching converter: .*\(basis: a half bridge on inductor (\S+?);", ln)
        if m:
            out.append(({"kind": "converter_inductor", "ind": m.group(1), "qual": "-"}, {"group": "r8", "rated": True}))
        if ln.startswith("common-gate pairs"):
            for a, b in re.findall(r"(\S+)/(\S+) \(", ln.split("): ", 1)[1]):
                out.append(({"kind": "common_gate_pair", "a": a.strip(","), "b": b, "qual": "gate"},
                            {"group": "r8", "rated": True}))
        m = re.match(r"^rail-like by topology \(not by name\): (\S+) ", ln)
        if m:
            out.append(({"kind": "rail_like", "net": m.group(1), "qual": "-"}, {"group": "fact", "rated": True}))
    P = data["paths"]
    for n in P["inputs"]:
        out.append(({"kind": "io_side", "net": n, "dir": "in", "qual": "in"}, {"group": "path", "rated": False}))
    for n in P["outputs"]:
        out.append(({"kind": "io_side", "net": n, "dir": "out", "qual": "out"}, {"group": "path", "rated": False}))
    return out


TEST = {"diff_pair": "level_mirrored", "cross_coupled": "level_mirrored", "tail": "rail_side",
        "tail_centred": "centred", "mirror": "one_row", "mirror_ref_end": "ref_at_end", "mirror_load": "one_row",
        "load": "one_row", "cascode": "same_col", "stack": "same_col", "inverter": "stacked",
        "bias_branch": "outside", "cm_sense": "one_row", "source_coupled_group": "one_row",
        "signal_path": "ltr_step", "feedback": "outside", "rail_like": "labelled"}


def gside(g, n):
    v = g.o.get(n, {}).get("gate")
    return v if v in ("L", "R") else None


def follows(c, g, dr):
    from n2s.drawing import orientation_descriptor
    from n2s.studio.briefclaims import check
    k = c["kind"]
    if k in TEST:
        v = check(c, g).get(TEST[k])
        if v is None:
            return None
        if isinstance(v, tuple):
            return v[0] == v[1] if v[1] else None
        return bool(v)
    if k in ("mirror_img", "mirror_load_img"):
        a, b = gside(g, c["ref"]), gside(g, c["out"])
        return None if (a is None or b is None) else a != b
    if k == "common_gate_pair":
        if not g.has(c["a"], c["b"]):
            return None
        a, b = gside(g, c["a"]), gside(g, c["b"])
        return g.level(c["a"], c["b"]) and a is not None and b is not None and a != b
    if k == "stage_bridge":
        if not g.has(c["dev"], c["stage"]):
            return None
        (x1, y1), (x2, y2) = g.c[c["dev"]], g.c[c["stage"]]
        return math.hypot(x1 - x2, y1 - y2) <= 1.5
    if k == "converter_inductor":
        d = dr.devices.get(c["ind"])
        ax = orientation_descriptor(d).get("axis") if d is not None else None
        return None if ax is None else ax == "H"
    if k == "io_side":
        sides = g.side.get(c["net"])
        return None if not sides else ("L" if c["dir"] == "in" else "R") in sides
    raise KeyError(k)


def cat(a, b, off):
    """a: brief2 draft follows, b: nobrief draft follows, off: official follows."""
    if a and b:
        return "both"
    if a and not b:
        return "helped" if off else "hurt"
    if b and not a:
        return "lost" if off else "avoided"
    return "ignored" if off else "none"


CONV = None


def main():
    global CONV
    from n2s.bench7 import load_design
    from n2s.recognize import recognize
    from n2s.studio.brief import brief_data, conventions
    from n2s.studio.brief2 import brief as brief_v2
    from n2s.studio.briefclaims import Geo
    CONV = conventions()
    pairs = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())["dev_probe30"]
    if "--all" in sys.argv:
        sample = list(pairs)
    else:
        sample = sorted(random.Random(20261118).sample(pairs, 10))
    extra = [a for a in ("briefv1", "old_v1", "old_noprior", "old_noex", "old_nobrief", "old_norules", "llmdirect")
             if "--extra" in sys.argv]
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    rows, chk = [], Counter()
    for pid in sample:
        deck = (BENCH / pid / "input.sp").read_text()
        c = load_design(deck, pid, flatten=False)
        sess = SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=pid)
        data = brief_data(sess)
        txt = brief_text(pid)
        regen = brief_v2(sess, conv=CONV)
        chk["text_equal"] += regen.strip() in txt
        cls = parse(pid, txt, data, c)
        D = {"off": official(pid), "brief2": drawing_of("brief2", pid), "nobrief": drawing_of("nobrief", pid)}
        for a in extra:
            D[a] = drawing_of(a, pid)
        G = {k: (Geo(v) if v is not None else None) for k, v in D.items()}
        for cl, meta in cls:
            f = {k: (follows(cl, G[k], D[k]) if G[k] is not None else None) for k in D}
            if any(f[k] is None for k in ("off", "brief2", "nobrief")):
                chk[f"unanswerable:{cl['kind']}"] += 1
                continue
            rows.append({"pair": pid, "tier": man[pid]["complexity"], "kind": cl["kind"], "qual": cl.get("qual"),
                         **{k: v for k, v in meta.items()}, "f": f,
                         "cat": cat(f["brief2"], f["nobrief"], f["off"]),
                         "what": {k: v for k, v in cl.items() if k not in ("fwd",)}})
    (OUT / ("rv_claims_all.json" if "--all" in sys.argv else "rv_claims_sample.json")).write_text(
        json.dumps({"sample": sample, "checks": dict(chk), "rows": rows}, indent=1, default=str))
    per = defaultdict(Counter)
    for r in rows:
        per[r["pair"]][r["cat"]] += 1
    print("sample", sample)
    print("checks", dict(chk))
    tot = Counter()
    for p in sample:
        tot.update(per[p])
        print(p, sum(per[p].values()), dict(per[p]))
    print("TOTAL", sum(tot.values()), dict(tot))


if __name__ == "__main__":
    main()
