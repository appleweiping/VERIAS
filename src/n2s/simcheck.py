"""Simulation checks with ngspice (WP-E; I7 §4.10; harness shared with I1's oracle scripts/i1_oracle.py, WP-V).

  * conformance (E2): ngspice 'listing e' and the device dump as the oracle for our flattening and parameter
    resolution (ngbehavior=hs for HSPICE decks, lt for LTspice).
  * sim_agree (E3b): source deck vs xschem-netlisted deck with identical model cards and the same testbench; by-name
    comparison of .op node voltages and device currents, .ac at 20 log points, a short .tran; rel 1e-6, abs 1e-9.
Simulating our own write_spice decks is a regression test only, never evidence.

Mechanics (ngspice 41, batch mode): each deck is stripped of its own analyses and control blocks, given the same
model cards (generic level-1 / default surrogates for models the decks use without defining them, unless `models`
is passed) and the same .control block; results come back through ascii raw files (`write`). Vectors are compared by
name after an optional rename of the other deck's nets (xschem's own net names -> source names, from
eda.xschem.parse_xschem_netlist's meta['net_rename']).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

REL_TOL = 1e-6
ABS_TOL = 1e-9
AC_SWEEP = "ac dec 2 1 1e9"          # 19 log points + the end point: the "20 log points" of I7 §4.10
TRAN = "tran 1n 100n"
_ANALYSIS = re.compile(r"^\s*\.(tran|ac|op|dc|noise|tf|four|step|meas|measure|print|plot|probe|save|backanno|end)\b",
                       re.I)
_BEHAVIOR = {"hspice": "hs", "ltspice": "lt"}
_SIM_ERROR = re.compile(r"^\s*(?:error\b|fatal\b|doAnalyses:|(?:op|ac|tran)\s+simulation\(s\)\s+aborted\b|"
                        r"timestep\s+too\s+small\b)", re.I | re.M)


def find_ngspice(exe: str | None = None) -> str | None:
    return exe or os.environ.get("N2S_NGSPICE") or shutil.which("ngspice")


def parse_raw_ascii(text: str) -> list:
    """Plots of an ngspice ascii raw file: [{'name', 'flags', 'vars': [names], 'points': [[values]]}] (complex
    values for complex plots)."""
    plots, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        if not lines[i].startswith("Title:"):
            i += 1
            continue
        p = {"name": "", "flags": "", "vars": [], "points": []}
        nvar = npts = 0
        while i < len(lines) and not lines[i].startswith("Variables:"):
            k, _, v = lines[i].partition(":")
            if k == "Plotname":
                p["name"] = v.strip()
            elif k == "Flags":
                p["flags"] = v.strip()
            elif k == "No. Variables":
                nvar = int(v)
            elif k == "No. Points":
                npts = int(v)
            i += 1
        if nvar <= 0 or npts <= 0:
            raise ValueError("raw plot has no variables or points")
        i += 1
        for _ in range(nvar):
            parts = lines[i].split()
            p["vars"].append(parts[1].lower())
            i += 1
        if len(set(p["vars"])) != nvar:
            raise ValueError("raw plot has duplicate vector names")
        while i < len(lines) and not lines[i].startswith("Values:"):
            i += 1
        i += 1
        cplx = "complex" in p["flags"]
        vals = []
        while i < len(lines) and len(p["points"]) < npts:
            s = lines[i].strip()
            i += 1
            if not s:
                continue
            tok = s.split()[-1]
            if cplx:
                re_, im = tok.split(",")
                vals.append(complex(float(re_), float(im)))
            else:
                vals.append(float(tok))
            if len(vals) == nvar:
                p["points"].append(vals)
                vals = []
        if len(p["points"]) != npts or vals:
            raise ValueError("raw plot has incomplete point data")
        plots.append(p)
    return plots


def _run(deck: str, control: list, exe: str | None, behavior: str | None = None, timeout: float = 300,
         evidence_dir: str | Path | None = None, ground_aliases: bool = True) -> tuple:
    exe = find_ngspice(exe)
    if not exe:
        raise FileNotFoundError("ngspice not found (set N2S_NGSPICE or put ngspice on PATH)")
    evidence = Path(evidence_dir) if evidence_dir is not None else None
    if evidence is not None:
        evidence.mkdir(parents=True, exist_ok=True)
        if any(evidence.iterdir()):
            raise ValueError("simulation evidence directory must be empty")
    td = Path(tempfile.mkdtemp(prefix="n2s_ng_"))
    process = None
    failure = None
    init_text = (f"set ngbehavior={behavior}\n" if behavior else "")
    if not ground_aliases:
        init_text += "set no_auto_gnd\n"
    try:
        if init_text:
            (td / ".spiceinit").write_text(init_text)
        body = [ln for ln in deck.splitlines() if not re.match(r"^\s*\.end\s*$", ln, re.I)]
        # A listing-only batch otherwise exits 1 despite executing the controls successfully.
        # Requested analysis outputs are checked separately; quit alone cannot establish success.
        text = "\n".join(body + [".control", *control, "quit 0", ".endc", ".end"]) + "\n"
        (td / "deck.cir").write_text(text)
        env = dict(os.environ)
        env["HOME"] = str(td)  # no user/global startup configuration, and no writes outside this private run
        process = subprocess.run([exe, "-b", "deck.cir"], cwd=str(td), env=env,
                                 capture_output=True, text=True, timeout=timeout)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, process.args,
                                                output=process.stdout, stderr=process.stderr)
        raws = {f.stem: f.read_text(errors="replace") for f in td.glob("*.raw")}
        return process.stdout + process.stderr, raws
    except (OSError, subprocess.SubprocessError) as e:
        failure = e
        raise
    finally:
        try:
            if evidence is not None:
                for stream in ("stdout", "stderr"):
                    value = getattr(process or failure, stream, "") or ""
                    if isinstance(value, bytes):
                        value = value.decode(errors="replace")
                    (td / f"{stream}.log").write_text(value)
                (td / "process.json").write_text(json.dumps({
                    "argv": [exe, "-b", "deck.cir"],
                    "ground_aliases": ground_aliases,
                    "private_home": True,
                    "spiceinit": init_text,
                    "spiceinit_sha256": hashlib.sha256(init_text.encode()).hexdigest(),
                    "returncode": getattr(process, "returncode", None),
                    "error": f"{type(failure).__name__}: {failure}" if failure else None}, indent=2))
                for path in td.iterdir():
                    if path.is_file():
                        shutil.copy2(path, evidence / path.name)
        finally:
            shutil.rmtree(td, ignore_errors=True)


def _strip(deck: str) -> list:
    """Deck lines without analyses, outputs, measurements, .control blocks and .end."""
    out, ctl = [], False
    for ln in deck.splitlines():
        s = ln.strip().lower()
        if s.startswith(".control"):
            ctl = True
            continue
        if s.startswith(".endc"):
            ctl = False
            continue
        if ctl or _ANALYSIS.match(ln):
            continue
        out.append(ln)
    return out


def _surrogates(*decks) -> list:
    """Generic model cards for models the decks use without defining them (level-1 MOS, default BJT/diode)."""
    from .netlist import parse_netlist
    defined, need = set(), {}
    for d in decks:
        for ln in d.splitlines():
            m = re.match(r"^\s*\.model\s+(\S+)", ln, re.I)
            if m:
                defined.add(m.group(1).lower())
        try:
            c = parse_netlist("\n".join(_strip(d)), "s", flatten=True)
        except Exception:  # noqa: BLE001
            continue
        for dev in c.devices:
            m = str(getattr(dev.model, "text", dev.model) or "").strip()
            if not m:
                continue
            typ = {"nmos": "nmos level=1", "pmos": "pmos level=1", "npn": "npn", "pnp": "pnp", "diode": "d"}.get(dev.kind)
            if typ:
                need.setdefault(m.lower(), (m, typ))
    return [f".model {m} {typ}" for k, (m, typ) in sorted(need.items()) if k not in defined]


def _vectors(raws: dict) -> dict:
    out = {}
    for stem, txt in raws.items():
        for p in parse_raw_ascii(txt):
            for j, v in enumerate(p["vars"]):
                if (stem, v) in out:
                    raise ValueError(f"duplicate raw vector {stem}:{v}")
                out[(stem, v)] = [pt[j] for pt in p["points"]]
    return out


def _rn(name: str, rename: dict) -> str:
    m = re.match(r"^([vi])\((.*)\)$", name)
    if not m:
        return name
    inner = rename.get(m.group(2), m.group(2))
    return f"{m.group(1)}({inner.lower()})"


def _validate_plot(plot: dict, analysis: str):
    """A finite partial plot is not evidence that the requested sweep completed."""
    if not any(re.fullmatch(r"[vi]\(.+\)", v) for v in plot["vars"]):
        raise ValueError(f"requested {analysis} plot has no circuit vectors")
    if analysis == "op":
        return
    from .spice.numbers import parse_number
    if analysis == "ac":
        axis_name = "frequency"
        start, stop = (float(parse_number(t, "ngspice")) for t in AC_SWEEP.split()[3:5])
    else:
        axis_name, start, stop = "time", 0.0, float(parse_number(TRAN.split()[2], "ngspice"))
    if axis_name not in plot["vars"]:
        raise ValueError(f"requested {analysis} plot has no {axis_name} coordinate")
    axis_index = plot["vars"].index(axis_name)
    axis = [complex(p[axis_index]) for p in plot["points"]]
    if any(not math.isfinite(t.real) or t.imag != 0 for t in axis):
        raise ValueError(f"requested {analysis} has nonfinite or complex {axis_name} coordinates")
    axis = [t.real for t in axis]
    # Coordinate coverage uses relative output precision, never the voltage absolute tolerance.
    if (len(axis) < 2 or any(b <= a for a, b in zip(axis, axis[1:]))
            or not math.isclose(axis[0], start, rel_tol=1e-6, abs_tol=0)
            or not math.isclose(axis[-1], stop, rel_tol=1e-6, abs_tol=0)):
        raise ValueError(f"requested {analysis} range incomplete: {axis[0]}..{axis[-1]}, expected {start}..{stop}")


def sim_agree(src_deck: str, other_deck: str, models: str | None = None, exe: str | None = None,
              analyses=("op", "ac", "tran"), rename: dict | None = None, dialect: str = "spice",
              rel: float = REL_TOL, abs_: float = ABS_TOL, evidence_dir: str | Path | None = None,
              ground_aliases: bool = True) -> dict:
    """Simulation agreement of two decks under the same models and testbench (E3b).

    Invalid requests/tolerances raise ValueError; execution or incomplete numerical
    evidence returns agree=False with errors, preserving the comparison result schema.
    Optional evidence_dir must be empty and retains source/other decks, process logs and raw plots.
    ground_aliases=False is an explicit source-context decision: the private
    ngspice startup disables its automatic GND=0 alias without changing DUT cards.
    """
    if not isinstance(ground_aliases, bool):
        raise ValueError("ground_aliases must be an explicit boolean")
    if isinstance(analyses, str):
        raise ValueError("analyses must be a nonempty sequence of op, ac, tran")
    try:
        analyses = tuple(analyses)
    except TypeError as e:
        raise ValueError("analyses must be a nonempty sequence of op, ac, tran") from e
    if not analyses or any(a not in ("op", "ac", "tran") for a in analyses):
        raise ValueError("analyses must be a nonempty sequence of op, ac, tran")
    if any(not isinstance(t, (int, float)) or not math.isfinite(t) or t < 0 for t in (rel, abs_)):
        raise ValueError("simulation tolerances must be finite and nonnegative")
    evidence = Path(evidence_dir) if evidence_dir is not None else None
    if evidence is not None:
        evidence.mkdir(parents=True, exist_ok=True)
        if any(evidence.iterdir()):
            raise ValueError("simulation evidence directory must be empty")
    rename = {k.lower(): v.lower() for k, v in (rename or {}).items()}
    cards = models.splitlines() if models else _surrogates(src_deck, other_deck)
    control = ["set filetype=ascii"]
    if "op" in analyses:
        control += ["op", "write op.raw all"]
    if "ac" in analyses:
        control += [AC_SWEEP, "write ac.raw all"]
    if "tran" in analyses:
        control += [TRAN, "write tran.raw all"]
    beh = _BEHAVIOR.get(dialect)
    res = {"agree": False, "compared": 0, "missing": [], "worst": None, "errors": [], "surrogates": cards if not models else []}
    outs = []
    plot_names = {"op": "Operating Point", "ac": "AC Analysis", "tran": "Transient Analysis"}
    for side, deck in zip(("source", "other"), (src_deck, other_deck)):
        lines = _strip(deck)
        title, body = (lines[0], lines[1:]) if lines else ("* deck", [])
        try:
            run_options = {"evidence_dir": evidence / side} if evidence is not None else {}
            if not ground_aliases:
                run_options["ground_aliases"] = False
            log, raws = _run("\n".join([title] + cards + body), control, exe, beh, **run_options)
            if _SIM_ERROR.search(log):
                error = next(line.strip() for line in log.splitlines() if _SIM_ERROR.search(line))
                raise ValueError(f"ngspice reported an error: {error}")
            for analysis in analyses:
                plots = parse_raw_ascii(raws.get(analysis, ""))
                if len(plots) != 1 or plots[0]["name"] != plot_names[analysis]:
                    raise ValueError(f"missing or wrong requested {analysis} plot")
                _validate_plot(plots[0], analysis)
            vectors = _vectors({a: raws[a] for a in analyses})
            for key, values in vectors.items():
                if not values or any(not (math.isfinite(complex(v).real) and math.isfinite(complex(v).imag))
                                     for v in values):
                    raise ValueError(f"empty or nonfinite vector {key[0]}:{key[1]}")
            outs.append(vectors)
        except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
            res["errors"].append(f"{side}: {type(e).__name__}: {e}")
    if res["errors"]:
        return res
    a, b = outs
    renamed = {}
    for key, values in b.items():
        target = (key[0], _rn(key[1], rename))
        if target in renamed:
            res["errors"].append(f"rename collision at {target[0]}:{target[1]}")
        renamed[target] = values
    if res["errors"]:
        return res
    b = renamed
    res["missing"] = [f"{k[0]}:{k[1]} (missing in {'other' if k in a else 'source'})"
                      for k in sorted(set(a) ^ set(b))]
    worst = (0.0, None)
    for key, va in a.items():
        vb = b.get(key)
        if vb is None:
            continue
        if len(va) != len(vb):
            res["missing"].append(f"{key[0]}:{key[1]} (length {len(va)} vs {len(vb)})")
            continue
        for x, y in zip(va, vb):
            d = abs(x - y)
            tol = abs_ + rel * max(abs(x), abs(y))
            res["compared"] += 1
            score = d / tol if tol else (0.0 if d == 0 else float("inf"))
            if score > worst[0]:
                worst = (score, (key[0], key[1], x, y))
    res["worst"] = worst[1] if worst[0] > 1 else None
    res["agree"] = res["compared"] > 0 and worst[0] <= 1 and not res["missing"]
    res["max_ratio"] = worst[0]
    return res


def _ng_name(dev) -> str:
    """ngspice's spelling of a flattened instance: '<letter>.<path joined by .>' (lower case)."""
    from .eda.names import dev_letter
    path = tuple(getattr(dev, "path", ()) or ()) or tuple(re.split(r"[/]", str(dev.name)))
    if len(path) == 1 and "." in path[0]:
        path = tuple(path[0].split("."))
    letter = dev_letter(dev).lower()
    if len(path) == 1:
        return path[0].lower()
    return letter + "." + ".".join(p.lower() for p in path)


