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

R8 additions (LLM_SPEC R8, refine-logs/round7/LLM_DESIGN.md R6 / R8 / R9), each stated only while the learned rate
of its drawing implication reaches R8_MIN_PRECISION (0.70) on the dev official drawings: common-gate pairs (level
and mirrored), mirrors and mirror loads "as mirror images" per qualifier, stage-bridging passives at depth gap 1
(next to the transistor they bridge; no orientation cue), a switching-converter hypothesis (a half bridge on an
inductor; the power train as the main path, its inductor horizontal). brief(..., r8=False) gives the R5 text.

Public API
  brief(session, conv=None, r8=True) -> str     prompt text (version 2); session as n2s.studio.brief.brief
  r8_items(circuit, brief_data, conv)          the R8 items a circuit gets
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

# structure type -> [(rate key without the qualifier, how the qualifier is formed, wording[, minimum rate])]
#   qualifier: "conf" the brief's confidence, "node" series / shared, "conf|outs" confidence and one / several outputs
#   minimum rate (LLM_SPEC R8 additions only): the statement is left out at a qualifier whose dev rate is below it
R8_MIN_PRECISION = 0.70
STATEMENTS = {
    "diff_pair": [("brief_diff_pair_level_mirrored", "conf", "halves level and mirrored")],
    "cross_coupled": [("brief_cross_coupled_level_mirrored", "conf", "level and mirrored")],
    "tail": [("brief_tail_rail_side", "conf", "on the rail side of its pair"),
             ("brief_tail_centred_centred", "conf", "centred on the pair's axis")],
    "mirror": [("brief_mirror_one_row", "conf|outs", "in one row"),
               ("brief_mirror_ref_end_ref_at_end", "conf|outs", "reference at an end of the row"),
               ("mirror_mirrored", "conf|outs", "reference and each output as mirror images", R8_MIN_PRECISION)],
    "mirror_load": [("brief_mirror_load_one_row", "conf", "in one row"),
                    ("mirror_load_mirrored", "conf", "reference and output as mirror images", R8_MIN_PRECISION)],
    "load": [("brief_load_one_row", "conf", "level")],
    "cascode": [("brief_cascode_same_col", "node", "in the column of the device it cascodes")],
    "stack": [("brief_stack_same_col", "conf", "in one column")],
    "inverter": [("brief_inverter_stacked", "conf", "PMOS directly above the NMOS")],
    "bias_branch": [("brief_bias_branch_outside", "conf", "the diode device outside the devices it biases")],
    "cm_sense": [("brief_cm_sense_one_row", "conf", "level")],
}
SIGNAL_KEY = "brief_signal_path_ltr_step"
# R8 (LLM_SPEC): circuit facts added to the brief only while their drawing implication holds in R8_MIN_PRECISION of
# the dev official drawings (learn_conventions keys; refine-logs/round7/LLM_DESIGN.md R8)
SYMPAIR_KEY = "sympair_level_mirrored@gate"          # common-gate pairs: drawn level and mirrored
BRIDGE_KEY = "bridge1_beside_stage"                  # stage-bridging passives: within 1.5 pitches of the stage
CONVERTER_KEYS = ("converter_hyp_type_ok", "converter_inductor_horizontal")   # recognition, inductor horizontal
MAX_SYMPAIRS = 12
MAX_BRIDGES = 4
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


def drawn_legend(structs: list, conv: dict, pins: dict, r8: bool = True) -> list[str]:
    """One line per structure type present: what the house rules imply about its drawing and how often the dev
    official drawings do it, at each qualifier present in this circuit (the rate of the qualifier when it has
    MIN_N dev cases, else the pooled rate). `r8` False leaves out the R8 statements (those with a minimum rate)."""
    out = []
    for t in dict.fromkeys(s["type"] for s in structs):
        parts = []
        for key, how, words, *least in STATEMENTS.get(t, []):
            if least and not r8:
                continue
            seen: dict = {}
            for s in structs:
                if s["type"] != t:
                    continue
                q = _qual(s, how, pins)
                if t == "mirror" and key.endswith("ref_at_end") and q and q.endswith("|one"):
                    continue            # one output: the reference is at an end by construction
                r = _rate(conv, key, q)
                if r and least and r[0] < least[0]:
                    continue            # an R8 statement below its minimum precision at this qualifier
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


def _passes(conv: dict, key: str) -> str | None:
    """The formatted dev rate of an R8 key when it reaches R8_MIN_PRECISION, else None."""
    r = _rate(conv, key)
    return B._fmt("pct", r[0]) if r and r[0] >= R8_MIN_PRECISION else None


