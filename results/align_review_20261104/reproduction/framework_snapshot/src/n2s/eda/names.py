"""Per-format spellings of instance and net names (WP-E; I7 §4.3; ROUND3_PLAN.md §2.1 item 1).

emit_name(dev_or_net, fmt) is the identity when the name is legal in the format and starts with the right letter.
Otherwise flattened paths become '<letter>.<path joined by '.'>' (ngspice's own spelling, e.g. 'm.xi0.mn0'),
AnalogGenie Spectre instances get the letter prefix ('I5' -> 'XI5'), and collisions are rejected at write time. Each
format stores the map: SPICE as '*n2s:map inst XI5 I5' pragmas; draw.io as n2s_name + n2s_emit on each cell; xschem as
the instance name plus a sidecar '<cell>.n2s.json'.

Reading side: `parse_pragmas(text)` recovers the map of a deck written by `spice_out.write_spice`, and
`restore(c, map)` renames a parsed circuit back to its IR names (devices, nets, references, ports). The front end
(WP-A, `netlist.parse_netlist(restore_names=True)`) is meant to call `restore(c, parse_pragmas(text)[0])`; until it
does, `spice_out.read_spice` does it.

Only entries whose emitted spelling differs from the IR name are written as pragmas, so a deck without pragmas
restores to itself. IR names inside a pragma are percent-encoded (whitespace and '%'), so any IR name survives.
"""
from __future__ import annotations

import dataclasses
import re
import urllib.parse
from dataclasses import dataclass, field

FORMATS = ("spice", "ngspice", "hspice", "ltspice", "spectre", "drawio", "xschem")
MAP_PRAGMA = "*n2s:map"
SRC_PRAGMA = "*n2s:src"
VERSION_PRAGMA = "*n2s:version"
PRAGMA_VERSION = "1"

SPICE_FORMATS = frozenset({"spice", "ngspice", "hspice", "ltspice"})
CASE_INSENSITIVE = frozenset({"spice", "ngspice", "hspice", "ltspice", "xschem"})

# element letter per IR kind (round-2 kinds plus the §2.2 additions)
LETTER_OF_KIND = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L", "diode": "D",
                  "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H", "subckt": "X",
                  "blackbox": "X", "coupling": "K"}

# characters that end a token or change its meaning in a SPICE deck (instance or node position)
_SPICE_BAD = re.compile(r"[\s=(),;{}'\"]")
# xschem: additionally bus notation ('a[3:0]', 'a,b', 'a<3>'), and the attribute quoting/escape characters
_XSCHEM_BAD = re.compile(r"[\s=(),;{}'\"\[\]<>:\\$]")


def _bad_re(fmt: str):
    if fmt == "xschem":
        return _XSCHEM_BAD
    if fmt in SPICE_FORMATS:
        return _SPICE_BAD
    return None


def _legalize(name: str, fmt: str) -> str:
    rx = _bad_re(fmt)
    if rx is None:
        return name
    return rx.sub("_", name) or "_"


def fold(s: str, fmt: str) -> str:
    """Comparison key of a name in a format (case-folded where the format is case-insensitive)."""
    return s.lower() if fmt in CASE_INSENSITIVE else s


@dataclass
class NameMap:
    """IR name -> emitted spelling, per kind (one map per written file)."""
    fmt: str = "spice"
    inst: dict = field(default_factory=dict)     # device IR name ('/'.join(path)) -> emitted instance name
    net: dict = field(default_factory=dict)      # IR net name -> emitted net name

    def inverse(self) -> tuple:
        """(emitted -> IR) maps for instances and nets."""
        return ({v: k for k, v in self.inst.items()}, {v: k for k, v in self.net.items()})

    def changed(self) -> "NameMap":
        """The entries whose spelling differs from the IR name (what a deck's pragmas carry)."""
        return NameMap(self.fmt, {k: v for k, v in self.inst.items() if k != v},
                       {k: v for k, v in self.net.items() if k != v})

    def to_dict(self) -> dict:
        return {"fmt": self.fmt, "inst": dict(self.inst), "net": dict(self.net)}

    @classmethod
    def from_dict(cls, d: dict) -> "NameMap":
        return cls(d.get("fmt", "spice"), dict(d.get("inst", {})), dict(d.get("net", {})))


