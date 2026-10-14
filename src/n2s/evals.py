"""Method-independent evaluations that do not reuse our structure-recognition rules (WP-L; I4 §4.5, §4.8; I7 §4.13).

1. Visual round-trip ("can the picture be read back?"): a VLM sees ONLY the rendered image and writes a SPICE netlist.
   Round 3 scores the reading NAME-ANCHORED (score_readback): a reader who swaps vinp/vinn or the identities of M1/M2 is
   no longer credited with an exact read-back. The round-2 name-agnostic columns stay as *_iso (and the whole round-2
   record with legacy=True). The reading is parsed leniently with an explicit policy and the rejected statements are
   reported (vrt_unparsed, vrt_rejected, vrt_parse_error) instead of silently turning into an empty circuit.
   The name-agnostic comparison uses the explicit equivalence mode 'topo_nobulk' (round-2 'nobulk' semantics) as soon
   as graph.MODES offers it (WP-B), else the round-2 spelling 'nobulk' of the same check.
2. Blind pairwise preference: a VLM judge sees two renderings of the same netlist (A/B, both orders); position bias is
   cancelled by evaluating both orders and reported explicitly (consistency()).
3. VLM task battery (ROUND3_DECISIONS U2: proxy reader evidence; no human study): ask_task() asks one comprehension
   item (T1 trace, T2 net membership, T3 signal path, T5 differential pair, T6 locate error) about one image; the
   ground truth comes from n2s.comprehension (netlist / annotation only); score_task() scores the answer.
Nothing here calls an API unless a VLM function is called; tests inject answers by monkeypatching n2s.evals.chat.
"""
from __future__ import annotations

import inspect
import itertools
import math
import re
from collections import Counter

from . import graph as _graph
from .graph import connection_f1, equivalent, ged_similarity
from .llm import chat, extract_json, image_part
from .netlist import Circuit, is_ground, is_supply, parse_netlist

TOPO_NOBULK = "topo_nobulk"
MOS = ("nmos", "pmos")
_LETTER = {"nmos": "m", "pmos": "m", "npn": "q", "pnp": "q", "res": "r", "cap": "c", "ind": "l", "diode": "d",
           "vsrc": "v", "isrc": "i", "vcvs": "e", "vccs": "g", "cccs": "f", "ccvs": "h", "subckt": "x"}
_AUTO = re.compile(r"^(net|n|node|nd|_n|_u|x)\d+$", re.I)

READ_PROMPT = """This image is a transistor-level circuit schematic. Write its SPICE netlist.
Rules: one line per device using the device names printed in the drawing; MOSFET lines as `NAME drain gate source bulk NMOS|PMOS`
(if the bulk terminal is not drawn, repeat the source node); BJTs `NAME collector base emitter NPN|PNP`; R/C/L/D/V/I as usual.
Name nodes by the labels/ports shown in the drawing (supply and ground by their symbol labels, ground = 0); invent names
like n1, n2 for unlabeled nodes. Two wires that cross without a dot are NOT connected. Output only the netlist inside ```spice``` fences."""


def topo_mode() -> str:
    """The explicit name-agnostic, bulk-free equivalence mode: 'topo_nobulk' once graph.MODES lists it, else the
    round-2 spelling of the same semantics ('nobulk')."""
    modes = getattr(_graph, "MODES", None) or ()
    return TOPO_NOBULK if TOPO_NOBULK in modes else "nobulk"


# ============================================================================================ lenient parse
_FENCE = re.compile(r"```(?:spice|cir|netlist)?[ \t]*\n?(.*?)```", re.S | re.I)


def reading_body(text: str) -> str:
    m = _FENCE.search(text or "")
    return m.group(1) if m else (text or "")


def _statements(body: str):
    out = []
    for raw in body.splitlines():
        s = raw.strip()
        if not s or s.startswith(("*", "//", ";", "$")):
            continue
        if s.startswith("+") and out:
            out[-1] = out[-1] + " " + s[1:].strip()
        else:
            out.append(s)
    return out


