"""Auditable, bounded ALIGN source adapters; original source files are never edited.

This module translates declaration syntax, not circuit intent.  A parsed input is
not evidence that its official image represents the same scope or connectivity.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from .netlist import parse_top
from .spice.lexer import lex
from .spice import numbers
from .spice.params import _TOK_RE, FUNCTIONS, strip_delims


SCHEMA = 1
REGISTRY_NAME = "align_bare_mos_4pin_v1"
MOS = {"nmos": "nmos", "pmos": "pmos"}
DECLARATIONS = {"subckt": ".subckt", "ends": ".ends", "global": ".global",
                "parameters": ".param"}
CONTEXT_CARDS = {".param", ".params", ".global", ".model", ".include", ".inc", ".lib"}


class InputPreparationError(ValueError):
    """A source ambiguity that must be resolved before generation."""


def align_registry(model):
    """Only the documented bare four-terminal MOS masters are added here.

    In particular, ind/moscap/mimcap/resistor are NOT guessed from their names.
    Existing explicit PDK rules remain available without changing their pins.
    """
    low = model.lower()
    if low in MOS:
        return MOS[low], ("d", "g", "s", "b"), 0
    from .pdk import lookup
    return lookup(model)


def _tokens(code):
    statements = lex(code, dialect="spice", title=False)
    return [t.text for t in statements[0].tokens] if statements else []


def _fields(tokens, cells=()):
    """Recover instance nodes/master without assuming an instance-name prefix."""
    if len(tokens) >= 3 and tokens[1].startswith("(") and tokens[1].endswith(")"):
        return {"name": tokens[0], "nodes": tokens[1][1:-1].split(),
                "master": tokens[2], "parameters": tokens[3:], "parenthesized": True}
    positional, parameters = [], []
    for token in tokens[1:]:
        (parameters if "=" in token or token.lower() == "params:" or parameters else positional).append(token)
    if len(positional) >= 2:
        # Ordinary independent sources have no model/master; their waveform
        # tokens are payload, never extra nodes. Keep raw tokens in the trace.
        last = positional[-1].lower()
        letter = tokens[0][:1].upper()
        if last not in cells and last not in MOS and letter in "VI":
            return {"name": tokens[0], "nodes": positional[:2], "master": "",
                    "value_tokens": positional[2:], "parameters": parameters, "parenthesized": False}
        return {"name": tokens[0], "nodes": positional[:-1], "master": positional[-1],
                "parameters": parameters, "parenthesized": False}
    return None


def _statements(text, source):
    rows, scope, cells = [], None, {}
    for statement in lex(text, file=source, dialect="spice", title=False):
        toks = [t.text for t in statement.tokens]
        word = toks[0].lower() if toks else ""
        canonical = DECLARATIONS.get(word, word)
        if canonical == ".subckt":
            if scope is not None or len(toks) < 2:
                raise InputPreparationError("nested or unnamed subcircuit declaration")
            scope = toks[1]
            if scope.lower() in cells:
                raise InputPreparationError(f"duplicate/case-colliding subcircuit {scope}")
            cells[scope.lower()] = scope
        row = {"source": source, "source_lines": list(statement.owned), "raw": statement.raw,
               "code": statement.code, "tokens": toks, "scope": scope,
               "keyword": canonical, "block": statement.block}
        rows.append(row)
        if canonical == ".ends":
            if scope is None:
                raise InputPreparationError("ends outside a subcircuit")
            scope = None
    if scope is not None:
        raise InputPreparationError(f"unclosed subcircuit {scope}")
    return rows, cells


def _required_scopes(rows, cells, top):
    if top is None:
        return None
    if top.lower() not in cells:
        raise InputPreparationError(f"selected top {top!r} is not declared")
    wanted = {top.lower()}
    while True:
        used = set(wanted)
        for row in rows:
            if (row["scope"] or "").lower() not in wanted:
                continue
            if row["keyword"].startswith(".") or row["block"] is not None:
                continue
            f = _fields(row["tokens"], cells)
            if f and f["master"].lower() in cells:
                used.add(f["master"].lower())
        if used == wanted:
            return wanted
        wanted = used


def _spectre_semantic_guards(trace, cells):
    """Fail closed when SPICE would change source numeric/name semantics.

    Inspect value positions only. Nodes and model/cell identifiers are never
    treated as numeric text, and no token is rewritten by these checks.
    """
    issues, values, declarations, overrides = [], [], {}, []
    for row in trace:
        if row["disposition"] != "included" or row["block"] is not None:
            continue
        toks, kw = row["tokens"], row["keyword"]
        f = row.get("original_fields")
        location = f"{row['source']}:{min(row['source_lines'])}"
        declaration = kw in (".param", ".params", ".subckt")
        for token in toks[1:]:
            assignment = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=(.*)", token, re.S)
            if not assignment:
                continue
            name, value = assignment.groups()
            if declaration:
                old = declarations.setdefault(name.lower(), name)
                if old != name:
                    issues.append(f"{location}: parameter case collision across retained scopes: {old}/{name}")
            elif f and f["master"].lower() in cells:
                overrides.append((location, name))
            values.append((location, value))
        if f:
            master = f["master"]
            if master.lower() in cells and master != cells[master.lower()]:
                issues.append(f"{location}: case-sensitive cell reference {master!r} differs from declaration {cells[master.lower()]!r}")
            if not f["parenthesized"]:
                if f["name"][:1].upper() in "RCL" and len(f["nodes"]) == 2:
                    if numbers.classify(master, "spice")[0] != "none":
                        values.append((location, master))
                values.extend((location, value) for value in f.get("value_tokens", []))
    for location, name in overrides:
        if name.lower() in declarations and name != declarations[name.lower()]:
            issues.append(f"{location}: case-sensitive parameter override {name!r} differs from declaration {declarations[name.lower()]!r}")
    for location, value in values:
        # The existing expression tokenizer distinguishes numeric literals from
        # identifiers such as node1M/model1M. Unknown expression syntax is left
        # to the strict parser; tokens we can identify must mean the same thing.
        for match in _TOK_RE.finditer(strip_delims(value)):
            token = match.group(match.lastgroup)
            if match.lastgroup == "num":
                before = numbers.classify(token, "spectre")
                after = numbers.classify(token, "spice")
                if before[0] != "num" or after[0] != "num" or before[1] != after[1]:
                    issues.append(f"{location}: numeric dialect ambiguity {token!r}: Spectre {before[:2]}, SPICE {after[:2]}; conversion unsupported")
            elif (match.lastgroup == "name" and token.lower() in declarations and not
                  (token.lower() in FUNCTIONS and strip_delims(value)[match.end():].lstrip().startswith("("))):
                if token != declarations[token.lower()]:
                    issues.append(f"{location}: case-sensitive parameter reference {token!r} differs from declaration {declarations[token.lower()]!r}")
    return sorted(set(issues))


def normalize_source(text, *, source="<input>", top=None, parameter_context=None):
    """Return normalized text plus a complete statement/physical-line trace.

    Selecting a top keeps its dependency definitions and top-level parameter,
    model, global and include cards. Everything else is explicitly out of scope.
    No device is removed from a retained scope. Unknown syntax reaches the strict
    parser and blocks preparation instead of being silently discarded.
    """
    rows, cells = _statements(text, source)
    spectre_source = bool(re.search(r"(?im)^\s*(?:simulator\s+lang\s*=\s*spectre\b|"
                                    r"(?:subckt|ends|global|parameters)\s)|generated for:\s*spectre", text))
    spectre_source = spectre_source or any(_fields(row["tokens"], cells) and
                                           _fields(row["tokens"], cells)["parenthesized"]
                                           for row in rows if row["block"] is None and not row["keyword"].startswith("."))
    wanted = _required_scopes(rows, cells, top)
    output, trace, fields, collisions = [], [], [], []
    node_spellings, instance_spellings = {}, {}
    requires_registry = False
    for row in rows:
        row = dict(row)
        scope = (row["scope"] or "<top>").lower()
        kw, toks = row["keyword"], row["tokens"]
        keep = wanted is None or scope in wanted or (scope == "<top>" and kw in CONTEXT_CARDS)
        if not keep:
            row.update(disposition="excluded_by_scope", normalized=None,
                       reason="outside selected DUT and its definition/parameter context", transformations=[])
            trace.append(row)
            continue
        normalized = row["code"]
        changes = []
        if toks and toks[0].lower() in DECLARATIONS:
            normalized = DECLARATIONS[toks[0].lower()] + " " + " ".join(toks[1:])
            changes.append("declaration_to_spice")
        elif toks and toks[0].lower() == "simulator" and re.fullmatch(
                r"simulator\s+lang\s*=\s*(spectre|spice)", row["code"], re.I):
            normalized = "* adapter language declaration: " + row["code"]
            changes.append("language_declaration_recorded_target_spice")
        f = None
        if toks and row["block"] is None and not kw.startswith(".") and toks[0].lower() != "simulator":
            f = _fields(toks, cells)
            if f:
                f.update(scope=row["scope"], source_lines=row["source_lines"])
                known_cell = f["master"].lower() in cells
                # Bare X-called MOS masters use an explicit 4-pin registry; no
                # renaming to M and no guessed body terminal are necessary.
                if not f["parenthesized"] and f["name"][:1].lower() == "x" and f["master"].lower() in MOS:
                    requires_registry = True
                # Spectre allows an arbitrary instance name.  Parenthesizing
                # such a known instance preserves its identity and all tokens.
                if not f["parenthesized"] and (known_cell and f["name"][:1].lower() != "x" or
                        f["master"].lower() in MOS and f["name"][:1].lower() not in ("m", "x")):
                    normalized = (f["name"] + " (" + " ".join(f["nodes"]) + ") " + f["master"] +
                                  (" " + " ".join(f["parameters"]) if f["parameters"] else ""))
                    changes.append("explicit_master_parenthesized_instance")
                fields.append(f)
                seen = instance_spellings.setdefault(scope, {})
                prior = seen.setdefault(f["name"].lower(), f["name"])
                if prior != f["name"]:
                    collisions.append(f"instance case collision in {scope}: {prior}/{f['name']}")
        nodes = toks[2:] if kw == ".subckt" else f["nodes"] if f else toks[1:] if kw == ".global" else []
        for node in nodes:
            if "=" in node or node.lower() == "params:":
                break
            seen = node_spellings.setdefault(scope, {})
            prior = seen.setdefault(node.lower(), node)
            if prior != node:
                collisions.append(f"node case collision in {scope}: {prior}/{node}")
        if row["block"] in ("comment", "blank"):
            normalized = row["raw"]
        elif row["block"] is not None:
            # Control/after_end blocks cannot be reconstructed from code alone.
            normalized = row["raw"]
        row.update(disposition="included", normalized=normalized, transformations=changes,
                   normalized_line=sum(x.count("\n") + 1 for x in output) + 1, original_fields=f)
        trace.append(row)
        output.append(normalized)
    context_trace = []
    if parameter_context:
        for context in parameter_context:
            for statement in lex(context["text"], file=context["source"], dialect="spice", title=False):
                is_parameter = bool(statement.tokens and statement.tokens[0].text.lower() in (".param", ".params"))
                context_trace.append({"source": context["source"], "source_lines": list(statement.owned),
                                      "raw": statement.raw, "normalized": statement.code if is_parameter else None,
                                      "disposition": "parameter_context" if is_parameter else "excluded_context_nonparameter",
                                      "authority": context["authority"]})
        imported_parameters = [x["normalized"] for x in context_trace if x["disposition"] == "parameter_context"]
        output = imported_parameters + output
        for row in trace:
            if row.get("normalized_line"):
                row["normalized_line"] += len(imported_parameters)
    for scope, spellings in node_spellings.items():
        for low, global_name in node_spellings.get("<top>", {}).items():
            # Only explicitly declared globals cross a subcircuit boundary.
            declared_global = any(row["keyword"] == ".global" and global_name in row["tokens"][1:]
                                  for row in rows)
            if scope != "<top>" and declared_global and low in spellings and spellings[low] != global_name:
                collisions.append(f"global node case collision in {scope}: {global_name}/{spellings[low]}")
    return {"text": "\n".join(output) + "\n", "trace": trace,
            "context_trace": context_trace, "original_fields": fields,
            "case_collisions": sorted(set(collisions)) if spectre_source else [],
            "semantic_blockers": _spectre_semantic_guards(trace, cells) if spectre_source else [],
            "source_dialect": "spectre_or_mixed" if spectre_source else "spice_or_hspice",
            "requires_registry": requires_registry,
            "selected_definitions": [cells[x] for x in sorted(wanted)] if wanted is not None else list(cells.values())}


def _default_decision(pair):
    pid = pair["id"]
    top = None
    notes = []
    official = "unreviewed"
    if pid.startswith("ex_"):
        top = pair["primary_netlist"].removesuffix(".sp")
    if pid.startswith("cdb_tb_"):
        top = "DUT"
        notes.append("Source-provided DUT/image same-stem association; electrical image matching still requires review.")
    selections = {
        "cdb_lfa_five_transistor_ota": "five_transistor_OTA",
        "cdb_lfa_fully_differential_telescopic_ota": "DC_converter_2018_11_09_telescopic_ota_schematic",
        "cdb_lfa_telescopic_ota_fully_differential": "telescopic_ota",
        "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb": "DC_converter_2018_11_09_telescopic_ota_schematic",
        "cdb_lfa_telescopic_ota_stacked_single_ended": "telescopic_ota",
        "cdb_pm_sc_dc_dc_converter_3_1": "sc_dc_dc_converter",
        "cdb_wl_adder": "adder",
        "cdb_wl_double_tail_sense_amplifier": "double_tail_sense_amplifier",
        "cdb_wl_linear_equalizer_2_switches": "linear_equalizer_2_switches",
        "cdb_wl_linear_equalizer_4_switches": "linear_equalizer_4_switches",
        "cdb_wl_single_to_differential_converter": "single_to_differential_converter",
        "cdb_wl_transimpedance_amplifier": "transimpedance_amplifier",
        "cdb_wl_variable_gain_amplifier": "variable_gain_amplifier",
        "cdb_wl_variable_gain_amplifier_4_level": "variable_gain_amplifier",
    }
    top = selections.get(pid, top)
    if pid in ("ex_telescopic_ota", "ex_telescopic_ota_guard_ring", "cdb_lfa_five_transistor_ota"):
        official = "core_only"
        notes.append("Official image includes external bias/load context beyond the selected DUT.")
    if pid in ("cdb_lfa_current_mirror_ota", "cdb_lfa_cascode_current_mirror_ota",
               "cdb_lfa_five_transistor_ota_stacked_single_ended", "cdb_lfa_five_transistor_ota_v2"):
        official = "scope_mismatch"
        notes.append("No DUT declaration: retain full source deck including explicit stimuli/load; image illustrates core/context only.")
    if pid == "cdb_lfa_switched_capacitor_filter":
        official = "scope_mismatch"
        notes.append("No complete filter DUT declaration: full deck retained; official filter image omits clock/CMFB testbench scope.")
    if pid in ("cdb_lfa_telescopic_ota_fully_differential", "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb"):
        official = "scope_mismatch"
        notes.append("Shared official image depicts a 10-MOS OTA core, not the complete CMFB/testbench; selecting declared OTA preserves all its pins/body nets, including external bias differences.")
    if pid == "cdb_lfa_fully_differential_telescopic_ota":
        official = "scope_review_required"
        notes.append("Declared DUT retains internal bias nets missing from its port list and two load capacitors; no port repair inferred.")
    if pid == "cdb_wl_adder":
        official = "scope_review_required"
        notes.append("Primary adder.sp is explicit 9-device DUT; alternative Netlist.sp and image include load/testbench context. Original ambiguity retained.")
    if pid == "cdb_pm_gate_driver_dldo":
        official = "scope_review_required"
        notes.append("Two source images retained; diagram abstraction/device multiplicity still requires manual matching.")
    reference_image = "Schematic.PNG" if pid == "cdb_pm_gate_driver_dldo" else pair["images"][0]["file"] if pair["images"] else None
    if pid == "cdb_pm_gate_driver_dldo":
        notes.append("Selected Schematic.PNG: transistor-level image shows approximately 10 MOS, matching Netlist.txt scope; Circuit_diagram_gate_driver.PNG is an auxiliary 3-MOS/resistor/switch abstraction, not the primary comparison. Pin matching remains unreviewed.")
    return {"source_file": pair["primary_netlist"], "top": top,
            "scope": "declared_dut" if top else "whole_deck",
            "reference_image": reference_image, "reference_page": 1,
            "auxiliary_images": [x["file"] for x in pair["images"] if x["file"] != reference_image],
            "official_match_status": official, "official_match_notes": notes}


def load_prepared(metadata):
    """Load the exact normalized file with the recorded selected DUT/registry.

    A caller must pass this Circuit to source-sensitive verification, rather than
    silently reloading X-called bare MOS inputs without the explicit registry.
    """
    if metadata["input_status"] != "parsed":
        raise InputPreparationError(f"{metadata['id']}: {metadata.get('blocked_reason')}")
    path = Path(metadata["normalized_path"])
    circuit = parse_top(path.read_text(encoding="utf-8"), metadata["id"], top=metadata["top"],
                        profile="r3", title=False, dialect="spice", registry=align_registry,
                        file=str(path), base_dir=path.parent)
    unresolved = [d for d in circuit.devices if d.kind in ("subckt", "blackbox") or d.blackbox]
    if unresolved:
        raise InputPreparationError("unresolved flat primitive/subcircuit: " + "; ".join(
            f"{d.name}: master {d.model!r}, pins {dict(d.pins)!r}" for d in unresolved))
    return circuit


def prepare_pair(pair_dir, record, output_dir, *, decision=None, parameter_context=None):
    """Prepare one manifest pair, including blocked cases, with a saved trace."""
    pair_dir, output_dir = Path(pair_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    decision = dict(_default_decision(record) if decision is None else decision)
    path = pair_dir / decision["source_file"]
    normalized_path = output_dir / f"{record['id']}.sp"
    trace_path = output_dir / f"{record['id']}.trace.json"
    metadata = dict(schema=SCHEMA, id=record["id"], **decision,
                    source_path=str(path.resolve()), source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    source_relative_path=f"{record['id']}/{decision['source_file']}",
                    normalized_path=str(normalized_path.resolve()), trace_path=str(trace_path.resolve()),
                    registry=REGISTRY_NAME, input_status="blocked", blocked_reason=None,
                    simulation_ready=False, simulation_limitation="Structural preparation only; no model/testbench/numerical validation performed.",
                    parameter_authority="source_symbolic_or_literal", images=record["images"])
    metadata["path_portability"] = "source_relative_path is relative to the pair dataset; normalized_path/trace_path/source_path are runtime-local generated locations. Rerun prepare_align_review on each checkout/host."
    metadata["primitive_canonicalization"] = (
        "Existing strict parser canonicalizes bare Spectre nmos/pmos keyword masters into device kind; "
        "Device.model may therefore be None. Literal masters remain in normalized source and trace.original_fields. "
        "Custom named models are never substituted by this adapter and must remain explicit or block parsing."
    )
    try:
        normalized = normalize_source(path.read_text(encoding="utf-8-sig"), source=str(path.resolve()),
                                      top=decision["top"], parameter_context=parameter_context)
    except InputPreparationError as exc:
        metadata["blocked_reason"] = str(exc)
        metadata["blocker_class"] = "source_structure"
        trace_path.write_text(json.dumps({"error": str(exc), "source": path.read_text()}, indent=2), encoding="utf-8")
        return metadata
    normalized_path.write_text(normalized.pop("text"), encoding="utf-8")
    trace_path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    metadata["requires_registry"] = normalized["requires_registry"]
    metadata["source_dialect"] = normalized["source_dialect"]
    metadata["selected_definitions"] = normalized["selected_definitions"]
    metadata["excluded_statement_count"] = sum(x["disposition"] == "excluded_by_scope" for x in normalized["trace"])
    if parameter_context:
        metadata["parameter_authority"] = "upstream_placeholder_context"
        metadata["parameter_context"] = [{k: v for k, v in item.items() if k != "text"} for item in parameter_context]
        metadata["simulation_limitation"] = "Official README calls these placeholder sizing parameters; replace before measured results. No PDK model validation."
    if normalized["case_collisions"]:
        metadata["blocked_reason"] = "; ".join(normalized["case_collisions"])
        metadata["blocker_class"] = "case_sensitive_source_ambiguity"
        return metadata
    if normalized["semantic_blockers"]:
        metadata["blocked_reason"] = "; ".join(normalized["semantic_blockers"])
        metadata["blocker_class"] = "spectre_numeric_or_identifier_semantics"
        return metadata
    # Parse is deliberately separate from official-image matching.
    metadata["input_status"] = "parsed"
    try:
        circuit = load_prepared(metadata)
    except (ValueError, KeyError) as exc:
        metadata.update(input_status="blocked", blocked_reason=str(exc), blocker_class="strict_parser_or_unknown_primitive")
        return metadata
    metadata["n_devices"] = len(circuit.devices)
    metadata["kinds"] = dict(Counter(x.kind for x in circuit.devices))
    metadata["ports"] = [x.name for x in circuit.interface.ports]
    metadata["name_map"] = {
        "adapter_devices": [{"scope": f["scope"], "source_name": f["name"], "normalized_name": f["name"]}
                            for f in normalized["original_fields"]],
        "flattened_devices": [{"source_instance_path": list(x.path), "normalized_name": x.name,
                               "parsed_pins": dict(x.pins)}
                              for x in circuit.devices],
        "source_nets": [{"scope": f["scope"], "source_name": node, "normalized_source_name": node}
                        for f in normalized["original_fields"] for node in f["nodes"]],
        "normalized_nets": sorted(circuit.nets()),
        "note": "Adapter preserves source spelling in normalized text. Flattened instance paths, parsed pin nets and net-origin classification record parser canonicalization separately.",
        "net_origin": circuit.net_origin,
    }
    return metadata


def prepare_all(pairs_dir, output_dir, *, context_dir=None):
    """Return schema/summary/all 39 decisions; known blockers are data, not exit failure."""
    pairs_dir, output_dir = Path(pairs_dir), Path(output_dir)
    if context_dir is None and (pairs_dir / "context/ota_testbench").is_dir():
        context_dir = pairs_dir / "context/ota_testbench"
    manifest = json.loads((pairs_dir / "manifest.json").read_text(encoding="utf-8-sig"))
    items, unexpected = [], []
    for record in manifest["pairs"]:
        try:
            parameter_context = None
            if record["id"] == "cdb_tb_single_ended_ota_testbench_2s_ota" and context_dir:
                context_dir = Path(context_dir)
                path = context_dir / "design_params.sp"
                sources = json.loads((context_dir / "sources.json").read_text())
                provenance = next(x for x in sources if x.get("file") == "design_params.sp" or x.get("local_path") == str(path))
                documentation = next(x for x in sources if x["source"].endswith("/README.md"))
                if provenance["commit"] != manifest["commit"] or hashlib.sha256(path.read_bytes()).hexdigest() != provenance["sha256"]:
                    raise InputPreparationError("2s official parameter context provenance mismatch")
                parameter_context = [dict(provenance, text=path.read_text(), authority="upstream_placeholder_context",
                                          documentation_source=documentation,
                                          warning="Official README: design_params.sp includes placeholder sizing parameters ... Replace these placeholders ... before using measured results.")]
            item = prepare_pair(pairs_dir / record["id"], record, output_dir,
                                parameter_context=parameter_context)
        except Exception as exc:
            item = {"id": record["id"], "input_status": "unexpected_failure", "error": f"{type(exc).__name__}: {exc}"}
            unexpected.append(record["id"])
        items.append(item)
    summary = dict(Counter(x["input_status"] for x in items))
    return {"schema": SCHEMA, "source_repo": manifest["source_repo"], "source_commit": manifest["commit"],
            "meaning": "Input preparation statuses only; no automatic official-image matching or electrical/simulation pass.",
            "summary": summary, "unexpected_failures": unexpected, "pairs": items}
