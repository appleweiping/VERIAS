"""Round-7 benchmark construction: circuit type, complexity, topology hashing, leak-free input netlists, splits.

The benchmark pairs a netlist with its official drawing. For the analog-canvas Gallery redraws of dataset figures,
the input netlist is generated from the official drawing's own connectivity (so names and devices correspond
exactly), then canonicalised so it carries no layout information: card order is shuffled with a per-circuit seed
and automatically generated net names (net12, N_5, ...) are renamed. Figure names (M1, Vin, VB1, ...) are kept,
as a designer's netlist would have them.
"""
from __future__ import annotations

import hashlib
import random
import re
from collections import Counter

import networkx as nx

# ----------------------------------------------------------------------------- type
# Ordered: the first matching rule wins. Patterns are matched on the lower-cased figure title.
TYPE_RULES: list[tuple[str, str]] = [
    ("small_signal_model", r"small[- ]signal|hybrid[- ]pi|\bt[- ]model\b|noise model|ac equivalent|equivalent circuit|"
                           r"\bmodel of\b|\bmodel with\b|midband .* model|incremental model"),
    ("comparator", r"comparator|sense amp|strongarm|strong-arm|preamp \+ latch"),
    ("rf", r"\blna\b|low[- ]noise amp|mixer|gilbert|\brf\b|tuned|\bbalun\b|power amplifier|\bpa\b|class[- ]e\b|"
           r"class[- ]f\b|inductive(ly)? degenerat|\brfc\b|matching network|transformer"),
    ("oscillator", r"oscillat|\bvco\b|colpitts|hartley|ring osc|crystal|relaxation|astable|multivibrator|\bpll\b|"
                   r"delay cell|delay stage"),
    ("data_converter", r"\bdac\b|\badc\b|sample[- ]and[- ]hold|track[- ]and[- ]hold|\bs/h\b|\bt/h\b|\bsar\b|"
                       r"flash|quantizer|sampler|sampling switch|bootstrapped switch|hold capacitor"),
    ("switched_capacitor", r"switched[- ]capacitor|\bsc (integrator|amplifier|filter)|charge[- ]redistribution"),
    ("reference_bias", r"bandgap|band-gap|reference|\bptat\b|\bctat\b|beta[- ]multiplier|vgs[- ]multiplier|vbe[- ]multiplier|"
                       r"self[- ]bias(ed)? current|bias(ing)? (circuit|network|generator|cell)|constant[- ]gm bias|"
                       r"supply[- ]independent"),
    ("power", r"\bldo\b|regulator|buck|boost converter|charge pump|rectifier|dc[- ]dc|converter|gate driver|"
              r"output driver|inverter bridge|power (stage|switch)"),
    ("current_mirror", r"current mirror|wilson|widlar|cascode mirror|current source|current sink|current steering"),
    ("filter", r"filter|biquad|\bgic\b|gyrator|active inductor|integrator|differentiator|notch|band[- ]?pass|"
               r"low[- ]?pass|high[- ]?pass"),
    ("logic", r"\bnand\b|\bnor\b|\bxor\b|flip[- ]flop|\bd latch|\bsr latch|\brs latch|logic|dynamic gate|"
              r"\binverter\b(?!.*amplif)|buffer chain|level shifter|schmitt|chopper|clock|\bcml\b|tspc|divide[- ]by|"
              r"\bmux\b|\blatch\b|precharge|sram|timer|function generator"),
    ("amplifier", r"amplif|op[- ]?amp|\bota\b|stage|follower|cascode|differential pair|diff pair|gain|"
                  r"transconductor|\bcs\b|\bce\b|\bcg\b|\bcb\b|telescopic|folded|miller|cmfb|feedback|push[- ]pull|"
                  r"class[- ]?a?b\b|input stage|output stage|current buffer|common[- ]gate|common[- ]source|"
                  r"diode[- ]connected|\bpair\b"),
]
TYPES = [t for t, _ in TYPE_RULES] + ["other"]


def classify_type(title: str) -> str:
    t = (title or "").lower()
    for typ, pat in TYPE_RULES:
        if re.search(pat, t):
            return typ
    return "other"


# ----------------------------------------------------------------------------- complexity
TIERS = (("simple", 10), ("medium", 25), ("complex", 10 ** 9))