def parse_reading(text: str, name: str = "read"):
    """Lenient, explicit parse of a reader's netlist: (Circuit, info), info = {'unparsed': n, 'rejected': [first 20
    statements], 'parse_error': None | str}. Element statements that produce no device are counted as rejected, never
    dropped silently; an exception gives an empty circuit with parse_error set. The parser runs with strict=False and
    title=False when it offers those options (round-3 front end, WP-A)."""
    body = reading_body(text)
    info = {"unparsed": 0, "rejected": [], "parse_error": None}
    kw = {}
    try:
        params = inspect.signature(parse_netlist).parameters
        if "strict" in params:
            kw["strict"] = False
        if "title" in params:
            kw["title"] = False
    except (TypeError, ValueError):  # pragma: no cover
        pass
    try:
        rc = parse_netlist(body, name=name, **kw)
    except Exception as e:  # noqa: BLE001 -- reported, not swallowed
        info["parse_error"] = repr(e)[:300]
        return Circuit(name=name, devices=[]), info
    left = Counter(re.sub(r"_\d+$", "", d.name).lower() for d in rc.devices)
    exact = Counter(d.name.lower() for d in rc.devices)
    depth, rejected = 0, []
    for st in _statements(body):
        low = st.split()[0].lower()
        if low == ".subckt":
            depth += 1
            continue
        if low == ".ends":
            depth = max(0, depth - 1)
            continue
        if depth or low.startswith(".") or low in ("end", "simulator", "global", "include", "parameters"):
            continue
        if exact.get(low, 0) > 0:
            exact[low] -= 1
            left[re.sub(r"_\d+$", "", low)] -= 1
            continue
        if left.get(low, 0) > 0:
            left[low] -= 1
            continue
        rejected.append(st[:120])
    info["unparsed"] = len(rejected)
    info["rejected"] = rejected[:20]
    return rc, info


# ============================================================================================ device matching
def _edit1(a: str, b: str) -> bool:
    """Levenshtein distance exactly 1, excluding a digit-for-digit substitution (M1 vs M7 is another device number,
    not an OCR slip) and names shorter than 4 characters."""
    if a == b or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [(x, y) for x, y in zip(a, b) if x != y]
        return len(diff) == 1 and not (diff[0][0].isdigit() and diff[0][1].isdigit())
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def _same_name(ref_name: str, read_name: str, kind: str) -> bool:
    """Equal case-insensitively, or equal up to the SPICE element letter a reader has to add (VMains for Mains)."""
    a, b = ref_name.lower(), read_name.lower()
    if a == b:
        return True
    let = _LETTER.get(kind, "")
    return bool(let) and (b == let + a or a == let + b)


def _hier_strip(a: str, b: str) -> bool:
    """xi0_mn0 -> mn0 (either side carries an instance-path prefix)."""
    a, b = a.lower(), b.lower()
    if a == b or min(len(a), len(b)) < 2:
        return False
    long_, short = (a, b) if len(a) > len(b) else (b, a)
    return any(long_.endswith(sep + short) for sep in ("_", ".", "/", ":"))


def _pin_class(d, role):
    if d is not None and d.kind in MOS and role in ("d", "s"):
        return "ds"
    if d is not None and d.kind in ("res", "cap", "ind"):
        return "t"
    return role


def _incidence(c: Circuit, devmap=None):
    """net -> Counter((device key, pin class)); MOS bulk excluded (topo_nobulk). With devmap, device names are
    translated (unmapped devices become ('?', name))."""
    out = {}
    for d in c.devices:
        key = d.name if devmap is None else devmap.get(d.name, ("?", d.name))
        for r, n in d.pins.items():
            if d.kind in MOS and r == "b":
                continue
            out.setdefault(n, Counter())[(key, _pin_class(d, r))] += 1
    return out


