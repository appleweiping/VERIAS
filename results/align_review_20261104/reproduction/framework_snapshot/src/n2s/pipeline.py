"""End-to-end generation: netlist -> structures -> placement -> realization -> verification."""
from __future__ import annotations

import time

from .drawio import read_drawio, to_drawio
from .extract import extract
from .graph import connection_f1, equivalent, ged_similarity, iso_net_mapping
from .metrics import convention_score, conventions, readability
from .netlist import Circuit
from .place import place
from .realize import realize
from .recognize import classify_port, recognize


def generate(c: Circuit, plan: dict | None = None, time_limit: float = 10.0, seed: int = 0,
             use_symmetry=True, use_rows=True, label_nets=(), route_kw=None, *, placer="anchor", router=None,
             representation=None, labels=None, cfg=None, cache=None):
    t0 = time.time()
    from .config import EngineConfig
    cfg = EngineConfig.active(cfg)
    st = recognize(c, cfg=cfg)
    h = None
    if cfg.profile == "r3" and cfg.containers != "off":
        from .hierarchy import build_hierarchy
        h = build_hierarchy(c, st)
    if placer == "anchor":
        # The placer preserves its r2 path internally; always forward cfg so an
        # explicit profile cannot be replaced by the caller's environment.
        kw = {"cfg": cfg, "hierarchy": h, "cache": cache}
        pl = place(c, st, plan=plan, time_limit=time_limit, seed=seed, use_symmetry=use_symmetry,
                   use_rows=use_rows, **kw)
    else:
        from .placers import PLACERS
        pl = PLACERS[placer](c, st, seed=seed, cfg=cfg)
    lnets = set(label_nets) | set(labels or ()) | set((plan or {}).get("label_nets") or []) | set(getattr(pl, "auto_labels", set()))
    sch = realize(c, pl, st, label_nets=lnets, route_kw=route_kw, router=router,
                  representation=representation, cfg=cfg, hierarchy=h,
                  blocks=getattr(pl, "blocks", None) or None, roles=getattr(st, "roles", None))
    if cfg.profile == "r3":
        sch.meta["profile"] = "r3"
        sch.meta["placement"] = pl
        sch.meta["hierarchy"] = h
    sch.meta["gen_time"] = time.time() - t0
    return sch, st, pl


