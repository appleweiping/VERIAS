"""Spectre -> SPICE front-end translation (round 5, ALIGN CircuitsDatabase decks).

The strict front end accepts Spectre *instance* syntax only (AnalogGenie). ALIGN's CircuitsDatabase ships Cadence
Spectre decks with `subckt ... ends`, `global`, `parameters`, unparenthesised instances and instance names whose
first letter is not a SPICE element letter (`N1 n1 vin vgnd vgnd nmos`, `R0 a b resistor r=20000`). This module
rewrites such a deck into SPICE, line for line (one output line per input line, so every ledger record still points
to the original file:line), and records each instance whose name had to gain an element letter as an
'*n2s:map inst <emitted> <original>' pragma, which the parser applies (`restore_names`), so device names stay the
designer's names.

Rules (each one checked by tests/round5/test_spectre_front_end.py):
  * `// ...` comments and blank lines are kept as '*' comments; `simulator lang=spectre|spice` switches the section
    (spice sections pass through unchanged).
  * `global a b 0`          -> `.global a b` (node 0 is global in SPICE anyway)
  * `parameters k=v ...`    -> `.param k=v ...`
  * `[inline] subckt n p..` -> `.subckt n p..` (ports may be parenthesised); `ends [n]` -> `.ends [n]`
  * `model n type k=v`      -> `.model n type k=v`
  * instance `name [(] nodes [)] master [k=v ...]`: master = the last token before the first k=v;
      - a subckt defined in the deck -> X (node count checked by the parser)
      - resistor/capacitor/inductor/vsource/isource/vcvs/vccs/diode keywords -> R/C/L/V/I/E/G/D
        (vsource/isource: `dc=v` / `type=dc dc=v` / `mag=` become SPICE source values; anything else is kept as
        k=v text so the parser decides)
      - explicit MOS keywords, declared model types and registered MOS primitives retain their kinds; unknown
        masters stay X calls rather than guessing a MOS from the number of nodes
  * analysis / control statements (`name ac ...`, `name tran ...`, `simulatorOptions options ...`, `save`, `ic`)
    are rejected by default. Explicit lenient translation records every exclusion; the direct parser marks its
    ledger incomplete rather than claiming complete-source validation.
  * numbers: a literal Spectre `M` suffix becomes SPICE `meg`; every emitted value is checked for equivalent
    semantics. Unsupported suffix/expression conversions and case-folding ambiguities are rejected.
Anything the translator does not understand is passed through unchanged, so the strict parser still rejects it.
"""
from __future__ import annotations

import re
import hashlib

__all__ = ["looks_like_spectre", "spectre_to_spice", "SpectreTranslation"]

_KW_RE = re.compile(r"^\s*(?:inline\s+)?(subckt|ends|global|parameters|model)\b", re.I)
_SIM_RE = re.compile(r"^\s*simulator\s+lang\s*=\s*(spectre|spice)\b", re.I)
_ANALYSES = {"ac", "dc", "tran", "noise", "pss", "pac", "pnoise", "pxf", "hb", "hbac", "hbnoise", "sp", "stb", "xf",
             "options", "info", "set", "shell", "sweep", "montecarlo", "alter", "altergroup", "check", "checklimit",
             "dcmatch", "envlp", "pz", "qpss", "qpac", "sens", "fourier", "tdr"}
_PRIM = {"resistor": "R", "capacitor": "C", "inductor": "L", "vsource": "V", "isource": "I", "vcvs": "E",
         "vccs": "G", "diode": "D"}
_SPECTRE_NUM = re.compile(r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)M$")


class SpectreTranslation(str):
    """The translated SPICE text; `.renamed` maps emitted -> original instance names, `.dropped` lists the
    (line, statement) pairs turned into comments."""
    renamed: dict
    dropped: list


def looks_like_spectre(text: str) -> bool:
    """True when the deck uses Spectre statements the strict parser rejects (subckt/ends/global/parameters/model
    without a dot, or a `simulator lang=spectre` section with such statements)."""
    for line in text.splitlines():
        s = line.split("//", 1)[0]
        if not s.strip() or s.lstrip().startswith(("*", ".", "+")):
            continue
        if _KW_RE.match(s):
            return True
    return False