def match_devices(c: Circuit, rc: Circuit):
    """Name-anchored device correspondence reader -> reference (I4 §4.5 step 1).
    1. exact name (case-insensitive; an added/missing SPICE element letter counts as exact);
    2. tolerant: same kind and an OCR-level slip (_edit1) or a hierarchy-prefix strip (xi0_mn0 -> mn0), unique on
       both sides;
    3. Hungarian assignment on pin-net incidence for the rest (same kind only); these names were NOT read.
    Returns (mapping {read: ref}, how {read: 'exact'|'typo'|'assigned'}, unmatched_ref, unmatched_read)."""
    ref = {d.name: d for d in c.devices}
    mapping, how = {}, {}
    free_ref = set(ref)
    rest = []
    for d in rc.devices:
        hit = sorted(r for r in free_ref if ref[r].kind == d.kind and _same_name(r, d.name, d.kind))
        if len(hit) == 1 or (hit and hit[0].lower() == d.name.lower()):
            r = next((h for h in hit if h.lower() == d.name.lower()), hit[0])
            mapping[d.name], how[d.name] = r, "exact"
            free_ref.discard(r)
        else:
            rest.append(d)
    cand = {}
    for d in rest:
        cs = [r for r in free_ref if ref[r].kind == d.kind and
              (_edit1(r.lower(), d.name.lower()) or _hier_strip(r, d.name))]
        if len(cs) == 1:
            cand[d.name] = cs[0]
    claimed = Counter(cand.values())
    rest2 = []
    for d in rest:
        r = cand.get(d.name)
        if r is not None and claimed[r] == 1 and r in free_ref:
            mapping[d.name], how[d.name] = r, "typo"
            free_ref.discard(r)
        else:
            rest2.append(d)
    if rest2 and free_ref:
        _assign(c, rc, ref, rest2, free_ref, mapping, how)
    unmatched_read = [d.name for d in rc.devices if d.name not in mapping]
    return mapping, how, sorted(free_ref), unmatched_read


def _assign(c, rc, ref, rest2, free_ref, mapping, how):
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    inc_ref = _incidence(c)
    inc_read = _incidence(rc, dict(mapping))
    netmap = {}                                 # provisional reader-net -> reference-net map from matched devices
    for rn, cnt in inc_read.items():
        best, bw = None, 0
        for n, cr in inc_ref.items():
            w = sum((cnt & cr).values())
            if w > bw:
                best, bw = n, w
        if best is not None:
            netmap[rn] = best
    fr = sorted(free_ref)
    big = 1e6
    cost = np.full((len(rest2), len(fr)), big)
    for i, d in enumerate(rest2):
        b = Counter((_pin_class(d, k), netmap.get(n, ("?", n))) for k, n in d.pins.items()
                    if not (d.kind in MOS and k == "b"))
        for j, r in enumerate(fr):
            if ref[r].kind != d.kind:
                continue
            a = Counter((_pin_class(ref[r], k), n) for k, n in ref[r].pins.items()
                        if not (d.kind in MOS and k == "b"))
            cost[i, j] = sum((a - b).values()) + sum((b - a).values())
    ri, ci = linear_sum_assignment(cost)
    for i, j in zip(ri, ci):
        if cost[i, j] < big:
            mapping[rest2[i].name], how[rest2[i].name] = fr[j], "assigned"
            free_ref.discard(fr[j])


# ============================================================================================ drawing styles
def _base(n: str) -> str:
    for sep in ("#", "@", "!"):
        n = n.split(sep)[0]
    return n


