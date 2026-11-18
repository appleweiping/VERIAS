"""The analysis brief, version 2 (LLM_SPEC R5; the default brief since R5).

Why a second version (refine-logs/round7/LLM_DESIGN.md R5, "Why the brief hurt"; DEV_LOG R5): on the 30-pair dev
probe the draft without the brief beat the draft with it (+0.034 DF-X, 19 wins / 6 losses), and the statements the
version-1 brief makes about the drawing were measured against the dev official drawings (n2s.studio.briefclaims,
rates brief_* in learned_conventions.json, hold-out families excluded):

  - its stack-level line ("L0: ... | L1: ...") reads as rows; designers put two devices of one level in one row in
    only 36% of 48,105 dev cases, and drafts with the brief did so in 63-70% against 56% without it (official 41%
    on the probe) - the measured cause of the row and pair losses;
  - "draw it like a rail" for a rail-like net: drawn in pieces like a rail in 25% of dev cases;
  - branch lines (a supply-to-ground chain, read as a column: 54% of steps), port-direction hypotheses (the
    implied side holds in 41-45%), function hypotheses of low precision (RF / LC 50%, mirror / bias network 43%,
    logic 30% against the benchmark's type), "net X is a bias line" for auto-named nets (labelled 0%), high
    fan-out nets (labelled 24%), and the device list the netlist already gives.

Version 2 keeps what is exact or precise: the ports with their name class and topology, rails, name pairs, cells
and parameters, every recognised structure with its roles, evidence and confidence, the input / output nets, the
main signal paths, feedback elements and the function hypotheses whose dev precision is at least
FUNCTION_MIN_PRECISION. It states what a statement implies about the drawing only as a measured rate, keyed to
learned_conventions.json (brief_<kind>_<test>@<qualifier>, the same {{pct:...}} mechanism as the house rules), per
structure instance at its own confidence (cascodes by their node: series / shared, LLM_SPEC R5 (c); mirrors by
their number of outputs). It drops the stack levels, branch lines, port-direction and bias-line hypotheses, the
low-precision function hypotheses, the high fan-out list and the device list, and says "rail-like" as a fact with
its rate.

Public API
  brief(session, conv=None) -> str     prompt text (version 2); session as n2s.studio.brief.brief
  STATEMENTS                           the rate key and wording of each structure / path statement
The version-1 text stays n2s.studio.brief.brief (knob -briefv1 of the draft arms; Workbench.brief_version 1).
"""
from __future__ import annotations

from collections import defaultdict

from . import brief as B

BRIEF_VERSION = 2
FUNCTION_MIN_PRECISION = 0.70        # function hypotheses below this dev precision are left out
MIN_N = 20                           # a qualified rate needs this many dev cases, else the pooled rate is quoted
MAX_SIGNAL = 4                       # signal paths shown
MAX_FEEDBACK = 4

# structure type -> [(rate key without the qualifier, how the qualifier is formed, wording)]
#   qualifier: "conf" the brief's confidence, "node" series / shared, "conf|outs" confidence and one / several outputs
STATEMENTS = {
    "diff_pair": [("brief_diff_pair_level_mirrored", "conf", "halves level and mirrored")],
    "cross_coupled": [("brief_cross_coupled_level_mirrored", "conf", "level and mirrored")],
    "tail": [("brief_tail_rail_side", "conf", "on the rail side of its pair"),
             ("brief_tail_centred_centred", "conf", "centred on the pair's axis")],
    "mirror": [("brief_mirror_one_row", "conf|outs", "in one row"),
               ("brief_mirror_ref_end_ref_at_end", "conf|outs", "reference at an end of the row")],
    "mirror_load": [("brief_mirror_load_one_row", "conf", "in one row")],
    "load": [("brief_load_one_row", "conf", "level")],
    "cascode": [("brief_cascode_same_col", "node", "in the column of the device it cascodes")],
    "stack": [("brief_stack_same_col", "conf", "in one column")],
    "inverter": [("brief_inverter_stacked", "conf", "PMOS directly above the NMOS")],
    "bias_branch": [("brief_bias_branch_outside", "conf", "the diode device outside the devices it biases")],
    "cm_sense": [("brief_cm_sense_one_row", "conf", "level")],
}
SIGNAL_KEY = "brief_signal_path_ltr_step"
FEEDBACK_KEY = "brief_feedback_outside"
RAIL_LIKE_KEY = "brief_rail_like_labelled"
FUNCTION_KEY = "brief_function_type_ok"


