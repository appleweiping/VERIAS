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
      - any other master (MOS model names such as nmos, pch_hvt, nmos_rf) -> M when it has 4 nodes (or 3: bulk =
        source is NOT assumed; 3-node MOS stay X and are reported by the parser), else X
  * analysis / control statements (`name ac ...`, `name tran ...`, `simulatorOptions options ...`, `save`, `ic`)
    become comments: they never change the circuit.
  * numbers: Spectre's `M` suffix is mega (SPICE `meg`); every other suffix is spelled the same in both.
Anything the translator does not understand is passed through unchanged, so the strict parser still rejects it.
"""
from __future__ import annotations

import re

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
    return m.group(1) + "meg" if m else tok


def _kv_fix(tok: str) -> str:
    if "=" in tok:
        k, v = tok.split("=", 1)
        return f"{k}={_num(v)}"
    return _num(tok)


def _split(code: str) -> list:
    """Tokens of one Spectre statement; a parenthesised node group becomes ('(', [nodes...]) at its position."""
    out, i = [], 0
    s = code.strip()
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        if s[i] == "(":
            j = s.index(")", i)
            out.append(("(", s[i + 1:j].split()))
            i = j + 1
            continue
        j = i
        while j < len(s) and not s[j].isspace() and s[j] != "(":
            j += 1
        out.append(s[i:j])
        i = j
    # rejoin 'k = v' spellings into one token
    merged = []
    for t in out:
        if merged and isinstance(t, str) and isinstance(merged[-1], str) and (t.startswith("=") or merged[-1].endswith("=")):
            merged[-1] = merged[-1] + t
        else:
            merged.append(t)
    return merged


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
        if k.lower() not in ("dc", "type", "mag", "phase"):
            rest.append(t)
    vals = []
    if "dc" in d:
        vals += ["DC", _num(d["dc"])]
    if "mag" in d:
        vals += ["AC", _num(d["mag"])] + ([_num(d["phase"])] if "phase" in d else [])
    return vals + rest


def spectre_to_spice(text: str) -> SpectreTranslation:
    lines = text.splitlines()
    subckts = _subckt_names(lines)
    out, renamed, dropped = [], {}, []
    lang = "spectre"
    joined_from = None
    for idx, raw in enumerate(lines):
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
            out.append(".param " + " ".join(_kv_fix(t) for t in _split(st[len("parameters"):]) if isinstance(t, str)))
            continue
        if first == "subckt":
            toks = _split(st)
            name = toks[1]
            ports = []
            for t in toks[2:]:
                ports += t[1] if isinstance(t, tuple) else [t]
            out.append(f".subckt {name} " + " ".join(ports))
            continue
        if first == "ends":
            out.append(".ends " + " ".join(st.split()[1:]))
            continue
        if first == "model":
            out.append("." + " ".join(_kv_fix(t) for t in st.split()))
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
        elif len(nodes) == 4:
            letter = "M"
        else:
            letter = "X"
        emitted = name if name[0].upper() == letter else letter + name
        if emitted != name:
            renamed[emitted] = name
        if letter in ("V", "I"):
            body = nodes + _source_values(kvs)
        elif letter in ("R", "C", "L", "E", "G"):
            body = nodes + [master] + [_kv_fix(t) for t in kvs]
            if letter in ("E", "G"):         # vcvs gain=k -> E n+ n- nc+ nc- k
                gain = [t.split("=", 1)[1] for t in kvs if t.lower().startswith("gain=")]
                body = nodes + (gain or ["1"])
        else:
            body = nodes + [master] + [_kv_fix(t) for t in kvs]
        out.append(" ".join([emitted] + body))
    pragmas = [f"*n2s:map inst {e} {o}" for e, o in sorted(renamed.items())]
    # pragmas go on the first comment-only line slots would shift numbering; append them at the end instead
    res = SpectreTranslation("\n".join(out + pragmas) + "\n")
    res.renamed = renamed
    res.dropped = dropped
    return res