def drawing_styles(sch, c: Circuit) -> dict:
    """Per-net drawing style: 'rail' | 'label' (>= 2 net-label symbols) | 'tag' (exactly one) | 'wire', with
    n_symbols, crossings (proper crossings with other nets' wires, not at a junction dot) and label dispersion (mean
    pairwise label distance / drawing diagonal). Local copy of I4 §4.2 NetStyle (metrics.net_styles is WP-K's)."""
    from .stimuli import net_crossings
    labs = {}
    for i in sch.insts.values():
        if i.role == "netlabel" and i.label:
            labs.setdefault(_base(i.label).strip().lower(), []).append(i.pin_xy("t"))
    x0, y0, x1, y1 = sch.bounds()
    diag = math.hypot(x1 - x0, y1 - y0) or 1.0
    out = {}
    for n in c.nets():
        pts = labs.get(n.lower(), [])
        if is_ground(n) or is_supply(n):
            style = "rail"
        elif len(pts) >= 2:
            style = "label"
        elif len(pts) == 1:
            style = "tag"
        else:
            style = "wire"
        disp = 0.0
        if len(pts) >= 2:
            ds = [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in itertools.combinations(pts, 2)]
            disp = sum(ds) / len(ds) / diag
        out[n] = {"style": style, "n_symbols": len(pts), "crossings": net_crossings(sch, n), "dispersion": round(disp, 4)}
    return out


def _visible_names(sch) -> set:
    out = set()
    for i in sch.insts.values():
        if i.role in ("netlabel", "port") and i.label:
            out.add(_base(i.label).strip().lower())
        elif i.role in ("vdd", "gnd") and i.label:
            out.add(i.label.strip().lower())
    return out


def required_names(c: Circuit, drawing=None) -> set:
    """Lower-case net names a reader must reproduce: declared ports, plus the names visible in the drawing when it is
    given, else the port-like names of comprehension.named_nets. Rails are checked by class, not here."""
    from .comprehension import named_nets
    iface = getattr(c, "interface", None)
    declared = {str(getattr(p, "name", p)).lower() for p in (getattr(iface, "ports", None) or [])} | \
               {str(p).lower() for p in (c.ports or [])}
    if drawing is not None:
        cand = _visible_names(drawing) | declared
    else:
        cand = {n.lower() for n in named_nets(c)} | declared
    return {n.lower() for n in c.nets() if n.lower() in cand and not (is_ground(n) or is_supply(n))}


# ============================================================================================ read-back scoring
def score_readback(c: Circuit, rc: Circuit, drawing=None) -> dict:
    """Name-anchored read-back scoring that separates error TYPES (I4 §4.5).
      exact_iso    name-agnostic isomorphism ('topo_nobulk'; the round-2 vrt_exact)
      exact_named  every reference net is read with exactly the right (device, pin-class) members AND every required
                   or claimed net name sits on the right net -- after tolerant device-name matching
      error_class  None | 'name_typo_only' | 'port_binding' | 'device_identity' | 'net_membership'
      name_typos   reader device names matched only by tolerant matching
      unmatched    reference devices without a name-anchored reading (assigned structurally, or missing)
      f1_named     incidence F1 under the name-anchored device map and a name-first net assignment
      nets         per-net records: net, correct, name_ok, n_members (+ style, n_symbols, crossings, dispersion when
                   `drawing` is given)
    A name the reader wrote for a net is a claim and must sit on the right net when the reference name is visible,
    declared or not auto-generated; a required name the reader omitted is an error."""
    mode = topo_mode()
    exact_iso = bool(rc.devices) and equivalent(c, rc, mode)
    mapping, how, unmatched_ref, unmatched_read = match_devices(c, rc)
    inc_ref = _incidence(c)
    inc_read = _incidence(rc, dict(mapping))
    read_sig = {}
    for rn, cnt in inc_read.items():
        read_sig.setdefault(frozenset(cnt.items()), []).append(rn)
    read_by_name = {}
    for rn in inc_read:
        read_by_name.setdefault(rn.lower(), []).append(rn)
    req = required_names(c, drawing)
    ref_supplies = {n for n in c.nets() if is_supply(n)}
    read_supplies = {n for n in rc.nets() if is_supply(n)}
    styles = drawing_styles(drawing, c) if drawing is not None else {}
    nets = []
    for n, cnt in inc_ref.items():
        sig = frozenset(cnt.items())
        holders = read_sig.get(sig, [])
        low = n.lower()
        if is_ground(n):
            name_ok = any(is_ground(h) for h in holders)
        elif is_supply(n):
            name_ok = any(is_supply(h) and (h.lower() == low or (len(ref_supplies) == 1 and len(read_supplies) == 1))
                          for h in holders)
        else:
            claimed = read_by_name.get(low, []) if (low in req or not _AUTO.match(low)) else []
            if claimed:
                name_ok = any(frozenset(inc_read[h].items()) == sig for h in claimed)
            else:
                name_ok = low not in req
        rec = {"net": n, "correct": bool(holders), "name_ok": bool(name_ok), "n_members": sum(cnt.values())}
        rec.update(styles.get(n, {}))
        nets.append(rec)
    all_correct = all(r["correct"] for r in nets)
    all_named = all(r["name_ok"] for r in nets)
    n_typos = sum(1 for v in how.values() if v == "typo")
    n_unmatched = len(unmatched_ref) + sum(1 for v in how.values() if v == "assigned")
    extra = len(unmatched_read)
    exact_named = bool(rc.devices) and all_correct and all_named and n_unmatched == 0 and extra == 0
    if exact_named:
        err = "name_typo_only" if n_typos else None
    elif not exact_iso:
        err = "net_membership"
    elif not all_correct or n_unmatched or extra:
        err = "device_identity"
    else:
        err = "port_binding"
    return {"exact_iso": bool(exact_iso), "exact_named": bool(exact_named), "error_class": err,
            "name_typos": n_typos, "unmatched": n_unmatched, "extra_read": extra,
            "f1_named": _f1_named(inc_ref, inc_read), "mode_iso": mode, "nets": nets}


