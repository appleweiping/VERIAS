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
SOURCE_PARSE_POLICY_VERSION = "original_source_ground_v1"
REGISTRY_NAME = "align_bare_mos_4pin_v1"
MOS = {"nmos": "nmos", "pmos": "pmos"}
DECLARATIONS = {"subckt": ".subckt", "ends": ".ends", "global": ".global",
                "parameters": ".param"}
CONTEXT_CARDS = {".param", ".params", ".global", ".model", ".include", ".inc", ".lib"}
PRIMITIVE_CELLS = {
    "prim_switch": "NMOS_S", "prim_dcl": "DCL_NMOS_S", "prim_dp": "DP_NMOS",
    "prim_ccp_s": "CCP_NMOS", "prim_ccp": "CCP_NMOS", "prim_cm": "SCM_NMOS",
    "prim_cmc": "CMC_S_NMOS", "prim_cmc_s": "CMC_NMOS", "prim_ls": "LS_NMOS",
    "prim_dummy": "DUMMY1_NMOS_S", "prim_dummy1": "DUMMY_NMOS_S", "prim_decap": "DCAP_NMOS",
}
OTA_2019 = {"a2019_telescopic_ota_visio", "a2019_telescopic_ota_virtuoso"}
EXTENSION_IDS = set(PRIMITIVE_CELLS) | OTA_2019 | {"prim_cmfb", "cdb_lfa_comparator_clocked_alt"}
COMPARATOR_SUPPLEMENT = "align_official_image_schema_v1"
COMPARATOR_DESCRIPTOR = (Path(__file__).resolve().parents[2] /
                         "data/align_pairs/context/clocked_comparator_official_schema_v1.json")
COMPARATOR_DESCRIPTOR_SHA256 = "3aa23a0048850bf59f31c4b5f5fb55192983a46a9ef019394e80df332f98adc4"
GATE_DRIVER_SUPPLEMENT = "align_gate_driver_official_schema_v1"
GATE_DRIVER_DESCRIPTOR = (Path(__file__).resolve().parents[2] /
                          "data/align_pairs/context/gate_driver_official_schema_v1.json")
GATE_DRIVER_DESCRIPTOR_SHA256 = "133cf9de7a7de2aee5a44b6accfbfcb007c0c7fa8e0194d37b50af302b304f4d"
CHARGE_PUMP_SUPPLEMENT = "align_charge_pump_official_schema_v1"
CHARGE_PUMP_DESCRIPTOR = (Path(__file__).resolve().parents[2] /
                          "data/align_pairs/context/charge_pump_official_schema_v1.json")
CHARGE_PUMP_DESCRIPTOR_SHA256 = "c60424a1844bd231def08c54ef1eb564443b9dd622a2cdfd4a8284625646ecf2"


def supplemental_profile(profile):
    """Finite adopted structural contexts; no generic registry extension."""
    if profile == COMPARATOR_SUPPLEMENT:
        return COMPARATOR_DESCRIPTOR, COMPARATOR_DESCRIPTOR_SHA256
    if profile == GATE_DRIVER_SUPPLEMENT:
        return GATE_DRIVER_DESCRIPTOR, GATE_DRIVER_DESCRIPTOR_SHA256
    if profile == CHARGE_PUMP_SUPPLEMENT:
        return CHARGE_PUMP_DESCRIPTOR, CHARGE_PUMP_DESCRIPTOR_SHA256
    raise InputPreparationError("unsupported supplemental preparation profile")


def _supplemental_descriptor(profile, value):
    _, expected = supplemental_profile(profile)
    digest = hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if digest != expected:
        raise InputPreparationError("supplemental descriptor differs from the approved immutable schema")
    return value


class InputPreparationError(ValueError):
    """A source ambiguity that must be resolved before generation."""


def _original_spectre_program(text):
    # Parenthesized instances also occur in official SPICE templates. Only
    # original language/declaration evidence authorizes Spectre ground semantics.
    return bool(re.search(
        r"(?im)^\s*(?:simulator\s+lang\s*=\s*spectre\b|"
        r"(?:subckt|ends|global|parameters)\s)|generated for:\s*spectre", text))


