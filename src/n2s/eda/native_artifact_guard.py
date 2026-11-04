"""Strict saved-native physical-instance profile shared by flat and hierarchy.

The observed inventory is compared with names parsed from this tool invocation,
never a source device list. Model/parameter context is legal; executable device
bodies in code cells and opaque device formats without physical pin references
cannot stand in for an actual saved schematic. Unsupported symbols fail closed.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re

from .xschem_read import parse_attrs, parse_xschem, resolve_sym
from ..spice.lexer import split_physical_lines, join_statements, tokenize

CONTEXT_TYPES = {"netlist_commands", "code", "simulator_commands"}
LABEL_TYPES = {"label", "ipin", "opin", "iopin"}
NONDEVICE_TYPES = {"logo", "title", "launcher", "probe", "ngspice_probe", "spice_probe", "graph",
                   "noconn", "architecture", "use", "package", "attributes", "port_attributes",
                   "verilog_preprocessor", "netlist_options", "annotate", "device_param_probe"}
DEVICE_TYPES = {"nmos", "pmos", "npn", "vertical_npn", "pnp", "diode", "resistor", "res", "capacitor",
                "varactor", "inductor", "vsource", "isource", "vcvs", "vccs", "cccs", "ccvs",
                "ammeter", "subcircuit", "primitive"}
ELEMENTS = frozenset("RCLDVIEGFHMQX")
CONTEXT_DIRECTIVES = frozenset((
    ".model", ".param", ".params", ".global", ".temp", ".option", ".options", ".func", ".function",
    ".op", ".ac", ".dc", ".tran", ".noise", ".tf", ".sens", ".pz", ".disto", ".four", ".sp",
    ".step", ".print", ".plot", ".probe", ".save", ".meas", ".measure", ".ic", ".nodeset"))


def _cards(text):
    # Keep quotes/braces as data and reject syntax which would need an
    # interpreter or an ambiguous lexical recovery. Comments/continuations are
    # then handled by the same lexer as the actual SPICE reader.
    for physical in split_physical_lines(str(text), dialect="ngspice"):
        if physical.issues:
            raise ValueError("NativeUnsupportedFormatSyntax:" + repr(physical.issues))
        quote, stack = None, []
        for ch in physical.code:
            if ch == "\\":
                raise ValueError("NativeUnsupportedFormatEscape")
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch in "{(":
                stack.append(ch)
            elif ch in "})":
                if not stack or stack.pop() != {"}": "{", ")": "("}[ch]:
                    raise ValueError("NativeUnbalancedFormat")
        if quote or stack:
            raise ValueError("NativeUnbalancedFormat")
    statements = join_statements(split_physical_lines(str(text), dialect="ngspice"),
                                 dialect="ngspice", title=False)
    if any(s.issues for s in statements):
        raise ValueError("NativeUnsupportedFormatSyntax")
    if any(s.block not in (None, "comment", "blank") for s in statements):
        raise ValueError("NativeUnsupportedFormatBlock")
    return [s.code.strip() for s in statements if s.code.strip() and s.block not in ("comment", "blank")]


def _context(text, name, *, value_placeholder=False):
    if value_placeholder and str(text).strip() == "@value":
        return
    try:
        cards = _cards(text)
    except ValueError as exc:
        raise ValueError(f"NativeElementBodyInCode:{name}: {exc}") from exc
    for code in cards:
        if code.split()[0].lower() not in CONTEXT_DIRECTIVES:
            raise ValueError(f"NativeElementBodyInCode:{name}: unsupported context {code[:100]}")


def _actual_records(names, records):
    if records is None:
        raise ValueError("NativeActualElementRecordsRequired")
    result = {}
    for record in records:
        name = str(record.get("name", ""))
        letter = str(record.get("letter", "")).upper()
        nodes = record.get("nodes")
        if (not name or re.search(r"\s", name) or len(letter) != 1 or not isinstance(nodes, (list, tuple))
                or any(not isinstance(n, str) or not n for n in nodes)):
            raise ValueError("NativeActualElementRecordInvalid:" + repr(name))
        key = name.lower()
        if key in result:
            raise ValueError("NativeDuplicateActualElement:" + name)
        result[key] = dict(record, name=name, letter=letter, nodes=list(nodes))
    if Counter(n.lower() for n in names) != Counter(result.keys()):
        raise ValueError("NativeActualElementInventoryMismatch")
    return result


def _scalar_value(text, props):
    """The finite keyed-value alternative must actually carry a value."""
    text = str(text).strip()
    placeholder = re.fullmatch(r"@([A-Za-z_][\w.]*)", text)
    if placeholder:
        text = str(props.get(placeholder[1], "")).strip()
    if not text or "@" in text or re.search(r"(?i)tcl|\[|\]|`|\n|\r", text):
        return False
    content = text
    while len(content) >= 2 and (content[0], content[-1]) in (("'", "'"), ('"', '"'), ("{", "}")):
        content = content[1:-1].strip()
    if not content or content.startswith((";", "$", "*", "//")):
        return False
    try:
        cards = _cards(text)
    except ValueError:
        return False
    return len(cards) == 1 and len(tokenize(cards[0], 1)) == 1


def _format(fmt, name, pins, props, actual):
    cards = _cards(fmt)
    words = [tok.text for tok in tokenize(cards[0], 1)] if len(cards) == 1 else []
    head = re.fullmatch(r"(?:@name|@spiceprefix@name|[RCLDVIEGFHMQX]@name)", words[0], re.I) if words else None
    if head is None:
        raise ValueError(f"NativeOpaqueDeviceFormat:{name}")
    if words[0] == "@name":
        prefix = ""
    elif words[0] == "@spiceprefix@name":
        prefix = str(props.get("spiceprefix", ""))
        if prefix and (len(prefix) != 1 or prefix.upper() not in ELEMENTS):
            raise ValueError(f"NativeUnsupportedSpicePrefix:{name}")
    else:
        prefix = words[0][0]
    emitted = prefix + name
    record = actual.get(emitted.lower())
    if record is None:
        raise ValueError(f"NativePhysicalElementMismatch: no actual element {emitted}")
    letter = record["letter"]
    if letter not in ELEMENTS or emitted[:1].upper() != letter:
        raise ValueError(f"NativeUnsupportedElement:{name}:{letter}")
    n = len(pins)
    pinlist = len(words) > 1 and words[1] == "@pinlist"
    explicit = [re.fullmatch(r"@@([A-Za-z_][\w\[\]:]*)", word) for word in words[1:n + 1]]
    named = (len(explicit) == n and all(explicit) and len({m[1] for m in explicit}) == n
             and {m[1] for m in explicit} == set(pins))
    if not pinlist and not named:
        raise ValueError(f"NativePhysicalPinReferencesUnavailable:{name}")
    order = list(pins) if pinlist else [m[1] for m in explicit]
    tail = words[2 if pinlist else n + 1:]
    if any("@pinlist" in word or "@@" in word for word in tail):
        raise ValueError(f"NativeExtraPinReferences:{name}")
    expected = {"R": (2,), "C": (2,), "L": (2,), "D": (2,), "V": (2,), "I": (2,),
                "E": (4,), "G": (4,), "F": (2,), "H": (2,), "M": (4,), "Q": (3, 4)}
    if len(record["nodes"]) != n or (letter != "X" and n not in expected[letter]):
        raise ValueError(f"NativePhysicalArityMismatch:{name}: physical={n}, actual={len(record['nodes'])}, letter={letter}")
    if letter == "X" and record.get("interface_authority") not in ("defined", "registered"):
        raise ValueError(f"NativeUnprovenCallInterface:{name}")
    primary, keyed = [], {}
    for word in tail:
        if re.search(r"(?i)tcl|\[|\]|`", word):
            raise ValueError(f"NativeUnsupportedFormatTail:{name}:{word}")
        if re.fullmatch(r"[A-Za-z_][\w.]*=.+", word):
            key, value = word.split("=", 1)
            keyed[key.lower()] = value
            continue
        if word == "@extra":
            continue  # actual arity and inventory still constrain this parameter-only stock macro
        if word in ("@model", "@symname", "@value", "@value@savecurrent", "@vnam") or \
                re.fullmatch(r"[A-Za-z_][\w.]*@model", word):
            primary.append(word)
        elif "@" not in word and (re.fullmatch(r"[A-Za-z_][\w.!:/+-]*", word)
                                   or re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?[A-Za-z]*", word)
                                   or (word[:1] in ("'", '"', "{") and _scalar_value(word, props))):
            primary.append(word)
        else:
            raise ValueError(f"NativeUnsupportedFormatTail:{name}:{word}")
    allowed = (1, 2) if letter in "RCLFH" else (1,)
    value_keys = {"R": ("r", "value"), "C": ("c", "value"), "L": ("l", "value"),
                  "V": ("dc", "ac", "value"), "I": ("dc", "ac", "value")}
    keyed_value = (not primary and any(key in keyed and _scalar_value(keyed[key], props)
                                      for key in value_keys.get(letter, ())))
    if len(primary) not in allowed and not keyed_value:
        raise ValueError(f"NativeUnsupportedFormatTail:{name}: primary fields {primary}")
    if letter in "FH" and len(primary) != 2:
        raise ValueError(f"NativeUnsupportedControlBranch:{name}")
    return emitted, order, words


def _coupling(fmt, name, pins, props, actual):
    from ..semantics import canon_value
    cards = _cards(fmt)
    words = [t.text for t in tokenize(cards[0], 1)] if len(cards) == 1 else []
    if pins or words != ["@name", "@L1", "@L2", "@K"] or name[:1].upper() != "K":
        raise ValueError(f"NativeUnsupportedCouplingFormat:{name}")
    record = actual.get(name.lower())
    if record is None or record["letter"] != "K" or record["nodes"]:
        raise ValueError(f"NativePhysicalElementMismatch: coupling {name}")
    refs = record.get("coupling_refs")
    coefficient = record.get("coefficient")
    if not isinstance(refs, (list, tuple)) or len(refs) != 2 or coefficient is None:
        raise ValueError(f"NativeActualCouplingRecordInvalid:{name}")
    saved = [str(props.get(k, "")) for k in ("L1", "L2")]
    if any(not n or re.search(r"\s", n) for n in saved) or len({n.lower() for n in saved}) != 2:
        raise ValueError(f"NativeCouplingReferencesInvalid:{name}")
    if [n.lower() for n in saved] != [str(n).lower() for n in refs]:
        raise ValueError(f"NativeCouplingReferenceMismatch:{name}")
    if canon_value(props.get("K", ""), "ngspice", strict=False).key != canon_value(
            getattr(coefficient, "text", coefficient), "ngspice", strict=False).key:
        raise ValueError(f"NativeCouplingCoefficientMismatch:{name}")
    return saved, words


def _default_dirs():
    from . import xschem as X
    dirs = [p for p in os.environ.get("XSCHEM_LIBRARY_PATH", "").split(":") if p]
    exe = X.find_xschem()
    share = X._sharedir(exe) if exe else os.environ.get("XSCHEM_SHAREDIR")
    if share:
        dirs.append(str(Path(share) / "xschem_library"))
    pdk = os.environ.get("PDK_ROOT")
    if pdk:
        dirs += [str(Path(pdk) / name / "libs.tech/xschem") for name in ("sky130A", "ihp-sg13g2")]
    return dirs


def audit_native_cell(schematic_text, emitted_device_names, *, actual_devices=None,
                      schematic_dir=None, symbol_dirs=None, lvs=True):
    """Return ``status='passed'`` or raise ValueError for an unsupported artifact.

    ``emitted_device_names`` must come from the actual just-netlisted local cell,
    before name restoration (or reversed with its own actual saved NameMap).
    ``schematic_dir`` resolves saved sibling .sym files; ``symbol_dirs`` may
    supply the same library roots used by the tool. By default use environment
    library roots, the actual Xschem share and installed PDK symbol directories.
    Embedded symbols are read from the actual C record. No symbol is invented.
    """
    actual = _actual_records(emitted_device_names, actual_devices)
    records = parse_xschem(schematic_text)
    dirs = list(symbol_dirs) if symbol_dirs is not None else _default_dirs()
    physical, trace, context_count, couplings = [], [], 0, []
    for record in records["instances"]:
        parsed = record.get("embedded")
        symbol_path = None
        if parsed is None:
            symbol_path = resolve_sym(record["sym"], dirs, schematic_dir)
            if symbol_path is None:
                raise ValueError(f"NativeSymbolUnavailable:{record['sym']}")
            parsed = parse_xschem(symbol_path.read_text(encoding="utf-8"))
        meta = parse_attrs(parsed.get("K") or parsed.get("G") or "")
        kind = meta.get("type", "").strip().lower()
        props = dict(parse_attrs(meta.get("template", "")), **record["attrs"])
        name = props.get("name", "")
        formats = {key: props.get(key, meta.get(key, "")) for key in ("format", "lvs_format")}
        format_key = "lvs_format" if lvs and formats["lvs_format"] else "format"
        selected_format = formats[format_key]
        if kind in CONTEXT_TYPES or Path(record["sym"]).stem in ("code", "code_shown"):
            _context(props.get("value", ""), name)
            if selected_format:
                _context(selected_format, name, value_placeholder=True)
            context_count += 1
            continue
        if kind in LABEL_TYPES or kind in NONDEVICE_TYPES:
            continue
        if kind not in DEVICE_TYPES and kind != "coupler":
            raise ValueError(f"NativeUnsupportedSymbolType:{record['sym']}:{kind}")
        ignore_key = "lvs_ignore" if lvs else "spice_ignore"
        if str(props.get(ignore_key, meta.get(ignore_key, "false"))).lower() not in ("", "false", "0"):
            raise ValueError(f"NativeIgnoredPhysicalDevice:{name}")
        pins = [p["name"] for p in parsed["pins"] if p.get("name")]
        if kind != "coupler" and (not pins or len(pins) != len(set(pins))):
            raise ValueError(f"NativePhysicalPinsUnavailable:{name}")
        if not name or re.search(r"\s", name):
            raise ValueError("NativePhysicalInstanceWithoutName")
        if not selected_format:
            raise ValueError(f"NativeDeviceFormatUnavailable:{name}")
        if kind == "coupler":
            refs, words = _coupling(selected_format, name, pins, props, actual)
            emitted, order = name, []
            couplings.append((name, refs))
        else:
            emitted, order, words = _format(selected_format, name, pins,
                                            {"spiceprefix": meta.get("spiceprefix", ""), **props}, actual)
        physical.append(emitted.lower())
        trace.append({"name": name, "emitted_name": emitted, "symbol": record["sym"],
                      "symbol_path": str(symbol_path) if symbol_path else None,
                      "embedded": record.get("embedded") is not None, "type": kind,
                      "physical_pins": pins, "terminal_order": order,
                      "actual_nodes": actual[emitted.lower()]["nodes"],
                      "actual_letter": actual[emitted.lower()]["letter"],
                      "checked_formats": [format_key], "effective_format": selected_format,
                      "format_tokens": words,
                      "symbol_sha256": hashlib.sha256(symbol_path.read_bytes()).hexdigest() if symbol_path else None,
                      "embedded_symbol_parsed_sha256": hashlib.sha256(
                          json.dumps(parsed, sort_keys=True).encode()).hexdigest() if symbol_path is None else None,
                      "mode": "lvs" if lvs else "simulation"})
        if kind == "coupler":
            trace[-1].update(coupling_refs=refs, coefficient=str(props.get("K", "")))
    if Counter(physical) != Counter(actual.keys()):
        raise ValueError(f"NativePhysicalElementMismatch: saved physical instances {sorted(physical)}; actual elements {sorted(actual)}")
    by_name = {entry["emitted_name"].lower(): entry for entry in trace}
    for name, refs in couplings:
        for ref in refs:
            coil = by_name.get(ref.lower())
            if coil is None or coil["actual_letter"] != "L" or len(coil["physical_pins"]) != 2:
                raise ValueError(f"NativeCouplingCoilUnavailable:{name}:{ref}")
    return {"schema": "n2s.native-physical-instances.v1", "status": "passed", "count": len(physical),
            "names": sorted(physical), "instances": trace, "context_cells": context_count,
            "policy": "actual physical instances equal actual native elements; every device format references actual physical pins; context has no device body"}