def _f1_named(inc_ref: dict, inc_read: dict) -> float:
    """Incidence F1: reference nets are paired with reader nets by name first (ground by class), the rest by a
    maximum-overlap assignment; hits = multiset intersection of (device, pin-class) incidences."""
    tot_ref = sum(sum(v.values()) for v in inc_ref.values())
    tot_read = sum(sum(v.values()) for v in inc_read.values())
    if not tot_ref or not tot_read:
        return 0.0
    pair, used = {}, set()
    by_name = {rn.lower(): rn for rn in inc_read}
    for n in inc_ref:
        if is_ground(n):
            cands = [rn for rn in inc_read if is_ground(rn) and rn not in used]
            if cands:
                best = max(cands, key=lambda rn: (sum((inc_ref[n] & inc_read[rn]).values()), rn))
                pair[n] = best
                used.add(best)
        elif n.lower() in by_name and by_name[n.lower()] not in used:
            pair[n] = by_name[n.lower()]
            used.add(pair[n])
    rest_ref = [n for n in inc_ref if n not in pair]
    rest_read = [rn for rn in inc_read if rn not in used]
    if rest_ref and rest_read:
        import numpy as np
        from scipy.optimize import linear_sum_assignment
        w = np.array([[sum((inc_ref[n] & inc_read[rn]).values()) for rn in rest_read] for n in rest_ref], float)
        ri, ci = linear_sum_assignment(-w)
        for i, j in zip(ri, ci):
            if w[i, j] > 0:
                pair[rest_ref[i]] = rest_read[j]
    hits = sum(sum((inc_ref[n] & inc_read[rn]).values()) for n, rn in pair.items())
    if not hits:
        return 0.0
    p, r = hits / tot_read, hits / tot_ref
    return 2 * p * r / (p + r)


def visual_roundtrip(png: bytes, c: Circuit, model: str = "gpt-6-astra", tag="vrt", sample_id=0, drawing=None,
                     legacy: bool = False):
    """VLM read-back of one image. Round 3 (default): name-anchored scoring (vrt_exact = exact_named, vrt_f1 =
    f1_named, vrt_error_class, vrt_name_typos), the round-2 name-agnostic columns vrt_exact_iso / vrt_f1_iso /
    vrt_ged, per-net records vrt_nets (with drawing styles when `drawing` is given) and the lenient-parse report.
    legacy=True returns exactly the round-2 record. The prompt (and so the response-cache key) is the same in both."""
    r = chat(model, [{"role": "user", "content": [{"type": "text", "text": READ_PROMPT}, image_part(png)]}],
             temperature=0.0, max_tokens=8000, tag=tag, sample_id=sample_id)
    return score_reading(r["text"], c, model=model, usage=r.get("usage"), drawing=drawing, legacy=legacy)