def source_parse_policy(metadata):
    """Derive and validate interpretation authority from immutable raw source.

    Adapter output uses SPICE syntax, but an original Spectre GND remains an
    ordinary named node. Coarse adapter dialect labels are not an authority.
    Older metadata without a policy is re-derived, never granted old validity.
    """
    try:
        raw = Path(metadata["source_path"]).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != metadata["source_sha256"]:
            raise InputPreparationError("source parse policy raw source SHA256 mismatch")
        spectre = _original_spectre_program(raw.decode("utf-8-sig"))
    except (OSError, KeyError, UnicodeError, TypeError) as exc:
        raise InputPreparationError(f"source parse policy authority unavailable: {exc}") from exc
    policy = {
        "policy_version": SOURCE_PARSE_POLICY_VERSION,
        "source_sha256": digest,
        "authority": "original_source_language_or_declarations_not_parenthesized_instances",
        "original_language": "spectre" if spectre else "spice_or_derived_spice",
        "parser_kwargs": {"dialect": "spice", "ground_aliases": not spectre},
    }
    recorded = metadata.get("source_parse_policy")
    if recorded is not None and recorded != policy:
        raise InputPreparationError("source parse policy differs from raw-source authority")
    fingerprint = _source_policy_hash(policy)
    if metadata.get("source_parse_policy_sha256", fingerprint) != fingerprint:
        raise InputPreparationError("source parse policy SHA256 mismatch")
    return policy


def _source_policy_hash(policy):
    return hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source_parse_context(metadata):
    """SPICE-syntax parse_top/parse_design kwargs, bound to original semantics."""
    return dict(source_parse_policy(metadata)["parser_kwargs"])


def source_parse_policy_sha256(metadata):
    """Receipt identity; changing interpretation invalidates prior evidence."""
    return _source_policy_hash(source_parse_policy(metadata))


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


