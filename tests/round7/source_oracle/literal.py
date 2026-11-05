"""Small independent readers of the frozen source languages, using only stdlib.

These readers produce reviewer facts, not Circuit objects or generator inputs.
They deliberately do not import the production adapter, grammar or extractor.
"""
import hashlib
import json
import re


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def tokens(text):
    """Keep quoted/braced/function expressions literal, including their delimiters."""
    out, word, quote, depth = [], [], None, 0
    for char in text:
        if quote:
            word.append(char)
            if char == quote:
                quote = None
        elif char in "'\"":
            word.append(char); quote = char
        elif char in "({":
            word.append(char); depth += 1
        elif char in ")}":
            word.append(char); depth -= 1
            if depth < 0:
                raise ValueError("unbalanced expression")
        elif char.isspace() and depth == 0:
            if word:
                out.append("".join(word)); word = []
        else:
            word.append(char)
    if quote or depth:
        raise ValueError("unterminated expression")
    if word:
        out.append("".join(word))
    return out


def field(raw=None, *, reason="not present in original source", state=None):
    if state is None:
        state = "supplied" if raw is not None else "unspecified"
    out = {"state": state, "raw": raw}
    if raw is None or state != "supplied":
        out["reason"] = reason
    return out


def parameter_facts(items):
    values = []
    for token in items:
        if "=" not in token:
            raise ValueError("unclassified parameter token: " + token)
        name, raw = token.split("=", 1)
        if not name or not raw:
            raise ValueError("empty parameter field")
        values.append({"name": name, "raw": raw, "raw_token": token})
    return values


def device(identity, invocation, kind, roles, nets, model, params, raw, lines):
    presence = {}
    for field_name, aliases in {"width": {"w"}, "length": {"l"}, "area": {"area"}, "multiplicity": {"m", "mult"}}.items():
        supplied = [p for p in params if p["name"].lower() in aliases]
        presence[field_name] = {"state": "supplied", "raw_fields": supplied} if supplied else field()
    return {"identity": identity, "invocation": invocation, "kind": kind,
            "terminals": [{"order": i + 1, "role": r, "net": n} for i, (r, n) in enumerate(zip(roles, nets, strict=True))],
            "model": field(model), "model_definition": field(model, state="unresolved", reason="original model definition/version unavailable") if model is not None else field(state="not_applicable", reason="no source model token"),
            "parameters": params, "raw": raw, "lines": lines,
            "presence": presence}