def complexity(n_devices: int) -> str:
    for name, hi in TIERS:
        if n_devices <= hi:
            return name
    return "complex"


# ----------------------------------------------------------------------------- topology hash
GROUND_EXACT = {"0", "gnd", "gnd!", "ground"}


def _net_class(net: str, ports: set[str]) -> str:
    from .netlist import is_ground_by_name, is_supply_by_name
    n = (net or "").lower()
    if n in GROUND_EXACT:
        return "gnd"
    if is_ground_by_name(n):
        return "vss"
    if is_supply_by_name(n):
        return "vdd"
    return "port" if net in ports else "sig"


def _role(kind: str, role: str) -> str:
    if kind in ("nmos", "pmos") and role in ("d", "s"):
        return "ds"
    if kind in ("res", "cap", "ind", "switch"):
        return "t"
    return role


ACTIVE = {"nmos", "pmos", "npn", "pnp", "subckt", "opamp", "switch", "diode", "vcvs", "vccs", "cccs", "ccvs"}


def device_net_graph(circuit, skeleton: bool = False, use_ports: bool = False) -> nx.Graph:
    """Anonymous bipartite device-net graph (names dropped). With `skeleton`, passives and independent sources are
    removed first (their nets kept), so variants that differ only in R/C/L loads or bias sources collide."""
    g = nx.Graph()
    ports = set(getattr(circuit, "ports", []) or []) if use_ports else set()
    for i, d in enumerate(circuit.devices):
        kind = d.kind
        if skeleton and kind not in ACTIVE:
            continue
        dn = ("d", i)
        g.add_node(dn, lab=f"D:{kind}")
        for role, net in d.pins.items():
            if kind in ("nmos", "pmos") and role == "b":
                continue  # bulk is drawn inconsistently across sources; ignore for hashing
            nn = ("n", net)
            if nn not in g:
                g.add_node(nn, lab=f"N:{_net_class(net, ports)}")
            lab = _role(kind, role)
            if g.has_edge(dn, nn):
                g.edges[dn, nn]["lab"] = "+".join(sorted(g.edges[dn, nn]["lab"].split("+") + [lab]))
            else:
                g.add_edge(dn, nn, lab=lab)
    # drop nets left without devices (skeleton)
    g.remove_nodes_from([n for n in list(g) if n[0] == "n" and g.degree(n) == 0])
    return g


def topo_hash(circuit, skeleton: bool = False) -> str:
    g = device_net_graph(circuit, skeleton=skeleton)
    if g.number_of_nodes() == 0:
        return "empty"
    return nx.weisfeiler_lehman_graph_hash(g, node_attr="lab", edge_attr="lab", iterations=4, digest_size=12)


# ----------------------------------------------------------------------------- leak-free input netlist
AUTO_NET = re.compile(r"^(net\d+|n_?\d+|_net\d*|\d+|node\d+|x\d+_\d+|net-[0-9a-f]+)$", re.I)


def canonical_input(circuit, seed_key: str) -> tuple[str, dict]:
    """SPICE text for the generation input: shuffled cards, auto-generated net names renamed n1, n2, ...
    (numbered in a seeded random order, not in drawing order). Returns (text, rename map)."""
    from .netlist import Circuit, Device

    rng = random.Random(int(hashlib.sha256(seed_key.encode()).hexdigest()[:12], 16))
    nets = sorted({n for d in circuit.devices for n in d.pins.values()})
    auto = [n for n in nets if AUTO_NET.match(n) and n not in GROUND_EXACT and n != "0"]
    rng.shuffle(auto)
    taken = {n.lower() for n in nets}
    ren: dict[str, str] = {}
    k = 1
    for n in auto:
        while f"n{k}" in taken:
            k += 1
        ren[n] = f"n{k}"
        taken.add(f"n{k}")
        k += 1
    devs = [Device(d.name, d.kind, {r: ren.get(n, n) for r, n in d.pins.items()}, d.model, dict(d.params))
            for d in circuit.devices]
    rng.shuffle(devs)
    c2 = Circuit(circuit.name, devs, [ren.get(p, p) for p in (circuit.ports or [])])
    return c2.to_spice(), ren


