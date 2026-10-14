"""Stimuli for the VLM task battery (WP-L; I4 §4.4, METHOD_V3 §7 WP-L; ROUND3_DECISIONS U2: no human study).

Per circuit of a saved run, every condition gets one .drawio and one .png (all PNGs rendered once by n2s.render.to_png
at the same px per grid unit) and one manifest entry (I4 §4.2 stimulus manifest):
  <method>              any stored method artifact (artifacts/<cid>__<method>__<tag>.drawio), e.g. rules_bon (C2), elk
  agent_labels          C1: ANCHOR's selected candidate re-realized from the intent log with the published score; kept
                        only if metrics and draw.io text equal the stored artifact (log_match), else rejected
  agent_labels_wired    C1w: the same placement and seed with the LLM label nets wired (router-level toggle:
                        agent.realize_intent(wire_label_nets=True) when WP-J provides it, else the I4 prototype mirror
                        realize_variant below); named toggled nets keep a name tag
  posctl                positive control: posctl_easy = stored Rules-BoN drawing, posctl_hard = stored ELK drawing of the
                        same circuit (same symbol library, re-rendered by the same renderer)
  calibration           orthogonal 2x2 edit cells of one C1w drawing per toggled net N1 with >= 1 crossing:
                        WW = C1w, WB = bridge_crossings(C1w, N1), LW = label_net(C1w, N1, like=C1),
                        LB = label_net(WB, N1, like=C1); infeasible edits are rejected and counted
The script refuses to run outside the final runs' solver environment (N2S_CPSAT_WORKERS=2, N2S_CPSAT_DET=1,
PYTHONHASHSEED=0), because placements depend on the CP-SAT worker count. It never calls an LLM/VLM and writes only
under --out.

  N2S_CPSAT_WORKERS=2 N2S_CPSAT_DET=1 PYTHONHASHSEED=0 python scripts/make_stimuli.py --run runs/A3_test --set ag_test \
      --per-tier 30 --seed 1 --conditions agent_labels,agent_labels_wired,rules_bon,posctl,calibration --out stimuli/
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

PINNED = {"N2S_CPSAT_WORKERS": "2", "N2S_CPSAT_DET": "1", "PYTHONHASHSEED": "0"}
MODEL = "claude-sonnet-5"


def solver_env_diff() -> dict:
    out = {k: (os.environ.get(k), v) for k, v in PINNED.items() if os.environ.get(k) != v}
    if sys.flags.hash_randomization and "PYTHONHASHSEED" not in out:
        out["PYTHONHASHSEED"] = ("randomized (python -I/-E?)", "0")
    return out


def sha(data) -> str:
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def placement_hash(sch) -> str:
    pos = sorted((i.dev or "", i.x, i.y, i.flipH, i.flipV) for i in sch.insts.values() if i.role == "device")
    return hashlib.sha1(repr(pos).encode()).hexdigest()[:16]


def png_scale(c) -> float:
    return 1.5 if len(c.devices) <= 80 else 0.6


# ----------------------------------------------------------------------------------------------- realization
def realize_variant(c, st, label_nets, seed, wire_label_nets=False, time_limit=10.0):
    """Mirror of agent._realize_intent for an intent with only label_nets (I4 prototype r3/I4/I4_fin_regen.py) plus the
    router-level toggle: place() receives the full intent label set (same island cut, same placement); the realized
    label set is (intent | auto) - W; toggled named nets get a name tag (port terminal)."""
    from n2s.agent import PITCH_LADDER, intent_to_plan
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    from n2s.netlist import is_ground, is_supply
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import classify_port
    intent = {"label_nets": list(label_nets)} if label_nets else {}
    plan, st2, port_cls = intent_to_plan(intent, c, st) if intent else ({}, st, {})
    pl = place(c, st2, plan=plan or None, time_limit=time_limit, seed=seed)
    auto = set(getattr(pl, "auto_labels", set()))
    llm = set(plan.get("label_nets", []) if plan else [])
    W = llm if wire_label_nets is True else set(wire_label_nets or ())
    lnets = (llm | auto) - W
    port_nets = None
    if W:
        port_nets = {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")} | \
                    {n for n in W if classify_port(n) is not None and not (is_ground(n) or is_supply(n))}
    for k, pitch in enumerate(PITCH_LADDER):
        sch = realize(c, pl, st2, label_nets=lnets, port_nets=port_nets, port_classes=port_cls, pitch=pitch)
        if equivalent(c, extract(read_drawio(to_drawio(sch)))[0], "strict"):
            return sch, k
    return sch, None


def realize_toggle(c, st, intent, seed, wired):
    """C1 / C1w through agent.realize_intent when it supports wire_label_nets (WP-J), else realize_variant."""
    from n2s.agent import realize_intent
    if not wired:
        sch, ev = realize_intent(c, st, intent, seed=seed)
        return sch, ev.get("ladder"), "agent.realize_intent"
    if "wire_label_nets" in inspect.signature(realize_intent).parameters:
        sch, ev = realize_intent(c, st, intent, seed=seed, wire_label_nets=True)
        return sch, ev.get("ladder"), "agent.realize_intent(wire_label_nets=True)"
    sch, rung = realize_variant(c, st, (intent or {}).get("label_nets") or [], seed, wire_label_nets=bool(wired))
    return sch, rung, "make_stimuli.realize_variant"


def metrics_of(c, sch) -> dict:
    from n2s.metrics import readability
    from n2s.pipeline import evaluate
    from n2s.recognize import recognize
    try:
        ev = evaluate(c, sch, recognize(c))
        return {"X": ev["crossings"], "Lw": ev.get("label_wire_syms"), "bends": ev["bends"], "n_labels": ev["n_labels"],
                "exact_strict": ev["exact_strict"]}
    except Exception:  # noqa: BLE001 -- foreign drawings: readability only
        r = readability(sch)
        return {"X": r["crossings"], "bends": r["bends"], "n_labels": r["n_labels"]}


# ----------------------------------------------------------------------------------------------- per circuit
class Writer:
    def __init__(self, out: Path):
        self.out = out
        (out / "drawio").mkdir(parents=True, exist_ok=True)
        (out / "png").mkdir(parents=True, exist_ok=True)
        self.entries, self.rejected = [], []

    def add(self, cid, set_name, cond, c, sch, **meta):
        from n2s.drawio import to_drawio
        from n2s.render import to_png
        text = to_drawio(sch)
        png = to_png(sch, scale=png_scale(c))
        dp = Path("drawio") / f"{cid}__{cond}.drawio"
        pp = Path("png") / f"{cid}__{cond}.png"
        (self.out / dp).write_text(text, encoding="utf-8")
        (self.out / pp).write_bytes(png)
        e = {"circuit": cid, "set": set_name, "condition": cond, "drawio": str(dp).replace("\\", "/"),
             "png": str(pp).replace("\\", "/"), "drawio_sha256": sha(text), "png_sha256": sha(png),
             "png_scale": png_scale(c), "placement_hash": placement_hash(sch), "metrics": metrics_of(c, sch)}
        e.update(meta)
        self.entries.append(e)
        return e

    def reject(self, cid, cond, reason):
        self.rejected.append({"circuit": cid, "condition": cond, "reason": reason})


def stored(art: Path, cid: str, method: str, model: str):
    for tag in (method, model):
        p = art / f"{cid}__{method}__{tag}.drawio"
        if p.exists():
            return p
    return None


def selected_candidate(d: dict):
    cands = [x for x in d["log"]["cands"] if x.get("exact_strict")]
    return min(cands, key=lambda x: x["score"]) if cands else None


def build_circuit(w: Writer, run: Path, it: dict, set_name: str, conds: list, model: str):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.recognize import recognize
    from n2s.stimuli import StimulusError, bridge_crossings, edit_summary, label_net, net_crossings
    cid, c = it["id"], it["circuit"]
    art = run / "artifacts"
    st = recognize(c)
    c1 = c1w = None
    ip = art / f"{cid}__agent_labels__{model}.intent.json"
    d = json.loads(ip.read_text()) if ip.exists() else None
    best = selected_candidate(d) if d else None
    llm_nets = list((best or {}).get("intent", {}).get("label_nets") or [])
    if any(k in conds for k in ("agent_labels", "agent_labels_wired", "calibration")):
        if best is None:
            w.reject(cid, "agent_labels", "no intent log / no exact candidate")
        else:
            intent = best.get("intent") or {}
            c1, rung, how = realize_toggle(c, st, intent, best["seed"], wired=False)
            ref = stored(art, cid, "agent_labels", model)
            m = metrics_of(c, c1)
            logged = (best["crossings"], best["bends"], best["n_labels"], best.get("label_wire_syms"))
            match = (m["X"], m["bends"], m["n_labels"], m.get("Lw")) == logged
            same_file = ref is not None and sha(ref.read_text(encoding="utf-8")) == sha(to_drawio(c1))
            meta = {"source": f"intent log {best['src']}@{best['seed']} via {how}", "selected_llm_label_nets": llm_nets,
                    "rung": rung, "log_match": bool(match), "artifact_match": bool(same_file),
                    "intent_sha256": sha(ip.read_text())}
            if not match:
                w.reject(cid, "agent_labels", f"log mismatch: regenerated {m} vs logged {logged}")
                c1 = None
            elif "agent_labels" in conds:
                w.add(cid, set_name, "agent_labels", c, c1, **meta)
            if c1 is not None and llm_nets and any(k in conds for k in ("agent_labels_wired", "calibration")):
                c1w, rung_w, how = realize_toggle(c, st, intent, best["seed"], wired=True)
                if placement_hash(c1w) != placement_hash(c1):
                    w.reject(cid, "agent_labels_wired", "toggle changed the placement")
                    c1w = None
                elif rung_w != rung:
                    w.reject(cid, "agent_labels_wired", f"pitch rung differs ({rung} vs {rung_w})")
                    c1w = None
                elif "agent_labels_wired" in conds:
                    w.add(cid, set_name, "agent_labels_wired", c, c1w, source=f"toggle of agent_labels via {how}",
                          toggled_nets=llm_nets, selected_llm_label_nets=llm_nets, rung=rung_w)
    for cond in conds:
        if cond in ("agent_labels", "agent_labels_wired", "posctl", "calibration"):
            continue
        p = stored(art, cid, cond, model)
        if p is None:
            w.reject(cid, cond, "no stored artifact")
            continue
        w.add(cid, set_name, cond, c, read_drawio(p.read_text(encoding="utf-8")), source=f"stored {p.name}")
    if "posctl" in conds:
        pe, ph = stored(art, cid, "rules_bon", model), stored(art, cid, "elk", model)
        if pe is None or ph is None:
            w.reject(cid, "posctl", "stored Rules-BoN or ELK drawing missing")
        else:
            w.add(cid, set_name, "posctl_easy", c, read_drawio(pe.read_text(encoding="utf-8")), source=f"stored {pe.name}",
                  renderer="n2s.render.to_png")
            w.add(cid, set_name, "posctl_hard", c, read_drawio(ph.read_text(encoding="utf-8")), source=f"stored {ph.name}",
                  renderer="n2s.render.to_png")
    if "calibration" in conds and c1 is not None and c1w is not None:
        for n1 in llm_nets:
            if net_crossings(c1w, n1) < 1:
                w.reject(cid, f"cal:{n1}", "no crossing on N1 in C1w")
                continue
            try:
                wb = bridge_crossings(c1w, c, n1)
                lw = label_net(c1w, c, n1, like=c1)
                lb = label_net(wb, c, n1, like=c1)
            except StimulusError as e:
                w.reject(cid, f"cal:{n1}", f"edit infeasible: {e}")
                continue
            src = f"{cid}__agent_labels_wired"
            for cell, sch in (("WW", c1w), ("WB", wb), ("LW", lw), ("LB", lb)):
                w.add(cid, set_name, f"cal_{n1}_{cell}", c, sch, edited_from=src, n1=n1, cell=cell,
                      edit_ops=sch.meta.get("edits", []), **edit_summary(c1w, sch, n1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", default="ag_test")
    ap.add_argument("--per-tier", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ids", default="")
    ap.add_argument("--max-dev", type=int, default=0)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--conditions", default="agent_labels,agent_labels_wired,rules_bon,posctl")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    diff = solver_env_diff()
    if diff:
        msg = ", ".join(f"{k}={v[0]!r} (required {v[1]})" for k, v in sorted(diff.items()))
        print(f"refusing to generate stimuli: the solver environment differs from the final runs' ({msg})",
              file=sys.stderr)
        return 3
    import n2s.llm as LLM

    def _offline(*x, **k):
        raise RuntimeError("offline: make_stimuli never calls an LLM/VLM")
    LLM._call = _offline
    from run_bench import load_set
    items = load_set(a.set, a.per_tier, a.seed)
    if a.ids:
        keep = set(a.ids.split(","))
        items = [it for it in items if it["id"] in keep]
    if a.max_dev:
        items = [it for it in items if len(it["circuit"].devices) <= a.max_dev]
    out = Path(a.out)
    w = Writer(out)
    conds = [x for x in a.conditions.split(",") if x]
    t0 = time.time()
    for it in items:
        try:
            build_circuit(w, Path(a.run), it, a.set, conds, a.model)
        except Exception as e:  # noqa: BLE001 -- every failure is recorded, never silent
            w.reject(it["id"], "*", f"error: {e!r}"[:300])
    import ortools
    meta = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "run": str(a.run), "set": a.set, "conditions": conds,
            "solver_env": {**{k: os.environ.get(k) for k in PINNED}, "ortools": ortools.__version__},
            "renderer": {"function": "n2s.render.to_png", "scale": "1.5 (<= 80 devices) else 0.6"},
            "python": platform.python_version(), "wall_s": round(time.time() - t0, 1)}
    (out / "manifest.json").write_text(json.dumps({"meta": meta, "entries": w.entries, "rejected": w.rejected},
                                                  indent=1), encoding="utf-8")
    print(f"{len(w.entries)} stimuli, {len(w.rejected)} rejected -> {out / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
