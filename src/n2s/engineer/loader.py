"""Input loader of the round-6 framework: the strict r3 front end with undefined subcircuits kept as black boxes.

An instance of a subcircuit that the deck never defines (a PDK passive called as X with a body or centre-tap pin,
an op-amp macro) is kept as ONE device of kind 'blackbox' with its positional pins (p0, p1, ...): it is drawn as a
symbol, netlisted as the same X line and checked like every other device. Nothing is guessed about its inside.
Known macros (MACRO_PORTS) get named pins on their symbol (amplifier triangle) - the device pins stay positional.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

MACRO_PORTS = {"opamp_se": ("inn", "inp", "out"), "opamp_fd": ("inn", "inp", "outn", "outp"), "amp1": ("in", "out")}


def load_deck(path, cid: str | None = None, top: str | None = None) -> dict:
    from ..netlist import parse_top
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    c = parse_top(text, top or path.stem, top=top, profile="r3", title=False, file=str(path), base_dir=path.parent,
                  allow_blackbox=True)
    c.name = "cell_" + hashlib.sha256(path.stem.encode()).hexdigest()[:8]
    _keep_bare_models(c, text)
    keep_port_spelling(c, text)
    bbs = [d.name for d in c.devices if d.kind == "blackbox"]
    return {"id": cid or path.stem, "source": "r6", "caption": None, "circuit": c, "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "blackboxes": bbs}


def _keep_bare_models(c, text: str, cell: str | None = None):
    """The canonical form drops a model token that only restates the device kind ('C1 a b cap', 'M0 d g s b nmos4',
    'Q0 c b e 0 npn'): it adds no meaning, but a drawing must netlist the same text as the input (Netgen compares
    device classes by that word). The source token is kept as the attribute `bare_model`.
    Tokens are read per definition block (`.subckt NAME` ... `.ends`, top level = None): with `cell` (one cell of a
    hierarchical design, n2s.engineer.design) the device is looked up in that block only; otherwise a device name that
    occurs in several blocks is used only if every block writes the same tokens."""
    import re
    joined = re.sub(r"\n\+\s*", " ", text)
    toks = {}                                   # local device name -> {block: positional tokens}
    block = None
    for ln in joined.splitlines():
        t = ln.split()
        if not t:
            continue
        if t[0].lower() == ".subckt" and len(t) > 1:
            block = t[1].lower()
            continue
        if t[0].lower() == ".ends":
            block = None
            continue
        if not re.match(r"^[RrCcLlMmQqDd]", t[0]):
            continue
        pos = []
        for x in t[1:]:
            if "=" in x:
                break
            pos.append(x)
        toks.setdefault(t[0].lower(), {})[block] = pos
    for d in c.devices:
        if d.kind not in ("res", "cap", "ind", "nmos", "pmos", "npn", "pnp", "diode"):
            continue
        if d.kind in ("res", "cap", "ind") and (d.params or {}).get("value"):
            continue
        if model_name(d):
            continue
        by_block = toks.get(d.name.split("/")[-1].lower()) or {}
        if cell is not None:
            pos = by_block.get(cell.lower())
        else:
            cands = {tuple(v[len(d.pins):len(d.pins) + 1]) for v in by_block.values()}
            pos = next(iter(by_block.values())) if len(cands) == 1 else None
        if pos and len(pos) > len(d.pins):
            d.bare_model = pos[len(d.pins)]


def keep_port_spelling(c, text: str, cell: str | None = None):
    """The canonical form spells a ground alias port ('gnd', 'GND') as '0'. A drawing must keep the interface exactly
    as written, so the source spelling of each port is kept as `c.port_spelling` {canonical: source} (used by the
    xschem writer). The header is the `.subckt` line of `cell`, else the one whose ports align with c.ports."""
    import re
    from ..netlist import is_ground_by_name
    ports = list(getattr(c, "ports", None) or [])
    heads = []
    for m in re.finditer(r"(?im)^\s*\.subckt\s+(\S+)([^\n]*)$", re.sub(r"\n\+\s*", " ", text)):
        heads.append((m.group(1), [t for t in m.group(2).split() if "=" not in t]))
    cands = [h for h in heads if cell is not None and h[0].lower() == cell.lower()] or heads
    best = None
    for name, hp in cands:
        if len(hp) == len(ports) and all(a == b or (a == "0" and is_ground_by_name(b)) for a, b in zip(ports, hp)):
            best = hp
            break
    c.port_spelling = {a: b for a, b in zip(ports, best or ports) if a != b}
    return c.port_spelling


def model_name(dev) -> str:
    m = getattr(dev, "model", None)
    return str(getattr(m, "text", m) or "")


def register_blackbox_symbols(c):
    """Cell symbols for black-box devices: named macro pins where known, else positional pins, as for any cell."""
    from ..realize import CELL_SYMBOLS
    from .cells import cell_symbol
    for d in c.devices:
        if d.kind != "blackbox":
            continue
        m = model_name(d)
        if not m or m in CELL_SYMBOLS:
            continue
        names = MACRO_PORTS.get(m.lower())
        roles = list(d.pins)
        if names and len(names) == len(roles):
            sym = cell_symbol(m, list(names))
            # pins are the device's positional roles (so read-back and checks see p0..pN); names are display text
            sym.pins = {r: sym.pins[n] for r, n in zip(roles, names)}
            sym.pin_labels = dict(zip(roles, names))
        else:
            sym = cell_symbol(m, roles)
        sym.port_order = roles
        sym.blackbox = True
        CELL_SYMBOLS[m] = sym
        from ..realize import CELL_NAMES_SIDE
        CELL_NAMES_SIDE.add(sym.name)


__all__ = ["load_deck", "register_blackbox_symbols", "MACRO_PORTS", "model_name"]