def conformance(deck: str, dialect: str = "spice", exe: str | None = None) -> dict:
    """Compare our parse/flatten of `deck` with ngspice's expanded listing and device dump: instance set (ngspice
    spelling), node lists in pin order, and R/C/L values (show r/c/l)."""
    from .netlist import parse_netlist
    from .spice.numbers import canon_number
    try:
        log, _ = _run("\n".join(_strip(deck) + _surrogates(deck)),
                      ["listing e", "show r : resistance", "show c : capacitance", "show l : inductance"], exe,
                      _BEHAVIOR.get(dialect))
    except (OSError, subprocess.SubprocessError) as e:
        return {"ok": False, "ours": 0, "ngspice": 0, "missing": [], "extra": [], "nodes": [], "values": [],
                "errors": [f"{type(e).__name__}: {e}"]}
    ng = {}
    for ln in log.splitlines():
        m = re.match(r"^\s*\d+\s*:\s*([a-z][^\s]*)\s+(.*)$", ln)
        if m and not m.group(1).startswith("."):
            ng[m.group(1)] = m.group(2).split()
    vals = {}
    blocks = re.split(r"\n\s*(?=\S.*:)", log)
    for blk in blocks:
        rows = [r.split() for r in blk.splitlines() if r.strip()]
        devrow = next((r for r in rows if r and r[0] == "device"), None)
        if devrow is None:
            continue
        for r in rows:
            if r and r[0] in ("resistance", "capacitance", "inductance"):
                for name, v in zip(devrow[1:], r[1:]):
                    vals[name] = v
    c = parse_netlist(deck, "conf", flatten=True)
    ours = {_ng_name(d): d for d in c.devices}
    rep = {"ok": False, "ours": len(ours), "ngspice": len(ng), "missing": [], "extra": [], "nodes": [], "values": []}
    rep["missing"] = sorted(set(ours) - set(ng))
    rep["extra"] = sorted(set(ng) - set(ours))
    for name in sorted(set(ours) & set(ng)):
        d = ours[name]
        want = [n.lower().replace("/", ".") for n in d.pins.values()]
        got = ng[name][:len(want)]
        if got != want:
            rep["nodes"].append((name, want, got))
        if d.kind in ("res", "cap", "ind") and name in vals:
            v = (d.params or {}).get("value")
            try:
                ov = canon_number(str(getattr(v, "text", v)), "ngspice" if dialect == "spice" else dialect, strict=False)
                ov = getattr(ov, "value", ov)
                if ov is not None and abs(float(ov) - float(vals[name])) > ABS_TOL + REL_TOL * abs(float(vals[name])):
                    rep["values"].append((name, str(v), vals[name]))
            except Exception:  # noqa: BLE001
                rep["values"].append((name, str(v), vals[name]))
    rep["ok"] = not (rep["missing"] or rep["extra"] or rep["nodes"] or rep["values"])
    if not rep["ok"]:
        rep["log"] = log[-1500:]
    return rep


__all__ = ["REL_TOL", "ABS_TOL", "find_ngspice", "parse_raw_ascii", "sim_agree", "conformance"]
