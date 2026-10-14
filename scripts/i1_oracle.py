"""Front-end sensitivity on raw input text, judged by ngspice (WP-V; I1 §7 X2; operators X2-* of
refine-logs/round3/I5_E3_operators.md §8).

Raw-token mutants are applied to the deck TEXT (never through our IR). For each mutant the oracle verdict is
ngspice-41's (scripts/oracles/ngspice_dump.py: `listing e` + `show all`; 'same' / 'changed') and our verdict is whether
our parser's IR changed (name-anchored device comparison: kind, node incidence with MOS d/s and R/C/L ends
orientation-free unless pin-attached areas differ, normalized parameter values). Reported as PARSER SENSITIVITY (does
a semantic change reach the IR?), never as verifier soundness; every disagreement is listed for root-causing.

  python scripts/i1_oracle.py deck1.sp [deck2.sp ...] --out x2.jsonl [--behavior hsa] [--ops X2-1,X2-B1,...]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from oracles.ngspice_dump import compare, dump, spice_number  # noqa: E402

SEMANTIC = ("X2-1", "X2-2", "X2-3", "X2-4", "X2-6", "X2-7", "X2-8", "X2-10", "X2-13", "X2-14", "X2-15")
COMPLETE = ("X2-B1", "X2-B2", "X2-B3", "X2-B5", "X2-B6", "X2-B7")
NUM = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?"


def _lines(text):
    return text.splitlines()


def _elem(lines, letters):
    return [i for i, ln in enumerate(lines) if ln.strip() and ln.strip()[0].lower() in letters
            and not ln.strip().startswith(("*", "."))]


def _scale_token(tok: str, f: float):
    m = re.fullmatch(rf"({NUM})([a-z]*)", tok, re.I)
    if not m:
        return None
    return f"{float(m.group(1)) * f:g}{m.group(2)}"


def mutate(text: str, op: str, rng: random.Random):
    """(mutant text | None, note)."""
    L = _lines(text)
    if op in ("X2-1", "X2-2", "X2-3"):
        f = {"X2-1": 2, "X2-2": 10, "X2-3": 0.1}[op]
        for i in rng.sample(_elem(L, "rclm"), len(_elem(L, "rclm"))):
            t = L[i].split()
            for j in range(3 if t[0][0].lower() in "rcl" else 5, len(t)):
                tok = t[j].split("=", 1)
                new = _scale_token(tok[-1], f)
                if new:
                    t[j] = (tok[0] + "=" + new) if len(tok) == 2 else new
                    L[i] = " ".join(t)
                    return "\n".join(L), f"{t[0]} x{f}"
        return None, "no numeric value"
    if op == "X2-4":
        for i in _elem(L, "rclvim"):
            if re.search(rf"\b{NUM}meg\b", L[i], re.I):
                L[i] = re.sub(rf"\b({NUM})meg\b", r"\1M", L[i], count=1, flags=re.I)
                return "\n".join(L), "Meg -> M"
        return None, "no Meg"
    if op == "X2-6":
        models = sorted({ln.split()[1] for ln in L if ln.lower().startswith(".model") and len(ln.split()) > 2})
        ms = _elem(L, "m")
        if len(models) >= 2 and ms:
            i = rng.choice(ms)
            t = L[i].split()
            others = [m for m in models if len(t) > 5 and m.lower() != t[5].lower()]
            if others:
                cur, t[5] = t[5], others[0]
                L[i] = " ".join(t)
                return "\n".join(L), f"model {cur} -> {t[5]}"
        return None, "fewer than two models"
    if op == "X2-7":
        for i in rng.sample(_elem(L, "mq"), len(_elem(L, "mq"))):
            t = L[i].split()
            kv = [j for j, x in enumerate(t) if "=" in x]
            if kv:
                j = rng.choice(kv)
                del t[j]
                L[i] = " ".join(t)
                return "\n".join(L), "k=v deleted"
        return None, "no k=v"
    if op == "X2-8":
        ms = [i for i in _elem(L, "m") if not re.search(r"\bm=", L[i], re.I)]
        if ms:
            i = rng.choice(ms)
            L[i] += " m=2"
            return "\n".join(L), "m=2 added"
        return None, "no MOS"
    if op == "X2-10":
        for i, ln in enumerate(L):
            if ln.lower().startswith(".model") and "=" in ln:
                L[i] = re.sub(rf"=\s*({NUM})", lambda m: f"={float(m.group(1)) * 2:g}", ln, count=1, flags=re.I)
                if L[i] != ln:
                    return "\n".join(L), ".model parameter x2"
        return None, "no .model parameter"
    if op == "X2-13":
        for i in _elem(L, "vi"):
            t = L[i].split()
            for j in range(3, len(t)):
                new = _scale_token(t[j], 2)
                if new:
                    t[j] = new
                    L[i] = " ".join(t)
                    return "\n".join(L), "source value x2"
        return None, "no source value"
    if op in ("X2-14", "X2-B6"):
        for i in _elem(L, "m"):
            t = L[i].split()
            if len(t) >= 5 and t[1] != t[3]:
                t[1], t[3] = t[3], t[1]
                if op == "X2-B6":
                    sw = {"ad": "as", "as": "ad", "pd": "ps", "ps": "pd", "nrd": "nrs", "nrs": "nrd"}
                    t = [(sw[x.split("=")[0].lower()] + "=" + x.split("=", 1)[1]) if "=" in x and x.split("=")[0].lower()
                         in sw else x for x in t]
                L[i] = " ".join(t)
                return "\n".join(L), "D/S swapped" + (" with areas" if op == "X2-B6" else "")
        return None, "no MOS"
    if op == "X2-15":
        for i in _elem(L, "eg"):
            t = L[i].split()
            if len(t) >= 5 and t[3] != t[4]:
                t[3], t[4] = t[4], t[3]
                L[i] = " ".join(t)
                return "\n".join(L), "control pins swapped"
        return None, "no E/G"
    if op == "X2-B1":
        for i in _elem(L, "rcl"):
            t = L[i].split()
            if len(t) > 3:
                v = spice_number(t[3])
                if v is not None and not re.fullmatch(NUM, t[3], re.I):
                    t[3] = f"{v:.12g}"
                    L[i] = " ".join(t)
                    return "\n".join(L), "suffix spelled out"
        return None, "no suffixed value"
    if op == "X2-B2":
        idx = _elem(L, "rclmqdvi")
        if idx:
            i = rng.choice(idx)
            L[i] = L[i].upper()
            return "\n".join(L), "statement upper-cased"
        return None, "no element"
    if op == "X2-B3":
        for i in _elem(L, "mq"):
            t = L[i].split()
            kv = [x for x in t if "=" in x]
            if len(kv) >= 2:
                head = [x for x in t if "=" not in x]
                L[i] = " ".join(head + kv[::-1])
                return "\n".join(L), "k=v order reversed"
        return None, "fewer than two k=v"
    if op == "X2-B5":
        for i in _elem(L, "rcl"):
            t = L[i].split()
            if len(t) > 3 and spice_number(t[3]) is not None:
                L.insert(1, f".param n2sp_{i}={t[3]}")
                t[3] = f"{{n2sp_{i}}}"
                L[i + 1] = " ".join(t)
                return "\n".join(L), ".param indirection"
        return None, "no value"
    if op == "X2-B7":
        for i in _elem(L, "rcl"):
            t = L[i].split()
            if len(t) > 3:
                t[1], t[2] = t[2], t[1]
                L[i] = " ".join(t)
                return "\n".join(L), "R/C/L ends swapped"
        return None, "no R/C/L"
    raise ValueError(op)


def ir_signature(text: str, name: str = "x"):
    """Name-anchored IR summary from OUR parser (top cell flattened by datasets.load_spice_top, the oracle's
    top-cell rule): {name: (kind, model, nodes, params)}."""
    from n2s.datasets import load_spice_top
    c = load_spice_top(text, name)
    sig = {}
    for d in c.devices:
        nodes = [n.lower() for n in d.pins.values()]
        if d.kind in ("res", "cap", "ind"):
            nodes = sorted(nodes)
        elif d.kind in ("nmos", "pmos"):
            p = {k.lower(): v for k, v in d.params.items()}
            if all(str(p.get(a, "0")) == str(p.get(b, "0")) for a, b in (("ad", "as"), ("pd", "ps"), ("nrd", "nrs"))):
                nodes = sorted([nodes[0], nodes[2]]) + [nodes[1]] + nodes[3:]
        params = {}
        for k, v in d.params.items():
            num = spice_number(str(v))
            params[k.lower()] = round(num, 15) if num is not None else str(v).lower()
        sig[d.name.lower()] = (d.kind, d.model.lower(), tuple(nodes), tuple(sorted(params.items())))
    return sig


def judge(text: str, mutant: str, behavior=None, name: str = "x", drop_params=("nfin",)):
    """(oracle comparison, our verdict). nfin is dropped from the oracle decks (BSIM surrogates reject it; nfin
    mutants are reported separately, I1 decision 11)."""
    d0 = dump(text, behavior, name_hint=name, drop_params=drop_params)
    d1 = dump(mutant, behavior, name_hint=name, drop_params=drop_params)
    oracle = compare(d0, d1)
    try:
        ours = "same" if ir_signature(text, name) == ir_signature(mutant, name) else "changed"
    except Exception as e:  # noqa: BLE001
        ours = f"error: {e!r}"[:100]
    return oracle, ours


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("decks", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--behavior", default=None)
    ap.add_argument("--ops", default=",".join(SEMANTIC + COMPLETE))
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    tab = Counter()
    with open(a.out, "w") as fh:
        for f in a.decks:
            text = Path(f).read_text()
            for op in a.ops.split(","):
                mut, note = mutate(text, op, rng)
                rec = {"deck": f, "op": op, "expected": "changed" if op in SEMANTIC else "same", "note": note,
                       "applicable": mut is not None}
                if mut is not None:
                    oracle, ours = judge(text, mut, a.behavior, Path(f).stem)
                    rec.update(oracle=oracle["verdict"], oracle_diffs=oracle["diffs"][:5], ours=ours)
                    tab[(op, oracle["verdict"], ours)] += 1
                fh.write(json.dumps(rec) + "\n")
    print("op        oracle   ours     n")
    for (op, o, u), n in sorted(tab.items()):
        flag = "" if o == u else "   <- disagreement (root-cause)"
        print(f"{op:9s} {o:8s} {u:8s} {n}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
