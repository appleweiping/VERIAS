"""Round 5: build the generation input of every ALIGN pair from its recipe in data/align_pairs/inputs.json.

The input is the part of the shipped netlist that the official drawing shows (the DUT; testbench stimulus sources are
removed and the nets they drove become ports; a bias current source or load capacitor stays when the official drawing
draws it). Every edit is a recipe entry with its reason; nothing is typed by hand into a deck.

Recipe kinds:
  as_is        the primary netlist, byte for byte (Spectre decks are translated by the parser itself)
  edit         the primary netlist with literal replacements [[old, new, why], ...]
  cell         `.subckt <name> <ports>` whose body is the body of subckt `cell` of the source deck, plus the listed
               top-level elements of the testbench (`extra`), plus the definitions of the cells it instantiates
               (`keep_defs`, copied verbatim); `extra_lines` [[line, why], ...] are testbench elements whose nodes had
               to be written in the DUT's names (each with its reason); `globals` are kept as a `.global` line
  wrap         a top-level deck without pins: its top-level statements wrapped into a subckt whose ports are the
               pins of the official drawing (`syntax`: spectre|spice)
  spectre_cell one Spectre subckt definition (`cell`, plus `keep_defs`) copied verbatim
  strip        the top-level statements of a testbench deck minus `drop` (sources, loads), wrapped in
               `.subckt <name> <ports>`; `globals` kept
  template     (round 6) one `.subckt <cell>` block of a template file, verbatim; a closing `.ends` that names another
               subckt (an ALIGN slip) is corrected to `.ends <cell>`, and the header says so
  verilog_module (round 6) a structural Verilog module (`cell`) of primitive instances, each expanded with the body of
               its official template (file `templates`; module primitive names mapped by `rename`, the layout-generator
               size suffix _n<k>_X<k>_Y<k> dropped); single-device primitives keep the module's instance name

Writes data/align_pairs/inputs/<id>.sp and data/align_pairs/inputs/INPUTS_MANIFEST.json (sha256 per file, recipe), then
parses every input with the production loader and prints the device count.

usage: python scripts/align_pairs_inputs.py [--check-only]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))
PAIRS = ROOT / "data/align_pairs"


def logical(text: str) -> list:
    """SPICE logical statements (continuations joined) as (first_line_no, text)."""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("+") and out:
            out[-1] = (out[-1][0], out[-1][1] + " " + line[1:].strip())
        else:
            out.append((i, line))
    return out


def blocks(text: str):
    """{subckt name (lower): [lines incl. .subckt/.ends]}, [top-level statements]"""
    defs, top, cur, name = {}, [], None, None
    for _, s in logical(text):
        t = s.strip()
        low = t.lower()
        if low.startswith(".subckt"):
            name = t.split()[1].lower()
            cur = [s]
            continue
        if cur is not None:
            cur.append(s)
            if low.startswith(".ends"):
                defs[name] = cur
                cur = None
            continue
        top.append(s)
    return defs, top


def elem_name(s: str) -> str:
    t = s.strip()
    if not t or t.startswith(("*", ".", "$", "//")):
        return ""
    return t.split()[0].lower()


def _commit_of(rec: dict) -> str:
    """Commit of the pair's source file (round 6 records it per file in manifest.json; round 5: 8d3cc2e)."""
    try:
        man = json.loads((PAIRS / "manifest.json").read_text(encoding="utf-8"))
        for p in man["pairs"]:
            if p["id"] == rec["id"]:
                for n in p.get("netlists", []):
                    if n.get("file") == rec["source"] and n.get("commit"):
                        repo = "2019-01-ALIGN" if "2019-01-ALIGN" in str(n.get("repo", "")) else "ALIGN-public"
                        return f"{repo} {n['commit'][:7]}"
    except (OSError, KeyError, ValueError):
        pass
    return "ALIGN-public 8d3cc2e"


def _template_block(text: str, cell: str):
    """(lines of the `.subckt <cell>` block up to its `.ends`, the original .ends line)"""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        t = ln.split()
        if len(t) >= 2 and t[0].lower() == ".subckt" and t[1] == cell:
            for j in range(i + 1, len(lines)):
                if lines[j].strip().lower().startswith(".ends"):
                    return lines[i:j], lines[j]
    raise KeyError(f"no .subckt {cell}")


