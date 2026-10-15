"""LTspice .asc reader and writer (WP-E; I7 §4.8, §4.12; I1 §4.12 datasets).

read_asc keeps a ledger at the .asc line level, reads SYMATTR Value/Value2/SpiceLine/SpiceModel, K and other TEXT '!'
directives (parsed by the SPICE front end with dialect='ltspice', title=False), IOPIN port directions, and rejects
unsupported symbols by name (instead of meta['unsupported'], baselines/weave.py:112). GUARD to keep:
tests/round3/test_I7_identity_and_names.py::test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader.
write_asc uses our own pin table (Weave's symbols.json has no licence).

Connectivity is unchanged from round 2 by construction: the geometry is the round-2 reader's
(baselines.weave.asc_to_schematic, LTspice pin offsets from the locally installed Weave symbol table) and the circuit is
extract.extract of that geometry, so the Weave-reader GUARD keeps its 53/54. read_asc adds, per profile:
  profile='r2'  exactly the round-2 (Circuit, Schematic) (the r2 bit-identity invariant: no values, no K);
  profile='r3'  values and models from SYMATTR (raw text kept as written; params_raw holds the texts of the SPICE line
                Value / Value2 / SpiceLine / SpiceLine2), F/H 'Value' split into control source and gain, K couplings
                from TEXT directives as 'coupling' devices (refs l/k; the coupled inductors become oriented),
                .model/.param cards, other directives kept verbatim (C2), IOPIN directions on the declared ports,
                requires {'K'} / {'func'}, dialect 'ltspice', and the .asc line ledger (meta['asc_ledger']).
strict=True raises spice.ledger.UnsupportedNetlistError naming every rejected line ('file:line: reason: raw').
"""
from __future__ import annotations

import re

ASC_DIALECT = "ltspice"
VALUE_IS_MODEL = {"nmos", "pmos", "npn", "pnp", "diode"}
LINE_KINDS = ("Version", "SHEET", "WIRE", "FLAG", "IOPIN", "SYMBOL", "SYMATTR", "WINDOW", "TEXT", "RECTANGLE", "LINE",
              "CIRCLE", "ARC")
COSMETIC = ("WINDOW", "RECTANGLE", "LINE", "CIRCLE", "ARC")
DEVICE_ATTRS = ("InstName", "Value", "Value2", "SpiceLine", "SpiceLine2", "SpiceModel", "Prefix")
META_ATTRS = ("Type", "Description", "ModelFile")
DIRECTIVE_CLS = {".model": "model", ".param": "param", ".params": "param", ".lib": "lib", ".include": "include",
                 ".inc": "include", ".tran": "analysis", ".ac": "analysis", ".dc": "analysis", ".op": "analysis",
                 ".noise": "analysis", ".tf": "analysis", ".four": "analysis", ".step": "analysis",
                 ".meas": "measure", ".measure": "measure", ".save": "output", ".print": "output", ".plot": "output",
                 ".probe": "output", ".ic": "ic", ".nodeset": "ic", ".func": "func", ".function": "func",
                 ".options": "option", ".option": "option", ".opt": "option", ".temp": "temp", ".global": "global",
                 ".backanno": "output", ".end": "after_end", ".wave": "output", ".net": "output"}
PORT_DIR = {"in": "in", "out": "out", "bidir": "inout", "inout": "inout"}


