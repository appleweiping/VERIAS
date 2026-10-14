"""SPICE reader for xschem netlists, for the NSX stage-2 tools (standalone; imports nothing from n2s).

Used by count.py (device/line counts, tiers) and dedup.py (isomorphism graphs). It is deliberately independent of
the method code: a small tokenizer, a block parser (.subckt/.ends, .control/.endc), a device-kind classifier by
element letter and model name, a hierarchy flattener and a device/pin/net graph builder.

Contents
- logical_lines(text)                    -> [(first_physical_line_no, line)] with '+' continuations joined
- tokenize(line)                         -> tokens; whitespace inside '...', "...", {...} and (...) is kept
- parse_netlist(text, top_hint=None)     -> dict(top=..., subckts=..., missing=..., n_physical=..., ...)
- device_kind(letter, model, subckts)    -> 'nmos' | 'pmos' | 'res' | 'cap' | 'ind' | 'dio' | 'npn' | 'pnp' | ...
- flatten(nl)                            -> (devices, problems); devices = [dict(path, kind, model, nodes, params)]
- PRIMITIVE_KINDS, SOURCE_KINDS
- circuit_graph(devices)                 -> networkx.Graph (device, pin and net nodes, attribute 'label')

Conventions
- Net and subcircuit names are compared case-insensitively (SPICE semantics); '0' and `.global` nets are global.
- A 0 V independent voltage source (xschem's ammeter) is a short: circuit_graph merges its two nets.
- Unknown black boxes (an X line whose subcircuit is neither defined in the netlist nor a recognised PDK device)
  get kind 'x:<model>' and are reported by the callers as `undefined_subckt`.
"""
from __future__ import annotations

import re

# ----------------------------------------------------------------------------------------------- tokens and lines


def logical_lines(text):
    """Join SPICE continuation lines ('+' in column 1). Returns [(line_no, text)] (1-based physical line numbers)."""
    out = []
    for i, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        s = raw.rstrip()
        if s.startswith("+") and out and not out[-1][1].lstrip().startswith("*"):
            out[-1] = (out[-1][0], out[-1][1] + " " + s[1:].strip())
        else:
            out.append((i, s))
    return out


def tokenize(line):
    """Split on whitespace outside quotes, braces and parentheses; re-join 'k = v' into 'k=v'."""
    toks = []
    buf = []
    quote = None
    depth_b = depth_p = 0
    for ch in line:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
            buf.append(ch)
            continue
        if ch == "{":
            depth_b += 1
        elif ch == "}":
            depth_b = max(0, depth_b - 1)
        elif ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p = max(0, depth_p - 1)
        if ch in " \t" and not depth_b and not depth_p:
            if buf:
                toks.append("".join(buf))
                buf = []
            continue
        buf.append(ch)
    if buf:
        toks.append("".join(buf))
    out = []
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == "=" and out and i + 1 < len(toks):
            out[-1] = out[-1] + "=" + toks[i + 1]
            i += 2
            continue
        if t.endswith("=") and t != "=" and i + 1 < len(toks):
            out.append(t + toks[i + 1])
            i += 2
            continue
        if t.startswith("=") and t != "=" and out:
            out[-1] = out[-1] + t
            i += 1
            continue
        out.append(t)
        i += 1
    return out


def _is_param(tok):
    return "=" in tok and not tok.startswith(("'", '"', "{", "("))


_NUM_RE = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?[a-zA-Z]*$")


def _is_number(tok):
    return bool(_NUM_RE.match(tok))


# ----------------------------------------------------------------------------------------------- device kinds

PRIMITIVE_KINDS = ("nmos", "pmos", "res", "cap", "ind", "dio", "npn", "pnp", "jfet")
SOURCE_KINDS = ("vsrc", "isrc", "ctrl", "bsrc")
MOS_KINDS = ("nmos", "pmos")

_CAP_RE = re.compile(r"cap|cmim|varactor|varicap|mim|mom", re.I)
_PMOS_RE = re.compile(r"pfet|pmos|pch(?![a-z])|^p(?:ch|mos)", re.I)
_NMOS_RE = re.compile(r"nfet|nmos|nch(?![a-z])|^n(?:ch|mos)", re.I)
_NPN_RE = re.compile(r"npn", re.I)
_PNP_RE = re.compile(r"pnp", re.I)
_RES_RE = re.compile(r"(^|_)res|rsil|rppd|rhigh|xhigh_po|high_po|(^|_)r(poly|ndiff|pdiff|well)|^[pn]tap1$|"
                     r"^(nplus|pplus)_[us]|polyf_|^nwell$|^rm[123]$|^tm\d+k$", re.I)
_DIO_RE = re.compile(r"diode|dantenna|dpantenna|schottky|(^|_)esd(?!_[np]fet)|^d(n|p)well", re.I)
_IND_RE = re.compile(r"(^|_)ind(uctor)?(\d|_|$)", re.I)


