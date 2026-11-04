"""SPICE writer (WP-E; I7 §4.5 "Emission"). Property: parse(write_spice(c)) == c, attribute-exact and with
identical names (randomized round trip over the grammar table, tests/round3/test_EDA_spice_roundtrip.py).
Circuit.to_spice() becomes an alias of write_spice (netlist.py, WP-A); the round-2 prompt text stays available,
byte-identical, as netlist.topology_view (WP-A).

Order of emission: title, *n2s: pragmas (version, source sha256, name map), .global, .option (applied), .temp,
.param (raw), .model (raw); .subckt definitions (black boxes; kept hierarchy when hierarchical); devices with original
letter/prefix, nodes, model, raw parameters, references, K, B expressions; kept-verbatim testbench lines in their
original order; .end.

Works on both IR generations (profile r2 / r3, ROUND3_ACCEPTANCE K3): Device.model / params may be round-2 strings or
Canon records (their raw text is emitted), `params_raw` (round 3) is authoritative when present except for explicit
flattened local bindings: these emit their effective value, with original expression/scope kept on the source IR.
Globally resolvable expressions remain adjustable and retain their original text. Keys that are not
SPICE parameters are never written: 'inst' (round-2 extract's helper id), 'ctrl' (an F/H relation, written as the
control-source token). Model tokens that only restate the kind (Spectre 'resistor', 'vsource', ...; semantics.BARE_MODELS)
are not written on R/C/L/V/I/E/G/F/H lines, where SPICE would read them as a value.

Reading back: `read_spice(text, name, **kw)` = netlist.parse_netlist + names.restore of the '*n2s:map' pragmas (until
the front end applies them itself, request EDA_to_WP-A).
"""
from __future__ import annotations

import hashlib
import inspect

from . import names as N

VALUE_FIRST = ("res", "cap", "ind")
SOURCE_KINDS = ("vsrc", "isrc")
CTRL_KINDS = ("cccs", "ccvs")
VC_KINDS = ("vcvs", "vccs")
NON_SPICE_KEYS = frozenset({"inst", "ctrl", "value"})
# round-2 read_asc keeps LTspice's raw attribute texts under these keys; they are written verbatim, not as k=v
RAW_TEXT_KEYS = ("value2", "spiceline", "spiceline2")
_BARE = {"nmos": {"nmos", "pmos", "nmos4", "pmos4", "nmos3", "pmos3"},
         "pmos": {"nmos", "pmos", "nmos4", "pmos4", "nmos3", "pmos3"},
         "npn": {"npn", "pnp"}, "pnp": {"npn", "pnp"}, "diode": {"d", "diode"},
         "res": {"resistor", "res", "r"}, "cap": {"capacitor", "cap", "c"}, "ind": {"inductor", "ind", "l"},
         "vsrc": {"vsource"}, "isrc": {"isource"}, "vcvs": {"vcvs"}, "vccs": {"vccs"}, "cccs": {"cccs"},
         "ccvs": {"ccvs"}}
DEFAULT_MODEL = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "diode": "D"}


def _txt(v) -> str:
    """Raw text of a round-2 string or a round-3 Canon (its text as written)."""
    if v is None:
        return ""
    t = getattr(v, "text", None)
    return str(t) if t is not None and not isinstance(v, str) else str(v)


def _model_text(d) -> str:
    return _txt(getattr(d, "model", None)).strip()


def _raw_params(d) -> dict:
    """Source text, with flattened scoped bindings specialized to their effective values."""
    from ..semantics import effective_params
    return effective_params(d)


def _value_text(d, raw: dict) -> str:
    if "value" in raw:
        return raw["value"]
    v = (getattr(d, "params", None) or {}).get("value")
    return _txt(v)


def _ref_name(r) -> str:
    if isinstance(r, (tuple, list)):
        return "/".join(str(x) for x in r)
    return str(r)


def _ctrl_of(d) -> str | None:
    refs = getattr(d, "refs", None) or {}
    if refs.get("ctrl"):
        return _ref_name(refs["ctrl"])
    v = (getattr(d, "params", None) or {}).get("ctrl")
    return _txt(v) if v not in (None, "") else None


def _kv(params: dict, skip=()) -> list:
    out = []
    for k, v in params.items():
        lk = k.lower()
        if lk in NON_SPICE_KEYS or lk in skip:
            continue
        if lk in RAW_TEXT_KEYS:
            if v:
                out.append(v)
            continue
        out.append(f"{k}={v}")
    return out


def _inst(nm: N.NameMap, name: str) -> str:
    return nm.inst.get(name, name)


def _net(nm: N.NameMap, n: str) -> str:
    return nm.net.get(n, n)