# ----------------------------------------------------------------------------- split
def assign_splits(items: list[dict], fractions=(("dev", 0.4), ("val", 0.2), ("test", 0.4)), seed: int = 7) -> dict:
    """Family-disjoint stratified split.

    items: dicts with 'id', 'family' (all members of a family go to the same split), 'stratum' (e.g.
    dataset|complexity) and optionally 'allowed' (splits this item may go to, e.g. {'dev', 'val'} for circuits seen
    in earlier rounds; a family may only go where all its members are allowed). Families are assigned greedily,
    largest first, to the allowed split whose share of each touched stratum is furthest below its target.
    Returns id -> split.
    """
    rng = random.Random(seed)
    fam: dict[str, list[dict]] = {}
    for it in items:
        fam.setdefault(it["family"], []).append(it)
    fams = list(fam.items())
    rng.shuffle(fams)
    fams.sort(key=lambda kv: -len(kv[1]))
    names = [n for n, _ in fractions]
    target = dict(fractions)
    strata_tot = Counter(it["stratum"] for it in items)
    have: dict[tuple[str, str], int] = Counter()
    out: dict[str, str] = {}
    for _f, members in fams:
        sc = Counter(m["stratum"] for m in members)

        def deficit(s):
            return sum(cnt * (target[s] - have[(s, st)] / max(1, strata_tot[st])) for st, cnt in sc.items())

        allowed = set(names)
        for m in members:
            allowed &= set(m.get("allowed") or names)
        cands = [s for s in names if s in allowed] or [names[0]]
        best = max(cands, key=lambda s: (deficit(s), -names.index(s)))
        for m in members:
            out[m["id"]] = best
            have[(best, m["stratum"])] += 1
    return out


# ----------------------------------------------------------------------------- loading designer decks
def load_design(text: str, name: str = "circuit", flatten: bool = True):
    """Parse a deck whose design is either at the top level or in the LAST .subckt (ALIGN / round-6 inputs:
    `.subckt <cell> <ports> ... .ends` with no instance). Hierarchy below the top is flattened when `flatten`;
    the definitions stay available in `circuit.subckts` either way."""
    from .netlist import Circuit, flatten_circuit, parse_netlist

    c = parse_netlist(text, name, flatten=False)
    if not c.devices and c.subckts:
        top_name = list(c.subckts)[-1]
        sub = c.subckts[top_name]
        others = {k: v for k, v in c.subckts.items() if k != top_name}
        c = Circuit(name=top_name, devices=list(sub.devices), ports=list(sub.ports), subckts=others,
                    couplings=list(sub.couplings), params=dict(sub.params))
    if flatten and any(d.kind == "subckt" and d.model in c.subckts for d in c.devices):
        subs = c.subckts
        c = flatten_circuit(c)
        c.subckts = subs
    return c


# ----------------------------------------------------------------------------- leak-free deck from an original netlist
_CANVAS_AUTO = re.compile(r"^net\d+$", re.I)


def canonical_deck(text: str, seed_key: str, top: str | None = None) -> tuple[str, dict, str]:
    """Keep the original deck (models, parameters, sub-circuit definitions, hierarchy) and remove layout hints
    from the top cell only: shuffle its device cards (seeded per pair) and rename auto-generated nets (netN, as the
    analog-canvas netlister names unnamed nets) to n1, n2, ... numbered in a seeded random order.
    Returns (deck text, net rename map, top cell name)."""
    from .netlist import _join_continuations

    rng = random.Random(int(hashlib.sha256(seed_key.encode()).hexdigest()[:12], 16))
    lines = _join_continuations(text)
    blocks = [i for i, l in enumerate(lines) if l.split() and l.split()[0].lower() == ".subckt"]
    if not blocks:
        raise ValueError("no .subckt block")
    names = [lines[i].split()[1] for i in blocks]
    if top is None:
        top = "dut" if "dut" in names else names[-1]
    start = blocks[names.index(top)]
    end = next(i for i in range(start + 1, len(lines)) if lines[i].split() and lines[i].split()[0].lower() == ".ends")
    head, body, tail = lines[:start + 1], lines[start + 1:end], lines[end:]
    dots = [l for l in body if l.startswith(".")]
    cards = [l for l in body if not l.startswith(".")]
    toks = {t for l in cards for t in l.split()[1:] if _CANVAS_AUTO.match(t)}
    auto = sorted(toks)
    rng.shuffle(auto)
    taken = {t.lower() for l in lines for t in l.split()}
    ren, k = {}, 1
    for n in auto:
        while f"n{k}" in taken:
            k += 1
        ren[n] = f"n{k}"
        taken.add(f"n{k}")
        k += 1
    cards = [" ".join([l.split()[0]] + [ren.get(t, t) for t in l.split()[1:]]) for l in cards]
    rng.shuffle(cards)
    out = head + dots + cards + tail
    return "\n".join(out) + "\n.end\n", ren, top