def _num(tok: str) -> str:
    m = _SPECTRE_NUM.match(tok)
    converted = m.group(1) + "meg" if m else tok
    # Validate the value actually emitted. Only a complete literal M suffix is
    # rewritten; expressions containing dialect-dependent suffixes stay blocked.
    from .numbers import classify
    from .params import _TOK_RE, strip_delims
    before, after = classify(tok, "spectre"), classify(converted, "spice")
    if before[0] == "num" and after[0] == "num" and before[1] == after[1]:
        return converted
    if before[0] != "none" or after[0] != "none":
        raise ValueError(f"numeric dialect ambiguity {tok!r}: Spectre {before[:2]}, SPICE {after[:2]}")
    for match in _TOK_RE.finditer(strip_delims(tok)):
        if match.lastgroup != "num":
            continue
        token = match.group("num")
        a, b = classify(token, "spectre"), classify(token, "spice")
        if a[0] != "num" or b[0] != "num" or a[1] != b[1]:
            raise ValueError(f"numeric dialect ambiguity inside expression {tok!r}: {token!r}")
    return converted


def _kv_fix(tok: str) -> str:
    if "=" in tok:
        k, v = tok.split("=", 1)
        return f"{k}={_num(v)}"
    return _num(tok)


def _split(code: str) -> list:
    """Reuse the strict lexer's complete grouped value tokens.

    Only a standalone node group in its grammatical position becomes a node
    tuple. Parentheses inside assignments/functions must remain value text.
    """
    from .lexer import lex
    statements = lex(code, dialect="spectre", title=False)
    tokens = [t.text for statement in statements for t in statement.tokens]
    node_position = 2 if tokens and tokens[0].lower() == "subckt" else 1
    return [("(", token[1:-1].split())
            if i == node_position and "=" not in tokens[0] and token.startswith("(") and token.endswith(")")
            else token for i, token in enumerate(tokens)]


def _subckt_names(lines) -> dict:
    names = {}
    for line in lines:
        s = line.split("//", 1)[0]
        m = re.match(r"^\s*(?:inline\s+)?\.?subckt\s+(\S+)\s*\(?([^)]*)\)?", s, re.I)
        if m:
            names[m.group(1).lower()] = len(m.group(2).split())
    return names


def _source_values(kvs):
    """SPICE value tokens of a Spectre vsource/isource (dc=, mag=, phase=); other keys stay as k=v text."""
    d = {}
    rest = []
    for t in kvs:
        k, v = t.split("=", 1)
        d[k.lower()] = v
        if k.lower() not in ("dc", "mag", "phase") and not (k.lower() == "type" and v.lower() == "dc"):
            rest.append(_kv_fix(t))
    if "type" in d and d["type"].lower() != "dc":
        raise ValueError(f"unsupported Spectre source type {d['type']!r}; no SPICE waveform conversion")
    vals = []
    if "dc" in d:
        vals += ["DC", _num(d["dc"])]
    if "mag" in d:
        vals += ["AC", _num(d["mag"])] + ([_num(d["phase"])] if "phase" in d else [])
    elif "phase" in d:
        rest.append("phase=" + _num(d["phase"]))
    return vals + rest


