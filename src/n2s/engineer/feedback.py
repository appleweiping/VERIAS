"""What the model (or a person) is told about a drawing version (round 6b): ONE text for every driver.

Round 6 built this text twice: the batch loop showed the LVS summary, the house findings, the plan and the fidelity
dict but never the name-bound issue list or the plan repairs; the CLI used by an interactive Claude Code session
printed issues and repairs but not the plan, the history or the fidelity. Both drivers now call version_text().

    version_text(session, v, rules=True, plan=True, history=True) -> str
"""
from __future__ import annotations


def _fidelity_text(f: dict, rules: bool = True) -> str:
    if not f:
        return "-"
    parts = []
    if f.get("gate_mismatch"):
        parts.append("gate side not as planned: " + ", ".join(f["gate_mismatch"]))
    if f.get("label_rollbacks"):
        # round 6b review: a clock that lost its labels is a failure (R6.1; the engine ranks variants by it), any other
        # rolled-back label net is a wire, which the house rules prefer (the advice only where the rules are shown)
        from n2s.recognize import classify_port
        rb = list(f["label_rollbacks"])
        clk = [n for n in rb if n in (f.get("clock_rollbacks") or [])] if "clock_rollbacks" in f else \
            [n for n in rb if classify_port(n) == "clk"]          # the engine's record (recognize.clock_like)
        other = [n for n in rb if n not in clk]
        if clk:
            parts.append("clock nets that did not get a label at every gate they drive (not honoured): give those gates "
                         "room - a free gate side or an empty row/column beside the switches: " + ", ".join(clk))
        if other:
            parts.append("planned label nets drawn as wires (no room for their labels" +
                         ("; wires are preferred - keep them unless the run is long" if rules else "") + "): " +
                         ", ".join(other))
    if f.get("label_merged"):
        parts.append("planned label nets drawn as ONE wire (their pins are neighbours): " + ", ".join(f["label_merged"]))
    if f.get("label_policy_wired"):
        parts.append("planned labels drawn as wires (designer convention: an anonymous internal node is a wire; labels "
                     "are for clocks, ports and named reference/bias lines): " + ", ".join(f["label_policy_wired"]))
    if f.get("label_pieces"):
        parts.append("label nets wired locally, one label per piece: " +
                     ", ".join(f"{n} ({len(v)} pieces)" for n, v in sorted(f["label_pieces"].items())))
    if f.get("port_side_mismatch"):
        parts.append("port on the other side: " + ", ".join(f["port_side_mismatch"]))
    if f.get("port_not_at_edge"):
        parts.append("port not on the planned outer edge (no free room there): " + ", ".join(f["port_not_at_edge"]))
    if f.get("ports_not_drawn_as_terminal"):
        parts.append("port drawn without its own terminal: " + ", ".join(f["ports_not_drawn_as_terminal"]))
    if f.get("engine_labels"):
        parts.append("nets the router could not complete, drawn as labels: " + ", ".join(f["engine_labels"]))
    if f.get("fallback_labels"):
        parts.append("the plan could not be routed: EVERY signal net is drawn as labels (all-label fallback)")
    rung = f.get("rung")
    if isinstance(rung, int) and 0 < rung < 50:
        parts.append(f"drawn at a wider pitch (rung {rung}) because the plan did not route at a smaller one")
    return "; ".join(parts) if parts else "everything in the plan was honoured"


def electrical_text(v) -> str:
    lvs = v.lvs or {}
    L = [lvs.get("summary") or (f"BUILD FAILED: {v.error}" if v.error else "?")]
    nb = lvs.get("name_bound") or {}
    issues = nb.get("issues") or []
    if issues:
        L.append("issues: " + "; ".join(str(x) for x in issues[:15]) + (" ..." if len(issues) > 15 else ""))
    if (lvs.get("reopen") or {}) and not (lvs.get("reopen") or {}).get("identical", True):
        L.append("the saved file did not re-open identically")
    return "\n".join(L)


def version_text(s, v, rules: bool = True, plan: bool = True, history: bool = True, limit: int = 40) -> str:
    """The state of version v of session s: electrical check, what the engine did not honour, plan repairs, house
    findings (ids, rules, objects), the plan (grid + JSON) and the version history."""
    from .checks import findings_text
    from .plan import grid_text
    L = [f"## Version v{v.idx} ({v.tag}{', from v' + str(v.parent) if v.parent is not None else ''})",
         "", "### Electrical check of the saved file", electrical_text(v),
         "", "### What the engine did not honour from the plan", _fidelity_text(v.fidelity or {}, rules=rules)]
    rep = list(getattr(v.plan, "repairs", None) or []) if v.plan is not None else []
    if rep:
        L += ["", "### Plan repairs (parts of the requested plan that were invalid and how they were handled)"]
        L += [f"- {r}" for r in rep[:20]]
    rj = (v.engine_info or {}).get("ops_rejected") or []
    if rj:
        L += ["", "### Operations that could not be applied"] + [f"- {o}: {why}" for o, why in rj[:20]]
    if rules and v.review:
        L += ["", "### House-rule checks (automatic)", findings_text(v.review, limit=limit)]
    if plan and v.plan is not None:
        L += ["", "### Plan (grid: '<'/'>' gate side, '~' horizontal)", "```", grid_text(v.plan, s.eng.c), "```",
              "### Plan (JSON)", "```json", v.plan.to_json(), "```"]
    if history and s.versions:
        L += ["", "### Versions so far"]
        L += [f"v{x.idx} {x.tag}: house score {x.score}, electrical {'exact' if x.electrical_ok else 'FAIL'}"
              for x in s.versions]
    return "\n".join(L)


__all__ = ["version_text", "electrical_text"]