def score_reading(text: str, c: Circuit, model: str = "", usage=None, drawing=None, legacy: bool = False) -> dict:
    """Score a reader's raw reply (used offline by scripts/rescore_readback.py on cached replies)."""
    usage = usage or {"in": 0, "out": 0}
    if legacy:
        m = re.search(r"```(?:spice)?\s*(.*?)```", text, re.S)
        try:
            rc = parse_netlist(m.group(1) if m else text, name="read")
        except Exception:  # noqa: BLE001 -- round-2 behaviour, kept verbatim for reproduction only
            rc = Circuit(name="read", devices=[])
        out = {"vrt_model": model, "vrt_n_read": len(rc.devices), "vrt_in": usage["in"], "vrt_out": usage["out"]}
        if not rc.devices:
            out.update(vrt_exact=False, vrt_ged=0.0, vrt_f1=0.0)
            return out
        out["vrt_exact"] = equivalent(c, rc, "nobulk")
        out["vrt_ged"] = 100.0 if out["vrt_exact"] else ged_similarity(c, rc, "nobulk")
        out["vrt_f1"] = 1.0 if out["vrt_exact"] else connection_f1(c, rc, "nobulk")
        return out
    rc, info = parse_reading(text)
    out = {"vrt_model": model, "vrt_n_read": len(rc.devices), "vrt_in": usage["in"], "vrt_out": usage["out"],
           "vrt_unparsed": info["unparsed"], "vrt_rejected": info["rejected"], "vrt_parse_error": info["parse_error"],
           "vrt_scoring": "named"}
    if not rc.devices:
        out.update(vrt_exact=False, vrt_exact_iso=False, vrt_ged=0.0, vrt_f1=0.0, vrt_f1_iso=0.0,
                   vrt_error_class="unreadable", vrt_name_typos=0, vrt_unmatched=len(c.devices), vrt_nets=[])
        return out
    s = score_readback(c, rc, drawing=drawing)
    mode = s["mode_iso"]
    out["vrt_exact"] = s["exact_named"]
    out["vrt_exact_iso"] = s["exact_iso"]
    out["vrt_f1"] = 1.0 if s["exact_named"] else min(s["f1_named"], 0.999999)
    out["vrt_f1_iso"] = 1.0 if s["exact_iso"] else connection_f1(c, rc, mode)
    out["vrt_ged"] = 100.0 if s["exact_iso"] else ged_similarity(c, rc, mode)
    out["vrt_error_class"] = s["error_class"]
    out["vrt_name_typos"] = s["name_typos"]
    out["vrt_unmatched"] = s["unmatched"]
    out["vrt_nets"] = s["nets"]
    return out


# ============================================================================================ preference
JUDGE_PROMPT = """You are an experienced analog IC designer. Drawings A and B show the SAME circuit.
Which drawing would you rather use in a textbook or a design review? Use your own judgement of readability.
Ignore differences in symbol artwork. Reply with JSON only: {"winner": "A" | "B" | "tie", "reason": "<one sentence>"}"""


def pairwise(png_a: bytes, png_b: bytes, model: str, tag="judge", sample_id=0):
    content = [{"type": "text", "text": JUDGE_PROMPT + "\n\nDrawing A:"}, image_part(png_a),
               {"type": "text", "text": "Drawing B:"}, image_part(png_b)]
    r = chat(model, [{"role": "user", "content": content}], temperature=0.0, max_tokens=600, tag=tag, sample_id=sample_id)
    try:
        w = str(extract_json(r["text"]).get("winner", "tie")).strip().upper()
    except Exception:  # noqa: BLE001
        w = "TIE"
    return {"A": "A", "B": "B"}.get(w, "tie"), r["usage"]


