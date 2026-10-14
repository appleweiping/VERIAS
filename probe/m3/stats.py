"""Acceptance rule, screen promotion, decision transfer and the prompt-hash gate (METHOD_V3 §4.5, §5.2, §6.1).
Port target: `scripts/analyze_components.py` and `scripts/transfer_check.py` (WP-K). One function decides every
component and both LLM credit routes (`keep_component`)."""
from __future__ import annotations

import random
import statistics

# m_k and guard margins (§4.5, no component-specific exceptions)
M_K = {"J": 0.27, "X": 0.27, "Jp": 0.27, "B": 1.0, "tau": 0.03, "tau_x": 0.03, "tau_y": 0.03, "MP": 0.05,
       "V": 0.02, "V_ind": 0.02, "R_eff": 0.20}
MARGIN = {"J": 0.27, "X": 0.27, "Jp": 0.27, "B": 1.0, "tau": 0.03, "tau_x": 0.03, "tau_y": 0.03, "MP": 0.05,
          "V": 0.01, "V_ind": 0.01, "R_eff": 0.20, "area": 0.40}


def boot_means(x, B=10000, seed=0):
    rng = random.Random(seed)
    n = len(x)
    return sorted(sum(x[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))


def one_sided_lb(x, alpha=0.05, B=10000, seed=0):
    """One-sided (1 - alpha) lower bound of the mean (percentile bootstrap by unit)."""
    if not x:
        return float("nan")
    ms = boot_means(list(x), B, seed)
    return ms[int(alpha * B)]


def one_sided_ub(x, alpha=0.05, B=10000, seed=0):
    if not x:
        return float("nan")
    ms = boot_means(list(x), B, seed)
    return ms[min(B - 1, int((1 - alpha) * B))]


def ci95(x, B=10000, seed=0):
    if not x:
        return (float("nan"),) * 3
    ms = boot_means(list(x), B, seed)
    return statistics.mean(x), ms[int(0.025 * B)], ms[min(B - 1, int(0.975 * B) - 1)]


def keep_component(delta, changed, m_k, guards=None, B=10000, seed=0, loo=True):
    """§4.5. delta: per in-scope circuit Delta_k = O(drop-k) - O(full), oriented so positive = removing k is worse.
    changed: per circuit bool (drop-k changes the selected drawing). guards: {name: (improvements, margin)} where
    improvements are per-circuit improvements that drop-k brings on the guard (positive = drop-k better).
    Returns {'keep': bool, 'reasons': [...], 'activity', 'mean', 'lb', 'n', 'loo_ok'}."""
    n = len(delta)
    out = {"n": n, "reasons": []}
    act = (sum(1 for c in changed if c) / len(changed)) if changed else 0.0
    out["activity"] = act
    if act < 0.20:
        out["reasons"].append("inactive")
    mean = statistics.mean(delta) if delta else float("nan")
    lb = one_sided_lb(delta, B=B, seed=seed)
    out["mean"], out["lb"] = mean, lb
    if not (lb > 0):
        out["reasons"].append("lb<=0")
    if not (mean >= m_k):
        out["reasons"].append("mean<m_k")
    for g, (imp, margin) in (guards or {}).items():
        ub = one_sided_ub(imp, B=B, seed=seed) if imp else float("-inf")
        if not (ub < margin):
            out["reasons"].append(f"guard:{g}")
    out["loo_ok"] = True
    if loo and n < 40 and n >= 2 and not out["reasons"]:
        for i in range(n):
            d2 = delta[:i] + delta[i + 1:]
            if not (one_sided_lb(d2, B=B, seed=seed) > 0 and statistics.mean(d2) >= m_k):
                out["loo_ok"] = False
                out["reasons"].append("fragile")
                break
    out["keep"] = not out["reasons"]
    return out


def promote(screen_means: dict, twin_mean: float, margin=0.27, k=2):
    """§5.2: the screened member with the lowest block-0 mean J is promoted if its mean is within `margin` of the
    Z-twin's block-0 mean or below it; at most two (the second by the same rule). Returns the promoted names."""
    out = []
    for name, m in sorted(screen_means.items(), key=lambda t: (t[1], t[0])):
        if len(out) >= k:
            break
        if m <= twin_mean + margin:
            out.append(name)
        else:
            break
    return out


def transfer_ok(probe_mean: float, prod_mean: float, m_k: float, decision: str) -> bool:
    """§6.1: a decision transfers iff the production mean Delta has the same sign as the probe engine's and, for
    'keep' decisions, is >= m_k / 2."""
    if probe_mean == 0 or prod_mean == 0 or (probe_mean > 0) != (prod_mean > 0):
        return False
    if decision == "keep":
        return abs(prod_mean) >= m_k / 2.0
    return True


def prompt_hash_gate(probe_manifest: dict, prod_manifest: dict):
    """Every T U C prompt must render byte-identically: returns (ok, sorted mismatching ids incl. missing ones)."""
    ids = set(probe_manifest) | set(prod_manifest)
    bad = sorted(i for i in ids if probe_manifest.get(i) != prod_manifest.get(i))
    return (not bad), bad


__all__ = ["M_K", "MARGIN", "boot_means", "one_sided_lb", "one_sided_ub", "ci95", "keep_component", "promote",
           "transfer_ok", "prompt_hash_gate"]
