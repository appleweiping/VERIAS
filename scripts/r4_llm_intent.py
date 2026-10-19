"""Round 4 / E4: LLM-authored designer intent (n2s.intent schema) for the fixed ALIGN twelve.

The model sees the flattened netlist (device, kind, every pin net, model and size parameters), the deterministic
analysis it may correct (rails, I6 stages, recognized pairs) and, in the 'k' variants, the designer knowledge file
src/n2s/knowledge/analog_schematic_style.md. It returns one JSON intent; it never gives coordinates. Every response
is stored verbatim with usage and the validated intent (unknown names dropped, repairs logged).
Writes <out>/<cid>.json  {source, model, variant, prompt_sha256, response, usage, raw, intent, repairs}.

usage: python scripts/r4_llm_intent.py --out DIR [--variant k|nok] [--model claude-opus-5-5] [--ids ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"
KNOWLEDGE = ROOT / "src/n2s/knowledge/analog_schematic_style.md"

SYSTEM = ("You are a senior analog IC designer. You decide how a transistor-level schematic should be drawn so that "
          "an experienced designer would recognise the circuit at a glance. A constraint solver places and routes "
          "the drawing from your intent and an independent checker verifies every connection; you never give "
          "coordinates. Answer with one JSON object only.")

SCHEMA = """{
 "function": "one line: what the circuit is (topology name)",
 "rails": {"supply": ["net"], "ground": ["net"]},
 "port_roles": {"net": "signal_in|signal_out|bias|clock|supply|ground|other"},
 "groups": [{"id": "G1", "name": "short functional name", "devices": ["device", "..."]}],
 "pairs": [["deviceA", "deviceB"]],
 "axis_groups": [["G1", "G2"]],
 "relations": [["G2", "above", "G1"], ["G3", "left_of", "G1"]],
 "port_sides": {"net": "left|right|top|bottom"},
 "label_nets": ["net"]
}"""

INSTRUCTIONS = """Decide the drawing intent:
1. function: name the topology.
2. rails / port_roles: classify every port net; correct the computed rails if they are wrong (an output or a control
   input is never a supply).
3. groups: partition the devices into functional groups (every device in exactly one group). The engine cannot split
   a computed stage between groups, so prefer groups that are unions of the computed stages unless a stage clearly
   mixes two functions.
4. pairs: matched devices that must be drawn as mirror images of each other (same kind, symmetric connections).
5. axis_groups: groups that share ONE vertical symmetry axis.
6. relations: relative placement of groups: "above"/"below" for stages stacked on the same axis, "left_of"/"right_of"
   for stages in cascade or bias columns. Only relations you are confident a designer would draw.
7. port_sides: the side of the drawing where each signal input/output enters or leaves (bias and clock nets usually
   need no side).