def dev_path(dev) -> tuple:
    """IR identity of a device: its path when set (round 3), else the name split at '/'."""
    p = tuple(getattr(dev, "path", ()) or ())
    return p if p else tuple(str(dev.name).split("/"))


def dev_letter(dev) -> str:
    """Element letter a SPICE deck must start the instance with (the source statement's letter when known)."""
    letter = (getattr(dev, "letter", "") or "").upper()
    if letter:
        return letter[:1]
    pre = (getattr(dev, "spiceprefix", "") or "").upper()
    if pre:
        return pre[:1]
    if getattr(dev, "blackbox", False):
        return "X"
    return LETTER_OF_KIND.get(dev.kind, (str(dev.name)[:1] or "X").upper())


def emit_name(dev_or_net, fmt: str) -> str:
    """Spelling of a device (by its letter and path) or a net name in format `fmt`."""
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r}; known {FORMATS}")
    if isinstance(dev_or_net, str):
        # Canonical IR has already applied its source-authorized ground aliases.
        # A remaining literal GND is an ordinary, nonzero node. ngspice treats
        # that spelling as node 0 by default, so keep it distinct through the
        # existing reversible map. build_map rejects collisions with this name.
        if fmt in SPICE_FORMATS | {"xschem"} and dev_or_net.lower() == "gnd":
            return "__n2s_node_gnd"
        return dev_or_net if fmt in ("drawio", "spectre") else _legalize(dev_or_net, fmt)
    return _emit_inst(dev_or_net, fmt)


def _emit_inst(dev, fmt: str) -> str:
    name = str(dev.name)
    if fmt in ("drawio", "spectre"):
        return name
    letter = dev_letter(dev)
    path = dev_path(dev)
    legal = _legalize(name, fmt)
    if legal == name and name[:1].upper() == letter and "/" not in name:
        return name
    if len(path) > 1:
        return _legalize(letter + "." + ".".join(path), fmt)
    if legal[:1].upper() == letter:
        return legal
    return letter + legal


def _nets_of(c) -> list:
    nets = list(c.nets()) if hasattr(c, "nets") else []
    seen = set(nets)
    extra = list(getattr(c, "ports", []) or [])
    extra += sorted(getattr(c, "globals", ()) or ())
    iface = getattr(c, "interface", None)
    extra += [p.name for p in (getattr(iface, "ports", None) or [])]
    for n in extra:
        if n not in seen:
            seen.add(n)
            nets.append(n)
    return nets


def _check_reserved_references(c, nm):
    """Reject opaque references that the reserved-node spelling cannot rewrite.

    Pin/node tokens are mapped structurally. Behavioral expressions and kept
    directives are still emitted verbatim, so silently retaining V(GND), .ic,
    or .save references would address a different node after GND is escaped.
    """
    if not any(k.lower() == "gnd" and k != v for k, v in nm.net.items()):
        return
    token = re.compile(r"(?<![\w.])gnd(?![\w.])", re.I)
    for value in (getattr(c, "params", None) or {}).values():
        if token.search(str(getattr(value, "text", value))):
            raise ValueError("unsupported reserved GND reference in parameter expression")
    for d in c.devices:
        raw = dict(getattr(d, "params", None) or {})
        raw.update(getattr(d, "params_raw", None) or {})
        texts = [getattr(d, "expr", None), *(raw.values())]
        if any(v is not None and token.search(str(getattr(v, "text", v))) for v in texts):
            raise ValueError(f"unsupported reserved GND reference in {d.name}: opaque expression/parameter")
    for directive in getattr(c, "directives", ()) or ():
        raw = str(getattr(directive, "raw", directive))
        if token.search(raw):
            raise ValueError("unsupported reserved GND reference in kept directive: " + raw)