def _template(rec: dict, text: str) -> str:
    cell = rec["cell"]
    body, ends = _template_block(text, cell)
    head = [f"* n2s round-6 generation input for {rec['id']}",
            f"* source: data/align_pairs/{rec['id']}/{rec['source']} ({_commit_of(rec)}, BSD-3-Clause)",
            f"* recipe: template {cell}; " + rec.get("why", "")]
    t = ends.split()
    if len(t) >= 2 and t[1] != cell:
        head.append(f"* (the template closes with '{ends.strip()}', the name of another subckt: corrected to "
                    f"'.ends {cell}')")
    return "\n".join(head + body + [f".ends {cell}", ""])


def _verilog_module(rec: dict, text: str) -> str:
    cell = rec["cell"]
    m = re.search(r"module\s+" + re.escape(cell) + r"\s*\(([^)]*)\)\s*;(.*?)endmodule", text, re.S)
    if not m:
        raise KeyError(f"no module {cell}")
    ports = [p.strip() for p in m.group(1).split(",") if p.strip()]
    tpl = (PAIRS / rec["id"] / rec["templates"]).read_text(encoding="utf-8", errors="replace")
    lines = [f"* n2s round-6 generation input for {rec['id']}",
             f"* source: data/align_pairs/{rec['id']}/{rec['source']} module {cell} ({_commit_of(rec)}, "
             "BSD-3-Clause)",
             f"* recipe: verilog_module; " + rec.get("why", ""),
             "* primitives expanded with their official template bodies (data/align_pairs/"
             f"{rec['id']}/{rec['templates']}): " + ", ".join(f"{k} = {v}" for k, v in rec.get("rename", {}).items()),
             f".subckt {cell} " + " ".join(ports)]
    for prim, inst, conns in re.findall(r"^\s*(\w+)\s+(\w+)\s*\((.*?)\)\s*;", m.group(2), re.M):
        base = re.sub(r"_n\d+_X\d+_Y\d+$", "", prim)
        tname = rec.get("rename", {}).get(base, base)
        body, _ = _template_block(tpl, tname)
        tports = body[0].split()[2:]
        bind = dict(re.findall(r"\.(\w+)\s*\(\s*([^)\s]+)\s*\)", conns))
        devs = [ln for ln in body[1:] if ln.strip() and not ln.strip().startswith(("*", "."))]
        for k, ln in enumerate(devs):
            t = ln.split()
            name = inst if len(devs) == 1 else f"{inst}_{t[0]}"
            nodes = [bind.get(x, x) if x in tports else x for x in t[1:5]]
            lines.append(" ".join([name] + nodes + t[5:]))
    lines += [f".ends {cell}", ""]
    return "\n".join(lines)