def _spectre_semantic_guards(trace, cells, *, check_numbers=True):
    """Fail closed when SPICE would change source numeric/name semantics.

    Inspect value positions only. Nodes and model/cell identifiers are never
    treated as numeric text, and no token is rewritten by these checks. A caller
    with its own numeric conversion check can retain identifier checks alone.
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
            if match.lastgroup == "num" and check_numbers:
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
    adapter = None
    if pid in PRIMITIVE_CELLS or pid == "prim_cmfb":
        top = PRIMITIVE_CELLS.get(pid, "CMFB_NMOS")
        adapter = "official_verilog_templates" if pid == "prim_cmfb" else "official_template_cell"
        official = "template_scope_review_required"
        notes.append("Official primitive-table crop and pinned template source; unlabelled polarity/body/size "
                     "details are not a complete image pin proof. Symbolic geometry stays symbolic.")
        if pid == "prim_dummy":
            official = "source_image_ambiguity"
            notes.append("Official Dummy gate/loop crossing has no junction dot; retain the documented "
                         "connection-reading ambiguity, not an unconditional exact-match claim.")
    elif pid in OTA_2019:
        top = "cascode_current_mirror_ota"
        official = "scope_review_required"
        notes.append("Official 2019 declared 10-MOS plus I3 DUT, retaining same-source top-level idc=20u "
                     "context and literal DC=idc. Both records share one source topology; "
                     "no foundry-model or full visible-pin proof.")
    elif pid == "cdb_lfa_comparator_clocked_alt":
        notes.append("Alternate official view of the original clocked-comparator source, not a new topology "
                     "or an authoritative pch_25 definition.")
    result = {"source_file": pair["primary_netlist"], "top": top,
            "scope": "declared_dut" if top else "whole_deck",
            "reference_image": reference_image, "reference_page": 1,
            "auxiliary_images": [x["file"] for x in pair["images"] if x["file"] != reference_image],
            "official_match_status": official, "official_match_notes": notes}
    if adapter:
        result.update(scope=adapter, source_adapter=adapter)
    return result


def _extension_provenance(pair_dir, record):
    """Check archived new source/crop bytes without inferring a model binding."""
    result = []
    for category in ("netlists", "images"):
        for entry in record[category]:
            path = pair_dir / entry["file"]
            expected = entry.get("crop_sha256", entry["sha256"])
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                raise InputPreparationError(f"official extension provenance mismatch: {path}")
            repo = entry.get("repo", record.get("repo", "https://github.com/ALIGN-analoglayout/ALIGN-public"))
            result.append(dict(entry, local_path=str(path.resolve()), category=category,
                               local_sha256=actual, source_repo=repo))
    return result


def _normalize_template(text, *, source, top):
    physical = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(physical)
              if re.match(r"^\s*\.subckt\s+" + re.escape(top) + r"(?:\s|$)", line)]
    if len(starts) != 1:
        raise InputPreparationError(f"official selected template {top!r} must have one declaration")
    start = starts[0]
    stop = next((i for i in range(start + 1, len(physical))
                 if re.match(r"^\s*\.ends(?:\s|$)", physical[i], re.I)), None)
    if stop is None:
        raise InputPreparationError(f"official selected template {top!r} has no closing line")
    # Historical template files contain unrelated duplicate declarations. Select
    # the explicit whole cell before parsing; retain every excluded physical row.
    result = normalize_source("".join(physical[start:stop + 1]), source=source, top=top)
    for row in result["trace"]:
        row["source_lines"] = [n + start for n in row["source_lines"]]
        if row.get("original_fields"):
            row["original_fields"]["source_lines"] = row["source_lines"]
    lines = result["text"].splitlines(keepends=True)
    for row in result["trace"]:
        if (row["disposition"] == "included" and row["keyword"] == ".ends" and
                len(row["tokens"]) > 1 and row["tokens"][1].lower() != top.lower()):
            # Only this explicit official-template recipe permits a correction;
            # raw tokens and physical source lines remain unchanged in the trace.
            row["normalized"] = ".ends " + top
            row["transformations"].append("official_selected_template_closing_name_correction")
            row["correction_reason"] = ("Pinned official template closes with a different cell name; "
                                        "selected declaration and complete device body retained.")
            lines[row["normalized_line"] - 1] = row["normalized"] + "\n"
    result["text"] = "".join(lines)

    def excluded(index):
        return {"source": source, "source_lines": [index + 1], "raw": physical[index].rstrip("\r\n"),
                "code": None, "tokens": [], "scope": None, "keyword": "", "block": "unselected_template_source",
                "disposition": "excluded_by_scope", "normalized": None,
                "reason": "outside the explicitly selected complete official template cell", "transformations": []}
    result["trace"] = ([excluded(i) for i in range(start)] + result["trace"] +
                       [excluded(i) for i in range(stop + 1, len(physical))])
    return result


def _normalize_cmfb(text, *, source, pair_dir):
    """Expand one audited structural module using its two official templates."""
    module = re.search(r"\bmodule\s+CMFB_NMOS\s*\(([^)]*)\)\s*;(.*?)\bendmodule\b", text, re.S)
    if module is None:
        raise InputPreparationError("official CMFB_NMOS module not found")
    ports = [p.strip() for p in module[1].split(",")]
    if ports != ["DA", "S", "DB", "GB"]:
        raise InputPreparationError("official CMFB module port declaration changed")
    template_path = pair_dir / "basic_template.sp"
    template_text = template_path.read_text(encoding="utf-8-sig")
    bridges = {"DCL_NMOS": "DCL_NMOS_S", "Switch_NMOS": "NMOS_S"}
    calls = list(re.finditer(r"(?m)^\s*(\w+)\s+(\w+)\s*\((.*?)\)\s*;[ \t]*$", module[2]))
    rest = module[2]
    for call in reversed(calls):
        rest = rest[:call.start()] + rest[call.end():]
    rest = re.sub(r"\binput\s+DA\s*,\s*S\s*,\s*DB\s*,\s*GB\s*;", "", rest)
    rest = re.sub(r"//[^\n]*", "", rest)
    if rest.strip() or len(calls) != 2:
        raise InputPreparationError("unsupported statement in official CMFB module; no statement discarded")
    output, provenance = [".subckt CMFB_NMOS " + " ".join(ports)], []
    for call in calls:
        primitive, name, connection_text = call.groups()
        suffix = re.fullmatch(r"(DCL_NMOS|Switch_NMOS)(_n\d+_X\d+_Y\d+)", primitive)
        if suffix is None:
            raise InputPreparationError(f"unsupported official CMFB primitive {primitive}")
        bindings = re.findall(r"\.(\w+)\s*\(\s*(\w+)\s*\)", connection_text)
        residue = re.sub(r"\.(\w+)\s*\(\s*(\w+)\s*\)", "", connection_text).replace(",", "").strip()
        template = normalize_source(template_text, source=str(template_path.resolve()), top=bridges[suffix[1]])
        header = next(r for r in template["trace"] if r["disposition"] == "included" and r["keyword"] == ".subckt")
        selected = [r for r in template["trace"] if r["disposition"] == "included" and r.get("original_fields")]
        bind = dict(bindings)
        if residue or len(bindings) != len(bind) or set(bind) != set(header["tokens"][2:]) or len(selected) != 1:
            raise InputPreparationError(f"incomplete/unsupported official CMFB port binding for {primitive}")
        row, fields = selected[0], selected[0]["original_fields"]
        if any(node not in bind for node in fields["nodes"]) or any(node not in ports for node in bind.values()):
            raise InputPreparationError(f"unbound official template node in {primitive}")
        nodes = [bind[node] for node in fields["nodes"]]
        output.append(" ".join([name] + nodes + [fields["master"]] + fields["parameters"]))
        source_line = text[:module.start(2) + call.start(1)].count("\n") + 1
        provenance.append({"source": source, "source_line": source_line, "raw_call": call[0],
                           "original_primitive": primitive, "original_instance": name,
                           "port_bindings": bindings, "uninterpreted_layout_suffix": suffix[2],
                           "template_source": str(template_path.resolve()), "template_cell": bridges[suffix[1]],
                           "template_source_lines": row["source_lines"], "template_raw": row["raw"],
                           "template_fields": fields, "normalized_line": len(output), "normalized": output[-1]})
    output.append(".ends CMFB_NMOS")
    result = normalize_source("\n".join(output) + "\n", source="<official CMFB template expansion>", top="CMFB_NMOS")
    result["source_adaptation"] = {"kind": "official_structural_verilog_and_explicit_templates",
        "source": source, "raw_source": text, "module_ports": ports, "instances": provenance,
        "note": ("Normalization trace indexes the derived SPICE; each instance above retains its original "
                 "Verilog call and template body. Layout suffixes supply no inferred sizes/counts.")}
    return result


def _comparator_descriptor(value):
    return _supplemental_descriptor(COMPARATOR_SUPPLEMENT, value)


def registry_for(metadata):
    """Return only the explicit interpretation context authorized for this row.

    Default native callers retain their previous None/align_registry behavior.
    The optional image-supported schema supplies a type/signature, never actual
    nodes, instance names, attributes, geometry, formal ports or numerical models.
    """
    context = metadata.get("registry_context")
    if context is None:
        if metadata.get("preparation_profile") not in (None, "strict_source_v1"):
            raise InputPreparationError("unsupported preparation profile without explicit schema context")
        return align_registry if metadata.get("requires_registry") else None
    if (not isinstance(context, dict) or
            metadata.get("preparation_profile") != context.get("profile")):
        raise InputPreparationError("unsupported supplemental preparation profile")
    try:
        descriptor = _supplemental_descriptor(context["profile"],
                                               json.loads(Path(context["descriptor_path"]).read_text()))
        ident = metadata["id"]
        expected = descriptor["approved_sources"].get(ident)
        source_path = Path(metadata["source_path"])
        source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
        if expected is None or source_hash != expected or metadata["source_sha256"] != expected:
            raise InputPreparationError("supplemental source hash/case is not approved")
        image_path = Path(context["authority_image_path"])
        image_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()
        if image_hash != descriptor["authority_image"]["sha256"]:
            raise InputPreparationError("supplemental official image hash mismatch")
        for authority in descriptor.get("authority_files", []):
            authority_path = Path(context["authority_root"]) / authority["relative_path"]
            if hashlib.sha256(authority_path.read_bytes()).hexdigest() != authority["sha256"]:
                raise InputPreparationError("supplemental official declaration hash mismatch")
        if metadata.get("top") is not None or metadata.get("scope") != "whole_deck":
            raise InputPreparationError("supplemental must preserve the undeclared whole-deck scope")
        # The approved raw source, not mutable metadata or a display-derived
        # netlist, remains the authority for the source circuit being compared.
        expected_text = normalize_source(source_path.read_text(encoding="utf-8-sig"),
                                         source=str(source_path.resolve()), top=None)["text"]
        if Path(metadata["normalized_path"]).read_text(encoding="utf-8") != expected_text:
            raise InputPreparationError("supplemental normalized input differs from the approved original source")
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise InputPreparationError(f"invalid supplemental binding: {exc}") from exc
    specs = descriptor.get("primitives") or [descriptor["primitive"]]
    signatures = {p["master"]: (p["kind"], tuple(p["ordered_roles"]), 0) for p in specs}

    def registry(model):
        # Only explicit finite signatures; native SPICE ordinary case folding.
        return signatures.get(model.lower()) or align_registry(model)

    return registry


def load_prepared(metadata):
    """Load the exact normalized file with the recorded selected DUT/registry.

    A caller must pass this Circuit to source-sensitive verification, rather than
    silently reloading X-called bare MOS inputs without the explicit registry.
    """
    if metadata["input_status"] != "parsed":
        raise InputPreparationError(f"{metadata['id']}: {metadata.get('blocked_reason')}")
    path = Path(metadata["normalized_path"])
    circuit = parse_top(path.read_text(encoding="utf-8"), metadata["id"], top=metadata["top"],
                        profile="r3", title=False, registry=registry_for(metadata) or align_registry,
                        **source_parse_context(metadata),
                        file=str(path), base_dir=path.parent)
    circuit.meta["source_parse_context"] = source_parse_context(metadata)
    circuit.meta["source_parse_policy"] = source_parse_policy(metadata)
    circuit.meta["source_parse_policy_sha256"] = source_parse_policy_sha256(metadata)
    unresolved = [d for d in circuit.devices if d.kind in ("subckt", "blackbox") or d.blackbox]
    if unresolved:
        raise InputPreparationError("unresolved flat primitive/subcircuit: " + "; ".join(
            f"{d.name}: master {d.model!r}, pins {dict(d.pins)!r}" for d in unresolved))
    return circuit


def prepare_pair(pair_dir, record, output_dir, *, decision=None, parameter_context=None, registry_context=None):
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
    if registry_context is not None:
        profile = registry_context.get("profile")
        supplemental_profile(profile)
        limitation = ("Official-image-supported structural schema only; original pch_25 numerical model unavailable. "
                      "No foundry identity, voltage rating or numerical defaults supplied."
                      if profile == COMPARATOR_SUPPLEMENT else
                      "Explicit adopted structural schema only; original numerical model unavailable. "
                      "No recovered original library, foundry identity, voltage rating or numerical defaults supplied.")
        metadata.update(preparation_profile=profile, registry_context=dict(registry_context),
                        registry=profile,
                        simulation_status="not_simulatable", simulation_blocker="original_model_unavailable",
                        simulation_limitation=limitation)
    try:
        metadata["source_parse_policy"] = source_parse_policy(metadata)
        metadata["source_parse_policy_sha256"] = source_parse_policy_sha256(metadata)
        text = path.read_text(encoding="utf-8-sig")
        if record["id"] in EXTENSION_IDS:
            metadata["official_sources"] = _extension_provenance(pair_dir, record)
        adapter = decision.get("source_adapter")
        if adapter == "official_template_cell":
            normalized = _normalize_template(text, source=str(path.resolve()), top=decision["top"])
        elif adapter == "official_verilog_templates":
            normalized = _normalize_cmfb(text, source=str(path.resolve()), pair_dir=pair_dir)
        else:
            normalized = normalize_source(text, source=str(path.resolve()),
                                          top=decision["top"], parameter_context=parameter_context)
    except InputPreparationError as exc:
        metadata["blocked_reason"] = str(exc)
        metadata["blocker_class"] = "source_structure"
        trace_path.write_text(json.dumps({"error": str(exc), "source": path.read_text()}, indent=2), encoding="utf-8")
        return metadata
    normalized_path.write_text(normalized.pop("text"), encoding="utf-8")
    trace_path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    metadata["requires_registry"] = normalized["requires_registry"] or registry_context is not None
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


def prepare_comparator_supplement(pairs_dir, output_dir, *, descriptor=None):
    """Separate opt-in evidence for the two approved clocked-comparator rows.

    Preserve freshly replayed strict blocked records; this never modifies the
    strict 55-case manifest or registers a globally available custom master.
    """
    pairs_dir, output_dir = Path(pairs_dir), Path(output_dir)
    descriptor = _comparator_descriptor(descriptor if descriptor is not None else
                                       json.loads(COMPARATOR_DESCRIPTOR.read_text()))
    manifest = json.loads((pairs_dir / "manifest.json").read_text(encoding="utf-8-sig"))
    selected = {r["id"]: r for r in manifest["pairs"] if r["id"] in descriptor["approved_sources"]}
    if set(selected) != set(descriptor["approved_sources"]):
        raise InputPreparationError("both approved comparator reference records must be available")
    output_dir.mkdir(parents=True, exist_ok=True)
    descriptor_path = output_dir / "schema.json"
    descriptor_path.write_text(json.dumps(descriptor, indent=2) + "\n", encoding="utf-8")
    context = {"profile": COMPARATOR_SUPPLEMENT, "descriptor_path": str(descriptor_path.resolve()),
               "authority_image_path": str((pairs_dir / descriptor["authority_image"]["relative_path"]).resolve()),
               "authority": "official_image_adjudicated_structural_only"}
    items = []
    for ident, record in selected.items():
        strict = prepare_pair(pairs_dir / ident, record, output_dir / "strict_source")
        if strict["input_status"] != "blocked":
            raise InputPreparationError(f"{ident}: strict source profile unexpectedly no longer blocked")
        supplemental = prepare_pair(pairs_dir / ident, record, output_dir / "prepared",
                                    registry_context=context)
        supplemental["strict_source_input_status"] = strict["input_status"]
        supplemental["strict_source_record"] = strict
        supplemental["official_match_notes"] = supplemental["official_match_notes"] + [
            "Supplement supplies only image-supported pch_25 PMOS D/G/S/B interpretation; strict source remains blocked. Alternative drawing omits bulk details; no full image-pin equality or original-model simulation claim."]
        items.append(supplemental)
    return {"schema": SCHEMA, "preparation_profile": COMPARATOR_SUPPLEMENT,
            "source_repo": manifest["source_repo"], "source_commit": manifest["commit"],
            "meaning": "Supplemental structural preparation only; strict-source blocked and original numerical model unavailable.",
            "summary": dict(Counter(x["input_status"] for x in items)), "unexpected_failures": [], "pairs": items}


def prepare_gate_driver_supplement(pairs_dir, output_dir, *, descriptor=None):
    """Prepare only the source-bound gate-driver structural supplement.

    Official MockPDK type evidence is explicitly adopted, image corroborated,
    and never claimed as the original source's technology/model binding.
    """
    pairs_dir, output_dir = Path(pairs_dir), Path(output_dir)
    descriptor = _supplemental_descriptor(
        GATE_DRIVER_SUPPLEMENT, descriptor if descriptor is not None else
        json.loads(GATE_DRIVER_DESCRIPTOR.read_text()))
    manifest = json.loads((pairs_dir / "manifest.json").read_text(encoding="utf-8-sig"))
    selected = [r for r in manifest["pairs"] if r["id"] in descriptor["approved_sources"]]
    if len(selected) != 1 or {r["id"] for r in selected} != set(descriptor["approved_sources"]):
        raise InputPreparationError("the exact approved gate-driver source record must be available")
    output_dir.mkdir(parents=True, exist_ok=True)
    descriptor_path = output_dir / "schema.json"
    descriptor_path.write_text(json.dumps(descriptor, indent=2) + "\n", encoding="utf-8")
    context = {"profile": GATE_DRIVER_SUPPLEMENT, "descriptor_path": str(descriptor_path.resolve()),
               "authority_image_path": str((pairs_dir / descriptor["authority_image"]["relative_path"]).resolve()),
               "authority_root": str(pairs_dir.resolve()), "authority": descriptor["authority"]}
    record = selected[0]
    strict = prepare_pair(pairs_dir / record["id"], record, output_dir / "strict_source")
    if strict["input_status"] != "blocked":
        raise InputPreparationError("gate-driver strict source profile unexpectedly no longer blocked")
    item = prepare_pair(pairs_dir / record["id"], record, output_dir / "prepared", registry_context=context)
    item.update(strict_source_input_status=strict["input_status"], strict_source_record=strict)
    item["official_match_notes"] += [
        "Official-MockPDK-schema-supported, image-corroborated structural supplement only; "
        "strict source remains blocked. Unlabelled image has ambiguous lower-stack name assignment. "
        "No recovered original PDK binding, full named-image pin proof or numerical validation."]
    return {"schema": SCHEMA, "preparation_profile": GATE_DRIVER_SUPPLEMENT,
            "source_repo": manifest["source_repo"], "source_commit": manifest["commit"],
            "meaning": "Explicitly adopted structural context; original library binding and numerical model unavailable.",
            "summary": {item["input_status"]: 1}, "unexpected_failures": [], "pairs": [item]}

def prepare_charge_pump_supplement(pairs_dir, output_dir, *, descriptor=None):
    """Prepare only the source-bound charge-pump structural supplement.

    Two-terminal MIM image evidence and exact HVT schema are explicitly adopted,
    and never claimed as the original source's technology/model binding.
    """
    pairs_dir, output_dir = Path(pairs_dir), Path(output_dir)
    descriptor = _supplemental_descriptor(
        CHARGE_PUMP_SUPPLEMENT, descriptor if descriptor is not None else
        json.loads(CHARGE_PUMP_DESCRIPTOR.read_text()))
    manifest = json.loads((pairs_dir / "manifest.json").read_text(encoding="utf-8-sig"))
    selected = [r for r in manifest["pairs"] if r["id"] in descriptor["approved_sources"]]
    if len(selected) != 1 or {r["id"] for r in selected} != set(descriptor["approved_sources"]):
        raise InputPreparationError("the exact approved charge-pump source record must be available")
    output_dir.mkdir(parents=True, exist_ok=True)
    descriptor_path = output_dir / "schema.json"
    descriptor_path.write_text(json.dumps(descriptor, indent=2) + "\n", encoding="utf-8")
    context = {"profile": CHARGE_PUMP_SUPPLEMENT, "descriptor_path": str(descriptor_path.resolve()),
               "authority_image_path": str((pairs_dir / descriptor["authority_image"]["relative_path"]).resolve()),
               "authority_root": str(pairs_dir.resolve()), "authority": descriptor["authority"]}
    record = selected[0]
    strict = prepare_pair(pairs_dir / record["id"], record, output_dir / "strict_source")
    if strict["input_status"] != "blocked":
        raise InputPreparationError("charge-pump strict source profile unexpectedly no longer blocked")
    item = prepare_pair(pairs_dir / record["id"], record, output_dir / "prepared", registry_context=context)
    item.update(strict_source_input_status=strict["input_status"], strict_source_record=strict)
    item["official_match_notes"] += [
        "Official-image-adjudicated MIM and MockPDK-supported HVT structural supplement only; "
        "strict source remains blocked. MIM p/n denote source positions only, not electrode polarity. "
        "No recovered original PDK binding, full named-image pin proof or numerical validation."]
    return {"schema": SCHEMA, "preparation_profile": CHARGE_PUMP_SUPPLEMENT,
            "source_repo": manifest["source_repo"], "source_commit": manifest["commit"],
            "meaning": "Explicitly adopted structural context; original library binding and numerical model unavailable.",
            "summary": {item["input_status"]: 1}, "unexpected_failures": [], "pairs": [item]}


def prepare_all(pairs_dir, output_dir, *, context_dir=None, manifest_path=None):
    """Prepare every supplied pair; known blockers are data, not exit failure.

    The default manifest includes the verified 55-pair extension. An explicit
    archived manifest permits exact original-39 replay without changing recipes.
    """
    pairs_dir, output_dir = Path(pairs_dir), Path(output_dir)
    if context_dir is None and (pairs_dir / "context/ota_testbench").is_dir():
        context_dir = pairs_dir / "context/ota_testbench"
    manifest_path = Path(manifest_path) if manifest_path is not None else pairs_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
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
