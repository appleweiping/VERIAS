"""ngspice-41 dump oracle (WP-V; I1 §7 X2/X3/X4): what does a simulator read from a deck?

dump(deck_text) runs `ngspice -b` on the deck with a control block `listing e` (expanded listing: subcircuits
flattened, parameters substituted) followed by `op` (when --op) and `show all` (resolved instance parameters), with
`ngbehavior` set by a private .spiceinit (hsa for ALIGN/HSPICE decks, lta for LTspice) and surrogate `.model` cards for
undefined MOS / BJT / diode models (they only let the deck load; nothing is simulated for its numbers). The result is a
Dump: devices {name: Dev(kind letter, nodes, params)} parsed from the listing, overlaid with the numeric `show`
parameters. compare(a, b) says 'same' or 'changed' (with the differences): device set, node incidence (R/C/L
orientation-free, MOS d/s interchangeable when no area differs) and parameter values (relative 1e-9).

  python scripts/oracles/ngspice_dump.py deck_a.cir [deck_b.cir] [--behavior hsa]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oracles import TOOLS, clean_env, tool  # noqa: E402

NGSPICE = tool("N2S_NGSPICE", TOOLS / "eda_bin" / "ngspice" if (TOOLS / "eda_bin" / "ngspice").exists()
               else TOOLS.parent / "envs" / "eda" / "bin" / "ngspice")
SCALE = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "mil": 25.4e-6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12,
         "f": 1e-15, "a": 1e-18}
NODES = {"r": 2, "c": 2, "l": 2, "d": 2, "v": 2, "i": 2, "e": 4, "g": 4, "f": 2, "h": 2, "m": 4, "q": 3, "j": 3,
         "b": 2, "k": 0}
ORIENTATION_FREE = {"r", "c", "l"}


@dataclass
class Dev:
    letter: str
    nodes: list
    params: dict = field(default_factory=dict)
    model: str = ""


@dataclass
class Dump:
    ok: bool
    devices: dict = field(default_factory=dict)
    listing: list = field(default_factory=list)
    error: str | None = None
    surrogates: list = field(default_factory=list)
    raw: str = ""


def spice_number(tok: str):
    """SPICE number with scale suffix (case-insensitive; trailing unit letters ignored), else None."""
    m = re.fullmatch(r"([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([a-zA-Z]*)", tok.strip())
    if not m:
        return None
    v, suf = float(m.group(1)), m.group(2).lower()
    for s in ("meg", "mil", "t", "g", "k", "m", "u", "n", "p", "f", "a"):
        if suf.startswith(s):
            return v * SCALE[s]
    return v


def available() -> bool:
    return NGSPICE.exists()


def _models_used(lines):
    used, defined = {}, set()
    for ln in lines:
        t = ln.split()
        if not t:
            continue
        k = t[0].lower()
        if k == ".model" and len(t) >= 3:
            defined.add(t[1].lower())
        elif k[0] == "m" and len(t) >= 6:
            used[t[5].lower()] = "mos"
        elif k[0] == "q" and len(t) >= 5:
            mod = t[5] if len(t) > 5 and "=" not in t[5] and spice_number(t[5]) is None and t[4].lower() not in defined \
                and t[5].lower() not in ("area",) else t[4]
            used[mod.lower()] = "bjt"
        elif k[0] == "d" and len(t) >= 4:
            used[t[3].lower()] = "diode"
        elif k[0] in "rc" and len(t) >= 4 and "=" not in t[3] and spice_number(t[3]) is None \
                and not t[3].startswith(("{", "'")):
            used[t[3].lower()] = k[0]          # HSPICE "r1 a b resistor r=800": a model-card name
    return {m: kd for m, kd in used.items() if m not in defined and "=" not in m}


def normalize(text: str, title="auto"):
    """Syntax-only normalization so ngspice can load decks written for HSPICE/Spectre-flavoured tools: '//' comment
    lines dropped, backslash and '+' continuations joined into one physical line. Title policy (I7 §4.2): True = line
    0 is the title (ngspice's own rule), False = there is no title line (ALIGN decks start with '.subckt'), 'auto' =
    line 0 is the title only when it is a comment or blank."""
    raw = text.splitlines() or [""]
    first = raw[0].strip()
    is_title = title is True or (title == "auto" and (not first or first.startswith(("*", "//", "$", ";"))))
    title_line = raw[0] if is_title else "* ngspice dump (no title line)"
    out, acc = [], None
    for ln in (raw[1:] if is_title else raw):
        s = ln.rstrip()
        st = s.strip()
        if st.startswith("//"):
            continue
        if acc is not None:
            acc = acc + " " + st.rstrip("\\").strip()
            if not st.endswith("\\"):
                out.append(acc)
                acc = None
            continue
        if st.startswith("+") and out:
            out[-1] = out[-1] + " " + st[1:].strip()
            continue
        if st.endswith("\\"):
            acc = st.rstrip("\\").strip()
            continue
        out.append(s)
    if acc is not None:
        out.append(acc)
    return title_line, out


def top_instance(lines, name_hint: str | None = None):
    """'xtop <ports> <cell>' for a deck that only defines subcircuits: the top cell is the subcircuit no other one
    instantiates, the one named like the file (name_hint) if several, else the last defined (datasets.load_spice_top's
    rule, so the oracle and our IR read the same cell)."""
    subs, used, top_level = {}, set(), False
    depth = 0
    for ln in lines:
        t = ln.split()
        if not t:
            continue
        k = t[0].lower()
        if k == ".subckt" and len(t) >= 2:
            depth += 1
            subs[t[1]] = [x for x in t[2:] if "=" not in x and x.lower() != "params:"]
        elif k == ".ends":
            depth = max(0, depth - 1)
        elif k[0] == "x":
            cell = next((x for x in reversed(t[1:]) if "=" not in x and x.lower() != "params:"), None)
            if cell:
                used.add(cell.lower())
            if depth == 0:
                top_level = True
        elif depth == 0 and k[0] in NODES and not k.startswith("."):
            top_level = True
    if top_level or not subs:
        return None
    tops = [n for n in subs if n.lower() not in used] or list(subs)
    top = next((n for n in tops if name_hint and n.lower() == name_hint.lower()), tops[-1])
    return f"xtop {' '.join(subs[top])} {top}"


def prepare_deck(text: str, op: bool = False, surrogates: bool = True, name_hint: str | None = None,
                 drop_params=(), title="auto"):
    """Deck with its own .control blocks removed, a top instance added when the deck only defines subcircuits,
    surrogate models added, the listed instance parameters dropped from MOS lines (recorded; e.g. nfin, which the
    BSIM models reject, I1 decision 11) and the dump control block appended."""
    title, lines = normalize(text, title)
    out, skip = [], False
    for ln in lines:
        low = ln.strip().lower()
        if low.startswith(".control"):
            skip = True
            continue
        if low.startswith(".endc"):
            skip = False
            continue
        if skip or low == ".end":
            continue
        if drop_params and low[:1] == "m":
            ln = " ".join(x for x in ln.split() if x.split("=")[0].lower() not in drop_params)
        out.append(ln)
    top = top_instance(out, name_hint)
    if top:
        out.append(top)
    out.insert(0, title if title.strip() else "* ngspice dump")
    sur = []
    if surrogates:
        for name, kd in sorted(_models_used(out[1:]).items()):
            if kd == "mos":
                pol = "pmos" if re.search(r"(^|_)p(mos|fet|ch)?($|_|\d)|pmos|pfet|pch", name) else "nmos"
                sur.append(f".model {name} {pol} level=54")   # BSIM4: accepts w, l, m, nf, areas (not nfin)
            elif kd == "bjt":
                sur.append(f".model {name} {'pnp' if 'pnp' in name else 'npn'}")
            elif kd in ("r", "c"):
                sur.append(f".model {name} {kd}")
            else:
                sur.append(f".model {name} d")
    ctl = [".control", "listing e"] + (["op"] if op else []) + ["show all", "quit", ".endc", ".end"]
    return "\n".join(out + sur + ctl) + "\n", sur


def _parse_listing(text: str):
    lines, on = [], False
    for ln in text.splitlines():
        m = re.match(r"^\s*(\d+)\s*:\s*(.*)$", ln)
        if m:
            on = True
            lines.append(m.group(2).strip())
        elif on and ln.strip() and not ln.startswith((" ", "\t")):
            on = False
    devs = {}
    for st in lines:
        t = st.split()
        if not t or t[0].startswith((".", "*")):
            continue
        name = t[0].lower()
        letter = name[0]
        n = NODES.get(letter)
        if letter == "x" or n is None:
            continue
        if letter == "q" and len(t) > 5 and "=" not in t[4] and spice_number(t[4]) is None and \
                ("=" in t[5] or spice_number(t[5]) is not None):
            n = 3
        nodes = [x.lower() for x in t[1:1 + n]]
        rest = t[1 + n:]
        params, model = {}, ""
        for tok in rest:
            if "=" in tok:
                k, v = tok.split("=", 1)
                params[k.lower()] = v
            elif not model and letter in "mqdj" and spice_number(tok) is None:
                model = tok.lower()
            elif letter in "rcl" and "value" not in params:
                params["value"] = tok
            elif letter in "vi":
                params.setdefault("spec", "")
                params["spec"] = (params["spec"] + " " + tok).strip()
            elif letter in "eg" and "gain" not in params:
                params["gain"] = tok
            elif letter in "fh":
                if "ctrl" not in params:
                    params["ctrl"] = tok.lower()
                elif "gain" not in params:
                    params["gain"] = tok
        devs[name] = Dev(letter, nodes, params, model)
    return lines, devs


def _parse_show(text: str, devs: dict):
    names = []
    for ln in text.splitlines():
        t = ln.split()
        if len(t) >= 2 and t[0] == "device":
            names = [x.lower() for x in t[1:]]
            continue
        if not names or len(t) < 2 or ":" in t[0]:
            continue
        key, vals = t[0].lower(), t[1:]
        if len(vals) != len(names):
            continue
        for nm, v in zip(names, vals):
            if nm in devs and key not in ("model",):
                num = spice_number(v)
                if num is not None:
                    devs[nm].params[f"show:{key}"] = num


def dump(deck_text: str, behavior: str | None = None, op: bool = False, timeout: int = 120, cwd=None,
         name_hint: str | None = None, drop_params=(), title="auto") -> Dump:
    if not available():
        return Dump(ok=False, error=f"UNAVAILABLE: ngspice not found at {NGSPICE}")
    deck, sur = prepare_deck(deck_text, op=op, name_hint=name_hint, drop_params=drop_params, title=title)
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "deck.cir").write_text(deck)
        if behavior:
            (d / ".spiceinit").write_text(f"set ngbehavior={behavior}\n")
        try:
            p = subprocess.run([str(NGSPICE), "-b", "deck.cir"], cwd=str(cwd or d), capture_output=True, text=True,
                               timeout=timeout, env=clean_env())
        except subprocess.TimeoutExpired:
            return Dump(ok=False, error="timeout", surrogates=sur)
    out = (p.stdout or "") + "\n" + (p.stderr or "")
    lines, devs = _parse_listing(p.stdout or "")
    _parse_show(p.stdout or "", devs)
    err = None
    m = re.search(r"(?im)^\s*(error[^\n]*)", out)
    if not devs:
        err = (m.group(1) if m else "no devices in the expanded listing")[:300]
    return Dump(ok=bool(devs), devices=devs, listing=lines, error=err, surrogates=sur, raw=out[-4000:])


def _num_equal(a, b, rel=1e-9):
    x, y = (spice_number(str(a)) if not isinstance(a, float) else a), (spice_number(str(b)) if not isinstance(b, float) else b)
    if x is None or y is None:
        return str(a).lower() == str(b).lower()
    return math.isclose(x, y, rel_tol=rel, abs_tol=1e-30)


def _ds_symmetric(d: Dev) -> bool:
    p = d.params
    return all(_num_equal(p.get(a, "0"), p.get(b, "0")) for a, b in (("ad", "as"), ("pd", "ps"), ("nrd", "nrs")))


def compare(a: Dump, b: Dump, rel: float = 1e-9) -> dict:
    """'same' iff both dumps have the same devices, node incidence and parameter values (both must be ok)."""
    if not (a.ok and b.ok):
        return {"verdict": "error", "diffs": [a.error or "", b.error or ""]}
    diffs = []
    na, nb = set(a.devices), set(b.devices)
    if na - nb:
        diffs.append(f"missing in b: {sorted(na - nb)[:10]}")
    if nb - na:
        diffs.append(f"extra in b: {sorted(nb - na)[:10]}")
    for n in sorted(na & nb):
        x, y = a.devices[n], b.devices[n]
        if x.letter != y.letter or x.model != y.model:
            diffs.append(f"{n}: kind/model {x.letter}/{x.model} vs {y.letter}/{y.model}")
            continue
        nx, ny = list(x.nodes), list(y.nodes)
        if x.letter in ORIENTATION_FREE and "ic" not in x.params and "ic" not in y.params:
            nx, ny = sorted(nx), sorted(ny)
        elif x.letter == "m" and _ds_symmetric(x) and _ds_symmetric(y):
            nx = [min(nx[0], nx[2]), nx[1], max(nx[0], nx[2])] + nx[3:]
            ny = [min(ny[0], ny[2]), ny[1], max(ny[0], ny[2])] + ny[3:]
        if nx != ny:
            diffs.append(f"{n}: nodes {x.nodes} vs {y.nodes}")
        keys = set(x.params) | set(y.params)
        for k in sorted(keys):
            if k == "spec":
                if " ".join(str(x.params.get(k, "")).lower().split()) != " ".join(str(y.params.get(k, "")).lower().split()):
                    vx, vy = str(x.params.get(k, "")).split(), str(y.params.get(k, "")).split()
                    if len(vx) != len(vy) or not all(_num_equal(p, q, rel) for p, q in zip(vx, vy)):
                        diffs.append(f"{n}.{k}: {x.params.get(k)} vs {y.params.get(k)}")
                continue
            if k not in x.params or k not in y.params:
                if k.startswith("show:"):
                    continue
                diffs.append(f"{n}.{k}: {x.params.get(k)} vs {y.params.get(k)}")
            elif not _num_equal(x.params[k], y.params[k], rel):
                diffs.append(f"{n}.{k}: {x.params[k]} vs {y.params[k]}")
    return {"verdict": "same" if not diffs else "changed", "diffs": diffs[:30]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("deck")
    ap.add_argument("other", nargs="?")
    ap.add_argument("--behavior", default=None, help="ngbehavior (hsa | lta | ps ...)")
    ap.add_argument("--op", action="store_true", help="run an operating point before `show all`")
    a = ap.parse_args(argv)
    d1 = dump(Path(a.deck).read_text(), a.behavior, a.op)
    if not a.other:
        print(json.dumps({"ok": d1.ok, "error": d1.error, "surrogates": d1.surrogates,
                          "devices": {k: vars(v) for k, v in d1.devices.items()}}, indent=1))
        return 0 if d1.ok else 2
    d2 = dump(Path(a.other).read_text(), a.behavior, a.op)
    r = compare(d1, d2)
    print(json.dumps(r, indent=1))
    return {"same": 0, "changed": 1}.get(r["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
