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
    bbs = [d.name for d in c.devices if d.kind == "blackbox"]
    return {"id": cid or path.stem, "source": "r6", "caption": None, "circuit": c, "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "blackboxes": bbs}


def _keep_bare_models(c, text: str):
    """A passive written 'C1 a b cap' carries a bare kind word that the canonical form drops (it adds no meaning);
    keep the source token (attribute `bare_model`) so the drawing netlists the same text as the input."""
    import re
    toks = {}
    for ln in text.splitlines():
        t = ln.split()
        if len(t) >= 4 and re.match(r"^[RrCcLl]", t[0]) and "=" not in t[3]:
            toks[t[0].lower()] = t[3]
    for d in c.devices:
        if d.kind not in ("res", "cap", "ind"):
            continue
        if (d.params or {}).get("value") or getattr(d, "model", None):
            continue
        tok = toks.get(d.name.split("/")[-1].lower())
        if tok:
            d.bare_model = tok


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


__all__ = ["load_deck", "register_blackbox_symbols", "MACRO_PORTS", "model_name"]
