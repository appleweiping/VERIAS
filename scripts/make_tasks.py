"""VLM task-battery items with netlist / annotation ground truth (WP-L; I4 §4.2-§4.3, §4.8; ROUND3_DECISIONS U2).

Items (one JSON line each; data/tasks/<set>.jsonl):
  T1 trace_connection  question {pin_a, pin_b}  answer yes/no, balanced per circuit          answer_source netlist
  T2 net_members       question {pin}           answer [[dev, pin-class], ...]              answer_source netlist
  T3 signal_path       question {src, dst}      only if comprehension.stable_answer exists, or the annotation gives an
                                                accepted set                                answer_source netlist|annotation
  T5 identify_diff_pair question {device}       partner from the annotation / ALIGN .const.json SymmetricBlocks pairs
                                                that pass comprehension.diff_pair_consistent  answer_source annotation
  T6 locate_error      question {reference}     a single-pin fault (fault spec) that passes comprehension.t6_item_valid;
                                                make_stimuli.py draws the faulty variant      answer_source netlist
Question pins are restricted to terminals a reader can identify in a drawing (MOS gate, BJT b/c/e, source and
controlled-source terminals, diode anode/cathode): MOS drain/source and R/C/L ends are interchangeable in the IR and
are only used inside answers, as pin classes. Rail nets are never asked about.
With --manifest (scripts/make_stimuli.py) each item carries, per condition, the drawing style of the nets it touches,
their crossings, label hops and whether the answer is readable from a visible name; the stratum
(toggled / untoggled / null) and the positive-control eligibility (>= --posctl-min more crossings on the touched nets
in posctl_hard than in posctl_easy) are derived from them.

  python scripts/make_tasks.py --set ag_test --per-tier 30 --seed 1 --out data/tasks/ag_test.jsonl
  python scripts/make_tasks.py --netlist amp.sp --out amp_tasks.jsonl --annotations ann.json
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n2s import comprehension as comp  # noqa: E402
from n2s.netlist import Circuit, is_ground, is_supply, parse_netlist  # noqa: E402

VISIBLE_PINS = {"nmos": ("g",), "pmos": ("g",), "npn": ("b", "c", "e"), "pnp": ("b", "c", "e"), "vsrc": ("p", "n"),
                "isrc": ("p", "n"), "diode": ("a", "k"), "vcvs": ("p", "n", "cp", "cn"), "vccs": ("p", "n", "cp", "cn"),
                "cccs": ("p", "n"), "ccvs": ("p", "n")}
IN_RE = re.compile(r"^(v?in|inp|inn|vip|vim|vinp|vinn|in\d|vi\d|vin\d)", re.I)
OUT_RE = re.compile(r"^(v?out|outp|outn|vop|von|vo\d|out\d|o\d?$)", re.I)


def rail(n: str) -> bool:
    return is_ground(n) or is_supply(n)


def question_pins(c: Circuit):
    return [(d.name, r) for d in c.devices for r in VISIBLE_PINS.get(d.kind, ()) if not rail(d.pins[r])]


def net_class_of(c: Circuit, net: str) -> str:
    if IN_RE.match(net):
        return "input"
    if OUT_RE.match(net):
        return "output"
    if re.match(r"^(vb|bias|ib|vbias|vcas|casc|vref|iref)", net, re.I):
        return "bias"
    if re.search(r"clk|phi", net, re.I):
        return "clock"
    return "internal"


def _item(cid, set_name, task, k, **kw):
    it = {"item_id": f"t_{cid}_{task}_{k:02d}", "circuit": cid, "set": set_name, "block": "main", "task": task,
          "accepted_answers": None, "stratum": None}
    it.update(kw)
    return it


def t1_items(c, cid, set_name, rng, n):
    pins = question_pins(c)
    by_net = {}
    for p in pins:
        by_net.setdefault(c.device(p[0]).pins[p[1]], []).append(p)
    yes = []
    for ps in by_net.values():
        for i, x in enumerate(ps):
            yes += [(x, y) for y in ps[i + 1:] if x[0] != y[0]]
    net_of = {p: c.device(p[0]).pins[p[1]] for p in pins}
    no = [(a, b) for a in pins for b in pins if a < b and a[0] != b[0] and net_of[a] != net_of[b]]
    rng.shuffle(yes)
    rng.shuffle(no)
    out = []
    for k in range(n):
        src = yes if (k % 2 == 0 and yes) or not no else no
        if not src:
            break
        a, b = src.pop()
        ans = comp.same_net(c, a, b)
        out.append(_item(cid, set_name, "trace_connection", k, question={"pin_a": list(a), "pin_b": list(b)},
                         answer="yes" if ans else "no", answer_source="netlist",
                         touches=sorted({c.device(a[0]).pins[a[1]], c.device(b[0]).pins[b[1]]}),
                         net_class=net_class_of(c, c.device(a[0]).pins[a[1]])))
    return out


def t2_items(c, cid, set_name, rng, n):
    pins = question_pins(c)
    seen, cands = set(), []
    for p in pins:
        net = c.device(p[0]).pins[p[1]]
        if net in seen or len(comp.net_members(c, net)) < 2:
            continue
        seen.add(net)
        cands.append((len(comp.net_members(c, net)), p, net))
    rng.shuffle(cands)
    cands.sort(key=lambda x: -min(x[0], 4))                # prefer fan-out >= 3, random within
    out = []
    for k, (_, p, net) in enumerate(cands[:n]):
        members = sorted(comp.net_members(c, net))
        out.append(_item(cid, set_name, "net_members", k, question={"pin": list(p)},
                         answer=[list(m) for m in members], answer_source="netlist", touches=[net],
                         net_class=net_class_of(c, net)))
    return out


def t3_items(c, cid, set_name, n, annotation=None):
    ins = [x for x in c.nets() if IN_RE.match(x) and not rail(x)]
    outs = [x for x in c.nets() if OUT_RE.match(x) and not rail(x)]
    out = []
    ann_paths = {(p["src"], p["dst"]): p["accepted"] for p in (annotation or {}).get("signal_paths", [])}
    for s in ins:
        for t in outs:
            if len(out) >= n:
                return out
            acc = ann_paths.get((s, t))
            if acc:
                out.append(_item(cid, set_name, "signal_path", len(out), question={"src": s, "dst": t},
                                 answer=acc[0], accepted_answers=acc, answer_source="annotation", touches=[s, t],
                                 net_class="signal"))
                continue
            ans = comp.stable_answer(c, "signal_path", s, t)
            if ans:
                out.append(_item(cid, set_name, "signal_path", len(out), question={"src": s, "dst": t}, answer=ans,
                                 accepted_answers=[ans], answer_source="netlist", touches=[s, t], net_class="signal"))
    return out


def t5_items(c, cid, set_name, annotation):
    out = []
    for rec in comp.diff_pair_items(c, annotation):
        if not rec["valid"]:
            continue
        a, b = rec["pair"]
        out.append(_item(cid, set_name, "identify_diff_pair", len(out), question={"device": a}, answer=b,
                         accepted_answers=[b], answer_source="annotation",
                         touches=sorted({c.device(a).pins.get("s") or c.device(a).pins.get("e")}), net_class="signal"))
    return out


def anonymized_reference(c: Circuit) -> str:
    """Reference netlist shown in a T6 item: device names, kinds and pins; ports and rails by name; internal nets
    renamed n1..nk in order of first use."""
    named = comp.named_nets(c)
    ren, k = {}, 0
    for n in c.nets():
        if n not in named and n not in ren:
            k += 1
            ren[n] = f"n{k}"
    c2 = copy.deepcopy(c)
    for d in c2.devices:
        d.pins = {r: ren.get(n, n) for r, n in d.pins.items()}
    return "\n".join(c2.to_spice().splitlines()[1:])


def t6_items(c, cid, set_name, rng, n, tries=200):
    pins = [(d.name, r) for d in c.devices for r in d.pins if not (d.kind in ("nmos", "pmos") and r == "b")]
    nets = [x for x in c.nets() if not rail(x)]
    out, used = [], set()
    for _ in range(tries):
        if len(out) >= n or not pins or len(nets) < 2:
            break
        dev, r = rng.choice(pins)
        cur = c.device(dev).pins[r]
        tgt = rng.choice([x for x in nets if x != cur] or [cur])
        if tgt == cur or (dev, r) in used:
            continue
        bad = copy.deepcopy(c)
        bad.device(dev).pins[r] = tgt
        if not comp.t6_item_valid(c, bad):
            continue
        used.add((dev, r))
        out.append(_item(cid, set_name, "locate_error", len(out), question={"reference": anonymized_reference(c)},
                         fault={"device": dev, "pin": r, "from": cur, "to": tgt}, answer=dev, accepted_answers=[dev],
                         answer_source="netlist", touches=[cur, tgt], net_class=net_class_of(c, cur)))
    return out


def make_items(c: Circuit, cid: str, set_name: str = "", rng: random.Random | None = None, n_t1: int = 2,
               n_t2: int = 2, n_t3: int = 1, n_t6: int = 0, annotation=None) -> list:
    rng = rng or random.Random(20261014)
    items = t1_items(c, cid, set_name, rng, n_t1) + t2_items(c, cid, set_name, rng, n_t2) + \
        t3_items(c, cid, set_name, n_t3, annotation)
    if annotation:
        items += t5_items(c, cid, set_name, annotation)
    if n_t6:
        items += t6_items(c, cid, set_name, rng, n_t6)
    return items


# ----------------------------------------------------------------------------------------------- per-condition features
def attach_conditions(items, c: Circuit, drawings: dict, posctl_min: int = 3):
    """drawings: condition -> Schematic. Adds conditions[cond] = {style, path}, stratum, answer_readable_from_name and,
    when posctl_easy/posctl_hard are present, block='positive_control' for eligible items."""
    from n2s.evals import drawing_styles
    styles = {k: drawing_styles(s, c) for k, s in drawings.items()}
    for it in items:
        conds = {}
        for k, st in styles.items():
            touched = [n for n in it.get("touches", []) if n in st]
            conds[k] = {"style": {n: st[n]["style"] for n in touched},
                        "path": {"crossings": sum(st[n]["crossings"] for n in touched),
                                 "label_hops": sum(max(0, st[n]["n_symbols"] - 1) for n in touched
                                                   if st[n]["style"] == "label")}}
        it["conditions"] = conds
        if "agent_labels" in conds and "agent_labels_wired" in conds:
            a, w = conds["agent_labels"]["style"], conds["agent_labels_wired"]["style"]
            toggled = any(a.get(n) == "label" and w.get(n) == "wire" for n in it.get("touches", []))
            it["stratum"] = "toggled" if toggled else ("null" if a == w else "untoggled")
        if "posctl_easy" in conds and "posctl_hard" in conds:
            d = conds["posctl_hard"]["path"]["crossings"] - conds["posctl_easy"]["path"]["crossings"]
            it["posctl_delta"] = d
            if d >= posctl_min:
                it["block"] = "positive_control"
        it["answer_readable_from_name"] = any(
            v in ("label", "tag") for cd in conds.values() for v in cd["style"].values()) and \
            it["task"] in ("trace_connection",)
    return items


def load_annotations(path: str | None, const_dir: str | None):
    ann = json.loads(Path(path).read_text()) if path else {}
    if const_dir:
        for p in Path(const_dir).glob("*.const.json"):
            cid = p.name[:-len(".const.json")]
            rec = ann.setdefault(cid, {})
            rec.setdefault("constraints", json.loads(p.read_text()))
    return ann


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", default="")
    ap.add_argument("--per-tier", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ids", default="")
    ap.add_argument("--max-dev", type=int, default=0)
    ap.add_argument("--netlist", action="append", default=[], help="netlist file(s) instead of --set")
    ap.add_argument("--annotations", default=None, help="json {circuit: {diff_pairs, loops, signal_paths, constraints}}")
    ap.add_argument("--align-const", default=None, help="directory of ALIGN <circuit>.const.json files")
    ap.add_argument("--align-gold", action="store_true",
                    help="T5 pairs from datasets.align_gold_pairs (ALIGN designer constraints mapped to IR names, WP-I)")
    ap.add_argument("--manifest", default=None, help="stimuli manifest (scripts/make_stimuli.py)")
    ap.add_argument("--t1", type=int, default=2)
    ap.add_argument("--t2", type=int, default=2)
    ap.add_argument("--t3", type=int, default=1)
    ap.add_argument("--t6", type=int, default=0)
    ap.add_argument("--posctl-min", type=int, default=3)
    ap.add_argument("--rng", type=int, default=20261014)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    items_by_id = {}
    if a.netlist:
        circuits = [(Path(p).stem, parse_netlist(Path(p).read_text(), name=Path(p).stem)) for p in a.netlist]
        set_name = a.set or "files"
    else:
        from run_bench import load_set
        items_by_id = {it["id"]: it for it in load_set(a.set, a.per_tier, a.seed)}
        circuits = [(cid, it["circuit"]) for cid, it in items_by_id.items()]
        set_name = a.set
    if a.ids:
        keep = set(a.ids.split(","))
        circuits = [x for x in circuits if x[0] in keep]
    if a.max_dev:
        circuits = [x for x in circuits if len(x[1].devices) <= a.max_dev]
    ann = load_annotations(a.annotations, a.align_const)
    if a.align_gold:
        from n2s import datasets as D
        if not hasattr(D, "align_gold_pairs"):
            ap.error("--align-gold needs datasets.align_gold_pairs (WP-I)")
        gold = D.align_gold()
        for cid, it in items_by_id.items():
            pairs = D.align_gold_pairs(it, gold)
            if pairs:
                ann.setdefault(cid, {}).setdefault("diff_pairs", []).extend([list(p) for p in pairs])
    manifest = json.loads(Path(a.manifest).read_text()) if a.manifest else None
    rng = random.Random(a.rng)
    n = 0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as fh:
        for cid, c in circuits:
            items = make_items(c, cid, set_name, rng, a.t1, a.t2, a.t3, a.t6, ann.get(cid))
            if manifest:
                from n2s.drawio import read_drawio
                base = Path(a.manifest).parent
                drawings = {e["condition"]: read_drawio((base / e["drawio"]).read_text(encoding="utf-8"))
                            for e in manifest.get("entries", []) if e["circuit"] == cid and e.get("drawio")}
                if drawings:
                    attach_conditions(items, c, drawings, a.posctl_min)
            for it in items:
                fh.write(json.dumps(it) + "\n")
                n += 1
    print(f"{n} items over {len(circuits)} circuits -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
