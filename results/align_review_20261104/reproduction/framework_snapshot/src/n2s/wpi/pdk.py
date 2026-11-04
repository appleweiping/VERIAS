"""Implementation of n2s.pdk (WP-I); import it from n2s.pdk.

PDK primitive registry (I8 §4.2 "PDK registry"; I7 registry hook `lookup(model) -> (kind, pin_order)`; ROUND3_DECISIONS
U1/amendment 4) and the PDK-to-primitive converter that feeds NSX-dev cells to the probe engine (METHOD_V3 §6.1:
"pdk.py map -> primitive M lines").

Pin orders are the order in which xschem's netlister writes the pins of the pinned PDK symbols (@pinlist = the symbol's
pin order; sim_pinnumber where present). They were checked on pw-server against
  pdk/sky130A/libs.tech/xschem/sky130_fd_pr/*.sym     (open_pdks sky130A 1.0.471)
  pdk/ihp-sg13g2/libs.tech/xschem/sg13g2_pr/*.sym     (IHP-Open-PDK v0.3.0)
e.g. nfet_01v8.sym D G S B; res_xhigh_po_0p35.sym M P B (two ends + body); npn_05v5.sym c b e s; pnp_05v5.sym
collector base emitter; npn13G2.sym C B E S; rhigh.sym P M + @body; cap_cmim.sym c0 c1; cap_rfcmim.sym c0 c1 bn.
Resistor and capacitor ends are not oriented, so the IR roles p/n follow the netlist order.

Multiplicity keys (PDK-specific semantics, I1 policy: no series/parallel reduction, nf != m, mult and m separate):
sky130 MOS m/mult (instances) and nf (fingers); sky130 resistors mult/m; sky130 MIM MF (= m); IHP MOS m and ng
(gate fingers); IHP HBT Nx (emitters, = m in LVS); IHP resistors m and b (bends, not multiplicity).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

PDKS = ("sky130", "sg13g2", "gf180")


@dataclass(frozen=True)
class DeviceRule:
    pattern: str              # regex on the model / cell name (matched in full, case-insensitive)
    prim: str                 # IR kind: nmos | pmos | res | cap | diode | npn | pnp | ind
    pins: tuple               # pin roles in the PDK's terminal order (netlist order)
    param_keys: tuple = ()
    mult_keys: tuple = ()
    min_pins: int = 0         # fewer pins in the netlist than len(pins) are accepted down to min_pins (0 = all)
    symbol: str = ""          # PDK symbol the rule was checked against


_SKY = "(?:sky130_fd_pr__)?"
_MOS_P = ("w", "l", "nf", "ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "mult", "m")
_GF = "(?:gf180mcu_fd_pr__)?"

PDK_MAPS: dict = {
    "sky130": [
        DeviceRule(_SKY + r"(?:esd_|special_)?nfet\w*", "nmos", ("d", "g", "s", "b"), _MOS_P, ("mult", "m"),
                   symbol="nfet_01v8.sym"),
        DeviceRule(_SKY + r"(?:esd_|special_)?pfet\w*", "pmos", ("d", "g", "s", "b"), _MOS_P, ("mult", "m"),
                   symbol="pfet_01v8.sym"),
        DeviceRule(_SKY + r"res_(?:x?high_po|iso_pw|generic)\w*", "res", ("p", "n", "b"), ("w", "l"), ("mult", "m"),
                   min_pins=2, symbol="res_xhigh_po_0p35.sym, res_generic_po.sym"),
        DeviceRule(_SKY + r"cap_mim_m3_[12]", "cap", ("p", "n"), ("w", "l"), ("mf", "m"), symbol="cap_mim_m3_1.sym"),
        DeviceRule(_SKY + r"cap_var_[lh]vt", "cap", ("p", "n", "b"), ("w", "l"), ("vm", "m"), min_pins=2,
                   symbol="cap_var_lvt.sym"),
        DeviceRule(_SKY + r"cap_vpp\w*", "cap", ("p", "n", "t", "b"), ("w", "l"), ("mult", "m"), min_pins=2,
                   symbol="vpp_cap.sym"),
        DeviceRule(_SKY + r"diode\w*", "diode", ("a", "k"), ("area", "pj"), ("m",), symbol="diode.sym"),
        DeviceRule(_SKY + r"npn\w*", "npn", ("c", "b", "e", "s"), (), ("m",), min_pins=3, symbol="npn_05v5.sym"),
        DeviceRule(_SKY + r"pnp\w*", "pnp", ("c", "b", "e"), (), ("m",), symbol="pnp_05v5.sym"),
        DeviceRule(_SKY + r"ind\w*", "ind", ("p", "n"), (), ("m",)),
    ],
    "sg13g2": [
        DeviceRule(r"sg13_(?:lv|hv)(?:_rf)?_nmos", "nmos", ("d", "g", "s", "b"), ("w", "l", "ng", "m"), ("m",),
                   symbol="sg13_lv_nmos.sym"),
        DeviceRule(r"sg13_(?:lv|hv)(?:_rf)?_pmos", "pmos", ("d", "g", "s", "b"), ("w", "l", "ng", "m"), ("m",),
                   symbol="sg13_hv_pmos.sym"),
        DeviceRule(r"rhigh|rppd|rsil", "res", ("p", "n", "b"), ("w", "l", "b"), ("m",), min_pins=2,
                   symbol="rhigh.sym (@pinlist @body)"),
        DeviceRule(r"ntap1|ptap1", "res", ("p", "n"), ("w", "l"), (), symbol="ntap1.sym"),
        DeviceRule(r"cap_cmim", "cap", ("p", "n"), ("w", "l"), ("m",), symbol="cap_cmim.sym"),
        DeviceRule(r"cap_rfcmim", "cap", ("p", "n", "b"), ("w", "l", "wfeed"), (), min_pins=2,
                   symbol="cap_rfcmim.sym"),
        # round 7 (generality): the RF device names of newer IHP releases (rfnmos.sym / rfpmos.sym / rfcmim.sym)
        DeviceRule(r"rfnmos(?:hv)?", "nmos", ("d", "g", "s", "b"), ("w", "l", "ng", "m"), ("m",),
                   symbol="sg13_lv_nmos.sym"),
        DeviceRule(r"rfpmos(?:hv)?", "pmos", ("d", "g", "s", "b"), ("w", "l", "ng", "m"), ("m",),
                   symbol="sg13_hv_pmos.sym"),
        DeviceRule(r"rfcmim", "cap", ("p", "n", "b"), ("w", "l", "wfeed"), (), min_pins=2,
                   symbol="cap_rfcmim.sym"),
        DeviceRule(r"npn13g2[lv]?_5t", "npn", ("c", "b", "e", "s", "t"), ("nx",), ("nx",), min_pins=3,
                   symbol="npn13G2_5t.sym"),
        DeviceRule(r"npn13g2[lv]?", "npn", ("c", "b", "e", "s"), ("nx",), ("nx",), min_pins=3, symbol="npn13G2.sym"),
        DeviceRule(r"pnpmpa", "pnp", ("c", "b", "e"), ("w", "l", "a", "p"), ("m",), symbol="pnpMPA.sym"),
        DeviceRule(r"dp?antenna", "diode", ("a", "k"), ("w", "l"), (), symbol="dantenna.sym"),
        DeviceRule(r"schottky_nbl1", "diode", ("a", "k", "b"), ("nx", "ny"), (), min_pins=2,
                   symbol="schottky_nbl1.sym"),
        DeviceRule(r"inductor2?", "ind", ("p", "n", "b"), ("w", "s", "d", "nr_r"), ("m",), min_pins=2,
                   symbol="inductor.sym"),
    ],
    "gf180": [   # full version (not in the MVP frame; the gf180mcu PDK is not installed on pw-server)
        DeviceRule(_GF + r"nfet_0[356]v[0-9]\w*", "nmos", ("d", "g", "s", "b"), _MOS_P, ("m",)),
        DeviceRule(_GF + r"pfet_0[356]v[0-9]\w*", "pmos", ("d", "g", "s", "b"), _MOS_P, ("m",)),
        DeviceRule(_GF + r"(?:ppolyf|npolyf|nplus|pplus)_[us]\w*|" + _GF + r"(?:rm[1-3]|tm\d\w*|nwell)", "res",
                   ("p", "n", "b"), ("w", "l"), ("m",), min_pins=2),
        DeviceRule(_GF + r"cap_(?:mim|nmos|pmos)\w*", "cap", ("p", "n"), ("w", "l"), ("m",)),
        DeviceRule(_GF + r"diode_\w+", "diode", ("a", "k"), ("area", "pj"), ("m",)),
    ],
}

_COMPILED = {pdk: [(re.compile(r.pattern, re.I), r) for r in rules] for pdk, rules in PDK_MAPS.items()}

_PDK_HINTS = (("sky130", re.compile(r"^sky130_", re.I)),
              ("sg13g2", re.compile(r"^(sg13_|npn13g2|pnpmpa|rhigh$|rppd$|rsil$|cap_cmim$|cap_rfcmim$|rfcmim$|rfnmos|rfpmos|dantenna$|"
                                    r"dpantenna$|schottky_nbl1$|ntap1$|ptap1$)", re.I)),
              ("gf180", re.compile(r"^gf180mcu_", re.I)))


def _norm_pdk(pdk):
    if pdk is None:
        return None
    p = str(pdk).lower()
    if p.startswith("sky130"):
        return "sky130"
    if p in ("sg13g2", "ihp-sg13g2", "ihp_sg13g2", "sg13cmos5l") or p.startswith("ihp"):
        return "sg13g2"
    if p.startswith("gf180"):
        return "gf180"
    return p


def rule_for(model: str, pdk: str | None = None):
    """The DeviceRule matching `model` (full, case-insensitive match), searched in `pdk` or in every PDK."""
    if not model:
        return None
    m = str(model).strip().strip("{}'\"")
    if pdk:
        pdks = [_norm_pdk(pdk)]
    else:       # the PDK the model name itself identifies first (npn13G2_5t is IHP, not a bare sky130 'npn*')
        own = detect_pdk([m])
        pdks = ([own] if own else []) + [p for p in PDK_MAPS if p != own]
    for p in pdks:
        for rx, rule in _COMPILED.get(p, ()):
            if rx.fullmatch(m):
                return rule
    return None


def lookup(model: str, pdk: str | None = None):
    """(kind, pin_order) of an X-called PDK primitive, or None if no rule matches (I7 registry hook)."""
    r = rule_for(model, pdk)
    return (r.prim, tuple(r.pins)) if r else None


def detect_pdk(models):
    """PDK of a deck from its model names (sky130_fd_pr__*, sg13_*, IHP device names, gf180mcu_*); None if no model
    name identifies one. With mixed names the PDK with the most hits wins (ties: PDKS order)."""
    if isinstance(models, str):
        models = [models]
    hits = {p: 0 for p in PDKS}
    for mdl in models or ():
        s = str(mdl).strip().strip("{}'\"")
        for p, rx in _PDK_HINTS:
            if rx.search(s):
                hits[p] += 1
                break
    best = max(PDKS, key=lambda p: (hits[p], -PDKS.index(p)))
    return best if hits[best] else None


# ----------------------------------------------------------------------------------------------- converter (probe engine)
_LETTER = {"nmos": "M", "pmos": "M", "res": "R", "cap": "C", "diode": "D", "npn": "Q", "pnp": "Q", "ind": "L"}
# round 7 (generality): converted PDK resistors / capacitors / inductors get a `.model <m> r|c|l` card too. Their
# lines keep the PDK model word (`C2 a b cap_cmim w=.. l=..`), which SPICE (and the strict front end) reads only as a
# defined model; without the card every NSX cell with a PDK passive was rejected at ingest (76/274 frame cells).
_MODEL_CARD = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "res": "r", "cap": "c", "ind": "l"}
_NCORE = {"nmos": 4, "pmos": 4, "res": 2, "cap": 2, "diode": 2, "npn": 3, "pnp": 3, "ind": 2}
# Actual two-terminal native R models, not arbitrary resistor subcircuit wrappers.
# Official sky130_fd_pr@ce7e41ed298100b3974fb47c601ac8eadef50c4e,
# models/sky130_fd_pr__model__r+c.model.spice:136..141 declares each as .model ... r.
_NATIVE_R_MODELS = {"sky130_fd_pr__res_generic_" + suffix for suffix in ("l1", "m1", "m2", "m3", "m4", "m5")}


def tokenize_line(line: str) -> list:
    """Split a SPICE element line on whitespace, keeping '...', "..." and {...} groups (with inner whitespace) in one
    token, e.g. ad='int((nf+1)/2) * W/nf * 0.29'."""
    toks, cur, i, n = [], [], 0, len(line)
    while i < n:
        ch = line[i]
        if ch in " \t":
            if cur:
                toks.append("".join(cur))
                cur = []
            i += 1
            continue
        if ch in "'\"{":
            close = {"'": "'", '"': '"', "{": "}"}[ch]
            depth, j = 0, i
            while j < n:
                if line[j] == ch and ch == "{":
                    depth += 1
                elif line[j] == close and (ch != "{" or depth == 1) and j > i:
                    break
                elif line[j] == close and ch == "{":
                    depth -= 1
                j += 1
            cur.append(line[i:j + 1])
            i = j + 1
            continue
        cur.append(ch)
        i += 1
    if cur:
        toks.append("".join(cur))
    return toks


def _squash(tok: str) -> str:
    """Remove whitespace inside a quoted/braced parameter value so a whitespace tokenizer keeps it whole."""
    return re.sub(r"\s+", "", tok)


def logical_lines(text: str) -> list:
    """Physical lines joined at '+' continuations (comments and blank lines kept as their own lines)."""
    out = []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("+") and out and not out[-1].lstrip().startswith("*"):
            out[-1] = out[-1].rstrip() + " " + s[1:].strip()
        else:
            out.append(raw.rstrip())
    return out


def drawing_name(netlist_name: str) -> str:
    """Instance name of the drawing behind an xschem netlist name: xschem prepends spiceprefix 'X' to PDK primitives
    (drawing M1 -> netlist XM1)."""
    if len(netlist_name) > 1 and netlist_name[0] in "Xx" and netlist_name[1].upper() in "MRCDQL":
        return netlist_name[1:]
    return netlist_name


def to_primitive_spice(text: str, pdk: str | None = None) -> tuple:
    """Rewrite X-called PDK primitives of an xschem simulation-mode netlist into primitive SPICE element lines that the
    round-2 parser reads (METHOD_V3 §6.1 probe engine). Returns (spice_text, report).

    - `XM1 d g s b sky130_fd_pr__nfet_01v8 L=.. W=..` -> `M1 d g s b sky130_fd_pr__nfet_01v8 L=.. W=..` plus one
      `.model <name> nmos|pmos|npn|pnp` card per primitive model, so polarity never depends on a name heuristic
      (round 7: and `.model <name> r|c|l` for resistors / capacitors / inductors, whose PDK model word SPICE reads
      only as a defined model);
    - the instance name is the drawing's name (spiceprefix removed); a name that does not start with the primitive's
      letter gets it prepended, and `report['name_map']` maps every converted name back to the drawing name;
    - pins beyond the primitive's core terminals (resistor/capacitor/diode body, BJT substrate) are not connectivity
      in the round-2 IR: they are recorded in `report['extra_pins']` and kept as a `n2s_<role>=<net>` parameter, never
      dropped silently;
    - quoted/braced parameter values are kept with their inner whitespace removed;
    - `.control ... .endc` blocks are removed and counted; every other line (comments, other X instances, dot cards) is
      kept verbatim.
    `report['ok']` is False when an X line names a model that looks like a PDK primitive of a known PDK but matches no
    rule, or has a pin count the rule does not allow."""
    lines = logical_lines(text)
    out, cards = [], {}
    # Preserve declared models (including coefficients) and parameter-valued R
    # tokens. A structural declaration must not change either interpretation.
    declared = set()
    control = False
    for ln in lines:
        toks = tokenize_line(ln.strip())
        if not toks:
            continue
        op = toks[0].lower()
        if op == ".control":
            control = True
        elif op == ".endc":
            control = False
        elif not control and op == ".model" and len(toks) > 1:
            declared.add(toks[1].lower())
        elif not control and op == ".param":
            declared.update(name.lower() for name in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=", ln))
    rep = {"pdk": None, "converted": 0, "by_kind": {}, "extra_pins": {}, "name_map": {}, "unknown_models": [],
           "pin_count_errors": [], "kept_x": [], "control_blocks": 0, "ok": True}
    models_seen = []
    for ln in lines:
        t = ln.split()
        if t and t[0][:1] in "Xx":
            toks = tokenize_line(ln.strip())
            k = next((i for i, tok in enumerate(toks[1:], 1) if "=" in tok), len(toks))
            if k >= 2:
                models_seen.append(toks[k - 1])
    used_pdk = _norm_pdk(pdk) or detect_pdk(models_seen)
    rep["pdk"] = used_pdk
    in_control = False
    names_used = set()
    for ln in lines:
        s = ln.strip()
        low = s.lower()
        if in_control:
            if low.startswith(".endc"):
                in_control = False
            continue
        if low.startswith(".control"):
            in_control = True
            rep["control_blocks"] += 1
            continue
        if not s or s[0] not in "Xx":
            if s and s[0] in "Rr":
                toks = tokenize_line(s)
                if len(toks) >= 4:
                    model = toks[3]
                    rule = rule_for(model, used_pdk) or rule_for(model)
                    if model.lower() in _NATIVE_R_MODELS and model.lower() not in declared and rule and rule.prim == "res":
                        cards[model] = "r"
                        rep.setdefault("native_resistor_type_declarations", {})[model] = "structural_kind_only"
            out.append(ln)
            continue
        toks = tokenize_line(s)
        k = next((i for i, tok in enumerate(toks[1:], 1) if "=" in tok), len(toks))
        if k < 3:
            out.append(ln)
            continue
        name, nets, model, params = toks[0], toks[1:k - 1], toks[k - 1], toks[k:]
        rule = rule_for(model, used_pdk) or rule_for(model)
        if rule is None:
            if detect_pdk([model]) is not None:
                rep["unknown_models"].append(model)
                rep["ok"] = False
            rep["kept_x"].append(name)
            out.append(ln)
            continue
        need = rule.min_pins or len(rule.pins)
        if not (need <= len(nets) <= len(rule.pins)):
            rep["pin_count_errors"].append(f"{name}: {len(nets)} pins for {model} (rule {need}..{len(rule.pins)})")
            rep["ok"] = False
            out.append(ln)
            continue
        letter = _LETTER[rule.prim]
        dname = drawing_name(name)
        new = dname if dname[:1].upper() == letter else letter + dname
        while new in names_used:
            new += "_"
        names_used.add(new)
        rep["name_map"][new] = dname
        ncore = _NCORE[rule.prim]
        core, extra = nets[:ncore], list(zip(rule.pins[ncore:], nets[ncore:]))
        if rule.prim in ("nmos", "pmos") and len(core) == 3:      # 3-pin MOS forms: body = source (never in PDKs)
            core = core + [core[2]]
        if extra:
            rep["extra_pins"][new] = {r: n for r, n in extra}
        ps = [_squash(p) for p in params] + [f"n2s_{r}={n}" for r, n in extra]
        out.append(" ".join([new] + core + [model] + ps))
        if rule.prim in _MODEL_CARD:
            cards[model] = _MODEL_CARD[rule.prim]
        rep["converted"] += 1
        rep["by_kind"][rule.prim] = rep["by_kind"].get(rule.prim, 0) + 1
    head = [f".model {m} {t}" for m, t in sorted(cards.items())]
    # model cards go after the leading comment block so the first line (title / sch_path comment) stays first
    i = 0
    while i < len(out) and out[i].lstrip().startswith("*"):
        i += 1
    res = out[:i] + head + out[i:]
    return "\n".join(res) + ("\n" if text.endswith("\n") else ""), rep


def convert_devices(c, pdk: str | None = None):
    """In-place conversion of a parsed Circuit whose X-called PDK primitives were read as kind 'subckt' (pins p0..pn,
    model = PDK cell): kind and pin roles from the rule; extra pins kept in params['n2s_<role>']. Returns the number of
    converted devices (recurses into c.subckts)."""
    from ..netlist import Device  # noqa: F401  (type of the objects edited)
    used = _norm_pdk(pdk) or detect_pdk([d.model for d in c.devices if d.kind == "subckt"])
    n = 0
    for d in c.devices:
        if d.kind != "subckt":
            continue
        rule = rule_for(d.model, used) or rule_for(d.model)
        if rule is None:
            continue
        nets = list(d.pins.values())
        need = rule.min_pins or len(rule.pins)
        if not (need <= len(nets) <= len(rule.pins)):
            continue
        ncore = _NCORE[rule.prim]
        roles = rule.pins[:ncore]
        d.pins = dict(zip(roles, nets[:ncore]))
        for r, net in zip(rule.pins[ncore:], nets[ncore:]):
            d.params[f"n2s_{r}"] = net
        d.kind = rule.prim
        d.kind_source = "registry"
        n += 1
    for sub in (getattr(c, "subckts", None) or {}).values():
        if hasattr(sub, "devices"):
            n += convert_devices(sub, used)
    return n


__all__ = ["PDKS", "DeviceRule", "PDK_MAPS", "lookup", "detect_pdk", "rule_for", "to_primitive_spice",
           "convert_devices", "tokenize_line", "logical_lines", "drawing_name"]