def _rate(conv: dict, key: str, qual: str | None = None):
    """(rate, n) of rates[key@qual] when it has MIN_N dev cases, else of rates[key]; None when neither exists."""
    rates = conv.get("rates") or {}
    for k in ([f"{key}@{qual}"] if qual else []) + [key]:
        r = rates.get(k)
        if isinstance(r, dict) and r.get("rate") is not None and int(r.get("n") or 0) >= (MIN_N if k != key else 1):
            return float(r["rate"]), int(r["n"])
    return None


def _pct(conv: dict, key: str, qual: str | None = None) -> str | None:
    r = _rate(conv, key, qual)
    return B._fmt("pct", r[0]) if r else None


def _pin_count(c) -> dict:
    k: dict = defaultdict(int)
    for d in c.devices:
        for n in d.pins.values():
            if n:
                k[n] += 1
    return k


def _qual(s: dict, how: str, pins: dict) -> str | None:
    conf = s["confidence"]
    if how == "conf":
        return conf
    if how == "node":
        node = (s.get("nets") or {}).get("node")
        return ("series" if pins.get(node, 0) <= 2 else "shared") if node else None
    if how == "conf|outs":
        outs = (s.get("roles") or {}).get("outputs") or []
        return f"{conf}|{'one' if len(outs) == 1 else 'several'}"
    return None


def _head(s: dict) -> str:
    roles = s["roles"]
    t = s["type"]
    if t in ("mirror", "mirror_load"):
        return f"ref {roles['reference']} -> out {', '.join(roles['outputs'])}"
    if t == "tail":
        return f"{roles['tail']} (tail of {roles['pair']})"
    if t == "cascode":
        return f"{roles['upper']} over {roles['lower']}"
    if t in ("clocked_switches", "source_coupled_group"):
        return (f"{roles['clock']}: " if "clock" in roles else "") + B._compress_names(s["devices"], 8)
    if t == "transformer" and "windings" in roles:
        return ",".join(roles["windings"])
    return ",".join(s["devices"][:8])


QUAL_WORDS = {"series": "series node", "shared": "shared node", "one": "one output", "several": "several outputs"}


def _qual_words(q: str | None) -> str:
    """'medium|several' -> 'medium, several outputs'."""
    return ", ".join(QUAL_WORDS.get(x, x) for x in str(q or "").split("|") if x)


def drawn_legend(structs: list, conv: dict, pins: dict) -> list[str]:
    """One line per structure type present: what the house rules imply about its drawing and how often the dev
    official drawings do it, at each qualifier present in this circuit (the rate of the qualifier when it has
    MIN_N dev cases, else the pooled rate)."""
    out = []
    for t in dict.fromkeys(s["type"] for s in structs):
        parts = []
        for key, how, words in STATEMENTS.get(t, []):
            seen: dict = {}
            for s in structs:
                if s["type"] != t:
                    continue
                q = _qual(s, how, pins)
                if t == "mirror" and key.endswith("ref_at_end") and q and q.endswith("|one"):
                    continue            # one output: the reference is at an end by construction
                r = _rate(conv, key, q)
                if r:
                    qq = q if (conv.get("rates") or {}).get(f"{key}@{q}", {}).get("n", 0) >= MIN_N else None
                    seen.setdefault(qq, B._fmt("pct", r[0]))
            if not seen:
                continue
            if list(seen) == [None]:
                parts.append(f"{words} {seen[None]}")
            else:
                parts.append(f"{words} " + ", ".join(f"{v} ({_qual_words(q)})" if q else v
                                                     for q, v in seen.items()))
        if parts:
            out.append(f"- {t}: " + "; ".join(parts))
    return out