def model_kind(model):
    """Device kind of a model or subcircuit name (PDK naming patterns; None when unknown)."""
    m = (model or "").strip().lower()
    if not m:
        return None
    if _CAP_RE.search(m):
        return "cap"
    if _PMOS_RE.search(m):
        return "pmos"
    if _NMOS_RE.search(m):
        return "nmos"
    if _NPN_RE.search(m):
        return "npn"
    if _PNP_RE.search(m):
        return "pnp"
    if _RES_RE.search(m):
        return "res"
    if _DIO_RE.search(m):
        return "dio"
    if _IND_RE.search(m):
        return "ind"
    return None


def device_kind(letter, model, subckts=None):
    """Kind of one netlist element. `subckts` = names of subcircuits defined in the netlist (lower case)."""
    L = letter.upper()
    m = (model or "").lower()
    if L == "X":
        if subckts is not None and m in subckts:
            return "sub"
        return model_kind(m) or ("x:" + m)
    if L == "M":
        k = model_kind(m)
        return k if k in MOS_KINDS else ("pmos" if m.startswith("p") else "nmos")
    if L == "R":
        return "res"
    if L == "C":
        return "cap"
    if L == "L":
        return "ind"
    if L == "D":
        return "dio"
    if L == "Q":
        return "pnp" if "pnp" in m else "npn"
    if L == "J":
        return "jfet"
    if L == "V":
        return "vsrc"
    if L == "I":
        return "isrc"
    if L in "EFGH":
        return "ctrl"
    if L == "B":
        return "bsrc"
    if L in "SW":
        return "sw"
    if L == "K":
        return "coupling"
    if L in "TOU":
        return "tline"
    return "other:" + L


# ----------------------------------------------------------------------------------------------- parsing


def parse_device(toks, line_no):
    """One element line. Nodes and model come from the positional tokens before the first `k=v` token (so a
    malformed parameter value cannot shift the model name); sources keep all their tokens as the value."""
    name = toks[0]
    letter = name[0].upper()
    rest = toks[1:]
    first_param = next((i for i, t in enumerate(rest) if _is_param(t)), len(rest))
    pos = rest[:first_param] if letter not in "VIEFGHBK" else [t for t in rest if not _is_param(t)]
    params = {}
    for t in rest:
        if _is_param(t):
            k, v = t.split("=", 1)
            params[k.lower()] = v
    model = None
    value = None
    if letter == "M":
        nodes, model = (pos[:4], pos[4]) if len(pos) >= 5 else (pos[:-1], pos[-1] if pos else None)
    elif letter == "X":
        nodes, model = (pos[:-1], pos[-1]) if pos else ([], None)
    elif letter in "RCL":
        nodes = pos[:2]
        value = pos[2] if len(pos) > 2 else None
        model = pos[3] if len(pos) > 3 and not _is_number(pos[3]) else (value if value and not _is_number(value)
                                                                         else None)
    elif letter == "D":
        nodes, model = pos[:2], (pos[2] if len(pos) > 2 else None)
    elif letter == "Q":
        if len(pos) >= 5 and not _is_number(pos[4]):
            nodes, model = pos[:4], pos[4]
        else:
            nodes, model = pos[:3], (pos[3] if len(pos) > 3 else None)
    elif letter == "J":
        nodes, model = pos[:3], (pos[3] if len(pos) > 3 else None)
    elif letter in "VIB":
        nodes = pos[:2]
        value = " ".join(rest[2:]) if len(rest) > 2 else ""
    elif letter in "EG":
        nodes = pos[:4] if not (len(pos) > 2 and pos[2].lower().startswith("poly")) else pos[:2]
        value = " ".join(rest[len(nodes):])
    elif letter in "FH":
        nodes = pos[:2]
        value = " ".join(rest[2:])
    elif letter == "S":
        nodes, model = pos[:4], (pos[4] if len(pos) > 4 else None)
    elif letter == "W":
        nodes, model = pos[:2], (pos[3] if len(pos) > 3 else None)
    elif letter == "K":
        nodes = []
        value = " ".join(rest)
    elif letter in "TO":
        nodes = pos[:4]
    else:
        nodes, model = (pos[:-1], pos[-1]) if pos else ([], None)
    return dict(name=name, letter=letter, nodes=nodes, model=model, value=value, params=params, line=line_no)