def _merge_reserved_scope_maps(c, nm):
    """Persist only the shared reserved-GND spelling of retained definitions.

    The existing pragma reader restores one map in every definition. That is
    safe for this one reserved spelling only when every source scope agrees on
    its original identity and none contains a literal emitted-prefix node.
    Other local names/instance maps are deliberately not merged globally.
    """
    if nm.fmt not in SPICE_FORMATS | {"xschem"}:
        return nm

    def nets(scope):
        found = set(_nets_of(scope))
        body = getattr(scope, "body", None)
        if body is None:
            body = getattr(scope, "devices", ())
        found.update(n for d in body for n in d.pins.values())
        found.update(n for d in body for n in (getattr(d, "refs", None) or {}).get("v_nodes", ()))
        found.update((getattr(scope, "net_origin", None) or {}).keys())
        iface = getattr(scope, "interface", None)
        if iface is not None:
            found.update((getattr(iface, "aliases", None) or {}).keys())
            found.update((getattr(iface, "aliases", None) or {}).values())
        return found

    reserved = {n for n in nm.net if n.lower() == "gnd"}
    for child in (getattr(c, "subckts", None) or {}).values():
        if not getattr(child, "drawn", False):
            reserved.update(n for n in nets(child) if n.lower() == "gnd")
    if not reserved:
        return nm
    if len(reserved) != 1:
        raise ValueError("reserved GND mapping is ambiguous across source scopes: " + repr(sorted(reserved)))
    original = next(iter(reserved))
    emitted = emit_name(original, nm.fmt)
    pending, visited = [c], set()
    while pending:
        scope = pending.pop()
        if id(scope) in visited:
            continue
        visited.add(id(scope))
        for name in nets(scope):
            if name != original and fold(emit_name(name, nm.fmt), nm.fmt) == fold(emitted, nm.fmt):
                raise ValueError(f"reserved GND net name collision across source scopes: {original!r} and {name!r}")
        pending.extend((getattr(scope, "subckts", None) or {}).values())
    for name, spelling in nm.net.items():
        if name != original and fold(spelling, nm.fmt) == fold(emitted, nm.fmt):
            raise ValueError("reserved GND net name collision in supplied NameMap: " + repr(name))
    if original in nm.net and nm.net[original] != emitted:
        raise ValueError("incompatible reserved GND spelling in supplied NameMap")
    nm.net[original] = emitted
    return nm


def build_map(c, fmt: str) -> NameMap:
    """NameMap for every device and net of a circuit; raises ValueError on a collision (two IR names with one
    spelling, case-folded in case-insensitive formats)."""
    nm = NameMap(fmt)
    seen = {}
    for d in c.devices:
        e = emit_name(d, fmt)
        key = fold(e, fmt)
        if key in seen and seen[key] != d.name:
            raise ValueError(f"instance name collision in {fmt}: {seen[key]!r} and {d.name!r} both emit as {e!r}")
        seen[key] = d.name
        nm.inst[d.name] = e
    seen = {}
    for n in _nets_of(c):
        e = emit_name(n, fmt)
        key = fold(e, fmt)
        if key in seen and seen[key] != n:
            raise ValueError(f"net name collision in {fmt}: {seen[key]!r} and {n!r} both emit as {e!r}")
        seen[key] = n
        nm.net[n] = e
    _merge_reserved_scope_maps(c, nm)
    _check_reserved_references(c, nm)
    return nm


_ENC_SAFE = "!#&()*+,-./:;<=>?@[]^_`{|}~$'\"\\"


def _enc(s: str) -> str:
    return urllib.parse.quote(s, safe=_ENC_SAFE)


def _dec(s: str) -> str:
    return urllib.parse.unquote(s)


def map_pragmas(name_map: NameMap) -> list:
    """'*n2s:map inst <emitted> <ir>' / '*n2s:map net <emitted> <ir>' comment lines (changed entries only)."""
    out = []
    for ir, em in sorted(name_map.inst.items(), key=lambda kv: (kv[1], kv[0])):
        if ir != em:
            out.append(f"{MAP_PRAGMA} inst {em} {_enc(ir)}")
    for ir, em in sorted(name_map.net.items(), key=lambda kv: (kv[1], kv[0])):
        if ir != em:
            out.append(f"{MAP_PRAGMA} net {em} {_enc(ir)}")
    return out