def consistency(v1: str, v2: str) -> str:
    """Both-order outcome for X (v1: X shown as A, v2: X shown as B): 'win' | 'loss' | 'tie' (both ties) |
    'position_biased' (the same position won both times) | 'mixed' (one decisive vote, one tie)."""
    x1 = "w" if v1 == "A" else "l" if v1 == "B" else "t"
    x2 = "w" if v2 == "B" else "l" if v2 == "A" else "t"
    if x1 == x2:
        return {"w": "win", "l": "loss", "t": "tie"}[x1]
    if "t" in (x1, x2):
        return "mixed"
    return "position_biased"


def preference(png_x: bytes, png_y: bytes, model: str, tag="judge", with_consistency: bool = False):
    """Both orders. Returns score for X in {1 (win), 0.5 (tie/inconsistent), 0 (loss)} and the raw votes; with
    with_consistency=True also the consistency() class (I4 §4.5 judges)."""
    v1, _ = pairwise(png_x, png_y, model, tag=tag, sample_id=0)       # X is A
    v2, _ = pairwise(png_y, png_x, model, tag=tag, sample_id=1)       # X is B
    x1 = 1.0 if v1 == "A" else 0.0 if v1 == "B" else 0.5
    x2 = 1.0 if v2 == "B" else 0.0 if v2 == "A" else 0.5
    if with_consistency:
        return (x1 + x2) / 2, (v1, v2), consistency(v1, v2)
    return (x1 + x2) / 2, (v1, v2)


# ============================================================================================ VLM task battery
PIN_WORDS = {"g": "gate", "ds": "drain/source", "d": "drain/source", "s": "drain/source", "b": "base",
             "c": "collector", "e": "emitter", "t": "terminal", "p": "+ terminal", "n": "- terminal", "a": "anode",
             "k": "cathode", "cp": "+ control", "cn": "- control"}
CLASS_OF_WORD = {"gate": "g", "drain/source": "ds", "drain": "ds", "source": "ds", "base": "b", "collector": "c",
                 "emitter": "e", "terminal": "t", "+ terminal": "p", "- terminal": "n", "plus": "p", "minus": "n",
                 "+": "p", "-": "n", "anode": "a", "cathode": "k", "+ control": "cp", "- control": "cn"}

TASK_PROMPT = """This image is a transistor-level circuit schematic. Answer one question about it.
Device names are the names printed in the drawing. Two wires that cross without a junction dot are NOT connected;
net labels with the same name ARE connected.
Question: {question}
Reply with JSON only: {{"answer": {answer_format}, "confidence": <1-5>}}"""

ANSWER_FORMAT = {"trace_connection": '"yes" | "no"',
                 "net_members": '["<device>:<terminal>", ...]  (terminal: gate, drain/source, base, collector, emitter, '
                                'terminal, + terminal, - terminal, anode, cathode)',
                 "signal_path": '["<device>", ...]  (in order)',
                 "identify_diff_pair": '"<device>"',
                 "locate_error": '"<device>"'}


def pin_text(c: Circuit, pin) -> str:
    dev, role = pin
    d = next((x for x in c.devices if x.name == dev), None)
    return f"the {PIN_WORDS.get(_pin_class(d, role), role)} of {dev}"


def question_text(c: Circuit, item: dict) -> str:
    t, q = item["task"], item["question"]
    if t == "trace_connection":
        return f"Is {pin_text(c, q['pin_a'])} connected to {pin_text(c, q['pin_b'])}?"
    if t == "net_members":
        return f"List every device terminal connected to {pin_text(c, q['pin'])} (include that terminal itself)."
    if t == "signal_path":
        return (f"A signal enters at net {q['src']} and leaves at net {q['dst']}. List, in order, the devices on the "
                f"shortest path it takes (count devices, not wires; supply and ground are not part of any path).")
    if t == "identify_diff_pair":
        return f"Which device forms a differential pair with {q['device']}?"
    if t == "locate_error":
        return ("The drawing should implement exactly this netlist (internal nets renamed n1, n2, ...):\n"
                f"{q['reference']}\nOne device is wired differently in the drawing. Which device?")
    raise ValueError(f"unknown task {t!r}")


