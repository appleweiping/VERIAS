"""E3 / V3 certificate-validity harness (WP-V; I5 §8.4, I1 X1, I2 E1/E5; operators frozen in
refine-logs/round3/I5_E3_operators.md).

For every artifact (a draw.io drawing + its reference netlist) and every operator, the mutant is judged by each
verifier and by the netgen oracle:
  r3       binding.verify_file(ref, text) -> Verdict.verified   (WP-C; 'not_implemented' until it lands)
  r2       round-2 contract: graph.equivalent(ref, extract(read_drawio(text)), 'topo')
  iso      unlabeled isomorphism, bulk-free (the round-2 read-back criterion)
  netgen   netgen on write_lvs_spice(ref) vs write_lvs_spice(extract(mutant)) at level 'bound' (properties and pins)
           and 'electrical' (parallel merging), scripts/oracles/netgen_lvs.py
Netlist-level operators (LVS classes L1-L8, hard cases H1-H5) are applied to the reference netlist and judged by netgen
and the anonymous checks only (they have no drawing). Output: one JSON line per (artifact, operator) with every
verdict; the summary prints per operator x verifier the false accepts (S passed, with the Clopper-Pearson 95% upper
bound) and false alarms (B rejected), and Cohen's kappa of each verifier against netgen. No expected rates.

  python scripts/mutation_verify.py --pairs pairs.jsonl --out e3.jsonl [--ops M1,M6,B2,...] [--netlist-ops]
  pairs.jsonl: {"artifact": "x.drawio", "netlist": "x.sp" | "netlist_text": "...", "id": "..."}
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

NETLIST_OPS = {"L1": "S", "L2": "S", "L3": "S", "L4": "S", "L5": "S", "L6": "S", "L7": "S", "L8": "S",
               "H1": "B", "H2": "bound:S/electrical:B", "H3": "B", "H4": "B", "H5": "B"}


# ----------------------------------------------------------------------------------------------- verifiers
def v_r3(ref, text):
    try:
        from n2s import binding
        return bool(binding.verify_file(ref, text).verified)
    except NotImplementedError:
        return "not_implemented"
    except Exception as e:  # noqa: BLE001 -- a crash is a reject, recorded
        return f"error: {e!r}"[:120]


def _extracted(text):
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    return extract(read_drawio(text))[0]


def v_r2(ref, text=None, circuit=None):
    from n2s.graph import equivalent
    try:
        # 'strict' now selects R3 attributes when both inputs carry them. This
        # historical oracle explicitly measures the unchanged anonymous graph.
        return bool(equivalent(ref, circuit if circuit is not None else _extracted(text), "topo"))
    except Exception as e:  # noqa: BLE001
        return f"error: {e!r}"[:120]


def v_iso(ref, text=None, circuit=None):
    from n2s.evals import topo_mode
    from n2s.graph import equivalent
    try:
        return bool(equivalent(ref, circuit if circuit is not None else _extracted(text), topo_mode()))
    except Exception as e:  # noqa: BLE001
        return f"error: {e!r}"[:120]


def v_netgen(ref, text=None, circuit=None, level="bound"):
    from oracles import netgen_lvs as NL
    try:
        drawn = circuit if circuit is not None else _extracted(text)
    except Exception as e:  # noqa: BLE001
        return f"error: {e!r}"[:120]
    r = NL.lvs_circuits(ref, drawn, "top", level=level)
    if r["verdict"] == "UNAVAILABLE":
        return "unavailable"
    return r["verdict"] == "MATCH"


# ----------------------------------------------------------------------------------------------- netlist operators
def _set_param_literal(device, key, text):
    """Make a fixture edit authoritative for both raw and typed export paths."""
    from decimal import Decimal
    from n2s.semantics import Canon, canon_value

    old = device.params[key]
    device.params[key] = (canon_value(text, old.dialect, strict=False)
                          if isinstance(old, Canon) else text)
    raw = device.params_raw
    matching = [k for k in raw if str(k).lower() == key.lower()]
    for raw_key in matching or [key]:
        raw[raw_key] = text
    # A literal mutation replaces the old expression binding, not just its
    # display text. Otherwise flattening's cached value can undo the edit.
    device.__dict__.get("_pvalues", {}).pop(key, None)
    device.param_scope.pop(key, None)
    device.specialized_params.discard(key)
    if key == "m":
        device.mult = Decimal(text)


def netlist_mutant(c, op: str, rng: random.Random):
    """(mutant Circuit | None, note) for the LVS classes and hard cases of the operator list."""
    from n2s.netlist import is_ground, is_supply
    m = copy.deepcopy(c)
    sig = [n for n in m.nets() if not (is_ground(n) or is_supply(n))]
    devs = list(m.devices)
    if op == "L1" and len(sig) >= 2:
        a, b = rng.sample(sig, 2)
        for d in m.devices:
            d.pins = {r: (a if n == b else n) for r, n in d.pins.items()}
        return m, f"short {a}+{b}"
    if op == "L2":
        cands = [(d, r) for d in devs for r, n in d.pins.items() if n in sig]
        if cands:
            d, r = rng.choice(cands)
            d.pins[r] = "__open__"
            return m, f"open {d.name}.{r}"
    if op == "L3" and devs:
        d = rng.choice(devs)
        m.devices.remove(d)
        return m, f"missing {d.name}"
    if op == "L4" and devs:
        d = copy.deepcopy(rng.choice(devs))
        d.name = d.name + "_extra"
        m.devices.append(d)
        return m, f"extra {d.name}"
    if op == "L5":
        sw = {"nmos": "pmos", "pmos": "nmos", "npn": "pnp", "pnp": "npn", "res": "cap", "cap": "res"}
        cands = [d for d in devs if d.kind in sw]
        if cands:
            d = rng.choice(cands)
            d.kind = sw[d.kind]
            if d.model.lower() in ("nmos", "pmos", "npn", "pnp"):
                d.model = d.kind
            return m, f"type {d.name}"
    if op == "L6":
        cands = [(d, k) for d in devs for k in ("w", "l", "m", "value") if k in d.params]
        if cands:
            from oracles.ngspice_dump import spice_number
            d, k = rng.choice(cands)
            v = getattr(d.params[k], "value", None)
            if v is None:
                v = spice_number(str(d.params[k]))
            if v is not None:
                _set_param_literal(d, k, f"{2 * v:g}")
                return m, f"property {d.name}.{k}"
    if op in ("L7", "L8"):
        ports = [p for p in (m.ports or []) if p in sig]
        if op == "L7" and len(ports) >= 2:
            a, b = rng.sample(ports, 2)
            for d in m.devices:
                d.pins = {r: (b if n == a else a if n == b else n) for r, n in d.pins.items()}
            return m, f"port swap {a}/{b}"
        if op == "L8" and ports:
            a = rng.choice(ports)
            for d in m.devices:
                d.pins = {r: ("zz_" + a if n == a else n) for r, n in d.pins.items()}
            return m, f"port rename {a}"
    if op == "H1":
        cands = [d for d in devs if d.kind in ("nmos", "pmos")]
        if cands:
            d = rng.choice(cands)
            d.pins["d"], d.pins["s"] = d.pins["s"], d.pins["d"]
            return m, f"d/s {d.name}"
    if op == "H2":
        cands = [d for d in devs if d.kind in ("nmos", "pmos") and str(d.params.get("m", "1")) in ("2", "2.0")]
        if cands:
            d = rng.choice(cands)
            _set_param_literal(d, "m", "1")
            e = copy.deepcopy(d)
            e.name = d.name + "_par"
            m.devices.append(e)
            return m, f"m=2 -> two devices {d.name}"
    if op == "H3":
        cands = [d for d in devs if d.kind in ("res", "cap", "ind")]
        if cands:
            d = rng.choice(cands)
            d.pins = dict(zip(d.pins, list(d.pins.values())[::-1]))
            return m, f"terminal swap {d.name}"
    if op == "H4":
        anon = [n for n in sig if n not in (m.ports or [])]
        ren = {n: f"anon_{k}" for k, n in enumerate(anon)}
        for d in m.devices:
            d.pins = {r: ren.get(n, n) for r, n in d.pins.items()}
        return m, f"{len(ren)} anonymous nets renamed"
    if op == "H5":
        from oracles.ngspice_dump import spice_number
        cands = [d for d in devs if "value" in d.params and spice_number(str(d.params["value"])) is not None]
        if cands:
            d = rng.choice(cands)
            _set_param_literal(d, "value", f"{spice_number(str(d.params['value'])):.6e}")
            return m, f"unit spelling {d.name}"
    return None, "not applicable"


# ----------------------------------------------------------------------------------------------- statistics
def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided Clopper-Pearson upper bound of a proportion k/n (bisection on the binomial CDF)."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0

    def cdf(p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def kappa(a: list, b: list) -> float:
    n = len(a)
    if not n:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def summarize(rows, out=print):
    verifiers = ("r3", "r2", "iso", "netgen", "netgen_el")
    agg = defaultdict(lambda: Counter())
    for r in rows:
        if not r.get("applicable"):
            continue
        cls = r["class"]
        for v in verifiers:
            x = r.get(v)
            if not isinstance(x, bool):
                agg[(r["op"], v)]["n/a"] += 1
                continue
            agg[(r["op"], v)]["n"] += 1
            if cls.startswith("S") or (cls.startswith("bound:S") and v != "netgen_el"):
                agg[(r["op"], v)]["false_accept"] += x
            elif cls == "B" or (cls.startswith("bound:S") and v == "netgen_el"):
                agg[(r["op"], v)]["false_alarm"] += (not x)
    out("operator  verifier   n  false_accepts (CP95 upper)  false_alarms  n/a")
    for (op, v), c in sorted(agg.items()):
        n = c["n"]
        out(f"{op:8s}  {v:9s} {n:3d}  {c['false_accept']:3d} ({cp_upper(c['false_accept'], n):.3f})"
            f"                  {c['false_alarm']:3d}         {c['n/a']}")
    for v in ("r3", "r2", "iso"):
        pairs = [(r[v], r["netgen"]) for r in rows if isinstance(r.get(v), bool) and isinstance(r.get("netgen"), bool)]
        if pairs:
            out(f"kappa({v}, netgen) = {kappa([a for a, _ in pairs], [b for _, b in pairs]):.3f} on {len(pairs)} mutants")


# ----------------------------------------------------------------------------------------------- driver
def run_pair(rec, ops, netlist_ops, seed, do_netgen=True):
    from n2s.netlist import parse_netlist
    import i1_mutate as MU
    text_ref = rec.get("netlist_text") or Path(rec["netlist"]).read_text()
    ref = parse_netlist(text_ref, name=rec.get("id", "ref"))
    if rec.get("ports"):
        ref.ports = list(rec["ports"])
    out = []
    art = Path(rec["artifact"]).read_text(encoding="utf-8") if rec.get("artifact") else None
    for op in ops if art else ():
        new, note = MU.mutate(art, op, seed)
        row = {"id": rec.get("id"), "artifact": rec.get("artifact"), "op": op, "class": MU.CLASS.get(op, "B"),
               "applicable": new is not None, "note": note}
        if new is not None:
            row.update(r3=v_r3(ref, new), r2=v_r2(ref, new), iso=v_iso(ref, new))
            if do_netgen:
                row.update(netgen=v_netgen(ref, new), netgen_el=v_netgen(ref, new, level="electrical"))
        out.append(row)
    rng = random.Random(seed)
    for op in (NETLIST_OPS if netlist_ops else ()):
        m, note = netlist_mutant(ref, op, rng)
        row = {"id": rec.get("id"), "artifact": None, "op": op, "class": NETLIST_OPS[op], "applicable": m is not None,
               "note": note}
        if m is not None:
            row.update(r2=v_r2(ref, circuit=m), iso=v_iso(ref, circuit=m))
            if do_netgen:
                row.update(netgen=v_netgen(ref, circuit=m), netgen_el=v_netgen(ref, circuit=m, level="electrical"))
        out.append(row)
    return out


def main(argv=None):
    import i1_mutate as MU
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ops", default=",".join(list(MU.OPS) + ["B8"]))
    ap.add_argument("--netlist-ops", action="store_true")
    ap.add_argument("--no-netgen", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    ops = [x for x in a.ops.split(",") if x]
    rows = []
    with open(a.out, "w") as fh:
        for line in Path(a.pairs).read_text().splitlines():
            if not line.strip():
                continue
            for row in run_pair(json.loads(line), ops, a.netlist_ops, a.seed, not a.no_netgen):
                rows.append(row)
                fh.write(json.dumps(row) + "\n")
    summarize(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