def device_tokens(d, nm: N.NameMap, dialect: str = "spice") -> list:
    """Tokens of one element line (instance, nodes, model/value, parameters) in `dialect`."""
    name = _inst(nm, d.name)
    nets = [_net(nm, n) for n in d.pins.values()]
    raw = _raw_params(d)
    if getattr(d, "dialect", None) == "spectre":
        from ..spice.numbers import classify
        # Spectre M means mega; SPICE M means milli. Exponent notation has the same meaning in both, including
        # when a mixed-format deck is re-read without an explicit dialect. Expressions remain verbatim.
        for key, value in raw.items():
            status, number, _ = classify(value, "spectre")
            if status == "num":
                raw[key] = str(number)
    kind = d.kind
    model = _model_text(d)
    expr = getattr(d, "expr", None)
    if kind == "coupling":
        refs = getattr(d, "refs", None) or {}
        ls = [_inst(nm, _ref_name(x)) for x in (refs.get("l") or [])]
        k = _txt(refs.get("k")) or raw.get("k") or raw.get("value", "")
        return [name] + ls + ([k] if k else []) + _kv(raw, skip=("k",))
    if dialect == "spectre":
        toks = [name, "(" + " ".join(nets) + ")"]
        if model:
            toks.append(model)
        val = _value_text(d, raw)
        if val and kind not in ("nmos", "pmos", "npn", "pnp", "diode", "subckt", "blackbox"):
            toks.append(f"{_SPECTRE_VALUE_KEY.get(kind, 'value')}={val}")
        return toks + _kv(raw)
    if getattr(d, "generic", False):
        toks = [name] + nets + ([model] if model else [])
        val = _value_text(d, raw)
        if val:
            toks.append(val)
        toks += _kv(raw)
        if expr:
            toks.append(str(expr))
        return toks
    if kind in ("nmos", "pmos", "npn", "pnp", "diode"):
        return [name] + nets + [model or DEFAULT_MODEL[kind]] + _kv(raw)
    if kind in ("subckt", "blackbox"):
        return [name] + nets + ([model] if model else []) + _kv(raw)
    val = _value_text(d, raw)
    keep_model = model and model.lower() not in _BARE.get(kind, ())
    if kind in VALUE_FIRST and (getattr(d, "spiceprefix", "") == "X" or getattr(d, "letter", "") == "X"):
        # round 5: an X-called primitive (ALIGN `xr0 a b vss resistor l=..`) keeps a model word (the parser does not
        # store a bare kind word), or the line re-reads as a call of a subcircuit named by its last node
        mdl = model or {"res": "resistor", "cap": "capacitor", "ind": "ind"}[kind]
        return [name] + nets + ([val] if val else []) + [mdl] + _kv(raw)
    if kind in VALUE_FIRST:
        toks = [name] + nets + ([val] if val else []) + ([model] if keep_model else [])
        return toks + _kv(raw)
    if kind in SOURCE_KINDS:
        return [name] + nets + ([val] if val else []) + _kv(raw)
    if kind in VC_KINDS:
        if expr:
            return [name] + nets + [str(expr)] + _kv(raw)
        return [name] + nets + ([val] if val else []) + _kv(raw)
    if kind in CTRL_KINDS:
        ctrl = _ctrl_of(d)
        return [name] + nets + ([_inst(nm, ctrl)] if ctrl else []) + ([val] if val else []) + _kv(raw)
    # unknown kind: keep everything we know, in SPICE order
    return [name] + nets + ([model] if model else []) + ([val] if val else []) + _kv(raw)


_SPECTRE_VALUE_KEY = {"res": "r", "cap": "c", "ind": "l", "vsrc": "dc", "isrc": "dc", "vcvs": "gain", "vccs": "gm",
                      "cccs": "gain", "ccvs": "rm"}


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _card_lines(c, nm, dialect) -> list:
    out = []
    globs = sorted(g for g in (getattr(c, "globals", None) or set()) if g != "0")
    if globs:
        out.append(".global " + " ".join(_net(nm, g) for g in globs))
    for k, v in (getattr(c, "options", None) or {}).items():
        out.append(f".option {k}" if v in (None, True, "") else f".option {k}={_txt(v)}")
    sim = getattr(c, "sim_context", None) or {}
    if "temp" in sim:
        out.append(f".temp {_txt(sim['temp'])}")
    if "tnom" in sim and "tnom" not in (getattr(c, "options", None) or {}):
        out.append(f".option tnom={_txt(sim['tnom'])}")
    for k, v in (getattr(c, "params", None) or {}).items():
        out.append(f".param {k}={_txt(v)}")
    for name, card in (getattr(c, "models", None) or {}).items():
        if isinstance(card, str):                # round-2 style {name: polarity}
            out.append(f".model {name} {card}")
            continue
        typ = getattr(card, "type", "") or ""
        raw = dict(getattr(card, "params_raw", None) or {})
        lvl = getattr(card, "level", None)
        if lvl is not None and not any(k.lower() == "level" for k in raw):
            raw = {"level": lvl, **raw}
        body = " ".join(f"{k}={_txt(v)}" for k, v in raw.items())
        out.append(f".model {getattr(card, 'name', name)} {typ}" + (f" ({body})" if body else ""))
    return out


