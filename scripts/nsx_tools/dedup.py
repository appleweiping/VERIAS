"""Cross-project isomorphism dedup of NSX cells and the human-human ceiling set (stage 2; imports nothing from n2s).

Input: the xschem simulation-mode netlists (netlist.py), their counts (count.py) and the stage-1 lists.
Universe: every netlisted NSX-v1 candidate, the stage-1 ceiling cells (re-examined here) and the NSX-dev pool P0.

Graph of a cell (nsx_spice.circuit_graph): the netlist flattened to primitive devices; one node per device labelled
with its kind (nmos, pmos, res, cap, ind, dio, npn, pnp, ...), one node per device terminal labelled with its role
(MOS drain and source share the role 'ds', so a D/S swap is an automorphism; two-terminal R/C/L terminals share
'p'), one node per net (unlabelled; 0 V ammeter sources are shorts). Sizes, models within a kind, net names and
port names are ignored: two cells are isomorphic when they are the same circuit topology with the same device kinds.
Parallel twins (same kind, same nets on the same roles) are merged into one node labelled '<kind>*<count>', which
preserves isomorphism exactly and removes the symmetry that makes VF2 slow on arrays.
Classes: cells are bucketed by (device count, kind multiset, Weisfeiler-Lehman hash, 6 iterations) and each bucket is
split into isomorphism classes by an exact individualisation-refinement test (`ir_isomorphic`, the method of
nauty/bliss), with networkx VF2++ as a fallback (nodes must match on their Weisfeiler-Lehman colour, which is
isomorphism-invariant); each test has a 60 s guard, and a pair on which both time out is recorded and treated as
'not isomorphic'.

Rules, in this order (pre-declared before the candidate hash is published):
 1. Novelty against development (I8 section 6.6 stratum, descriptive): a candidate isomorphic to an NSX-dev P0 cell
    is flagged `iso_P0`. It is not excluded: exact and near copies of P0 cells were already removed in stage 1.
 2. Ceiling set (I8 section 4.7, human-human ceiling): an isomorphism class gives one pair when it holds flat cells
    with 6-45 devices by at least two authors, counting candidates and P0 cells (a P0 drawing is a human drawing;
    the ceiling does not involve the method). Classes are ordered by sha256(class key) (key = device count, kind
    multiset, WL hash; content only, no ids). In a class the pair is the eligible cell with the smallest
    sha256(id) and the first eligible cell by sha256(id) that has another author, another basename, another .sch
    file (sha256) and is not a copied drawing (fewer than 50% of the instances share symbol, position, rotation and
    flip). At most 10 pairs. Candidate cells of a pair leave the candidate list (`ceiling`); P0 cells stay in P0.
 3. Dedup: in every class, of the candidates left the representative stays (flat before hierarchical, then earliest
    repository first commit, then repository, then path, as in stage 1) and every other member is excluded
    (`iso_dup`, with `dup_of` and `dup_scope` cross_project / within_project).
Stage-1 ceiling cells take part as ordinary candidates in 1-3; stage-1 ceiling cells that cannot be netlisted
(gf180mcu, PDK not installed) stay set aside as `ceiling_unverified`.
History (for the record): a first version excluded every candidate isomorphic to a P0 cell and paired candidates
only; it gave 3 ceiling pairs (below I8's gate of 6) and removed 41 candidates, mostly 4-8-transistor logic gates
that are isomorphic to IHP standard cells. Rules 1 and 2 were changed to the form above before any sample, run or
result existed, because I8 treats novelty against development as a reported stratum, not an exclusion.

usage: python -I dedup.py --netlists <data/nsx/netlists> --lists <stage-1 lists> --tree <data/nsx/stage1>
                          --out <dedup_stage2.json>
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import posixpath
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402
import nsx_spice as S  # noqa: E402

SCHEMA = "nsx-stage2-dedup/1"
CEIL_MIN, CEIL_MAX, MAX_PAIRS = 6, 45, 10
COPY_OVERLAP = 0.5
VF2_TIMEOUT = 60
WL_ITER = 6


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def ir_isomorphic(G1, G2):
    """Exact isomorphism test by individualisation-refinement (the method of nauty/bliss, without automorphism
    pruning): joint colour refinement of the disjoint union starting from the node labels; while a colour class has
    more than one node, individualise one node of G1 in the smallest such class and try every node of G2 of that
    colour; a discrete colouring defines a bijection that is accepted only if it maps every edge onto an edge.
    Complete and sound; fast on the symmetric structures (arrays, mirrors) where VF2 struggles."""
    n1 = G1.number_of_nodes()
    nodes = list(G1) + list(G2)
    index = {("a", v): i for i, v in enumerate(G1)}
    index.update({("b", v): n1 + i for i, v in enumerate(G2)})
    adj = [[] for _ in nodes]
    for u, v in G1.edges():
        a, b = index[("a", u)], index[("a", v)]
        adj[a].append(b)
        adj[b].append(a)
    for u, v in G2.edges():
        a, b = index[("b", u)], index[("b", v)]
        adj[a].append(b)
        adj[b].append(a)
    labels = sorted({G1.nodes[v]["label"] for v in G1} | {G2.nodes[v]["label"] for v in G2})
    lid = {s: i for i, s in enumerate(labels)}
    col0 = [lid[G1.nodes[v]["label"]] for v in G1] + [lid[G2.nodes[v]["label"]] for v in G2]
    edges1 = {frozenset((index[("a", u)], index[("a", v)])) for u, v in G1.edges()}
    N = len(nodes)

    def refine(col):
        k = len(set(col))
        while True:
            sig = [(col[v], tuple(sorted(col[u] for u in adj[v]))) for v in range(N)]
            ids = {s: i for i, s in enumerate(sorted(set(sig)))}
            new = [ids[s] for s in sig]
            k2 = len(ids)
            if k2 == k:
                return new
            col, k = new, k2

    def balanced(col):
        return collections.Counter(col[:n1]) == collections.Counter(col[n1:])

    def search(col):
        col = refine(col)
        if not balanced(col):
            return False
        cnt = collections.Counter(col[:n1])
        multi = sorted((k, c) for c, k in cnt.items() if k > 1)
        if not multi:
            where = {col[j]: j for j in range(n1, N)}
            perm = {i: where[col[i]] for i in range(n1)}
            return all(frozenset((perm[a], perm[b])) in edges2 for a, b in (tuple(e) for e in edges1))
        c = multi[0][1]
        v = next(i for i in range(n1) if col[i] == c)
        fresh = max(col) + 1
        for w in [j for j in range(n1, N) if col[j] == c]:
            new = list(col)
            new[v] = new[w] = fresh
            if search(new):
                return True
        return False

    edges2 = {frozenset((index[("b", u)], index[("b", v)])) for u, v in G2.edges()}
    return search(col0)


def isomorphic(G1, G2):
    """True / False, or None when both exact tests hit their time guard."""
    import networkx as nx
    if G1.number_of_nodes() != G2.number_of_nodes() or G1.number_of_edges() != G2.number_of_edges():
        return False
    old = signal.signal(signal.SIGALRM, _alarm)
    try:
        signal.alarm(VF2_TIMEOUT)
        try:
            return bool(ir_isomorphic(G1, G2))
        except _Timeout:
            pass
        finally:
            signal.alarm(0)
        signal.alarm(VF2_TIMEOUT)
        try:
            # 'wl' = the node's Weisfeiler-Lehman colour (refined from 'label'); colours are invariant under
            # isomorphism, so matching them loses no isomorphism
            return bool(nx.vf2pp_is_isomorphic(G1, G2, node_label="wl"))
        except _Timeout:
            return None
        finally:
            signal.alarm(0)
    finally:
        signal.signal(signal.SIGALRM, old)


def drawing_instances(path):
    """Multiset of (symbol basename, x, y, rot, flip) of a .sch file (for the copied-drawing test)."""
    with open(path, "rb") as f:
        p = C.parse_xschem(f.read().decode("utf-8", "replace"))
    return collections.Counter((posixpath.basename(i["sym"].replace("\\", "/")), i["x"], i["y"], i["rot"], i["flip"])
                               for i in p["instances"])


def overlap(a, b):
    inter = sum((a & b).values())
    return inter / max(1, max(sum(a.values()), sum(b.values())))


def main():
    import networkx as nx
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--netlists", required=True)
    ap.add_argument("--lists", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    def rd(fn):
        with open(os.path.join(a.lists, fn), encoding="utf-8") as f:
            return json.load(f)
    meta_cells = {}
    pool_of = {}
    for c in rd("candidates_stage1.json")["candidates"]:
        meta_cells[c["id"]] = c
        pool_of[c["id"]] = "candidate"
    for c in rd("nsx_dev_pool.json")["cells"]:
        meta_cells[c["id"]] = c
        pool_of[c["id"]] = "dev"
    stage1_ceiling = []
    for pr in rd("ceiling_pool_stage1.json")["pairs"]:
        stage1_ceiling.append(pr["pair"])
        for c in pr["cells"]:
            meta_cells.setdefault(c["id"], c)
            pool_of[c["id"]] = "ceiling_stage1"
    with open(os.path.join(a.netlists, "counts_stage2.json"), encoding="utf-8") as f:
        counts = {r["id"]: r for r in json.load(f)["cells"]}
    with open(os.path.join(a.netlists, "netlist_results.json"), encoding="utf-8") as f:
        nres = {r["id"]: r for r in json.load(f)["cells"]}
    repo_first = {}
    for c in meta_cells.values():
        repo_first[c["repo"]] = c.get("repo_first_commit") or "9999"

    # ------------------------------------------------------------------ graphs and signatures
    t0 = time.time()
    graphs, sig = {}, {}
    for cid, k in sorted(counts.items()):
        if not k.get("counted"):
            continue
        r = nres[cid]
        with open(os.path.join(a.netlists, "sim", cid + ".spice"), "rb") as f:
            data = f.read()
        if C.sha256_bytes(data) != r["modes"]["sim"]["sha256"]:
            raise SystemExit(f"netlist hash mismatch: {cid}")
        stem = os.path.splitext(os.path.basename(r["path"]))[0]
        nl = S.parse_netlist(data.decode("utf-8", "replace"), top_hint=stem)
        devs, _ = S.flatten(nl)
        G = S.circuit_graph(devs)
        graphs[cid] = G
        kinds = collections.Counter()
        for n in G:
            if n[0] == "d":
                kinds[G.nodes[n]["kind"]] += G.nodes[n]["count"]
        wl = nx.weisfeiler_lehman_graph_hash(G, node_attr="label", iterations=WL_ITER)
        colours = nx.weisfeiler_lehman_subgraph_hashes(G, node_attr="label", iterations=WL_ITER,
                                                       include_initial_labels=True)
        for n in G:
            G.nodes[n]["wl"] = colours[n][-1]
        sig[cid] = json.dumps([sum(kinds.values()), sorted(kinds.items()), wl])
    buckets = collections.defaultdict(list)
    for cid, s in sig.items():
        buckets[s].append(cid)
    classes = []  # list of lists of ids
    timeouts = []
    n_tests = 0
    for s, ids in sorted(buckets.items()):
        tb = time.time()
        reps = []  # [(rep_id, [members])]
        for cid in sorted(ids, key=lambda x: h(x)):
            placed = False
            for rep, members in reps:
                n_tests += 1
                iso = isomorphic(graphs[rep], graphs[cid])
                if iso is None:
                    timeouts.append([rep, cid])
                    continue
                if iso:
                    members.append(cid)
                    placed = True
                    break
            if not placed:
                reps.append((cid, [cid]))
        for rep, members in reps:
            classes.append(dict(key_sha256=h(s), signature=s, members=sorted(members)))
        if time.time() - tb > 5:
            print(f"  slow bucket: {len(ids)} cells, {len(reps)} classes, {time.time() - tb:.1f}s", flush=True)
    # a bucket may hold several classes (same WL hash, not isomorphic): disambiguate their keys deterministically
    by_key = collections.defaultdict(list)
    for cl in classes:
        by_key[cl["key_sha256"]].append(cl)
    for key, cls in by_key.items():
        if len(cls) > 1:
            for cl in cls:
                cl["key_sha256"] = h(cl["signature"] + "#" + min(h(m) for m in cl["members"]))
    class_of = {}
    for cl in classes:
        for m in cl["members"]:
            class_of[m] = cl["key_sha256"]
    t_iso = round(time.time() - t0, 1)

    # ------------------------------------------------------------------ rule 1: novelty flag against P0
    decision = {}
    K = [cid for cid in graphs if pool_of[cid] in ("candidate", "ceiling_stage1")]
    dev_in_class = collections.defaultdict(list)
    for cid in graphs:
        if pool_of[cid] == "dev":
            dev_in_class[class_of[cid]].append(cid)
    iso_p0 = {cid: sorted(dev_in_class[class_of[cid]], key=h) for cid in K if dev_in_class.get(class_of[cid])}
    # ------------------------------------------------------------------ rule 2: ceiling pairs
    members_by_class = collections.defaultdict(list)  # candidates (K) per class
    all_by_class = collections.defaultdict(list)  # K and P0 per class
    for cid in K:
        members_by_class[class_of[cid]].append(cid)
    for cid in graphs:
        all_by_class[class_of[cid]].append(cid)
    draw_cache = {}

    def drawing(cid):
        if cid not in draw_cache:
            c = meta_cells[cid]
            draw_cache[cid] = drawing_instances(os.path.join(a.tree, C.slug(c["repo"]), c["path"]))
        return draw_cache[cid]

    pairs = []
    pair_log = []
    for key in sorted(all_by_class):
        mem = all_by_class[key]
        elig = sorted([cid for cid in mem if not counts[cid]["hier"] and
                       CEIL_MIN <= counts[cid]["n_dev_flat"] <= CEIL_MAX], key=h)
        if len({meta_cells[c]["author"] for c in elig}) < 2:
            continue
        a0 = elig[0]
        ca = meta_cells[a0]
        b0 = None
        rejected = []
        for cid in elig[1:]:
            cb = meta_cells[cid]
            if cb["author"] == ca["author"]:
                continue
            why = []
            if posixpath.basename(cb["path"]).lower() == posixpath.basename(ca["path"]).lower():
                why.append("same_basename")
            if cb["sha256_sch"] == ca["sha256_sch"]:
                why.append("same_sch")
            if not why:
                ov = overlap(drawing(a0), drawing(cid))
                if ov >= COPY_OVERLAP:
                    why.append(f"copied_drawing({ov:.2f})")
            if why:
                rejected.append(dict(id=cid, why=why))
                continue
            b0 = cid
            break
        pair_log.append(dict(class_key=key, n_members=len(mem), n_eligible=len(elig), a=a0, b=b0,
                             rejected=rejected))
        if b0 is None:
            continue
        if len(pairs) >= MAX_PAIRS:
            continue
        cb = meta_cells[b0]
        pairs.append(dict(
            pair=[a0, b0], class_key=key, class_size=len(mem), n_dev_flat=counts[a0]["n_dev_flat"],
            kinds=counts[a0]["by_kind"], drawing_overlap=round(overlap(drawing(a0), drawing(b0)), 3),
            pools=[pool_of[a0], pool_of[b0]],
            stage1_pair=any(sorted([a0, b0]) == sorted(p) for p in stage1_ceiling),
            cells=[{k: meta_cells[c][k] for k in ("id", "repo", "sha", "path", "project", "author", "pdk", "license",
                                                  "sha256_sch", "closure_sha256", "closure", "hier")}
                   | dict(pool=pool_of[c], n_dev_flat=counts[c]["n_dev_flat"], tier=counts[c]["tier"],
                          netlist_sim_sha256=nres[c]["modes"]["sim"]["sha256"],
                          netlist_lvs_sha256=nres[c]["modes"]["lvs"]["sha256"]) for c in (a0, b0)]))
        for c in (a0, b0):
            if pool_of[c] != "dev":
                decision[c] = dict(status="ceiling", pair=[a0, b0])
    # ------------------------------------------------------------------ rule 3: dedup
    def rank(cid):
        c = meta_cells[cid]
        return (bool(counts[cid]["hier"]), repo_first.get(c["repo"], "9999"), c["repo"].lower(), c["path"])

    for key in sorted(members_by_class):
        mem = [cid for cid in members_by_class[key] if cid not in decision]
        if len(mem) < 2:
            continue
        mem.sort(key=rank)
        rep = mem[0]
        for cid in mem[1:]:
            scope = "within_project" if meta_cells[cid]["project"] == meta_cells[rep]["project"] else "cross_project"
            decision[cid] = dict(status="iso_dup", dup_of=rep, dup_scope=scope)
    for cid in K:
        decision.setdefault(cid, dict(status="candidate"))
        decision[cid]["iso_class"] = class_of[cid]
        decision[cid]["class_size"] = sum(1 for x in graphs if class_of[x] == class_of[cid])
        decision[cid]["iso_P0"] = iso_p0.get(cid, [])[:3]
    for pr in rd("ceiling_pool_stage1.json")["pairs"]:
        for c in pr["cells"]:
            if c["id"] not in graphs:
                decision[c["id"]] = dict(status="ceiling_unverified",
                                         reason=nres.get(c["id"], {}).get("reason") or "not_netlisted",
                                         stage1_pair=pr["pair"])

    # ------------------------------------------------------------------ output
    multi = [cl for cl in classes if len(cl["members"]) > 1]
    for cl in multi:
        cl["pools"] = dict(collections.Counter(pool_of[m] for m in cl["members"]))
        cl["projects"] = len({meta_cells[m]["project"] for m in cl["members"]})
        cl["authors"] = len({meta_cells[m]["author"] for m in cl["members"]})
    out = dict(schema=SCHEMA, rule=__doc__.split("usage:")[0].strip(),
               params=dict(ceiling_device_range=[CEIL_MIN, CEIL_MAX], max_pairs=MAX_PAIRS,
                           copied_drawing_overlap=COPY_OVERLAP, vf2pp_timeout_s=VF2_TIMEOUT, wl_iterations=WL_ITER,
                           networkx=nx.__version__),
               tool_sha256={fn: C.sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn))
                            for fn in ("dedup.py", "nsx_spice.py", "nsx_common.py")},
               counts_sha256=C.sha256_file(os.path.join(a.netlists, "counts_stage2.json")),
               n_graphs=len(graphs), n_classes=len(classes), n_multi_classes=len(multi), n_vf2_tests=n_tests,
               vf2_timeouts=timeouts, classes_multi=multi, decisions=dict(sorted(decision.items())),
               ceiling_pairs=pairs, ceiling_candidates_log=pair_log,
               stage1_ceiling_pairs=stage1_ceiling)
    with open(a.out, "w", encoding="ascii", newline="\n") as f:
        f.write(canon_json(out))
    # aggregate report only
    print(f"graphs {len(graphs)}  classes {len(classes)}  multi-member classes {len(multi)}  vf2 tests {n_tests}  "
          f"timeouts {len(timeouts)}  {t_iso}s")
    print("decisions:", dict(collections.Counter((pool_of.get(c, "?"), d["status"]) for c, d in decision.items())))
    print("iso_dup scope:", dict(collections.Counter(d.get("dup_scope") for d in decision.values()
                                                    if d["status"] == "iso_dup")))
    print("multi-member classes by pools:", dict(collections.Counter(json.dumps(cl["pools"], sort_keys=True)
                                                                     for cl in multi)))
    print(f"ceiling pairs: {len(pairs)} (classes with >= 2 authors among eligible: {len(pair_log)}); "
          f"from stage-1 pairs: {sum(p['stage1_pair'] for p in pairs)}; pools: "
          f"{dict(collections.Counter('+'.join(sorted(p['pools'])) for p in pairs))}")
    print("candidates flagged iso_P0 (all K):", sum(1 for d in decision.values() if d.get("iso_P0")),
          "; still candidates:", sum(1 for d in decision.values() if d.get("iso_P0") and d["status"] == "candidate"))
    print("ceiling pairs pdk/tier:", dict(collections.Counter(
        (p["cells"][0]["pdk"], p["cells"][0]["tier"]) for p in pairs)))
    print("pair rejections:", dict(collections.Counter(w.split("(")[0] for pl in pair_log for r in pl["rejected"]
                                                       for w in r["why"])))
    s1 = []
    for p in stage1_ceiling:
        if all(x in graphs for x in p):
            s1.append(class_of[p[0]] == class_of[p[1]])
    print(f"stage-1 ceiling pairs netlisted: {len(s1)}; isomorphic: {sum(s1)}")


if __name__ == "__main__":
    main()