def ask_task(png: bytes, item: dict, model: str, c: Circuit | None = None, tag: str = "task", sample_id: int = 0) -> dict:
    """One VLM task-battery call (I4 §4.8): {'answer', 'confidence', 'raw', 'parse_ok', 'usage'}. The question is
    item['question_text'] when present, else built from the item and the circuit."""
    qtext = item.get("question_text") or question_text(c, item)
    prompt = TASK_PROMPT.format(question=qtext, answer_format=ANSWER_FORMAT[item["task"]])
    r = chat(model, [{"role": "user", "content": [{"type": "text", "text": prompt}, image_part(png)]}],
             temperature=0.0, max_tokens=1500, tag=tag, sample_id=sample_id)
    ans, conf, ok = None, None, False
    try:
        j = extract_json(r["text"])
        ans, conf, ok = j.get("answer"), j.get("confidence"), "answer" in j
    except Exception:  # noqa: BLE001 -- recorded as parse_ok=False and scored as incorrect
        pass
    return {"answer": ans, "confidence": conf, "raw": r["text"], "parse_ok": ok, "usage": r.get("usage")}


def _t2_classes(c: Circuit, members) -> frozenset:
    by = {d.name.lower(): d for d in c.devices}
    return frozenset((str(dev).lower(), _pin_class(by.get(str(dev).lower()), role)) for dev, role in members)


def parse_member(s: str):
    dev, _, term = str(s).partition(":")
    term = term.strip().lower()
    return dev.strip(), CLASS_OF_WORD.get(term, term)


def score_task(c: Circuit, item: dict, answer) -> dict:
    """Correctness of one battery answer against the netlist ground truth (n2s.comprehension). net_members is scored on
    the pin classes a reader can see (MOS drain/source merged, R/C/L terminals unordered): exact and F1."""
    from . import comprehension as comp
    t, q = item["task"], item["question"]
    if answer is None:
        return {"correct": False, "f1": 0.0 if t == "net_members" else None}
    if t == "trace_connection":
        return {"correct": comp.is_correct(c, t, (tuple(q["pin_a"]), tuple(q["pin_b"])), answer)}
    if t == "net_members":
        gold = _t2_classes(c, next(iter(comp.accepted_answers(c, t, tuple(q["pin"])))))
        try:
            got = _t2_classes(c, [parse_member(x) if isinstance(x, str) else tuple(x) for x in answer])
        except Exception:  # noqa: BLE001
            got = frozenset()
        hit = len(gold & got)
        return {"correct": got == gold, "f1": round(0.0 if not hit else 2 * hit / (len(gold) + len(got)), 4)}
    if t == "signal_path":
        acc = item.get("accepted_answers")
        if acc:
            r = tuple(str(x).lower() for x in answer)
            return {"correct": any(tuple(str(x).lower() for x in a) == r for a in acc)}
        return {"correct": comp.is_correct(c, t, (q["src"], q["dst"]), list(answer))}
    if t in ("identify_diff_pair", "locate_error"):
        acc = {str(a).lower() for a in (item.get("accepted_answers") or [item.get("answer")])}
        return {"correct": str(answer).strip().lower() in acc}
    raise ValueError(f"unknown task {t!r}")


__all__ = ["READ_PROMPT", "JUDGE_PROMPT", "TASK_PROMPT", "TOPO_NOBULK", "topo_mode", "reading_body", "parse_reading",
           "match_devices", "drawing_styles", "required_names", "score_readback", "visual_roundtrip", "score_reading",
           "pairwise", "consistency", "preference", "question_text", "ask_task", "score_task", "parse_member"]