def _source_guard(text: str, source: str):
    """Use the same conservative source-identity guard as strict ALIGN admission.

    SPICE language sections retain SPICE case rules. The translator separately
    checks numeric semantics at the actual emitted value positions.
    """
    from ..align_inputs import normalize_source, _spectre_semantic_guards
    shadow, lang = [], "spectre"
    for line in text.splitlines():
        switch = _SIM_RE.match(line)
        if switch:
            lang = switch.group(1).lower()
        shadow.append(re.sub(r"^(\s*)inline\s+(?=subckt\b)", r"\1", line, flags=re.I)
                      if lang == "spectre" else "")
    normalized = normalize_source("\n".join(shadow), source=source)
    trace = normalized["trace"]
    cells = {name.lower(): name for name in normalized["selected_definitions"]}
    issues = []
    for issue in normalized["case_collisions"]:
        # The adapter's summary names both colliding spellings; bind it to the
        # original line carrying the later spelling for the direct parser.
        later = issue.rsplit(":", 1)[-1].strip().split("/")[-1]
        row = next((r for r in trace if later in r["tokens"] or
                    later in (r.get("original_fields") or {}).get("nodes", ())), None)
        line = min(row["source_lines"]) if row else 1
        issues.append(f"{source}:{line}: {issue}")
    issues += _spectre_semantic_guards(trace, cells, check_numbers=False)
    models = {}
    for row in trace:
        if row["keyword"] in (".model", "model") and len(row["tokens"]) > 1:
            name = row["tokens"][1]
            old = models.setdefault(name.lower(), name)
            if old != name:
                issues.append(f"{source}:{min(row['source_lines'])}: model case collision: {old}/{name}")
    for row in trace:
        if row["keyword"] in (".model", "model"):
            continue
        fields = row.get("original_fields")
        master = fields["master"] if fields else None
        if master and master.lower() in models and master != models[master.lower()]:
            issues.append(f"{source}:{min(row['source_lines'])}: case-sensitive model reference {master!r} "
                          f"differs from declaration {models[master.lower()]!r}")
    if issues:
        raise ValueError("Spectre source cannot be represented faithfully as SPICE:\n" + "\n".join(sorted(set(issues))))
    return trace