def r8_items(c, D: dict, conv: dict) -> list[dict]:
    """The LLM_SPEC R8 additions this circuit gets: common-gate pairs, stage-bridging passives and switching-converter
    power trains, each only while its dev precision passes (_passes). [{kind, text, ...}]."""
    out = []
    if _passes(conv, SYMPAIR_KEY):
        for e in symmetric_pairs(c, D["structures"]):
            if e["relation"] == "gate":
                out.append({"kind": "common_gate_pair", "a": e["a"], "b": e["b"], "net": e["shared"]["gate"]})
    if _passes(conv, BRIDGE_KEY):
        fb = {x["device"] for x in (D.get("paths") or {}).get("feedback") or []}
        out += [{**e, "kind": "stage_bridge", "part": e["kind"]} for e in bridging_passives(c, D)
                if e["device"] not in fb]
    if all(_passes(conv, k) for k in CONVERTER_KEYS):
        rl = (D.get("facts") or {}).get("rail_like") or []
        out += [{**e, "kind": "converter"} for e in converter_trains(c, rl)]
    return out


def brief(session, conv: dict | None = None, max_structures: int = 40, r8: bool = True) -> str:
    """Prompt-ready brief, version 2 (module docstring); `r8` False leaves out the LLM_SPEC R8 additions (the
    version R5 defined)."""
    conv = B.conventions() if conv is None else conv
    D = B.brief_data(session)
    c = B._circuit(session)
    pins = _pin_count(c)
    f = D["facts"]
    R8 = r8_items(c, D, conv) if r8 else []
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
    legend = drawn_legend(S, conv, pins, r8=r8)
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
    cg = [x for x in R8 if x["kind"] == "common_gate_pair"]
    if cg:
        L.append("common-gate pairs (same kind, one shared gate net, no other such partner; drawn level and mirrored "
                 f"in {_passes(conv, SYMPAIR_KEY)} of dev cases): "
                 + ", ".join(f"{x['a']}/{x['b']} ({x['net']})" for x in cg[:MAX_SYMPAIRS])
                 + (f" ... ({len(cg)} pairs)" if len(cg) > MAX_SYMPAIRS else ""))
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
    br = [x for x in R8 if x["kind"] == "stage_bridge"]
    for x in br[:MAX_BRIDGES]:
        L.append(f"stage bridge: {x['part']} {x['device']} joins the gate and the drain of {x['stage']} "
                 f"({' / '.join(x['nets'])}): compensation or feedback around one stage")
    if br:
        L.append(f"(drawn: within 1.5 device pitches of the transistor it bridges in {_passes(conv, BRIDGE_KEY)} of "
                 "dev cases)")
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
    for x in (y for y in R8 if y["kind"] == "converter"):
        sw = ", ".join(x["switches"][:4])
        out_ = ", ".join(x["output"][:3])
        train = (f"{out_} -> {x['inductor']} -> switch node {x['node']} ({sw})" if x["order"] == "input-inductor-switch"
                 else f"switch node {x['node']} ({sw}) -> {x['inductor']} -> {out_}")
        H.append(f"switching converter: the power train {train} is the main path (basis: a half bridge on inductor "
                 f"{x['inductor']}; right in {_passes(conv, CONVERTER_KEYS[0])} of dev cases; drawn with the inductor "
                 f"lying horizontal in {_passes(conv, CONVERTER_KEYS[1])})")
    L += ["", "## Hypotheses (weak; check against the facts)"]
    L += [f"H{k} {t}" for k, t in enumerate(H, 1)] or ["none"]
    return "\n".join(L)


# ============================================================================ R8 candidates (LLM_SPEC R8)
# Reference-free circuit facts the spec proposed as brief additions. Each is measured on the dev official drawings by
# scripts/r7/learn_conventions.py (rates sympair_*, bridge1_*, converter_train_*); the brief states one only when
# about 70% or more of the dev drawings follow what it implies (refine-logs/round7/LLM_DESIGN.md R8).
PAIR_STRUCTURES = ("diff_pair", "cross_coupled", "mirror", "mirror_load", "load", "cm_sense", "source_coupled_group")


def symmetric_pairs(c, structs: list) -> list[dict]:
    """Same-kind transistor pairs related by a shared non-rail gate net and / or a shared non-rail channel net on
    the same role (n2s.studio.arrangecheck.relation: 'gate+channel', 'gate', 'channel'), each device with exactly
    one such partner, not already together in a brief structure and not gated by a clock (two switches on one
    phase are not symmetric halves). [{a, b, relation, shared}], a before b by name."""
    from .arrangecheck import TRANSISTORS, relation
    together = {frozenset((a, b)) for s in structs if s["type"] in PAIR_STRUCTURES
                for i, a in enumerate(s["devices"]) for b in s["devices"][i + 1:]}
    devs = [d for d in c.devices if d.kind in TRANSISTORS]
    cand: dict = defaultdict(list)
    for i, a in enumerate(devs):
        for b in devs[i + 1:]:
            if a.kind != b.kind or frozenset((a.name, b.name)) in together:
                continue
            rel, sh = relation(a, b, a, b)
            if rel not in ("gate+channel", "gate", "channel") or (sh.get("gate") and B.is_clock(sh["gate"])):
                continue
            e = {"a": a.name, "b": b.name, "relation": rel, "shared": sh}
            cand[a.name].append(e)
            cand[b.name].append(e)
    out = [e for es in cand.values() for e in es if len(cand[e["a"]]) == 1 and len(cand[e["b"]]) == 1]
    return sorted({(e["a"], e["b"]): e for e in out}.values(), key=lambda e: (e["a"], e["b"]))