8. label_nets: nets to draw as name labels instead of wires (clocks, far-reaching biases); never main signal nets.
Use the exact device and net names given. Output the JSON object only, following this schema:
"""


def device_lines(c) -> list:
    lines = []
    for d in c.devices:
        pins = " ".join(f"{r}={n}" for r, n in d.pins.items())
        params = " ".join(f"{k}={v}" for k, v in sorted((d.params or {}).items()) if k not in ("inst",))[:160]
        model = getattr(d, "model", None) or ""
        lines.append(f"{d.name} {d.kind} {pins} {model} {params}".rstrip())
    return lines


def signature(ctx) -> list:
    """Name-free topology features for experience retrieval."""
    c = ctx.c
    kinds = [d.kind for d in c.devices]
    clocks = sum(1 for p in getattr(c.interface, "ports", []) or [] if any(t in p.name.lower() for t in ("clk", "phi")))
    return [kinds.count("nmos"), kinds.count("pmos"), kinds.count("cap"), kinds.count("res"),
            len(ctx.h.stage_ids), len(ctx.pairs0.all_pairs()), clocks, sum("/" in d.name for d in c.devices)]


def experience_block(ctx, lib: dict, k: int) -> str:
    """Top-k library entries by cosine similarity of the topology signature (deterministic ties by id)."""
    import math
    s = signature(ctx)

    def cos(a, b):
        na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
        return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0
    ranked = sorted(lib.items(), key=lambda kv: (-cos(s, kv[1]["signature"]), kv[0]))[:k]
    parts = []
    for cid, e in ranked:
        parts.append(f"Previously drawn circuit ({e['function']}); outcome: {e['outcome']}\nDevices:\n"
                     + "\n".join(e["devices"]) + "\nIntent that was executed and verified:\n"
                     + json.dumps(e["intent"], ensure_ascii=False))
    return ("Experience from earlier drawings (different circuits; reuse the conventions, not the names):\n\n"
            + "\n\n".join(parts)) if parts else ""


def render(ctx, knowledge: bool, experience: str = "") -> list:
    c, h = ctx.c, ctx.h
    lines = device_lines(c)
    ports = [p.name for p in getattr(c.interface, "ports", []) or []]
    stages = [f"{s} ({h.units[s].role}): {' '.join(h.units[s].devices)}" for s in h.stage_ids]
    if h.relations:
        stages.append("loose (between stages): " + " ".join(h.relations))
    pairs = [f"{a}~{b}" for a, b in ctx.pairs0.all_pairs()]
    user = []
    if knowledge:
        user.append("Designer knowledge (conventions to follow):\n" + KNOWLEDGE.read_text(encoding="utf-8"))
    if experience:
        user.append(experience)
    user.append(f"Circuit with {len(c.devices)} devices. Ports: {' '.join(ports) or '(none declared)'}\n"
                "Devices (name kind pin=net ... model params):\n" + "\n".join(lines))
    user.append("Deterministic analysis (may be wrong; correct it where needed):\n"
                f"computed supply: {' '.join(sorted(ctx.rm.supply)) or '-'}; computed ground: "
                f"{' '.join(sorted(ctx.rm.ground)) or '-'}\ncomputed stages (atomic units of the engine):\n  "
                + "\n  ".join(stages) + f"\nrecognized pairs: {' '.join(pairs) or '-'}")
    user.append(INSTRUCTIONS + SCHEMA)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n\n".join(user)}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="k", choices=("k", "nok"))
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--ids", default="")
    ap.add_argument("--max_tokens", type=int, default=12000)
    ap.add_argument("--experience", default="", help="experience library JSON (scripts/r4_build_experience.py)")
    ap.add_argument("--exp_k", type=int, default=2)
    ap.add_argument("--inputs", default="", help="alternative input decks (e.g. anonymized copies)")
    ap.add_argument("--temperature", type=float, default=0.0, help="sampling temperature (frozen arms: 0)")
    ap.add_argument("--sample", type=int, default=0, help="sample index (part of the cache key; frozen arms: 0)")
    a = ap.parse_args()
    os.environ.setdefault("N2S_CACHE", str(ROOT / "results/round4_llm/cache"))
    os.environ.setdefault("N2S_LEDGER", str(ROOT / "results/round4_llm/llm_ledger.jsonl"))
    from n2s import llm
    from n2s.intent import validate
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in man["items"]]
    if a.ids:
        want = {"al_" + s.removeprefix("al_") for s in a.ids.split(",")}
        ids = [i for i in ids if i in want]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for cid in ids:
        item = load_item(Path(a.inputs or FV4 / "inputs") / (cid.removeprefix("al_") + ".sp"))
        ctx = arrangement_context(item, seed_block=0)
        exp, exp_ids = "", []
        if a.experience:
            lib = {k: v for k, v in json.loads(Path(a.experience).read_text(encoding="utf-8")).items() if k != cid}
            exp = experience_block(ctx, lib, a.exp_k)
            exp_ids = [k for k in lib if lib[k]["function"] and lib[k]["function"] in exp]
        msgs = render(ctx, a.variant == "k", exp)
        psha = hashlib.sha256(json.dumps(msgs, ensure_ascii=False).encode()).hexdigest()
        rec = {"source": f"llm_{a.variant}" + ("_exp" if exp else ""), "model": a.model, "variant": a.variant,
               "prompt_sha256": psha, "cid": cid, "experience_ids": exp_ids, "temperature": a.temperature,
               "sample": a.sample}
        try:
            r = llm.chat(a.model, msgs, temperature=a.temperature, max_tokens=a.max_tokens, sample_id=a.sample,
                         tag=f"r4_intent_{a.variant}:{cid}" + (f":s{a.sample}" if a.sample else ""))
            rec.update(response=r["text"], usage=r.get("usage"), response_model=r.get("response_model"),
                       finish_reason=(r.get("response_metadata") or {}).get("finish_reason"), cached=r.get("cached"))
            raw = llm.extract_json(r["text"])
            it = validate(raw, ctx.c, source=f"llm_{a.variant}")
            rec.update(raw=raw, intent=json.loads(it.to_json()), repairs=it.repairs, status="ok")
        except Exception as e:  # noqa: BLE001 - a failed call or parse is recorded and the arm falls back explicitly
            rec.update(status="failed", error=f"{type(e).__name__}: {e}")
        (out / f"{cid}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        print(cid, rec["status"], (rec.get("usage") or {}), len(rec.get("repairs") or []), "repairs",
              (rec.get("raw") or {}).get("function", "")[:80], flush=True)


if __name__ == "__main__":
    main()