def build(rec: dict) -> str:
    src = PAIRS / rec["id"] / rec["source"]
    text = src.read_text(encoding="utf-8", errors="replace")
    kind = rec["kind"]
    head = [f"* n2s round-{6 if rec.get('tier') else 5} generation input for {rec['id']}",
            f"* source: data/align_pairs/{rec['id']}/{rec['source']} ({_commit_of(rec)}, BSD-3-Clause)",
            f"* recipe: {kind}; " + rec.get("why", "")]
    if kind == "as_is":
        return text
    if kind == "template":
        return _template(rec, text)
    if kind == "verilog_module":
        return _verilog_module(rec, text)
    if kind == "edit":
        for old, new, _why in rec["replace"]:
            assert text.count(old) == 1, (rec["id"], old)
            text = text.replace(old, new)
        return text
    if kind == "wrap":
        # a top-level (testbench-free) deck that declares no pins: its top-level statements are wrapped into
        # `subckt <name> <ports>` (Spectre spelling for Spectre decks), the pins being those the official drawing shows
        out, opened = [], False
        spectre = rec.get("syntax") == "spectre"
        depth = 0
        for line in text.splitlines():
            t = line.split("//", 1)[0].strip().lower()
            w = t.split()[0] if t else ""
            if w in ("subckt", ".subckt", "inline"):
                depth += 1
            elif w in ("ends", ".ends"):
                depth -= 1
            elif depth == 0 and t and not opened and not t.startswith(("*", ".", "+", "global", "simulator",
                                                                          "parameters")):
                out.append(("subckt " if spectre else ".subckt ") + rec["name"] + " " + " ".join(rec["ports"]))
                opened = True
            out.append(line)
        end = [i for i, ln in enumerate(out) if ln.strip().lower() == ".end"]
        close = ("ends " if spectre else ".ends ") + rec["name"]
        if end:                                   # the subckt closes before a trailing .END
            out.insert(end[-1], close)
        else:
            out.append(close)
        return "\n".join((("// " if spectre else "* ") + h.lstrip("* ")) for h in head) + "\n" + "\n".join(out) + "\n"
    if kind == "spectre_cell":     # one Spectre subckt definition (and the definitions it uses), verbatim
        keep, cur = [], None
        want = {d.lower() for d in rec.get("keep_defs", [])} | {rec["cell"].lower()}
        for line in text.splitlines():
            t = line.split("//", 1)[0].strip()
            w = t.lower().split()
            if w and w[0] == "subckt":
                cur = w[1] if w[1] in want else None
            if cur is not None:
                keep.append(line)
            if w and w[0] == "ends":
                cur = None
        return "\n".join(["simulator lang=spectre"] + ["// " + h.lstrip("* ") for h in head] + keep) + "\n"
    defs, top = blocks(text)
    lines = list(head)
    if rec.get("globals"):
        lines.append(".global " + " ".join(rec["globals"]))
    for d in rec.get("keep_defs", []):
        lines += defs[d.lower()] + [""]
    lines.append(f".subckt {rec['name']} " + " ".join(rec["ports"]))
    if kind == "cell":
        body = defs[rec["cell"].lower()][1:-1]
        lines += [s for s in body if not s.strip().lower().startswith(".param") or rec.get("keep_params")]
        want = [e.lower() for e in rec.get("extra", [])]
        got = {elem_name(s): s for s in top if elem_name(s)}
        missing = [e for e in want if e not in got]
        assert not missing, (rec["id"], missing)
        lines += [got[e] for e in want]
        lines += [ln for ln, _why in rec.get("extra_lines", [])]
    elif kind == "strip":
        drop = {e.lower() for e in rec["drop"]}
        found = set()
        for s in top:
            n = elem_name(s)
            if not n:
                continue
            if n in drop:
                found.add(n)
                continue
            lines.append(s)
        assert found == drop, (rec["id"], sorted(drop - found))
    else:
        raise ValueError(kind)
    lines += [f".ends {rec['name']}", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    from run_align_deepseek import load_item
    recipes = json.loads((PAIRS / "inputs.json").read_text(encoding="utf-8"))
    out = PAIRS / "inputs"
    out.mkdir(exist_ok=True)
    man, ok = [], 0
    from n2s.cell_symbols import symbol_cells
    from n2s.spice.spectre import looks_like_spectre, spectre_to_spice
    for rec in recipes["pairs"]:
        f = out / f"{rec['id']}.sp"
        if not a.check_only:
            text = build(rec)
            # standard cells with a symbol (gates, amplifiers) stay blocks: '*n2s:keep' (n2s.netlist.keep_cells_of)
            cells = symbol_cells(str(spectre_to_spice(text)) if looks_like_spectre(text) else text)
            if cells:
                text = (f"*n2s:keep {' '.join(sorted(cells))}\n"
                        f"* (n2s round 5: instances of these cells are drawn as {', '.join(sorted({v['kind'] for v in cells.values()}))} symbols)\n" + text)
            f.write_text(text, encoding="utf-8")
        entry = {"id": rec["id"], "file": f.name, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                 "recipe": rec["kind"]}
        try:
            c = load_item(f)["circuit"]
            from n2s.netlist import keep_cells_of
            entry.update(n_dev=len(c.devices), kinds=sorted({d.kind for d in c.devices}),
                         ports=[p.name for p in c.interface.ports],
                         keep_cells=sorted(keep_cells_of(f.read_text(encoding="utf-8"))))
            ok += 1
        except Exception as e:  # noqa: BLE001 - reported
            entry["error"] = f"{type(e).__name__}: {str(e)[:400]}"
        man.append(entry)
        print(json.dumps(entry), flush=True)
    (out / "INPUTS_MANIFEST.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"{ok}/{len(man)} inputs parse with the production loader")


if __name__ == "__main__":
    main()