def bridging_passives(c, data: dict) -> list[dict]:
    """Resistors / capacitors at depth gap 1 that bridge a stage: both nets non-rail and reached from the inputs
    (brief paths depth), one on a transistor's control pin and the other on that transistor's drain / collector (a
    Miller capacitor, a feedback resistor around one stage; brief.py flags only gap >= 2). [{device, kind, stage,
    nets}]."""
    depth = (data.get("paths") or {}).get("depth") or {}
    out = []
    for d in c.devices:
        if d.kind not in ("res", "cap"):
            continue
        nets = [n for n in d.pins.values() if n]
        if len(nets) != 2 or any(B._rail(n) for n in nets) or any(n not in depth for n in nets) or \
                abs(depth[nets[0]] - depth[nets[1]]) != 1:
            continue
        for t in c.devices:
            if t.kind in B.TRANS and {B._ctrl(t), B._drn(t)} == set(nets):
                out.append({"device": d.name, "kind": d.kind, "stage": t.name, "nets": nets})
                break
    return out


def converter_trains(c, rail_like=None) -> list[dict]:
    """Switching-converter power trains: an inductor with both ends off the rails, one end a switch node - a half
    bridge: at least one MOS channel or diode from the node to a ground rail and at least one more MOS channel or
    diode on the node, none of them cross-coupled (an LC oscillator's pair is not a switch) - the other end the load
    side (its capacitors to a rail, else its other devices). Order from the input: switch node -> inductor -> load
    side (buck-like); when the inductor's other end is an input-class or supply-like net (VIN), the train runs input
    -> inductor -> switch node (boost-like). `rail_like`: the brief's rail-like nets (computed when omitted).
    A winding of a K coupling (the circuit's K cards) is never a power-train inductor: the brief states it as a
    transformer winding, and the converter cue (inductor horizontal) does not hold for windings (merge review: an
    oscillator's and a resonant converter's windings, drawn vertical, were also named power-train inductors).
    [{inductor, node, switches, output, order}]."""
    from ..netlist import is_ground, resolve_coupling
    if rail_like is None:
        rail_like = B._Ctx(c).rail_like if any(d.kind == "ind" for d in c.devices) else []
    on: dict = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            if n:
                on[n].append((d, r))

    def far_end(d, r, node):
        if d.kind == "diode":
            ends = [x for x in d.pins.values() if x and x != node]
            return ends[0] if ends else None
        return d.pins.get("s" if r == "d" else "d")

    wound = {x.lower() for k in (getattr(c, "couplings", None) or []) for x in resolve_coupling(k, c.devices)}
    out = []
    for ind in (d for d in c.devices if d.kind == "ind" and d.name.lower() not in wound):
        ends = [n for n in ind.pins.values() if n]
        if len(ends) != 2 or ends[0] == ends[1] or any(B._rail(n) for n in ends):
            continue
        for node in ends:
            sw = [(d, r) for d, r in on[node] if (d.kind in B.MOS and r in ("d", "s")) or d.kind == "diode"]
            low = [d for d, r in sw if is_ground(far_end(d, r, node) or "")]
            cross = any(d.kind in B.MOS and any(B._ctrl(d) == B._drn(e) for e, _r in sw if e is not d)
                        for d, _r in sw)
            if not low or len(sw) < 2 or cross:
                continue
            load = ends[1] if ends[0] == node else ends[0]
            caps = [d.name for d, _r in on[load] if d.kind == "cap" and any(B._rail(x) for x in d.pins.values())]
            other = caps or [d.name for d, _r in on[load] if d.name != ind.name]
            if not other:
                continue
            boost = B.net_class(load) == "in" or load in rail_like
            out.append({"inductor": ind.name, "node": node, "switches": [d.name for d, _r in sw], "output": other,
                        "order": "input-inductor-switch" if boost else "switch-inductor-output"})
            break
    return out


__all__ = ["BRIEF_VERSION", "FUNCTION_MIN_PRECISION", "STATEMENTS", "bridging_passives", "brief", "converter_trains",
           "symmetric_pairs"]
