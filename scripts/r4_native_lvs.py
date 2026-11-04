"""Round 4 / E5: independent native check of saved drawings (xschem netlister + Netgen LVS).

For every given .drawio: the drawing is read back, its own stored device attributes form the circuit handed to the
xschem writer (nothing is copied from the source netlist), xschem's own netlister derives connectivity from the
drawing geometry, and Netgen compares that netlist with
  (a) the ORIGINAL ALIGN deck as Netgen parses it (no project parser on that side), and
  (b) the project's normalized LVS export of the parsed source (reported for diagnosis).
Writes <out>/lvs.jsonl, one record per drawing.

usage: python scripts/r4_native_lvs.py --out DIR DRAWING.drawio[:CID] ... | --glob "RUN/*/cand_*.drawio"
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def _cid_of(path: str) -> str:
    m = re.search(r"(al_[a-z0-9_]+?)__", Path(path).as_posix())
    return m.group(1) if m else ""


def _top_name(deck: str, stem: str) -> str:
    names = re.findall(r"(?im)^\s*\.subckt\s+(\S+)", deck)
    return stem if stem in names else (names[-1] if names else stem)


SIZE = ("w", "l", "nf", "nfin", "m")


def _num(v):
    from n2s.spice.numbers import parse_number
    try:
        return float(parse_number(str(v)))
    except Exception:  # noqa: BLE001
        return str(v).lower()


def name_bound(c_src, xs_text: str, *, actual_interface=None) -> dict:
    """Name-bound comparison of xschem's own netlist with the parsed source: every source device must appear under its
    name with its kind letter; its pin nets must map through ONE injective net bijection (source -> xschem) shared by
    all devices; declared ports and rails map to the same names; MOS sizes w/l/nf/nfin/m agree (passive values and
    unresolved expressions are compared by the certificate only); xschem's netlist has no instance the source lacks.
    Unlike graph matching it cannot be confused by symmetric or repeated cells, because instance names survive.
    Net aliases come only from each circuit's own parser context; no source fields are supplied to the native reader.
    """
    from n2s.eda import names as N
    from n2s.extract import _net_alias_keys
    if actual_interface is None:
        from n2s.eda.xschem import parse_xschem_netlist
        try:
            actual_interface = parse_xschem_netlist(xs_text).interface
        except Exception:  # The legacy comparator also accepts text outside the reader's supported grammar.
            actual_interface = None

    def net_key(interface, dialect):
        aliases = getattr(interface, "aliases", None)
        # Preserve the original name-bound folding when there is no context.
        return _net_alias_keys(aliases, dialect)[0] if aliases else str.lower

    source_key = net_key(c_src.interface, c_src.dialect)
    actual_key = net_key(actual_interface, getattr(actual_interface, "dialect", "ngspice"))
    nm = N.build_map(c_src, "xschem")
    lines = [l for l in xs_text.splitlines() if l and not l.startswith(("*", "**", ".", "+"))]
    xs = {}
    for l in lines:
        t = l.split()
        xs[t[0].lower()] = t
    fwd, bwd, issues = {}, {}, []
    unresolved = 0

    def ok(a, b):
        a, b = source_key(a), actual_key(b)
        return fwd.get(a, b) == b and bwd.get(b, a) == a

    def bind(a, b):
        a, b = source_key(a), actual_key(b)
        if fwd.setdefault(a, b) != b or bwd.setdefault(b, a) != a:
            issues.append(f"net {a}->{fwd[a]} vs {b}")
    order = sorted(c_src.devices, key=lambda d: d.kind not in ("nmos", "pmos"))
    deferred = []
    for d in order:
        t = xs.get(nm.inst.get(d.name, N.emit_name(d, "xschem")).lower())
        if t is None:
            issues.append(f"missing {d.name}")
            continue
        if d.kind in ("nmos", "pmos"):
            dn, gn, sn, bn = t[1:5]
            bind(d.pins["g"], gn)
            bind(d.pins["b"], bn)
            deferred.append((d, dn, sn))
            kv = {k.lower(): v for k, v in (x.split("=", 1) for x in t[6:] if "=" in x)}
            src = {k.lower(): v for k, v in {**d.params, **(getattr(d, "params_raw", None) or {})}.items()}
            for k in SIZE:
                if k in src and k in kv:
                    a, b = _num(src[k]), _num(kv[k])
                    if isinstance(a, str):
                        unresolved += 1          # an unresolved source expression: compared by the certificate only
                    elif a != b:
                        issues.append(f"{d.name} {k} {src[k]} != {kv[k]}")
        else:
            for n0, n in zip(list(d.pins.values())[:2], t[1:3]):
                bind(n0, n)
    for _ in range(3):                           # MOS drain/source are interchangeable (Netgen 'permute' alike)
        rest = []
        for d, dn, sn in deferred:
            sd, ss = d.pins["d"], d.pins["s"]
            straight, swapped = ok(sd, dn) and ok(ss, sn), ok(sd, sn) and ok(ss, dn)
            if straight and not swapped:
                bind(sd, dn), bind(ss, sn)
            elif swapped and not straight:
                bind(sd, sn), bind(ss, dn)
            elif straight and swapped:
                rest.append((d, dn, sn))
            else:
                issues.append(f"{d.name} drain/source {sd},{ss} vs {dn},{sn}")
        deferred = rest
    for d, dn, sn in deferred:
        bind(d.pins["d"], dn), bind(d.pins["s"], sn)
    names = {nm.inst.get(d.name, N.emit_name(d, "xschem")).lower() for d in c_src.devices}
    extra = sorted(k for k in xs if k not in names)
    if extra:
        issues.append(f"extra instances in the drawn cell: {extra[:5]}")
    head = next((l.split() for l in xs_text.splitlines() if l.lower().startswith(".subckt")), [])
    pins = {p.lower() for p in head[2:]}
    for p in getattr(c_src.interface, "ports", []) or []:
        k = source_key(p.name)
        want = nm.net.get(p.name, N.emit_name(p.name, "xschem")).lower()
        if k in fwd and fwd[k] != actual_key(want):
            issues.append(f"port {p.name} bound to {fwd[k]}")
        if want not in pins:
            issues.append(f"port {p.name} is not a pin of the drawn cell")
    return {"ok": not issues, "issues": issues[:12], "n_devices": len(c_src.devices), "unresolved_params": unresolved,
            "n_named_in_xschem": sum(nm.inst.get(d.name, N.emit_name(d, "xschem")).lower() in xs for d in c_src.devices)}


def check(drawing: str, cid: str, out: Path, deck: str | Path | None = None) -> dict:
    """deck: the original input deck (default: the fixed twelve's formal_v4 input of `cid`)."""
    from n2s.drawio import read_drawio
    from n2s.eda.xschem import run_xschem, write_bundle
    from n2s.extract import extract
    from oracles.netgen_lvs import lvs, setup_file, write_lvs_spice
    from run_align_deepseek import load_item
    rec = {"drawing": drawing, "cid": cid}
    src = Path(deck) if deck else FV4 / "inputs" / (cid.removeprefix("al_") + ".sp")
    item = load_item(src)
    c_src = item["circuit"]
    sch = read_drawio(Path(drawing).read_text(encoding="utf-8"), cid)
    ext, _ = extract(sch)
    ext.interface = c_src.interface            # declared port ORDER only; port nets come from the drawing labels
    with tempfile.TemporaryDirectory(prefix="r4lvs_") as td:
        td = Path(td)
        bundle = write_bundle(sch, ext, td / "bundle")
        try:
            net = run_xschem(bundle, lvs=True)
        except Exception as e:  # noqa: BLE001
            rec.update(xschem="ERROR", error=f"{type(e).__name__}: {str(e)[:300]}")
            return rec
        xs = td / "xschem.spice"
        xs.write_text(net, encoding="utf-8")
        cell_x = _top_name(net, bundle.stem)
        deck = src.read_text(encoding="utf-8")
        top = _top_name(deck, src.stem)
        orig = td / "orig.spice"
        orig.write_text("\n".join(l for l in deck.splitlines()
                                  if not re.match(r"(?i)^\s*\.(option|temp)\b", l)) + "\n", encoding="utf-8")
        ra = lvs(orig, top, xs, cell_x, setup=setup_file("bound"), prefix=out / f"{Path(drawing).parent.name}_{Path(drawing).stem}_orig")
        norm = td / "norm.spice"
        ports = [p.name for p in c_src.interface.ports]
        norm.write_text(write_lvs_spice(c_src, cell_x, ports), encoding="utf-8")
        rb = lvs(norm, cell_x, xs, cell_x, setup=setup_file("bound"), prefix=out / f"{Path(drawing).parent.name}_{Path(drawing).stem}_norm")
        nb = name_bound(c_src, net)
        rec.update(xschem="OK", cell_x=cell_x, top=top, verdict_original_deck=ra.get("verdict"),
                   verdict_normalized=rb.get("verdict"), n_devices=len(c_src.devices),
                   name_bound_ok=nb["ok"], name_bound_issues=nb["issues"],
                   name_bound_unresolved_params=nb["unresolved_params"])
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--glob", default="")
    ap.add_argument("drawings", nargs="*")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = [d for d in a.drawings] + sorted(glob.glob(a.glob)) if a.glob else list(a.drawings)
    for d in items:
        path, _, cid = d.partition(":")
        cid = cid or _cid_of(path)
        try:
            r = check(path, cid, out)
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            r = {"drawing": path, "cid": cid, "xschem": "EXCEPTION", "error": f"{type(e).__name__}: {str(e)[:300]}"}
        with open(out / "lvs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r) + "\n")
        print(json.dumps({k: r.get(k) for k in ("cid", "xschem", "verdict_original_deck", "verdict_normalized",
                                               "name_bound_ok", "name_bound_issues", "error")}),
              flush=True)


if __name__ == "__main__":
    main()