def brief(session, conv: dict | None = None, max_structures: int = 40) -> str:
    """Prompt-ready brief, version 2 (module docstring)."""
    conv = B.conventions() if conv is None else conv
    D = B.brief_data(session)
    c = B._circuit(session)
    pins = _pin_count(c)
    f = D["facts"]
    L = [f"# Circuit brief: {D['cell']} ({f['n_devices']} devices, {f['n_nets']} nets: "
         + ", ".join(f"{k} {v}" for k, v in f["kinds"].items()) + ")",
         "Facts are exact. Structures are recognised from the netlist and may be wrong; confidence: "
         + D["confidence_rule"] + ". A percentage is how often designers drew such a thing that way in the official "
         "dev drawings of other circuits: a statistic of drawings, not a fact of this circuit. Devices and pins: see "
         "the netlist.", "", "## Facts"]
    if len(f["ports"]) <= 24:
        L.append("ports: " + (" ".join(f"{p['net']}[{p['class']}; {p['topology']}]" for p in f["ports"])
                              or "none declared"))
    else:
        groups = defaultdict(list)
        for p in f["ports"]:
            groups[(p["class"], p["topology"])].append(p["net"])
        L.append(f"ports ({len(f['ports'])}, by class): " + "; ".join(
            f"{k[0]} [{k[1]}] x{len(v)}: {B._compress_names(v, 8)}" for k, v in groups.items()))
    L.append(f"rails: supply {', '.join(f['rails']['supply']) or '-'}; ground {', '.join(f['rails']['ground']) or '-'}")
    for n in f["rail_like"]:
        k = sum(1 for d in c.devices if d.kind in B.TRANS and B._src(d) == n)
        p = _pct(conv, RAIL_LIKE_KEY)
        L.append(f"rail-like by topology (not by name): {n} (source of {k} transistors, no drain on it)"
                 + (f"; such nets are drawn in pieces joined by name like a rail in {p} of dev cases, otherwise "
                    "as a wire" if p else ""))
    if f["name_pairs"]:
        L.append("name pairs: " + ", ".join(f"{a}/{b}" for a, b in f["name_pairs"][:10])
                 + (f" ... ({len(f['name_pairs'])} pairs)" if len(f["name_pairs"]) > 10 else ""))
    for h in f["hierarchy"]:
        L.append(f"cell {h['cell']}({', '.join(h['ports'])}): {h['n_devices']} devices "
                 f"{h['kinds']}; instances: {', '.join(h['instances']) or 'none'}")
        if h.get("windings"):                       # coupled windings of a cell (K cards), when the brief has them
            L.append(f"coupled windings in cell {h['cell']}: " + "; ".join(h["windings"]))
    if f["black_boxes"]:
        L.append("black-box cells (no definition): " + ", ".join(f["black_boxes"]))
    if f["parameters"]:
        L.append("parameters: " + " ; ".join(f["parameters"]))
    if f.get("windings"):
        L.append("coupled windings (mutual inductance, K cards; not wires): "
                 + "; ".join("transformer: " + w["text"] for w in f["windings"]))
    L += ["", "## Structures"]
    S = D["structures"]
    if not S:
        L.append("none recognised")
    legend = drawn_legend(S, conv, pins)
    if legend:
        L.append("Drawn in the official dev drawings (share of such structures):")
        L += legend
    shown, hidden, by_type = 0, defaultdict(int), defaultdict(int)
    for s in S:
        by_type[s["type"]] += 1
        if shown >= max_structures or (D["mode"] == "grouped" and by_type[s["type"]] > 8):
            hidden[s["type"]] += 1
            continue
        shown += 1
        L.append(f"{s['id']} {s['type']} {_head(s)} [{s['confidence']}]: " + "; ".join(s["evidence"]))
    if hidden:
        L.append(f"... {sum(hidden.values())} more: " + ", ".join(f"{k} x{v}" for k, v in hidden.items()))
    P = D["paths"]
    L += ["", "## Paths"]
    L.append(f"inputs: {B._compress_names(P['inputs'], 12) or '-'} (by {P['basis']['inputs']}); "
             f"outputs: {B._compress_names(P['outputs'], 12) or '-'} (by {P['basis']['outputs']})")
    sig = P["signal"][:MAX_SIGNAL]
    for p in sig:
        L.append("signal: " + B._path_text(p))
    if P["n_signal"] > len(sig):
        L.append(f"... {P['n_signal'] - len(sig)} more input-output paths")
    if sig:
        p = _pct(conv, SIGNAL_KEY)
        if p:
            L.append(f"(drawn: a signal path's next device stands level with or right of the previous one in {p} "
                     "of dev path steps)")
    for fbk in P["feedback"][:MAX_FEEDBACK]:
        L.append("feedback: " + fbk["evidence"])
    if P["feedback"]:
        p = _pct(conv, FEEDBACK_KEY)
        if p:
            L.append(f"(drawn: a feedback element stands above or below every forward-path device in {p} of dev "
                     "cases; otherwise among them)")
    H = []
    from .briefclaims import function_of
    for h in D["hypotheses"]:
        txt = h["text"]
        if txt.startswith(("port ", "net ")):
            continue                       # port directions and bias lines: dropped (module docstring)
        if txt.startswith("cell "):
            H.append(f"{txt} (basis: {h['basis']})")
            continue
        fn = function_of(txt)
        r = _rate(conv, FUNCTION_KEY, fn[0]) if fn else None
        if fn and (r is None or r[0] < FUNCTION_MIN_PRECISION):
            continue
        H.append(f"{txt} (basis: {h['basis']}" + (f"; right in {B._fmt('pct', r[0])} of dev cases" if r else "")
                 + ")")
    L += ["", "## Hypotheses (weak; check against the facts)"]
    L += [f"H{k} {t}" for k, t in enumerate(H, 1)] or ["none"]
    return "\n".join(L)


__all__ = ["BRIEF_VERSION", "FUNCTION_MIN_PRECISION", "STATEMENTS", "brief"]