def spectre_to_spice(text: str, *, strict: bool = True, source: str = "<input>", registry=None) -> SpectreTranslation:
    trace = _source_guard(text, source)
    lines = text.splitlines()
    subckts = _subckt_names(lines)
    model_types = {}
    for row in trace:
        if row["keyword"] in (".model", "model") and len(row["tokens"]) > 2:
            model_types[row["tokens"][1]] = row["tokens"][2].split("(", 1)[0].lower()
    out, renamed, dropped = [], {}, []
    lang = "spectre"
    joined_from = None
    for idx, raw in enumerate(lines):
        def located(fn, *args):
            try:
                return fn(*args)
            except ValueError as error:
                raise ValueError(f"{source}:{idx + 1}: {error}") from error

        fix = lambda token: located(_kv_fix, token)
        if joined_from is not None:          # continuation of the previous Spectre statement (consumed there)
            out.append("*" + raw)
            joined_from = joined_from if raw.rstrip().endswith("\\") else None
            continue
        m = _SIM_RE.match(raw)
        if m:
            lang = m.group(1).lower()
            out.append("* " + raw.strip())
            continue
        if lang == "spice":
            out.append(raw)
            continue
        code = raw
        if code.rstrip().endswith("\\"):      # Spectre line continuation: join the following lines
            parts, k = [code.rstrip()[:-1]], idx + 1
            while k < len(lines):
                nxt = lines[k]
                parts.append(nxt.rstrip()[:-1] if nxt.rstrip().endswith("\\") else nxt)
                if not nxt.rstrip().endswith("\\"):
                    break
                k += 1
            code = " ".join(parts)
            joined_from = idx
        code = code.split("//", 1)[0]
        st = code.strip()
        if not st:
            out.append("*" + raw if raw.strip() else "")
            continue
        if st.startswith(("*", ".", "+")):   # SPICE spellings inside a Spectre deck pass through
            out.append(raw)
            continue
        low = st.lower()
        first = low.split()[0]
        if first == "inline":
            st = st[len("inline"):].strip()
            low = st.lower()
            first = low.split()[0]
        if first == "global":
            nets = [n for n in st.split()[1:] if n != "0"]
            out.append(".global " + " ".join(nets) if nets else "* " + st)
            continue
        if first == "parameters":
            out.append(".param " + " ".join(fix(t) for t in _split(st[len("parameters"):]) if isinstance(t, str)))
            continue
        if first == "subckt":
            toks = _split(st)
            name = toks[1]
            ports = []
            for t in toks[2:]:
                ports += t[1] if isinstance(t, tuple) else [fix(t) if "=" in t else t]
            out.append(f".subckt {name} " + " ".join(ports))
            continue
        if first == "ends":
            out.append(".ends " + " ".join(st.split()[1:]))
            continue
        if first == "model":
            out.append("." + " ".join(fix(t) for t in st.split()))
            continue
        if first in ("save", "ic", "nodeset", "include", "ahdl_include", "statistics", "export"):
            out.append("* [n2s spectre: not a circuit statement] " + st)
            dropped.append((idx + 1, st))
            continue
        toks = _split(st)
        name = toks[0] if isinstance(toks[0], str) else None
        rest = toks[1:]
        # master = last plain token before the first k=v
        kv_at = next((i for i, t in enumerate(rest) if isinstance(t, str) and "=" in t), len(rest))
        head = rest[:kv_at]
        kvs = [t for t in rest[kv_at:] if isinstance(t, str)]
        if name is None or not head:
            out.append(raw)
            continue
        master = head[-1] if isinstance(head[-1], str) else None
        nodes = []
        for t in head[:-1]:
            nodes += t[1] if isinstance(t, tuple) else [t]
        if master is None:
            out.append(raw)
            continue
        ml = master.lower()
        if ml in _ANALYSES or (not nodes and ml not in subckts):
            out.append("* [n2s spectre: analysis/control statement] " + st)
            dropped.append((idx + 1, st))
            continue
        if ml in subckts:
            letter = "X"
        elif ml in _PRIM:
            letter = _PRIM[ml]
        elif ml in ("nmos", "pmos", "nmos4", "pmos4"):
            letter = "M" if len(nodes) == 4 else "X"
        else:
            letter = "X"
            declared = model_types.get(master)
            if declared in ("nmos", "pmos", "npn", "pnp", "d", "diode"):
                letter = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "d": "D", "diode": "D"}[declared]
            elif registry is not False:
                lookup = registry
                if lookup is None:
                    from ..pdk import lookup
                registered = lookup(master)
                if registered and registered[0] in ("nmos", "pmos") and len(nodes) == 4:
                    letter = "M"
        emitted = name if name[0].upper() == letter else letter + name
        if emitted != name:
            renamed[emitted] = name
        if letter in ("V", "I"):
            body = nodes + located(_source_values, kvs)
        elif letter in ("R", "C", "L", "E", "G"):
            body = nodes + [master] + [fix(t) for t in kvs]
            if letter in ("E", "G"):         # vcvs gain=k -> E n+ n- nc+ nc- k
                gain = [t.split("=", 1)[1] for t in kvs if t.lower().startswith("gain=")]
                if not gain:
                    raise ValueError(f"{source}:{idx + 1}: Spectre {master} requires an explicit gain")
                body = nodes + [located(_num, gain[0])] + [fix(t) for t in kvs
                                                         if not t.lower().startswith("gain=")]
        else:
            body = nodes + [master] + [fix(t) for t in kvs]
        out.append(" ".join([emitted] + body))
    pragmas = [f"*n2s:map inst {e} {o}" for e, o in sorted(renamed.items())]
    # pragmas go on the first comment-only line slots would shift numbering; append them at the end instead
    res = SpectreTranslation("\n".join(out + pragmas) + "\n")
    res.renamed = renamed
    res.dropped = dropped
    excluded = dict(dropped)
    res.source_trace = [{"source": source, "source_lines": [i + 1], "raw": raw,
                         "normalized": out[i],
                         "disposition": "excluded_unsupported" if i + 1 in excluded else "translated_or_retained"}
                        for i, raw in enumerate(lines)]
    res.source_guard_trace = trace
    res.source_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    res.source_text = text
    if strict and dropped:
        raise ValueError("Unsupported Spectre statements cannot be excluded by strict parsing:\n" +
                         "\n".join(f"{source}:{line}: {statement}" for line, statement in dropped))
    return res