def evaluate(c: Circuit, sch, st=None, via_drawio: bool = True, *, cfg=None, policy=None, gt=None) -> dict:
    """Verify + score. When via_drawio, the schematic is serialized and re-read from the draw.io
    text so the check covers the actual deliverable, not just the in-memory IR."""
    from .config import EngineConfig, profile
    meta = getattr(sch, "meta", None) or {}
    header = getattr(sch, "header", None) or meta.get("header", {})
    is_r3_file = meta.get("profile") == "r3" or header.get("n2s_writer") == "object"
    if cfg is None and (is_r3_file or policy is not None or gt is not None):
        cfg = profile("r3")
    cfg = EngineConfig.active(cfg)
    if cfg.profile == "r3" or is_r3_file or policy is not None or gt is not None:
        return _evaluate_r3(c, sch, st, via_drawio, cfg, policy, gt)
    st = st or recognize(c)
    if via_drawio:
        sch_eval = read_drawio(to_drawio(sch), name=c.name)
    else:
        sch_eval = sch
    ext, xstats = extract(sch_eval)
    out = {
        "n_dev": len(c.devices),
        "n_net": len(c.nets()),
        "exact_strict": equivalent(c, ext, "strict"),
        "exact_nobulk": equivalent(c, ext, "nobulk"),
    }
    # names: the isomorphism check ignores names, so separately check that every named port is visible by name
    drawn = {(i.label or "").strip().lower() for i in sch_eval.insts.values() if i.role in ("port", "netlabel", "vdd", "gnd")}
    ports = sorted({n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")})
    out["ports_total"] = len(ports)
    out["ports_named"] = sum(1 for n in ports if n.strip().lower() in drawn)
    out["ports_missing"] = ",".join(n for n in ports if n.strip().lower() not in drawn)[:200]
    # labels that replace wires: non-rail nets drawn with >= 2 label symbols (single name tags and rail flags excluded)
    from collections import Counter

    from .netlist import is_ground_by_name, is_supply_by_name
    labs = Counter((i.label or "").strip().lower() for i in sch_eval.insts.values() if i.role == "netlabel")
    wire_labs = {n: k for n, k in labs.items() if k >= 2 and n and n != "0" and not (is_ground_by_name(n) or is_supply_by_name(n))}
    out["label_wire_nets"] = len(wire_labs)
    out["label_wire_syms"] = sum(wire_labs.values())
    out["ged_sim"] = 100.0 if out["exact_strict"] else ged_similarity(c, ext, "strict")
    out["conn_f1"] = 1.0 if out["exact_strict"] else connection_f1(c, ext, "strict")
    out.update(xstats)
    out.update(readability(sch_eval, cfg=cfg))
    netmap = iso_net_mapping(c, ext, "strict") if out["exact_strict"] else (
        iso_net_mapping(c, ext, "nobulk") if out["exact_nobulk"] else None)
    conv = conventions(sch_eval, c, st, ext=ext if netmap else None, netmap=netmap)
    out.update({f"conv_{k}": v for k, v in conv.items()})
    out["convention_score"] = convention_score(conv)
    return out


def _binding_fields(v):
    """Serialize the already computed file verdict; do not repeat the correspondence search."""
    p, r = v.ports, v.rails
    return {
        "exact_bound": v.sound, "interface_complete": v.complete,
        "interface_complete_native": v.complete_native, "verify_undecided": v.undecided,
        "verify_path": v.stats.get("path"), "verify_ms": v.stats.get("t_ms"),
        "ports_source": p["source"], "ports_total": p["total"], "ports_shown": p["shown"],
        "ports_bound": p["bound"], "ports_native": p["native"], "ports_misbound": len(p["misbound"]),
        "ports_missing": ",".join(p["missing"]), "rails_total": r["total"], "rails_shown": r["shown"],
        "rails_bound": r["bound"], "rails_missing": ",".join(r["missing"]),
        "devices_bound": v.stats.get("devices_bound"), "exact_bound_nets_only": v.stats.get("nets_only"),
        "hidden_mismatch": v.stats.get("hidden_mismatch", 0), "typed_by_rule": v.stats.get("typed_by_rule", 0),
        "orbit_size": v.orbit_size, "orbit_capped": v.orbit_capped,
    }


def _evaluate_r3(c, sch, st, via_drawio, cfg, policy, gt):
    """Compose independent input, file binding, attributes, display and lint checks.

    Topology remains a diagnostic. The certificate is never inferred from it, and a
    supplied designer ground truth bypasses the generator's recognizer for scoring.
    """
    from collections import Counter
    from dataclasses import replace

    from .binding import orbit_conventions, verify_file
    from .containers import quotient_check, view_check
    from .display import scene_from_drawio, visibility_report
    from .graph import topo_equivalent, verify
    from .netlist import Interface, PortDecl, is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    from .schema import compose_levels
    from .verdict import ISSUE_CODES, VerifyPolicy, issues_field, make_issue

    policy = policy or VerifyPolicy()
    ref = c
    if gt is not None and "ports" in gt:
        iface = getattr(c, "interface", None) or Interface()
        ports = [PortDecl(n, i, None, role, "declared") for i, (n, role) in enumerate(gt["ports"].items())]
        ref = replace(c, interface=replace(iface, ports=ports, source="declared"), ports=list(gt["ports"]))
    if gt is None:
        st = st or recognize(c, cfg=cfg)
    xml = to_drawio(sch, cfg=cfg) if via_drawio else None
    sch_eval = read_drawio(xml, name=c.name, scene=True) if xml is not None else sch
    # Always use the attribute-aware extractor on the r3 path, including foreign files.
    net_aliases = getattr(ref.interface, "aliases", None)
    ext, xstats = extract(sch_eval, name=c.name, cfg=cfg, naming="r3", ir="canon",
                          net_aliases=net_aliases,
                          net_alias_dialect=(ref.dialect if net_aliases else None))
    v = verify_file(ref, xml if xml is not None else sch_eval, policy)
    # File binding independently checks visible names. The extracted circuit names
    # already bind devices; leave internal nets free for semantic comparison.
    av = verify(ref, ext, policy=policy, binding={"nets": {}})
    issues = list(v.issues) + list(av.issues) + list(ext.meta.get("issues", []))
    ledger = getattr(c, "ledger", None)
    input_complete = bool(ledger.complete) if ledger is not None else bool(c.meta.get("input_complete", True))
    if not input_complete:
        issues.append(make_issue("RejectedStatement", detail="the source input ledger is incomplete"))
    out = {"schema": 3, "n_dev": len(c.devices), "n_net": len(c.nets()),
           "input_complete": input_complete, "input_audit": "ledger" if ledger is not None else "provided_ir",
           "exact_topo": topo_equivalent(c, ext, "strict", policy.timeout_s),
           "exact_topo_nobulk": topo_equivalent(c, ext, "nobulk", policy.timeout_s),
           **_binding_fields(v), **xstats}
    for key in ("attr_total", "attr_preserved", "ref_total", "ref_preserved", "ctx_total", "ctx_preserved",
                "tb_total", "tb_preserved", "expr_total", "expr_preserved", "attr_mismatches",
                "attr_precision", "attr_recall"):
        out[key] = av.stats.get(key, [] if key == "attr_mismatches" else 0)
    has_attributes = sum(out[k] for k in ("attr_total", "ref_total", "ctx_total", "tb_total")) > 0
    out["exact_attr"] = (av.exact_attr is True) if has_attributes else av.exact_attr
    out["verify_undecided"] = bool(v.undecided or av.undecided)
    scene = sch_eval.meta.get("scene")
    if scene is None:
        scene = scene_from_drawio(xml if xml is not None else to_drawio(sch_eval))
    vis = visibility_report(ext, scene)
    issues.extend(vis["issues"])
    for key in ("attr_shown", "attr_visible", "text_collisions", "own_violations", "hidden_text",
                "n_text_lines", "legend_entries", "text_block_area", "visual_severe", "visual_warnings",
                "visual_details"):
        out[key] = vis[key]
    out["visible_consistent"] = bool(vis["sd_ok"])
    if not vis["sd_ok"] or any(i.severity == "error" and ISSUE_CODES.get(i.code)
                               and ISSUE_CODES[i.code].part in ("A", "R", "C", "SD") for i in issues):
        out["exact_attr"] = False
    out["lint_clean"] = not any(i.severity == "error" and ISSUE_CODES.get(i.code)
                                and ISSUE_CODES[i.code].part == "L" for i in issues)
    out["refs_resolved"] = not any(i.severity == "error" and i.code in ("RefUnresolved", "RefWrongKind") for i in issues)
    out.update(compose_levels(out, visible=vis["visible_ok"] if policy.visible else None,
                              flat=bool(getattr(c, "hierarchy", None))))
    out["issues"] = issues_field(issues)
    out["issue_details"] = [{"code": i.code, "severity": i.severity, "ref": i.ref,
                             "cell": i.cell, "detail": i.detail} for i in issues]
    # This branch also handles an R3 file supplied with an R2 config.
    out.update(readability(sch_eval, cfg=replace(cfg, profile="r3")))
    labs = Counter((i.label or "").strip().lower() for i in sch_eval.insts.values() if i.role == "netlabel")
    wire_labs = {n: k for n, k in labs.items() if k >= 2 and n and n != "0"
                 and not (is_ground_by_name(n) or is_supply_by_name(n))}
    out["label_wire_nets"], out["label_wire_syms"] = len(wire_labs), sum(wire_labs.values())
    out["ged_sim"] = 100.0 if out["exact_topo"] else ged_similarity(c, ext, "strict")
    out["conn_f1"] = 1.0 if out["exact_topo"] else connection_f1(c, ext, "strict")
    out["convention_score"], out["convention_score_max"] = None, None
    if gt is None:
        conv = orbit_conventions(ref, v, st)
        if conv["conv"] is not None:
            out.update({f"conv_{k}": val for k, val in conv["conv"].items()})
        out["convention_score"] = conv["score_min"]
        out["convention_score_max"] = conv["score_max"]
        out["convention_score_internal"] = conv["score_min"]
    else:
        from .designer_metrics import conventions as gold_conventions
        conv = gold_conventions(sch_eval, c, gt=gt, ext=ext, netmap=av.mapping)
        out.update({f"conv_{k}": val for k, val in conv.items()})
        out["convention_score_gold"] = convention_score(conv)
        out["convention_score_internal"] = None
    pl, h = sch.meta.get("placement"), sch.meta.get("hierarchy")
    if sch_eval.containers:
        # After a file round trip the original hierarchy may be unavailable. The
        # declared membership remains auditable; no recognition is used as gold.
        blocks = pl or h or [
            [sch_eval.insts[i].dev for i in ct.members if i in sch_eval.insts
             and sch_eval.insts[i].role == "device"] for ct in sch_eval.containers.values()]
        q = quotient_check(sch_eval, c, blocks)
        out.update(quotient_ok=q["ok"], transit_crossings=q["transit_crossings"],
                   unported_crossings=q["unported"], quotient_issues=q["issues"])
    else:
        out.update(quotient_ok=None, transit_crossings=0, unported_crossings=0)
    out["view_ok"] = view_check(sch_eval, c)["ok"]
    if pl is not None:
        out.update(sym_relaxed=getattr(pl, "relaxed", False), budget_exhausted=getattr(pl, "budget_exhausted", False),
                   place_det=getattr(pl, "det_time", None), n_solves=getattr(pl, "n_solves", None),
                   time_capped=getattr(pl, "time_capped", False), n_blocks=len(getattr(pl, "blocks", [])))
    for key in ("router", "g_nr", "dir_mirrored", "fidelity", "containers_skipped"):
        if key in sch.meta:
            out[key] = sch.meta[key]
    out.update({f"route_{k}": val for k, val in sch.meta.get("route_stats", {}).items()
                if isinstance(val, (str, int, float, bool)) or val is None})
    return out