def literal_source(data, *, dialect, schemas=None):
    text = data.decode() if isinstance(data, bytes) else data
    physical, logical = [], []
    for line_number, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        kind = "blank" if not stripped else "comment" if stripped.startswith("*") else "continuation" if stripped.startswith("+") else "statement"
        physical.append({"line": line_number, "kind": kind, "raw": raw})
        if kind == "continuation":
            if not logical or logical[-1]["kind"] != "statement":
                raise ValueError("orphan continuation")
            logical[-1]["raw"] += "\n" + raw
            logical[-1]["joined"] += " " + stripped[1:].strip()
            logical[-1]["lines"].append(line_number)
        else:
            logical.append({"kind": kind, "raw": raw, "joined": stripped, "lines": [line_number]})
    result = {"source_sha256": digest(data), "dialect": dialect, "root_interface": "not_declared", "aliases": [],
              "devices": [], "physical_lines": physical, "statements": [], "directives": [], "dependencies": []}
    control = False
    for row in logical:
        raw, line_ids, stripped = row["raw"], row["lines"], row["joined"]
        classification = row["kind"]
        if classification not in ("blank", "comment"):
            if dialect == "spectre_fragment":
                match = re.fullmatch(r"(\S+)\s+\(([^()]*)\)\s+(\S+)(.*)", stripped)
                if not match:
                    raise ValueError("unclassified Spectre statement")
                identity, pin_text, model, tail = match.groups()
                if model in ("npn", "pnp"):
                    roles, kind = ("C", "B", "E", "S"), model
                elif model in ("nmos4", "pmos4"):
                    roles, kind = ("D", "G", "S", "B"), model[:-1]
                else:
                    raise ValueError("unknown Spectre source master")
                nets = pin_text.split()
                params = parameter_facts(tokens(tail))
                result["devices"].append(device(identity, identity[0], kind, roles, nets, model, params, raw, line_ids))
                classification = "device"
            elif stripped.startswith("."):
                keyword = stripped.split()[0].lower()
                if keyword not in (".end", ".param", ".lib", ".include", ".control", ".endc", ".subckt", ".ends"):
                    raise ValueError("unsupported directive: " + keyword)
                if keyword == ".control":
                    if control: raise ValueError("nested control block")
                    control = True
                if keyword == ".endc":
                    if not control: raise ValueError("orphan endc")
                    control = False
                if keyword == ".subckt": result["root_interface"] = "declared"
                classification = "directive"
                result["directives"].append({"raw": raw, "scope": "control" if control or keyword == ".endc" else "root", "lines": line_ids})
                if keyword in (".lib", ".include"):
                    result["dependencies"].append({"raw": stripped, "state": "unresolved"})
            elif control:
                if stripped.split()[0].lower() not in ("tran", "write"):
                    raise ValueError("unsupported control command")
                classification = "control"
                result["directives"].append({"raw": raw, "scope": "control", "lines": line_ids})
            else:
                ts = tokens(stripped)
                if ts[0].startswith("X"):
                    params_at = next((i for i, v in enumerate(ts) if "=" in v), len(ts))
                    model = ts[params_at - 1]
                    if model not in (schemas or {}):
                        raise ValueError("missing explicit source schema: " + model)
                    kind, roles = schemas[model]
                    nets = ts[1:params_at - 1]
                    params = parameter_facts(ts[params_at:])
                elif ts[0].startswith("V"):
                    kind, roles, nets, model = "voltage", ("+", "-"), ts[1:3], None
                    params = [{"name": "value", "raw": " ".join(ts[3:]), "raw_token": " ".join(ts[3:])}]
                else:
                    raise ValueError("unclassified electrical statement: " + ts[0])
                result["devices"].append(device(ts[0], ts[0][0], kind, roles, nets, model, params, raw, line_ids))
                classification = "device"
        result["statements"].append({"kind": classification, "raw": raw, "lines": line_ids})
    if control:
        raise ValueError("unclosed control block")
    return result


def limited_json(data):
    def unique(pairs):
        values = {}
        for key, value in pairs:
            if key in values: raise ValueError("duplicate JSON key")
            values[key] = value
        return values
    parsed = json.loads(data, object_pairs_hook=unique)
    if set(parsed) != {"ckt_type", "ckt_netlist"}:
        raise ValueError("unknown source JSON root field")
    components = []
    for index, item in enumerate(parsed["ckt_netlist"]):
        if set(item) != {"component_type", "port_connection"}:
            raise ValueError("unknown source component field")
        name, pins = item["component_type"], item["port_connection"]
        supported = {"Res": ("Neg", "Pos"), "Cap": ("Neg", "Pos"), "PMOS": ("Drain", "Gate", "Source"),
                     "NMOS": ("Drain", "Gate", "Source"), "Diso_amp": ("InN", "InP", "Out")}
        if name not in supported or tuple(pins) != supported[name]:
            raise ValueError("unknown/missing/extra/reordered known source roles")
        components.append({"row_id": f"row:{index}", "source_type": name,
                           "source_identity": field(reason="JSON supplies no instance name"),
                           "terminals": [{"order": i + 1, "role": r, "net": n}for i, (r, n)in enumerate(pins.items())],
                           "unknown_fields": {k: field() for k in ("bulk", "model", "value", "width", "length", "multiplicity")}})
    return {"source_sha256": digest(data), "kind": "limited", "ckt_type": parsed["ckt_type"],
            "root_interface": "not_declared", "aliases": [], "components": components,
            "row_ledger": [{"row": i, "raw": item} for i, item in enumerate(parsed["ckt_netlist"])]}


def xschem_declared_pins(data):
    """Read literal B5 order and optional numbering, never a native extraction."""
    text = data.decode() if isinstance(data, bytes) else data
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("B 5 "):
            continue
        raw = line[line.index("{") + 1:line.rindex("}")]
        attrs = dict(v.split("=", 1) for v in tokens(raw))
        out.append({"name": attrs["name"], "sim_pinnumber": attrs.get("sim_pinnumber"), "line": number,
                    "raw_attributes": raw})
    return out
