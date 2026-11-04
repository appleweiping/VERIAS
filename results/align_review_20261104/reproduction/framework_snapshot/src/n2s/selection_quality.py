"""Bounded visibility selection for the frozen R3b production comparison.

The original G1-G6 contract is unchanged. Both search arms use this exact filter
before the existing score and semantic tie breaker. Limits are preregistered;
they are not fitted to wins or individual benchmark outcomes.
"""
from __future__ import annotations

import math


def filter_candidates(candidates):
    verified = [c for c in candidates if c.m.get("verified")]
    if not verified:
        raise ValueError("quality selection requires verified candidates")
    hard = min(c.m["hard"] for c in verified)
    safe = [c for c in verified if c.m["hard"] == hard]
    anchor = min(safe, key=lambda c: c.KS)
    a = anchor.m
    limits = {"J": a["J"] + max(2, math.ceil(.2 * a["J"])),
              "Lw": a["Lw"] + 2, "area": 2 * a["area"],
              "WL": 1.5 * a["WL"] + 200, "B": 1.5 * a["B"] + 4}
    allowed = [c for c in safe if all(c.m[k] <= v for k, v in limits.items())]
    # Missing diagnostics never count as zero defects on a production path.
    def diagnostic(c, name):
        value = c.m.get(name)
        return float("inf") if value is None else value
    severe = min(diagnostic(c, "visual_severe") for c in allowed)
    shortlist = [c for c in allowed if diagnostic(c, "visual_severe") == severe]
    best_k = min(c.m["K"] for c in shortlist)
    shortlist = [c for c in shortlist if c.m["K"] == best_k]
    warnings = min(diagnostic(c, "visual_warnings") for c in shortlist)
    shortlist = [c for c in shortlist if diagnostic(c, "visual_warnings") == warnings]
    return shortlist, {"policy": "r3b-bounded-visibility-v1", "anchor": anchor.idx,
                       "limits": limits, "min_hard": hard, "verified": len(verified),
                       "bounded": len(allowed), "remaining": len(shortlist),
                       "visual_severe": None if math.isinf(severe) else severe,
                       "visual_warnings": None if math.isinf(warnings) else warnings}