def parse_netlist(text, top_hint=None):
    """Parse an xschem SPICE netlist (simulation or LVS mode).

    Returns dict(top=dict(name, ports, devices, is_subckt), subckts={lower name: dict(name, ports, params, devices)},
    globals=set, missing=[str], pininfo={port: dir}, iopins={port: dir}, directives=Counter-like dict,
    n_physical, n_logical, n_comment, n_blank, n_control_lines, end_seen, malformed_lines=[line numbers of lines
    that are not element lines: first token with '=' or not starting with a letter], unbalanced_quote_lines=[...]).
    Simulation mode: the top cell's device lines are outside any .subckt (xschem writes '**.subckt' as a comment).
    LVS mode: the top cell is a real .subckt; it is the one named `top_hint`, else the only one not instantiated.
    """
    phys = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    n_physical = len(phys) - (1 if phys and phys[-1] == "" else 0)
    outside = dict(name=None, ports=[], params={}, devices=[], is_subckt=False)
    subckts = {}
    cur = outside
    in_control = False
    globals_ = {"0"}
    missing = []
    pininfo = {}
    iopins = {}
    directives = {}
    malformed = []
    unbalanced = []
    n_logical = n_comment = n_blank = n_control = 0
    end_seen = False
    for ln, line in logical_lines(text):
        s = line.strip()
        if not s:
            n_blank += 1
            continue
        n_logical += 1
        low = s.lower()
        if in_control:
            n_control += 1
            if low.startswith(".endc"):
                in_control = False
            continue
        if s.startswith("*"):
            n_comment += 1
            m = re.match(r"^\*\*\.subckt\s+(\S+)(.*)$", s, re.I)
            if m and outside["name"] is None:
                outside["name"] = m.group(1)
                outside["ports"] = [t for t in tokenize(m.group(2)) if not _is_param(t)]
            if "IS MISSING" in s:
                mm = re.match(r"^\*\s*(\S+)\s+-\s+(\S+)\s+IS MISSING", s)
                missing.append(mm.group(2) if mm else s[:80])
            m2 = re.match(r"^\*\.PININFO\s+(.*)$", s, re.I)
            if m2:
                for t in m2.group(1).split():
                    if ":" in t:
                        p, d = t.rsplit(":", 1)
                        pininfo[p] = d
            m3 = re.match(r"^\*\.(ipin|opin|iopin)\s+(\S+)", s, re.I)
            if m3:
                iopins[m3.group(2)] = m3.group(1).lower()
            continue
        if low.startswith(".control"):
            in_control = True
            n_control += 1
            continue
        if low.startswith(".subckt"):
            toks = tokenize(s)[1:]
            if not toks:
                continue
            name = toks[0]
            ports, params = [], {}
            seen_params = False
            for t in toks[1:]:
                if t.lower() == "params:":
                    seen_params = True
                    continue
                if _is_param(t):
                    k, v = t.split("=", 1)
                    params[k.lower()] = v
                elif not seen_params:
                    ports.append(t)
            cur = subckts.setdefault(name.lower(), dict(name=name, ports=ports, params=params, devices=[],
                                                        is_subckt=True))
            continue
        if low.startswith(".ends"):
            cur = outside
            continue
        if low.startswith(".global"):
            globals_.update(t.lower() for t in tokenize(s)[1:])
            continue
        if re.match(r"^\.end\b", low):
            end_seen = True
            break
        if s.startswith("."):
            d = low.split()[0]
            directives[d] = directives.get(d, 0) + 1
            continue
        if s.count("'") % 2 or s.count('"') % 2:
            unbalanced.append(ln)
        toks = tokenize(s)
        if toks:
            if "=" in toks[0] or not re.match(r"^[A-Za-z]", toks[0]):
                malformed.append(ln)  # e.g. a symbol format with a raw newline: 'l=0.13u' on a line of its own
                continue
            cur["devices"].append(parse_device(toks, ln))
    # top cell
    if outside["devices"] or not subckts:
        top = outside
    else:
        instantiated = set()
        for sc in subckts.values():
            for d in sc["devices"]:
                if d["letter"] == "X" and d["model"]:
                    instantiated.add(d["model"].lower())
        roots = [k for k in subckts if k not in instantiated]
        if top_hint and top_hint.lower() in subckts:
            top = subckts[top_hint.lower()]
        elif len(roots) == 1:
            top = subckts[roots[0]]
        else:
            top = outside
    return dict(top=top, subckts=subckts, globals=globals_, missing=missing, pininfo=pininfo, iopins=iopins,
                directives=directives, n_physical=n_physical, n_logical=n_logical, n_comment=n_comment,
                n_blank=n_blank, n_control_lines=n_control, end_seen=end_seen, malformed_lines=malformed,
                unbalanced_quote_lines=unbalanced)


# ----------------------------------------------------------------------------------------------- flattening


