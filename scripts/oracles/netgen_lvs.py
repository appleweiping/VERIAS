"""netgen LVS oracle (WP-V; I5 搂8.4 E3, I2 E5, ROUND3_PLAN V3/V4): wrapper over ${N2S_ROOT}/tools/netgen_lvs.sh.

  lvs(a_spice, cell_a, b_spice, cell_b, setup=None, prefix=None) -> {'verdict', 'report', 'json', 'log'}
      verdict: MATCH | MATCH_PROPERTY_ERRORS | MISMATCH | PIN_MISMATCH | ERROR | UNAVAILABLE (tool missing)
  write_lvs_spice(c, cell, ports=None) -> str     a Circuit as one LVS subcircuit (element letters, models, W/L/M and
                                                   R/C/L values from the raw parameter layer when present)
  lvs_circuits(ref, drawn, cell, ports, level) -> result of comparing two Circuits
  setup_file(level) -> path of the generic (non-PDK) setup: 'bound' keeps parallel devices distinct, 'electrical'
                       merges them (`property parallel enable`), both permute MOS source/drain and R/C/L terminals
PDK cells use the PDK setups ($NETGEN_SETUP_SKY130A / $NETGEN_SETUP_SG13G2 from tools/eda_env.sh).

  python scripts/oracles/netgen_lvs.py a.spice cellA b.spice cellB [--setup S] [--prefix out/report]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oracles import TOOLS, clean_env, tool  # noqa: E402

WRAPPER = tool("N2S_NETGEN_LVS", TOOLS / "netgen_lvs.sh")
NETGEN = tool("N2S_NETGEN", TOOLS / "eda_bin" / "netgen" if (TOOLS / "eda_bin" / "netgen").exists()
              else TOOLS.parent / "envs" / "eda" / "bin" / "netgen")
LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L", "diode": "D",
          "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H", "subckt": "X"}
SIZE_KEYS = ("w", "l", "m", "nf", "nfin")
# round 7 (generality follow-up): MOS properties only a simulation netlist carries (sky130's xschem symbols write them
# in simulation mode; the LVS format of the same symbols writes L, W, nf, m only). Present on ONE side they are not
# compared (`lvs`); W, L, nf, m - and these keys when both sides carry them - are compared as before.
SIM_ONLY_MOS = ("ad", "as", "pd", "ps", "nrd", "nrs", "sa", "sb", "sd", "mult")

GENERIC_SETUP = """# generic netgen setup for SPICE primitives (EVAL-A / WP-V; not a PDK setup)
permute default
property default
{parallel}
"""


def available() -> bool:
    return WRAPPER.exists() and NETGEN.exists()


def setup_file(level: str = "bound") -> Path:
    """Generic setup: 'bound' (parallel devices stay distinct) or 'electrical' (parallel merging enabled)."""
    par = "property parallel enable" if level == "electrical" else "property parallel none"
    d = Path(tempfile.gettempdir()) / "n2s_netgen_setup"
    d.mkdir(exist_ok=True)
    p = d / f"generic_{level}.tcl"
    p.write_text(GENERIC_SETUP.format(parallel=par))
    return p


def _name(d) -> str:
    let = LETTER.get(d.kind, "X")
    return d.name if d.name[:1].upper() == let else let + d.name


def _params(d, keys) -> str:
    raw = getattr(d, "params_raw", None) or {}
    src = {**{k.lower(): v for k, v in d.params.items()}, **{k.lower(): v for k, v in raw.items()}}
    return " ".join(f"{k}={src[k]}" for k in keys if k in src and src[k] not in ("", None))


def write_lvs_spice(c, cell: str, ports=None, case_fold: bool = True) -> str:
    """One LVS subcircuit for netgen. MOS bulk kept; models as written (AnalogGenie 'NMOS'/'PMOS' stay generic).
    case_fold lower-cases net names (SPICE semantics; drawn label names are read case-insensitively)."""
    if ports is None:
        iface = getattr(c, "interface", None)
        ports = [getattr(p, "name", p) for p in (getattr(iface, "ports", None) or [])] or list(c.ports or [])
    f = (lambda s: s.lower()) if case_fold else (lambda s: s)
    nets = {f(n) for n in c.nets()}
    ports = list(dict.fromkeys(f(p) for p in ports if f(p) in nets))
    lines = [f"* {cell}", f".subckt {cell} {' '.join(ports)}".rstrip()]
    for d in c.devices:
        n = " ".join(f(x) for x in d.pins.values())
        if d.kind in ("nmos", "pmos"):
            lines.append(f"{_name(d)} {n} {f(d.model or d.kind)} {_params(d, SIZE_KEYS)}".rstrip())
        elif d.kind in ("npn", "pnp"):
            lines.append(f"{_name(d)} {n} {f(d.model or d.kind)} {_params(d, ('m', 'area'))}".rstrip())
        elif d.kind in ("res", "cap", "ind"):
            lines.append(f"{_name(d)} {n} {d.params.get('value', '1')}")
        elif d.kind == "diode":
            lines.append(f"{_name(d)} {n} {d.model or 'D'}")
        elif d.kind in ("vsrc", "isrc"):
            lines.append(f"{_name(d)} {n} {d.params.get('value', '0')}")
        elif d.kind in ("vcvs", "vccs"):
            lines.append(f"{_name(d)} {n} {d.params.get('value', '1')}")
        elif d.kind in ("cccs", "ccvs"):
            lines.append(f"{_name(d)} {n} {d.params.get('ctrl', 'V0')} {d.params.get('value', '1')}")
        else:
            lines.append(f"{_name(d)} {n} {d.model}")
    lines += [f".ends {cell}", ".end"]
    return "\n".join(lines) + "\n"


def _mos_props(path) -> dict:
    """Round 7 (generality follow-up): {model (lower case): (model as written, {property keys, lower case})} over the
    M (MOS) lines of a SPICE file, continuation lines joined; the model is the fifth positional token."""
    joined = []
    for raw in Path(path).read_text(errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("+") and joined:
            joined[-1] += " " + s[1:]
        else:
            joined.append(s)
    out = {}
    for s in joined:
        if s[:1] not in ("m", "M"):
            continue
        toks = s.split()[1:]
        pos = [t for t in toks if "=" not in t]
        if len(pos) < 5:
            continue
        rec = out.setdefault(pos[4].lower(), (pos[4], set()))
        rec[1].update(t.split("=", 1)[0].lower() for t in toks if "=" in t and t.split("=", 1)[0])
    return out


def one_sided_sim_props(a_spice, b_spice) -> dict:
    """Round 7 (generality follow-up): {1 | 2: {model as written in that netlist: [keys]}} - the simulation-only MOS
    properties (SIM_ONLY_MOS) that a model carries in one netlist and not in the other (models present in both)."""
    pa, pb = _mos_props(a_spice), _mos_props(b_spice)
    out = {1: {}, 2: {}}
    for k in sorted(set(pa) & set(pb)):
        for side, mine, other in ((1, pa[k], pb[k]), (2, pb[k], pa[k])):
            keys = sorted((mine[1] - other[1]) & set(SIM_ONLY_MOS))
            if keys and re.fullmatch(r"[A-Za-z0-9_.:+-]+", mine[0]):
                out[side][mine[0]] = keys
    return out


def lvs(a_spice, cell_a: str, b_spice, cell_b: str, setup=None, prefix=None, timeout: int = 600,
        sim_one_sided: bool = True) -> dict:
    """sim_one_sided (round 7, generality follow-up): the simulation-only MOS properties one netlist carries and the
    other does not (one_sided_sim_props: a simulation netlist vs an LVS netlist of the same PDK cells) are deleted from
    the comparison by a setup that sources `setup` first; with none, `setup` is used as given (unchanged runs)."""
    if not available():
        return {"verdict": "UNAVAILABLE", "error": f"netgen or wrapper missing ({WRAPPER}, {NETGEN})"}
    setup = str(setup or os.environ.get("NETGEN_SETUP") or setup_file("bound"))
    own = prefix is None
    td = tempfile.mkdtemp(prefix="n2s_lvs_") if own else None
    prefix = Path(prefix) if prefix else Path(td) / "report"
    ignored = {}
    if sim_one_sided:
        try:
            ignored = one_sided_sim_props(a_spice, b_spice)
        except OSError:
            ignored = {}
        if ignored.get(1) or ignored.get(2):
            lines = ["# round 7 (generality follow-up): simulation-only MOS properties carried by one netlist only",
                     f"source {{{setup}}}"]
            for side in (1, 2):
                for model, keys in sorted(ignored[side].items()):
                    lines.append(f'property "-circuit{side} {model}" delete {" ".join(keys)}')
            aug = Path(str(prefix) + ".setup.tcl")
            aug.parent.mkdir(parents=True, exist_ok=True)
            aug.write_text("\n".join(lines) + "\n")
            setup = str(aug)
    env = clean_env(drop=("DISPLAY",))
    env["N2S_NETGEN"] = str(NETGEN)
    env["NETGEN_TIMEOUT"] = str(timeout)
    p = subprocess.run(["bash", str(WRAPPER), str(a_spice), cell_a, str(b_spice), cell_b, setup, str(prefix)],
                       capture_output=True, text=True, timeout=timeout + 30, env=env)
    verdict = (p.stdout.strip().splitlines() or ["ERROR"])[-1]
    res = {"verdict": verdict, "report": str(prefix) + ".txt", "log": str(prefix) + ".log", "setup": setup}
    if ignored.get(1) or ignored.get(2):          # round 7 (generality follow-up): what was not compared
        res["ignored_one_sided"] = {f"circuit{k}": v for k, v in ignored.items() if v}
    jp = Path(str(prefix) + ".json")
    if jp.exists():
        try:
            res["json"] = json.loads(jp.read_text())
        except ValueError:
            res["json"] = None
    return res


def lvs_circuits(ref, drawn, cell: str = "top", ports=None, level: str = "bound", setup=None) -> dict:
    """netgen on write_lvs_spice(ref) vs write_lvs_spice(drawn), same cell name and port list."""
    if ports is None:
        iface = getattr(ref, "interface", None)
        ports = [getattr(p, "name", p) for p in (getattr(iface, "ports", None) or [])] or list(ref.ports or [])
    with tempfile.TemporaryDirectory(prefix="n2s_lvsc_") as td:
        a, b = Path(td) / "ref.spice", Path(td) / "drawn.spice"
        a.write_text(write_lvs_spice(ref, cell, ports))
        b.write_text(write_lvs_spice(drawn, cell, ports))
        r = lvs(a, cell, b, cell, setup=setup or setup_file(level), prefix=Path(td) / "report")
        r.pop("report", None)
        r.pop("log", None)
        return r


def matched(verdict: str, properties: bool = True) -> bool:
    """MATCH (and, with properties=False, MATCH_PROPERTY_ERRORS) counts as equivalent."""
    return verdict == "MATCH" or (not properties and verdict == "MATCH_PROPERTY_ERRORS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("a")
    ap.add_argument("cell_a")
    ap.add_argument("b")
    ap.add_argument("cell_b")
    ap.add_argument("--setup", default=None)
    ap.add_argument("--level", default="bound", choices=("bound", "electrical"))
    ap.add_argument("--prefix", default=None)
    x = ap.parse_args(argv)
    r = lvs(x.a, x.cell_a, x.b, x.cell_b, setup=x.setup or setup_file(x.level), prefix=x.prefix)
    print(r["verdict"])
    return 0 if r["verdict"] == "MATCH" else 1 if r["verdict"] in ("MATCH_PROPERTY_ERRORS", "MISMATCH",
                                                                    "PIN_MISMATCH") else 2


if __name__ == "__main__":
    sys.exit(main())
