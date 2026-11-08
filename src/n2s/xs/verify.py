"""Electrical check of a SAVED xschem drawing against the input netlist (round 6).

    check(editor, c_src, deck_path=None) -> dict

1. xschem netlists the saved .sch with its own netlister (LVS mode: `.subckt <cell> <drawn pins>`).
2. Name-bound comparison (exact, `compare`): every source device appears under its own name with the same kind and
   model (including a model token the canonical form drops, e.g. 'nmos4', 'capacitor'); all its pins map through
   ONE injective net mapping source -> drawing shared by all devices (MOS drain/source and R/C/L terminals may swap,
   as in Netgen's permute); every parameter has the same value (numbers compared numerically, expressions
   textually); declared ports are pins of the drawn cell bound to the same nets; the drawing has no device the
   source lacks and no net that joins two source nets.
3. Netgen LVS (independent tool): the xschem netlist vs the ORIGINAL deck when Netgen can read it (SPICE), else vs the
   normalized LVS export of the parsed source; the reference used is reported. A mismatch against a readable original
   deck is a failure (the normalized export is then compared too, for diagnosis only).
`ok` = name-bound exact AND Netgen MATCH (or Netgen unavailable, reported).
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

PERMUTE = {"nmos": ("d", "s"), "pmos": ("d", "s"), "res": ("p", "n"), "cap": ("p", "n"), "ind": ("p", "n")}


def _num(v):
    from ..spice.numbers import parse_number
    try:
        x = parse_number(str(v).strip(), "ngspice")
        return float(x) if x is not None else str(v).strip().lower()
    except Exception:  # noqa: BLE001
        return str(v).strip().lower()


def _params(d) -> dict:
    from ..eda.spice_out import _raw_params
    try:
        raw = _raw_params(d)
    except Exception:  # noqa: BLE001
        raw = {}
    out = {}
    for k, v in {**{k: v for k, v in (d.params or {}).items()}, **raw}.items():
        lk = str(k).lower()
        if lk in ("inst", "ctrl") or v in (None, ""):
            continue
        out[lk] = v
    return out


def _same(a, b) -> bool:
    x, y = _num(a), _num(b)
    if isinstance(x, float) and isinstance(y, float):
        return abs(x - y) <= 1e-9 * max(1.0, abs(x), abs(y))
    return str(a).strip().lower().replace(" ", "") == str(b).strip().lower().replace(" ", "")


def compare(c_src, c_x, name_map=None) -> dict:
    """Name-bound equality of two Circuits (source vs drawn); see module doc."""
    from ..eda import names as N
    nm = name_map or N.build_map(c_src, "xschem")
    xs = {d.name.lower(): d for d in c_x.devices}
    fwd, bwd, issues = {}, {}, []
    counts = {"devices": 0, "params_checked": 0, "params_text": 0}

    def can(a, b):
        a, b = a.lower(), b.lower()
        return fwd.get(a, b) == b and bwd.get(b, a) == a

    def bind(a, b, who):
        a, b = a.lower(), b.lower()
        if not can(a, b):
            issues.append(f"{who}: source net {a} -> drawn {b} conflicts with {fwd.get(a)} / {bwd.get(b)}")
            return
        fwd[a], bwd[b] = b, a

    deferred = []
    for d in sorted(c_src.devices, key=lambda d: d.kind in PERMUTE):
        if d.kind == "coupling":
            continue
        en = nm.inst.get(d.name, N.emit_name(d, "xschem")).lower()
        x = xs.get(en) or xs.get(d.name.lower())
        if x is None:
            issues.append(f"missing device {d.name}")
            continue
        counts["devices"] += 1
        if x.kind != d.kind and {x.kind, d.kind} != {"subckt", "blackbox"}:
            issues.append(f"{d.name}: kind {d.kind} drawn as {x.kind}")
        ma, mb = (d.model or "").lower(), (x.model or "").lower()
        if ma and ma != mb:
            issues.append(f"{d.name}: model {d.model} drawn as {x.model}")
        ba = getattr(d, "bare_model", None)        # source token the canonical form drops ('nmos4', 'capacitor')
        if ba and not ma:
            if getattr(x, "bare_unknown", False):
                counts["tokens_unchecked"] = counts.get("tokens_unchecked", 0) + 1
            else:
                bx = getattr(x, "bare_model", None) or x.model or ""
                counts["tokens_checked"] = counts.get("tokens_checked", 0) + 1
                if ba.lower() != str(bx).lower():
                    issues.append(f"{d.name}: model token {ba} drawn as {bx or None}")
        if set(d.pins) != set(x.pins):
            issues.append(f"{d.name}: pins {sorted(d.pins)} drawn as {sorted(x.pins)}")
            continue
        perm = PERMUTE.get(d.kind)
        for r, n in d.pins.items():
            if perm and r in perm:
                continue
            bind(n, x.pins[r], d.name)
        if perm:
            deferred.append((d, x, perm))
        ps, px = _params(d), _params(x)
        for k, v in ps.items():
            if k in ("value",) and "value" not in px and d.kind in ("nmos", "pmos"):
                continue
            if k not in px:
                issues.append(f"{d.name}: parameter {k}={v} missing in the drawing")
                continue
            counts["params_checked"] += 1
            if isinstance(_num(v), str):
                counts["params_text"] += 1
            if not _same(v, px[k]):
                issues.append(f"{d.name}: parameter {k}={v} drawn as {px[k]}")
        for k in px:
            if k not in ps and k not in ("m",):
                issues.append(f"{d.name}: extra parameter {k}={px[k]} in the drawing")
            elif k == "m" and k not in ps and not _same(px[k], 1):
                issues.append(f"{d.name}: extra m={px[k]}")
    # permutable pins (MOS d/s, R/C/L ends): find ONE orientation per device that is consistent with the injective
    # net mapping. Forced orientations are propagated; when only ambiguous devices remain (e.g. the parallel NMOS /
    # PMOS of a transmission gate), branch on one and propagate again (backtracking). Binding all ambiguous devices
    # 'straight' at once could contradict itself and fail an exact drawing (integrity: ag_400 transmission gate).
    def _pairs(item, orient):
        d, x, (a, b) = item
        sa, sb, xa, xb = d.pins[a].lower(), d.pins[b].lower(), x.pins[a].lower(), x.pins[b].lower()
        return ((sa, xa), (sb, xb)) if orient == 0 else ((sa, xb), (sb, xa))

    def _ok(f, g, prs):
        f2, g2 = dict(f), dict(g)
        for s_, x_ in prs:
            if f2.get(s_, x_) != x_ or g2.get(x_, s_) != s_:
                return None
            f2[s_], g2[x_] = x_, s_
        return f2, g2

    budget = [20000]

    def _solve(items, f, g):
        while True:
            rest, progressed = [], False
            for it in items:
                o0, o1 = _ok(f, g, _pairs(it, 0)), _ok(f, g, _pairs(it, 1))
                if o0 is None and o1 is None:
                    return None
                if o0 is not None and o1 is not None:
                    rest.append(it)
                    continue
                f, g = o0 if o0 is not None else o1
                progressed = True
            items = rest
            if not items:
                return f, g
            if not progressed:
                break
        budget[0] -= 1
        if budget[0] < 0:
            return None
        for orient in (0, 1):
            o = _ok(f, g, _pairs(items[0], orient))
            r = _solve(items[1:], *o) if o is not None else None
            if r is not None:
                return r
        return None
    sol = _solve(list(deferred), dict(fwd), dict(bwd))
    if sol is not None:
        fwd.clear(), fwd.update(sol[0]), bwd.clear(), bwd.update(sol[1])
    else:                                   # no consistent orientation exists: report as before
        for d, x, (a, b) in deferred:
            sa, sb, xa, xb = d.pins[a], d.pins[b], x.pins[a], x.pins[b]
            st, sw = can(sa, xa) and can(sb, xb), can(sa, xb) and can(sb, xa)
            if st:
                bind(sa, xa, d.name), bind(sb, xb, d.name)
            elif sw:
                bind(sa, xb, d.name), bind(sb, xa, d.name)
            else:
                issues.append(f"{d.name}: {a}/{b} nets {sa},{sb} drawn as {xa},{xb}")
    names = {nm.inst.get(d.name, N.emit_name(d, "xschem")).lower() for d in c_src.devices} | \
            {d.name.lower() for d in c_src.devices}
    extra = sorted(k for k in xs if k not in names)
    if extra:
        issues.append(f"extra devices in the drawing: {extra[:6]}")
    from ..netlist import _GROUND_ALIASES
    galias = {"0"} | {g for v in _GROUND_ALIASES.values() for g in v}
    fold = (lambda x: "0" if x.lower() in galias else x.lower())     # pins folded as the parser folds their nets
    xpins = {fold(p): p.lower() for p in (c_x.ports or [])}
    xports = list(xpins)
    sports = [getattr(p, "name", p) for p in (getattr(getattr(c_src, "interface", None), "ports", None) or [])] or \
        list(c_src.ports or [])
    spelled = {k.lower(): v for k, v in (getattr(c_src, "port_spelling", None) or {}).items()}
    image = set()
    for p in sports:
        k = p.lower()
        want = fwd.get(k)
        # the drawn pin must carry the port's own name, or the writer's legal spelling of it (xschem: 'a<0>' ->
        # 'a_0_'; a ground alias kept as written: '0' <- 'gnd')
        ok_names = {k, N.emit_name(p, "xschem").lower(), str(nm.net.get(p, p)).lower()}
        if k in spelled:
            ok_names |= {spelled[k].lower(), N.emit_name(spelled[k], "xschem").lower()}
        if want is None:
            hit = [x for x in xports if xpins[x] in ok_names]
            if not hit:
                issues.append(f"port {p} is not drawn as a pin")
            image |= set(hit[:1])
            continue
        image.add(want)
        if want not in xpins:
            issues.append(f"port {p} (drawn net {want}) is not a pin of the drawn cell")
        elif xpins[want] not in ok_names:
            issues.append(f"port {p} drawn as pin {xpins[want]}")
    extra_pins = sorted(x for x in xports if x not in image)
    if extra_pins:
        issues.append(f"drawn pins that are not ports of the source: {extra_pins[:6]}")
    src_nets = {n.lower() for n in c_src.nets()}
    x_nets = {n.lower() for n in c_x.nets()}
    unbound = sorted(n for n in x_nets if n not in bwd and n not in ("0",))
    if unbound:
        issues.append(f"drawn nets with no source net: {unbound[:6]}")
    lost = sorted(n for n in src_nets if n not in fwd)
    if lost:
        issues.append(f"source nets not drawn: {lost[:6]}")
    renamed = sorted((a, b) for a, b in fwd.items() if a != b)
    return {"ok": not issues, "issues": issues[:20], "n_issues": len(issues), **counts,
            "n_nets": len(src_nets), "renamed_nets": renamed[:20], "n_renamed": len(renamed)}


def _top_name(text: str, default: str) -> str:
    names = re.findall(r"(?im)^\s*\.subckt\s+(\S+)", text)
    return default if default in names else (names[-1] if names else default)


_TOKEN_KINDS = ("res", "cap", "ind", "nmos", "pmos", "npn", "pnp", "diode")


def _attach_drawn_tokens(cx, text: str, c_src, sidecar: dict | None = None):
    """Bare model tokens ('nmos4', 'capacitor') of the DRAWN devices, read from the drawn netlist lines by the names
    xschem actually wrote (it spells 'Mxm44<1>' as 'Mxm44_1_' and a flattened 'xi29/Rxr3' as 'R.xi29.Rxr3'; inside
    the cells of a hierarchical drawing the local name). A device whose line cannot be identified unambiguously is
    marked `bare_unknown` (its token is then counted as unchecked, not as a mismatch)."""
    import copy
    from ..eda import names as N
    from ..engineer.loader import model_name
    toks, block = {}, None
    for ln in text.splitlines():
        t = ln.split()
        if not t:
            continue
        lo = t[0].lower()
        if lo == ".subckt" and len(t) > 1:
            block = t[1].lower()
            continue
        if lo == ".ends":
            block = None
            continue
        if not re.match(r"^[RrCcLlMmQqDd]", t[0]):
            continue
        pos = []
        for x in t[1:]:
            if "=" in x:
                break
            pos.append(x)
        toks.setdefault(lo, {})[block] = pos
    try:
        side = (sidecar or {}).get("name_map")
        nm = N.NameMap.from_dict(side) if side else N.build_map(c_src, "xschem")
    except Exception:  # noqa: BLE001 - lookup falls back to the other spellings
        nm = N.NameMap("xschem")
    for d in cx.devices:
        if d.kind not in _TOKEN_KINDS or model_name(d):
            continue
        if d.kind in ("res", "cap", "ind") and (d.params or {}).get("value"):
            continue
        local = d.name.split("/")[-1]
        keys = [nm.inst.get(d.name), d.name, local]
        for nmx in (d.name, local):
            try:
                dd = copy.copy(d)
                dd.name = nmx
                keys.append(N.emit_name(dd, "xschem"))
            except Exception:  # noqa: BLE001
                pass
        by_block = next((toks[k.lower()] for k in keys if k and k.lower() in toks), None)
        if not by_block:
            d.bare_unknown = True
            continue
        cands = {tuple(v[len(d.pins):len(d.pins) + 1]) for v in by_block.values()}
        if len(cands) != 1:
            d.bare_unknown = True
            continue
        pos = next(iter(by_block.values()))
        if len(pos) > len(d.pins):
            d.bare_model = pos[len(d.pins)]


def check(editor, c_src, deck_path=None, netgen: bool = True) -> dict:
    from ..eda.xschem import parse_xschem_netlist
    rec = {"sch": str(editor.sch)}
    from .editor import sha256_file
    rec["sch_sha256"] = sha256_file(editor.sch)
    try:
        text = editor.netlist(lvs=True)
    except Exception as e:  # noqa: BLE001
        rec.update(ok=False, stage="netlist", error=f"{type(e).__name__}: {str(e)[:400]}")
        return rec
    text = re.sub(r"\n\+\s*", " ", text)         # xschem wraps long .subckt lines with '+' continuations
    (editor.dir / f"{editor.cell}.xschem.spice").write_text(text, encoding="utf-8")
    try:
        if len(re.findall(r"(?im)^\.subckt\s", text)) > 1:
            # hierarchical drawing: flatten xschem's netlist with the same parser that flattened the source, so the
            # instance paths of both sides are spelled alike (cells are also compared by Netgen, hierarchically)
            from ..netlist import parse_top, to_canon  # noqa: F401
            body = "\n".join(ln for ln in text.splitlines() if not ln.startswith("**"))
            cx = parse_top(body, editor.cell, top=editor.cell, profile="r3", title=False, allow_blackbox=True)
        else:
            cx = parse_xschem_netlist(text, editor.sidecar())
        _attach_drawn_tokens(cx, text, c_src, editor.sidecar())    # compared with the source's (black boxes: no Netgen)
    except Exception as e:  # noqa: BLE001
        rec.update(ok=False, stage="parse", error=f"{type(e).__name__}: {str(e)[:400]}")
        return rec
    nb = compare(c_src, cx)
    rec["name_bound"] = nb
    rec["netgen"] = netgen_check(text, c_src, deck_path, editor.dir, cell=editor.cell,
                                 labels=(editor.sidecar() or {}).get("labels") or ()) if netgen else {"verdict": "SKIPPED"}
    v = rec["netgen"].get("verdict")
    # Netgen must have run and matched; the only exception is a design with undefined black-box macros (Netgen
    # 1.5.133 aborts on them), where the name-bound comparison is the check of record. UNAVAILABLE fails closed.
    rec["ok"] = bool(nb["ok"]) and (v in ("MATCH", "MATCH_EXPR", "SKIPPED_BLACKBOX") or (v == "SKIPPED" and not netgen))
    rec["summary"] = ("OK" if rec["ok"] else "FAIL") + f": name-bound {'exact' if nb['ok'] else 'FAIL'}" \
                     f" ({nb['devices']} devices, {nb['params_checked']} parameters), Netgen {v}" \
                     f" vs {rec['netgen'].get('reference', '-')}"
    return rec


def _undefined_cells(text: str) -> list:
    defined = {m.lower() for m in re.findall(r"(?im)^\s*\.subckt\s+(\S+)", text)}
    used = set()
    for ln in text.splitlines():
        t = ln.split()
        if t and t[0][:1] in "Xx" and len(t) >= 2:
            last = [x for x in t[1:] if "=" not in x]
            if last:
                used.add(last[-1].lower())
    return sorted(used - defined)


def _hide_auto_nets(xs_text: str, keep=()) -> tuple:
    """xschem names unlabelled nets net1, net2, ...; such a name can coincide with a source name of a DIFFERENT net
    and Netgen, which resolves symmetries by net names, then reports a false mismatch (ag_406: a symmetric ring whose
    drawn 'net6' is the source's 'net16'). Automatic names that are neither drawn labels nor ports are renamed to
    'n2s_auto_netK' (topology unchanged; only a misleading name hint is removed). Returns (text, n_renamed)."""
    keep = {k.lower() for k in keep}
    out, n = [], 0
    for ln in xs_text.splitlines():
        t = ln.split()
        if not t or ln.lstrip().startswith(("*", ".")):
            if t and t[0].lower() == ".subckt":
                keep |= {x.lower() for x in t[2:] if "=" not in x}
            out.append(ln)
            continue
        new = [t[0]]                               # the instance name itself is never a net
        for x in t[1:]:
            if re.fullmatch(r"(?i)net\d+", x) and x.lower() not in keep:
                new.append("n2s_auto_" + x)
                n += 1
            else:
                new.append(x)
        out.append(" ".join(new))
    return "\n".join(out) + "\n", n


def netgen_check(xs_text: str, c_src, deck_path, workdir, cell: str = "cell", labels=()) -> dict:
    from oracles.netgen_lvs import lvs, setup_file, write_lvs_spice
    bb = _undefined_cells(xs_text)
    if bb:      # Netgen 1.5.133 segfaults on black-box cells: the name-bound comparison is the check of record
        return {"verdict": "SKIPPED_BLACKBOX", "reference": f"black boxes {bb}", "report": None}
    cell_x = _top_name(xs_text, cell)
    wd = Path(workdir) / "lvs"
    wd.mkdir(exist_ok=True)
    xs = wd / "drawn.spice"
    xs_text, n_auto = _hide_auto_nets(xs_text, labels)
    xs.write_text(xs_text, encoding="utf-8")
    ref, top, reference = None, None, None
    if deck_path:
        deck = Path(deck_path).read_text(encoding="utf-8", errors="replace")
        spectre = bool(re.search(r"(?im)^\s*(subckt|simulator\s+lang\s*=\s*spectre)\b", deck)) and \
            not re.search(r"(?im)^\s*\.subckt\b", deck)
        if not spectre and re.search(r"(?im)^\s*\.subckt\b", deck):
            ref = wd / "orig.spice"
            ref.write_text("\n".join(ln for ln in deck.splitlines()
                                     if not re.match(r"(?i)^\s*\.(option|temp|include|lib)\b", ln)) + "\n",
                           encoding="utf-8")
            top = _top_name(deck, Path(deck_path).stem)
            reference = "original deck"
    if ref is None:
        ref = wd / "norm.spice"
        ports = [getattr(p, "name", p) for p in (getattr(getattr(c_src, "interface", None), "ports", None) or [])]
        ref.write_text(write_lvs_spice(c_src, cell_x, ports or None), encoding="utf-8")
        top = cell_x
        reference = "normalized export of the parsed source"
    r = lvs(ref, top, xs, cell_x, setup=setup_file("bound"), prefix=wd / "report")
    if r.get("verdict") not in ("MATCH",) and reference == "original deck":
        # diagnosis only: the normalized export of the parsed source shares the parser's view of the deck, so it
        # cannot overrule the original deck (a dropped model token would pass it); the verdict stays the original's
        ref2 = wd / "norm.spice"
        ports = [getattr(p, "name", p) for p in (getattr(getattr(c_src, "interface", None), "ports", None) or [])]
        ref2.write_text(write_lvs_spice(c_src, cell_x, ports or None), encoding="utf-8")
        r2 = lvs(ref2, cell_x, xs, cell_x, setup=setup_file("bound"), prefix=wd / "report_norm")
        return {"verdict": _expr_only(r), "reference": "original deck", "normalized_export": _expr_only(r2),
                "report": r.get("report"), "report_norm": r2.get("report")}
    return {"verdict": _expr_only(r), "reference": reference, "report": r.get("report")}


def _expr_only(r) -> str:
    """MATCH_PROPERTY_ERRORS whose every property error is a 'property type mismatch' (an unevaluated .param
    expression on one side, its value on the other) -> 'MATCH_EXPR' (topology matched; values compared textually by
    the name-bound check)."""
    v = r.get("verdict")
    if v != "MATCH_PROPERTY_ERRORS" or not r.get("report") or not Path(r["report"]).exists():
        return v
    txt = Path(r["report"]).read_text(errors="replace")
    errs = [ln for ln in txt.splitlines() if "circuit1:" in ln or "circuit2:" in ln]
    return "MATCH_EXPR" if errs and all("property type mismatch" in ln for ln in errs) else v


__all__ = ["check", "compare", "netgen_check"]
