"""Conservative geometric protection of uniquely matched MOS branches.

This is a drawing constraint, never permission to swap electrical terminals.
Starting at an accepted high-confidence seed, a same-role match may introduce
one new non-rail net correspondence. Each partner must be unique in both
directions; equal kinds alone, names, and LLM suggestions are insufficient.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class MatchedBranches:
    pairs: list = field(default_factory=list)
    groups: list = field(default_factory=list)
    evidence: list = field(default_factory=list)


def _attrs(d):
    from .semantics import canon_value
    if d.kind not in ("nmos", "pmos") or set(d.pins) != {"d", "g", "s", "b"}:
        return None
    if getattr(d, "refs", None) or getattr(d, "expr", None):
        return None
    # Include every parameter (also pin-attached AD/AS etc.). Unresolved
    # expressions cannot establish an exact match across instance scopes.
    values = []
    for k, v in sorted((d.params or {}).items()):
        cv = canon_value(v, getattr(d, "dialect", None), strict=False)
        if cv.value is None:
            return None
        values.append((k, cv.value))
    return d.kind, str(d.model), tuple(values)


def matched_branches(c, seeds, accepted_pairs=(), groups=(), rails=()):
    """Return protected pairs/evidence; ``seeds`` are caller-validated hard seeds.

    Existing one-partner decisions are never replaced. A new pair supported by
    conflicting seed trees is rejected, rather than resolved by device order.
    Gates/body on a common net stay common; different body or rail nets never
    acquire an inferred correspondence. Device D/G/S/B roles are never swapped.
    """
    by = {d.name: d for d in c.devices}
    attrs = {n: _attrs(d) for n, d in by.items()}
    railset = set(rails) | {"0"}
    accepted = {tuple(sorted(p)) for p in accepted_pairs}
    seedset = {tuple(sorted(p)) for p in seeds}
    partner = {a: b for p in accepted for a, b in (p, p[::-1])}
    seed_devices = {d for p in seedset for d in p}
    proposals = defaultdict(list)

    for seed in sorted(seedset):
        a, b = seed
        if attrs.get(a) is None or attrs[a] != attrs.get(b):
            continue
        netmap = {}
        valid = True
        for r, u in by[a].pins.items():
            v = by[b].pins[r]
            if u == v:
                continue
            if r == "b" or u in railset or v in railset or netmap.get(u, v) != v or netmap.get(v, u) != u:
                valid = False
                break
            netmap[u], netmap[v] = v, u
        if not valid:
            continue
        used = set(seed_devices)
        lineage = {tuple(sorted((u, v))): seed for u, v in netmap.items()}
        while True:
            choices = defaultdict(list)
            names = sorted(n for n in by if n not in used and attrs[n] is not None)
            for i, x in enumerate(names):
                for y in names[i + 1:]:
                    if attrs[x] != attrs[y] or partner.get(x, y) != y or partner.get(y, x) != x:
                        continue
                    mapped, fresh = [], []
                    for r, u in by[x].pins.items():
                        v = by[y].pins[r]
                        if u == v:
                            continue
                        if r == "b" or u in railset or v in railset:
                            break
                        if netmap.get(u) == v:
                            mapped.append((r, u, v))
                        elif u not in netmap and v not in netmap:
                            fresh.append((r, u, v))
                        else:
                            break
                    else:
                        if mapped and len(fresh) <= 1:
                            choices[x].append((y, mapped, fresh))
                            choices[y].append((x, mapped, fresh))
            unique = [(x, ys[0]) for x, ys in choices.items()
                      if len(ys) == 1 and len(choices[ys[0][0]]) == 1 and x < ys[0][0]]
            if not unique:
                break
            # Simultaneous candidates must agree on newly inferred net maps.
            fresh_targets = defaultdict(set)
            for x, (y, mapped, fresh) in unique:
                for _, u, v in fresh:
                    fresh_targets[u].add(v)
                    fresh_targets[v].add(u)
            added = False
            for x, (y, mapped, fresh) in sorted(unique):
                if any(len(fresh_targets[u]) != 1 or len(fresh_targets[v]) != 1 for _, u, v in fresh):
                    continue
                pair = (x, y)
                proposals[pair].append({"pair": list(pair), "origin": "unique_matched_branch", "seed": list(seed),
                                        "mapped_roles": mapped, "new_net_roles": fresh,
                                        "parents": sorted({lineage[tuple(sorted((u, v)))] for _, u, v in mapped}),
                                        "model_and_all_params_equal": True,
                                        "reciprocal_unique_partner": True})
                used.update(pair)
                for _, u, v in fresh:
                    netmap[u], netmap[v] = v, u
                    lineage[tuple(sorted((u, v)))] = pair
                added = True
            if not added:
                break
    proposed_partners = defaultdict(set)
    for a, b in proposals:
        proposed_partners[a].add(b)
        proposed_partners[b].add(a)
    protected = sorted(p for p in proposals if all(len(proposed_partners[d]) == 1 for d in p))
    while True:
        allowed = set(protected) | seedset
        keep = [p for p in protected if any(set(map(tuple, e["parents"])) <= allowed for e in proposals[p])]
        if keep == protected:
            break
        protected = keep
    # Keep existing axes separate. New branch pairs join their supporting seed;
    # evidence reaching multiple existing axes does not merge those axes.
    outgroups = [list(map(lambda p: tuple(sorted(p)), g)) for g in groups]
    owner = {p: i for i, g in enumerate(outgroups) for p in g}
    for p in protected:
        if p in owner:
            continue
        targets = {owner[tuple(e["seed"])] for e in proposals[p] if tuple(e["seed"]) in owner}
        if len(targets) == 1:
            gi = targets.pop()
            outgroups[gi].append(p)
            owner[p] = gi
        elif len(targets) != 1:
            # An unowned/multiple-axis new pair is not safe to enforce.
            continue
    protected = [p for p in protected if p in owner]
    while True:
        allowed = set(protected) | seedset
        keep = [p for p in protected if any(set(map(tuple, e["parents"])) <= allowed for e in proposals[p])]
        if keep == protected:
            break
        protected = keep
    outgroups = [[p for p in g if p in accepted or p in protected] for g in outgroups]
    return MatchedBranches(protected, [sorted(g) for g in outgroups],
                           [e for p in protected for e in proposals[p]
                            if set(map(tuple, e["parents"])) <= set(protected) | seedset])