def _subckt_lines(c, nm, dialect) -> list:
    out = []
    for name, sd in (getattr(c, "subckts", None) or {}).items():
        if getattr(sd, "drawn", False):
            continue  # already expanded into c.devices; its original body is provenance, not an active definition
        ports = list(getattr(sd, "ports", ()) or [])
        body = getattr(sd, "body", None)
        if body is None:
            body = getattr(sd, "devices", None) or []
        # The formal header and its actual body must use one local map. In
        # particular a canonical nonzero GND must be escaped on both sides;
        # build_map also rejects collisions with the reserved emitted spelling.
        from ..netlist import Circuit
        local = N.build_map(Circuit(name=name, devices=list(body), ports=ports,
                                    params=dict(getattr(sd, "local_params", None) or {}),
                                    directives=list(getattr(sd, "directives", None) or [])), nm.fmt)
        defaults = getattr(sd, "defaults", None) or {}
        head = f".subckt {name} " + " ".join(_net(local, p) for p in ports)
        if defaults:
            head += " params: " + " ".join(f"{k}={_txt(v)}" for k, v in defaults.items())
        out.append(head.rstrip())
        for k, v in (getattr(sd, "local_params", None) or {}).items():
            out.append(f".param {k}={_txt(v)}")
        for d in body:
            out.append(" ".join(device_tokens(d, local, dialect)))
        out.append(f".ends {name}")
    return out


def _directive_lines(c) -> list:
    out = []
    for s in getattr(c, "directives", None) or []:
        raw = getattr(s, "raw", None)
        out.append(str(raw if raw is not None else s).rstrip("\n"))
    return out


def write_spice(c, dialect: str | None = None, hierarchical: bool = True, name_map: N.NameMap | None = None) -> str:
    """Deck text of a circuit in `dialect` (default c.dialect, else 'spice'). The name map (built with
    names.build_map when not given) is written as '*n2s:map' pragmas and stored on `c.name_map` only when the
    caller passes `store=True` to `write_spice_map`; write_spice itself never mutates c."""
    text, _ = write_spice_map(c, dialect, hierarchical, name_map)
    return text


def write_spice_map(c, dialect: str | None = None, hierarchical: bool = True, name_map: N.NameMap | None = None,
                    store: bool = False) -> tuple:
    """(deck text, NameMap) - see write_spice."""
    d0 = dialect or getattr(c, "dialect", None) or "spice"
    fmt = d0 if d0 in N.FORMATS else "spice"
    if d0 == "spectre_inst":
        # The front end uses this tag for Spectre instance syntax without a simulator declaration. Keeping that
        # syntax preserves case-sensitive model names as well as the primitive master's meaning.
        d0 = "spectre"
    # Do not mutate a caller's map when adding the one shared reserved spelling.
    nm = (N.NameMap(name_map.fmt, dict(name_map.inst), dict(name_map.net)) if name_map is not None
          else N.build_map(c, fmt))
    N._merge_reserved_scope_maps(c, nm)
    N._check_reserved_references(c, nm)
    if store:
        c.name_map = nm
    title = getattr(c, "title", None) or c.name
    lines = [f"* {title}" if not str(title).startswith("*") else str(title)]
    lines.append(f"{N.VERSION_PRAGMA} {N.PRAGMA_VERSION}")
    sha = (getattr(c, "meta", None) or {}).get("source_sha256")
    if sha:
        lines.append(f"{N.SRC_PRAGMA} sha256 {sha}")
    lines += N.map_pragmas(nm)
    declared = [p for p in getattr(getattr(c, "interface", None), "ports", ()) if p.source == "declared"]
    if declared:
        # xschem-compatible comment declares the flat design's ordered interface without emitting its body twice.
        # Ordinary SPICE simulators ignore it; our strict reader already recognizes this native header convention.
        lines.append("**.subckt n2s_top " + " ".join(_net(nm, p.name) for p in declared))
        for p in declared:
            directive = {"in": "ipin", "out": "opin", "inout": "iopin"}.get(p.direction)
            if directive:
                lines.append(f"*.{directive} {_net(nm, p.name)}")
    lines += _card_lines(c, nm, d0)
    if hierarchical:
        lines += _subckt_lines(c, nm, d0)
    for d in c.devices:
        lines.append(" ".join(t for t in device_tokens(d, nm, d0) if t != ""))
    lines += _directive_lines(c)
    lines.append(".end")
    return "\n".join(lines), nm


def read_spice(text: str, name: str = "circuit", **kw):
    """parse_netlist(text) with the deck's '*n2s:map' pragmas applied (IR names restored). Keyword arguments are
    passed to parse_netlist when its signature accepts them (round-3 front end: dialect, title, strict, ...)."""
    from ..netlist import parse_netlist
    try:
        sig = inspect.signature(parse_netlist).parameters
        kw = {k: v for k, v in kw.items() if k in sig}
    except (TypeError, ValueError):   # pragma: no cover
        kw = {}
    c = parse_netlist(text, name, **kw)
    nm, info = N.parse_pragmas(text)
    N.restore(c, nm, "spice")          # idempotent: build_map guarantees no IR name equals another's spelling
    if info.get("src_sha256"):
        c.meta = dict(getattr(c, "meta", None) or {})
        c.meta.setdefault("source_sha256", info["src_sha256"])
    return c



def source_sha256(text: str) -> str:
    return _sha256(text)


__all__ = ["write_spice", "write_spice_map", "read_spice", "device_tokens", "source_sha256"]