def decode_asc(data: bytes) -> str:
    """Text of an .asc file: UTF-16 (LTspice XVII default; BOM or interleaved NULs), else UTF-8, else Latin-1 (older
    LTspice files store 'µ' as the single byte 0xB5)."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    if len(data) > 4 and data[1:2] == b"\x00" and data[3:4] == b"\x00":
        return data.decode("utf-16-le")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _kv_tokens(text: str) -> dict:
    """k=v pairs of an LTspice SpiceLine/Value2 text (keys lower case; values as written; 'k = v' accepted)."""
    out = {}
    t = re.sub(r"\s*=\s*", "=", text or "")
    for tok in t.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            if k:
                out[k.lower()] = v
    return out


def _directive_statements(raw: str) -> list:
    """The directives of one TEXT '!' line (LTspice writes several, joined by a literal '\\n')."""
    return [s.strip() for s in raw.split("\\n") if s.strip()]


def read_asc(text: str, name: str = "asc", profile: str = "r3", strict: bool = False) -> tuple:
    """(Circuit, Schematic) of an LTspice .asc text (the Schematic is the human reference drawing)."""
    from ..baselines.weave import SYMMAP, _symbols, asc_to_schematic
    from ..extract import extract
    from ..spice.ledger import Ledger, Statement, UnsupportedNetlistError
    sch = asc_to_schematic(text, name)
    c, stats = extract(sch, name=name)
    c.meta = dict(getattr(c, "meta", None) or {})
    c.meta["extract_stats"] = dict(stats)
    if profile == "r2":
        return c, sch
    known = _symbols()
    by_inst = {(d.params or {}).get("inst"): d for d in c.devices}
    stmts, rejected = [], []
    k = 0
    cur_id, cur_sym, attrs = None, None, {}
    per_inst = {}                    # inst id -> {attr: text}
    flags = {}                       # (x, y) -> name
    iopins = []                      # (x, y, dir)
    directives = []                  # (line no, raw directive text)

    def add(i, raw, cls, disp, ref=None, reason=None):
        st = Statement(id=f"{name}:{i}", file=name, lines=(i, i), raw=raw, dialect="ltspice_asc", cls=cls,
                       disposition=disp, ref=ref, reason=reason)
        stmts.append(st)
        if disp == "rejected":
            rejected.append(st)
        return st

    for i, ln in enumerate(text.splitlines(), 1):
        t = ln.split()
        if not t:
            add(i, ln, "blank", "comment")
            continue
        kw = t[0]
        if kw in ("Version", "SHEET"):
            add(i, ln, "comment", "comment")
        elif kw == "WIRE":
            add(i, ln, "element", "applied")
        elif kw == "FLAG":
            k += 1
            if len(t) >= 4:
                flags[(t[1], t[2])] = " ".join(t[3:])
            add(i, ln, "element", "applied", ref=" ".join(t[3:]))
        elif kw == "IOPIN":
            if len(t) >= 4:
                iopins.append((t[1], t[2], t[3]))
            add(i, ln, "element", "applied")
        elif kw == "SYMBOL":
            sname = t[1] if len(t) > 1 else ""
            k += 1
            if sname not in known or sname not in SYMMAP:
                cur_id, cur_sym = None, None
                add(i, ln, "element", "rejected", reason=f"unsupported LTspice symbol {sname!r}")
            else:
                cur_id, cur_sym = f"s{k}", sname
                per_inst[cur_id] = {}
                add(i, ln, "element", "device", ref=cur_id)
        elif kw == "SYMATTR":
            key = t[1] if len(t) > 1 else ""
            val = ln.split(None, 2)[2].strip() if len(t) > 2 else ""
            if cur_id is None:
                add(i, ln, "element", "rejected", reason="attribute of an unsupported symbol")
            elif key in DEVICE_ATTRS:
                per_inst[cur_id][key] = val
                add(i, ln, "element", "device", ref=cur_id)
            elif key in META_ATTRS:
                per_inst[cur_id][key] = val
                add(i, ln, "comment", "comment", ref=cur_id)
            else:
                add(i, ln, "element", "rejected", reason=f"unknown SYMATTR {key!r}")
        elif kw in COSMETIC:
            add(i, ln, "comment", "comment")
        elif kw == "TEXT":
            m = re.match(r"^TEXT\s+\S+\s+\S+\s+\S+\s+\S+\s+(.*)$", ln)
            body = m.group(1) if m else ""
            if body.startswith("!"):
                for d in _directive_statements(body[1:]):
                    if d.startswith(";"):
                        add(i, ln, "comment", "comment")
                    else:
                        directives.append((i, d))
            else:
                add(i, ln, "comment", "comment")
        else:
            add(i, ln, "unknown", "rejected", reason=f"unknown .asc line {kw!r}")

    # ---- device attributes
    for iid, a in per_inst.items():
        d = by_inst.get(iid)
        if d is None:
            continue
        d.dialect = ASC_DIALECT
        raw = {}
        val = a.get("Value")
        if d.kind in VALUE_IS_MODEL:
            if val:
                d.model = val
            elif a.get("SpiceModel"):
                d.model = a["SpiceModel"]
        elif d.kind in ("cccs", "ccvs") and val:
            parts = val.split(None, 1)
            d.params["ctrl"] = parts[0]
            if len(parts) > 1:
                d.params["value"] = parts[1]
                raw["value"] = parts[1]
        elif val is not None:
            d.params["value"] = val
            raw["value"] = val
        if a.get("Value2"):
            if d.kind in VALUE_IS_MODEL:
                d.params.update(_kv_tokens(a["Value2"]))
            else:
                d.params["value2"] = a["Value2"]
            raw["value2"] = a["Value2"]
        for key in ("SpiceLine", "SpiceLine2"):
            if a.get(key):
                d.params.update(_kv_tokens(a[key]))
                raw[key.lower()] = a[key]
        if a.get("Prefix"):
            d.letter = a["Prefix"][:1].upper()
            d.spiceprefix = a["Prefix"]
        d.params_raw = raw
        d.kind_source = "part_table"
        meta = {x: a[x] for x in META_ATTRS if x in a}
        if meta:
            c.meta.setdefault("asc_attrs", {})[d.name] = meta

    # ---- directives: K couplings, cards, verbatim testbench
    from ..netlist import Device, ModelCard
    from ..semantics import canon_value
    names = {d.name.lower(): d for d in c.devices}
    requires = set()
    for i, d in directives:
        first = d.split()[0]
        low = first.lower()
        if low[:1] == "k" and not low.startswith("."):
            toks = d.split()
            ls, kval = toks[1:-1], toks[-1] if len(toks) >= 3 else ""
            missing = [x for x in ls if x.lower() not in names or names[x.lower()].kind != "ind"]
            if len(toks) < 4 or missing:
                add(i, d, "element", "rejected",
                    reason=f"coupling {first}: {'unknown inductor(s) ' + str(missing) if missing else 'needs >= 2 inductors and k'}")
                continue
            kd = Device(name=first, kind="coupling", pins={}, model="", params={"k": kval})
            kd.refs = {"l": [(names[x.lower()].name,) for x in ls], "k": kval}
            kd.letter, kd.dialect, kd.params_raw = "K", ASC_DIALECT, {"k": kval}
            for x in ls:
                names[x.lower()].oriented = True
            c.devices.append(kd)
            requires.add("K")
            add(i, d, "element", "device", ref=first)
            continue
        cls = DIRECTIVE_CLS.get(low)
        if cls is None:
            add(i, d, "unknown", "rejected", reason=f"unclassified directive {first!r}")
            continue
        if cls == "model":
            m = re.match(r"^\.model\s+(\S+)\s+([A-Za-z0-9_]+)\s*(?:\((.*)\))?\s*(.*)$", d, re.I | re.S)
            if m:
                body = (m.group(3) or "") + " " + (m.group(4) or "")
                c.models[m.group(1)] = ModelCard(m.group(1), m.group(2), _kv_tokens(body).get("level"),
                                                 _kv_tokens(body), {})
                add(i, d, "model", "applied", ref=m.group(1))
                continue
        if cls == "param":
            for kk, vv in _kv_tokens(re.sub(r"^\.params?\s+", "", d, flags=re.I)).items():
                c.params[kk] = canon_value(vv, ASC_DIALECT, "<top>", strict=False)
            add(i, d, "param", "applied")
            continue
        if cls == "func":
            requires.add("func")
        disp = "external_ref" if cls in ("lib", "include") else "kept_verbatim"
        st = add(i, d, cls, disp)
        c.directives.append(st)

    # ---- ports (IOPIN on a FLAG)
    from ..netlist import PortDecl
    ports = []
    for x, y, dr in iopins:
        nm = flags.get((x, y))
        if nm is not None and nm not in [p.name for p in ports]:
            ports.append(PortDecl(name=nm, index=len(ports), direction=PORT_DIR.get(dr.lower()), source="declared"))
    if ports:
        c.interface.ports = ports
        c.interface.source = "declared"
        c.ports = [p.name for p in ports]
    c.dialect = ASC_DIALECT
    c.interface.dialect = ASC_DIALECT
    c.requires = set(c.requires or set()) | requires
    led = Ledger(statements=stmts, line_owner={(name, s.lines[0]): s.id for s in stmts}, title_policy="none",
                 dialect="ltspice_asc", complete=not rejected)
    c.meta["asc_ledger"] = led
    if strict and rejected:
        msg = "; ".join(f"{s.id}: {s.reason}: {s.raw.strip()}" for s in rejected)
        raise UnsupportedNetlistError(f"{name}: {len(rejected)} unsupported line(s): {msg}", rejected)
    return c, sch


def read_asc_file(path, name: str | None = None, profile: str = "r3", strict: bool = False) -> tuple:
    """read_asc of a file, decoded with decode_asc."""
    from pathlib import Path
    p = Path(path)
    return read_asc(decode_asc(p.read_bytes()), name or p.stem, profile=profile, strict=strict)


def write_asc(sch, c) -> str:
    """.asc text of a realized schematic (full fix, I7 §4.12)."""
    raise NotImplementedError("WP-E: eda.ltspice.write_asc (I7 §4.12, full fix; not in the MVP)")


__all__ = ["decode_asc", "read_asc", "read_asc_file", "write_asc"]