def align_reference(ref, circuit, ren: dict):
    """Rename the reference drawing's nets (auto-net map) and devices (to the deck's card names) so that the
    reference and the generation input share names. A drawing device D matches the card named D, XD, MD, QD, ...
    whose nets contain D's pin nets. Returns (aligned Drawing, name map ref->card, unmatched ref devices)."""
    import copy

    from .drawing import Drawing

    dr = Drawing.from_dict(copy.deepcopy(ref.to_dict()))
    for d in dr.devices.values():
        for p in d.pins.values():
            p.net = ren.get(p.net, p.net)
    for w in dr.wires:
        w.net = ren.get(w.net, w.net)
    dr.junctions = [(x, y, ren.get(n, n)) for x, y, n in dr.junctions]
    for lab in dr.labels:
        lab.net = ren.get(lab.net, lab.net)
    cards = {c.name.lower(): c for c in circuit.devices}
    used, nmap, unmatched = set(), {}, []
    for d in list(dr.devices.values()):
        want = {p.net.lower() for p in d.pins.values() if p.net}
        hit = None
        for cand in (d.name, "X" + d.name, "M" + d.name, "Q" + d.name, "J" + d.name, "D" + d.name, "R" + d.name,
                     "C" + d.name, "L" + d.name, "V" + d.name, "I" + d.name, "E" + d.name, "G" + d.name,
                     "F" + d.name, "H" + d.name, "S" + d.name):
            c = cards.get(cand.lower())
            if c is not None and c.name not in used and want <= {n.lower() for n in c.pins.values()}:
                hit = c
                break
        if hit is None:
            unmatched.append(d.name)
            continue
        used.add(hit.name)
        nmap[d.name] = hit.name
    devs = {}
    for old, d in dr.devices.items():
        if old in nmap:
            d.name = nmap[old]
        devs[d.name] = d
    dr.devices = devs
    return dr, nmap, unmatched


SKELETON_MIN_ACTIVE = 4


def n_active(circuit) -> int:
    return sum(1 for d in circuit.devices if d.kind in ACTIVE)


def family_key(circuit) -> tuple[str, str]:
    """(family hash, kind). Circuits with >= SKELETON_MIN_ACTIVE active devices are grouped by their skeleton
    (passive/bias variants of one topology share a family); smaller circuits by exact topology, because their
    skeletons are too generic (every single-transistor stage would collapse into one family)."""
    if n_active(circuit) >= SKELETON_MIN_ACTIVE:
        return topo_hash(circuit, skeleton=True), "skeleton"
    return topo_hash(circuit), "exact"


def assign_splits_stable(items: list[dict], fractions=(("dev", 0.4), ("val", 0.2), ("test", 0.4)),
                         salt: str = "n2s-r7-split-v1") -> dict:
    """Stable family-disjoint split: a family's split depends only on sha256(salt + family), so adding or removing
    other data never moves it. Families with any member restricted by 'allowed' (circuits seen in earlier rounds)
    are re-drawn into the allowed splits by the same hash. Returns id -> split."""
    fam_allowed: dict[str, set] = {}
    names = [n for n, _ in fractions]
    for it in items:
        al = set(it.get("allowed") or names)
        fam_allowed[it["family"]] = fam_allowed.get(it["family"], set(names)) & al
    out = {}
    cache: dict[str, str] = {}
    for it in items:
        f = it["family"]
        if f not in cache:
            u = int(hashlib.sha256((salt + "|" + f).encode()).hexdigest()[:15], 16) / 16 ** 15
            allowed = [n for n in names if n in fam_allowed[f]] or [names[0]]
            fr = [(n, p) for n, p in fractions if n in allowed]
            tot = sum(p for _, p in fr)
            acc, pick = 0.0, fr[-1][0]
            for n, p in fr:
                acc += p / tot
                if u < acc:
                    pick = n
                    break
            cache[f] = pick
        out[it["id"]] = cache[f]
    return out