def flatten(nl, max_depth=40):
    """Flatten the top cell through locally defined subcircuits.

    Returns (devices, info): devices = [dict(path, kind, model, nodes, params, value)], nodes are flattened net
    names (lower case; internal nets prefixed with the instance path); info = dict(depth, n_sub_inst,
    port_mismatch=[...], cycle=bool)."""
    subs = nl["subckts"]
    globals_ = nl["globals"]
    out = []
    info = dict(depth=0, n_sub_inst=0, port_mismatch=[], cycle=False)

    def rec(block, prefix, netmap, depth, stack):
        info["depth"] = max(info["depth"], depth)
        for d in block["devices"]:
            nodes = []
            for n in d["nodes"]:
                ln = n.lower()
                if ln in netmap:
                    nodes.append(netmap[ln])
                elif ln in globals_:
                    nodes.append(ln)
                else:
                    nodes.append(prefix + ln)
            kind = device_kind(d["letter"], d["model"], subs)
            if kind == "sub":
                sc = subs[d["model"].lower()]
                info["n_sub_inst"] += 1
                key = d["model"].lower()
                if key in stack or depth >= max_depth:
                    info["cycle"] = True
                    continue
                if len(nodes) != len(sc["ports"]):
                    info["port_mismatch"].append(f"{prefix}{d['name']}:{len(nodes)}/{len(sc['ports'])}")
                newmap = {p.lower(): nodes[i] for i, p in enumerate(sc["ports"]) if i < len(nodes)}
                rec(sc, prefix + d["name"].lower() + "/", newmap, depth + 1, stack | {key})
            else:
                out.append(dict(path=prefix + d["name"].lower(), kind=kind, model=d["model"], nodes=nodes,
                                params=d["params"], value=d["value"]))

    top = nl["top"]
    rec(top, "", {}, 0, frozenset([top["name"].lower()]) if top.get("name") and top.get("is_subckt") else frozenset())
    return out, info


# ----------------------------------------------------------------------------------------------- graphs

ROLES = {
    "nmos": ("ds", "g", "ds", "b"), "pmos": ("ds", "g", "ds", "b"), "jfet": ("ds", "g", "ds"),
    "res": ("p", "p", "b"), "cap": ("p", "p", "b"), "ind": ("p", "p"), "dio": ("a", "k", "b"),
    "npn": ("c", "b", "e", "s"), "pnp": ("c", "b", "e", "s"), "vsrc": ("+", "-"), "isrc": ("+", "-"),
}


def is_zero_vsource(dev):
    """xschem ammeter / measurement short: an independent V source with a 0 (or empty) DC value."""
    if dev["kind"] != "vsrc":
        return False
    v = (dev.get("value") or "").strip().lower()
    v = re.sub(r"^dc\s+", "", v)
    if v in ("", "0", "0v", "0.0", "dc"):
        return True
    return bool(re.match(r"^0(\.0*)?\s*(v)?\s*$", v))


def circuit_graph(devices, merge_parallel=True):
    """Device/pin/net graph with node attribute 'label' (device: kind; pin: terminal role; net: 'net').

    MOS drain and source share the role 'ds' (so a D/S swap is an automorphism); 0 V sources are shorts (their nets
    are merged). Unknown black boxes keep their model in the label ('x:<model>').
    merge_parallel: devices of the same kind whose terminals connect to the same nets with the same roles (parallel
    twins, e.g. a unit-capacitor array or a multi-device mirror leg) become one device node labelled
    '<kind>*<count>'. Twins are interchangeable, so two circuits are isomorphic exactly when their merged graphs are;
    the merge only removes the symmetry that makes VF2 slow. Requires networkx."""
    import networkx as nx

    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            parent[a] = parent.get(parent[a], parent[a])
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for d in devices:
        if is_zero_vsource(d) and len(d["nodes"]) == 2:
            union(d["nodes"][0], d["nodes"][1])
    def roles_of(d):
        roles = ROLES.get(d["kind"], ())
        return [roles[j] if j < len(roles) else f"t{j}" for j in range(len(d["nodes"]))]

    groups = {}  # twin signature -> (first device index, count)
    order = []
    for i, d in enumerate(devices):
        if is_zero_vsource(d):
            continue
        if merge_parallel:
            key = (d["kind"], tuple(sorted(zip(roles_of(d), (find(n) for n in d["nodes"])))))
        else:
            key = i
        if key in groups:
            groups[key][1] += 1
        else:
            groups[key] = [i, 1]
            order.append(key)
    G = nx.Graph()
    for key in order:
        i, cnt = groups[key]
        d = devices[i]
        dn = ("d", i)
        G.add_node(dn, label=d["kind"] if cnt == 1 else f"{d['kind']}*{cnt}", kind=d["kind"], count=cnt)
        for j, (role, n) in enumerate(zip(roles_of(d), d["nodes"])):
            pn = ("p", i, j)
            nn = ("n", find(n))
            G.add_node(pn, label=role)
            G.add_node(nn, label="net")
            G.add_edge(dn, pn)
            G.add_edge(pn, nn)
    return G