_PRAGMA_RE = re.compile(r"^\s*\*n2s:(map|src|version)\s+(.*?)\s*$")


def is_pragma(line: str) -> bool:
    return bool(_PRAGMA_RE.match(line or ""))


def parse_pragmas(text: str) -> tuple:
    """(NameMap of the changed entries, {'src_sha256': ..., 'version': ...}) from a deck's '*n2s:' comment lines."""
    nm, info = NameMap("spice"), {}
    for ln in (text or "").splitlines():
        m = _PRAGMA_RE.match(ln)
        if not m:
            continue
        kw, rest = m.group(1), m.group(2).split()
        if kw == "map" and len(rest) == 3 and rest[0] in ("inst", "net"):
            getattr(nm, rest[0])[_dec(rest[2])] = rest[1]
        elif kw == "src" and len(rest) == 2:
            info["src_" + rest[0]] = rest[1]
        elif kw == "version" and rest:
            info["version"] = rest[0]
    return nm, info


def restore(c, name_map: NameMap, fmt: str | None = None):
    """Rename a parsed circuit in place from emitted spellings back to IR names: device names (and paths), pins,
    F/H control references (params['ctrl'] and refs), K member references, B/VALUE node references, ports.
    Emitted spellings are matched case-folded in case-insensitive formats. Returns c."""
    fmt = fmt or name_map.fmt
    inst_inv = {fold(v, fmt): k for k, v in name_map.inst.items()}
    net_inv = {fold(v, fmt): k for k, v in name_map.net.items()}
    if not inst_inv and not net_inv:
        return c

    def rn(n):
        return net_inv.get(fold(n, fmt), n) if isinstance(n, str) else n

    def ri(n):
        return inst_inv.get(fold(n, fmt), n) if isinstance(n, str) else n

    def rref(v):
        if isinstance(v, str):
            return ri(v)
        if isinstance(v, tuple):
            r = inst_inv.get(fold("/".join(str(x) for x in v), fmt))
            return tuple(r.split("/")) if r is not None else v
        if isinstance(v, list):
            return [rref(x) for x in v]
        return v

    for d in c.devices:
        new = inst_inv.get(fold(str(d.name), fmt))
        if new is not None:
            d.name = new
            if hasattr(d, "path") and (getattr(d, "path", ()) or "/" in new):
                d.path = tuple(new.split("/"))
        d.pins = {r: rn(n) for r, n in d.pins.items()}
        prm = getattr(d, "params", None)
        if isinstance(prm, dict) and isinstance(prm.get("ctrl"), str):
            prm["ctrl"] = ri(prm["ctrl"])
        refs = getattr(d, "refs", None)
        if isinstance(refs, dict) and refs:
            new_refs = {}
            for k, v in refs.items():
                if k == "k":
                    new_refs[k] = v
                elif k == "v_nodes":
                    new_refs[k] = [rn(x) for x in v] if isinstance(v, (list, tuple)) else rn(v)
                else:
                    new_refs[k] = rref(v)
            d.refs = new_refs
    if hasattr(c, "ports"):
        c.ports = [rn(p) for p in (c.ports or [])]
    if hasattr(c, "globals"):
        c.globals = {rn(p) for p in (c.globals or ())}
    iface = getattr(c, "interface", None)
    if iface is not None and getattr(iface, "ports", None):
        iface.ports = [dataclasses.replace(p, name=rn(p.name)) if dataclasses.is_dataclass(p) else p
                       for p in iface.ports]
    if getattr(c, "net_origin", None):
        c.net_origin = {rn(k): v for k, v in c.net_origin.items()}
    return c


__all__ = ["FORMATS", "MAP_PRAGMA", "SRC_PRAGMA", "VERSION_PRAGMA", "PRAGMA_VERSION", "LETTER_OF_KIND", "NameMap",
           "fold", "dev_path", "dev_letter", "emit_name", "build_map", "map_pragmas", "is_pragma", "parse_pragmas",
           "restore"]
