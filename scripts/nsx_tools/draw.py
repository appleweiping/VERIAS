"""NSX-v1 sampling rules: dev split, stratified test sample with the I8 caps, G-fill (stage 2; imports nothing from n2s).

THIS FILE DOES NOT DRAW THE SAMPLE BY ITSELF. It holds the pre-registered rules as code (`RULES`, `dev_split`,
`draw_test`) so that they are fixed, and hashed with the candidate list, before any randomness exists. The real draw
needs the two drand quicknet randomness values, which do not exist yet when the candidate hash is published:

  rho_dev  = randomness of round R_dev  = first quicknet round at or after T1 + 24 h
             (T1 = time of the pushed commit that contains candidates.sha256);
  rho_test = randomness of round R_test = first quicknet round at or after T_test, a fixed instant after the method,
             I/O and evaluation freezes (RULES['beacon']['t_test_utc']).
  round(t) = ceil((t - 1692803367) / 3) + 1   (chain 52db9ba7...e971, genesis 1692803367, period 3 s)

`python draw.py --candidates candidates.json --rho-dev <hex> --rho-test <hex> --round-dev N --round-test M` runs the
draw. It refuses to run unless both rounds are the ones the rule fixes (`--t1`), the candidate file matches
candidates.sha256, and the freeze tags `v3-method-freeze`, `v3-io-freeze` and `v3-eval-freeze` exist in the repository
(`--repo`). Other modes print aggregates only and never touch real randomness:
  --capacity         per-stratum supply under the caps (no randomness at all);
  --simulate N       N draws with synthetic random seeds (NOT beacon values): distribution of stratum fills and of
                     G-fill moves, aggregate only (no cell is printed or written);
  --selftest         the rules on a synthetic candidate list.

Rules (I8 section 4.3, ROUND3_PLAN section 4.6, ROUND3_DECISIONS section 3.1):
- Sampling frame: `candidates.json` cells (netlisted sky130/sg13g2 cells after the stage-2 exclusions).
- Dev split: projects ordered by SHA256(project || rho_dev || "dev"); the first ceil(0.15 * |projects|) projects form
  NSX-dev-B (whole projects, all their cells). They are development data from then on.
- Test sample, from the cells of the other projects whose `mvp_stratum` is set: one random permutation of these
  cells, ordered by SHA256(seed || cell id) with seed = SHA256(candidates_sha256 || rho_test || "test"); a single
  pass accepts a cell when its stratum still has quota and the caps hold: <= 2 cells per project and <= 4 cells per
  author over the whole sample (flat and hierarchical strata together).
- Quotas: {sky130, sg13g2} x {S, M, L} flat x 8 = 48, plus hierarchical cells (<= 80 devices) 4 per PDK = 8.
- G-fill: after the pass, the deficit of an under-filled stratum moves, in this order, to (1) the same tier of the
  other PDK, (2) the adjacent tier of the same PDK, (3) the adjacent tier of the other PDK (adjacent: S->M, L->M,
  M->L then S; H moves only to the other PDK's H); each move is followed by another pass over the same permutation
  under the same caps; every move is reported. Strata are processed in the fixed order of RULES['strata'].
- The sample is at most 56 cells; it can be smaller when the caps and the supply do not allow 56.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import random
import subprocess
import sys

SCHEMA = "nsx-v1-draw/1"
QUICKNET = dict(chain="52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971", genesis=1692803367,
                period=3)
RULES = dict(
    schema=SCHEMA,
    frame="candidates.json 'candidates' (stage-2 final list); test sample only from cells with mvp_stratum set",
    dev_fraction=0.15,
    dev_order="SHA256(project || rho_dev || 'dev') ascending; first ceil(0.15 * |projects|) projects -> NSX-dev-B",
    test_seed="SHA256(candidates_sha256 || rho_test || 'test')",
    test_order="SHA256(seed || cell_id) ascending",
    strata=["sky130/S", "sky130/M", "sky130/L", "sg13g2/S", "sg13g2/M", "sg13g2/L", "sky130/H", "sg13g2/H"],
    quota={"sky130/S": 8, "sky130/M": 8, "sky130/L": 8, "sg13g2/S": 8, "sg13g2/M": 8, "sg13g2/L": 8,
           "sky130/H": 4, "sg13g2/H": 4},
    caps=dict(per_project=2, per_author=4),
    gfill=["same tier, other PDK", "adjacent tier, same PDK", "adjacent tier, other PDK"],
    adjacent={"S": ["M"], "L": ["M"], "M": ["L", "S"], "H": []},
    beacon=dict(QUICKNET, network="drand quicknet (unchained, BLS on G1)",
                round_formula="ceil((t - genesis) / period) + 1",
                r_dev="first round at or after T1 + 86400 s (T1 = push time of the commit with candidates.sha256)",
                t_test_utc="2026-10-31T00:00:00Z",
                r_test="first round at or after t_test_utc; if any freeze tag (v3-method-freeze, v3-io-freeze, "
                       "v3-eval-freeze) is pushed later than t_test_utc - 24 h, R_test moves to the first round at "
                       "or after 24 h after the last such push, and the move is reported"),
    freeze_tags=["v3-method-freeze", "v3-io-freeze", "v3-eval-freeze"],
)


def sha(*parts):
    hh = hashlib.sha256()
    for p in parts:
        hh.update(p.encode() if isinstance(p, str) else p)
    return hh.hexdigest()


def beacon_round(t_unix):
    return math.ceil((t_unix - QUICKNET["genesis"]) / QUICKNET["period"]) + 1


# ----------------------------------------------------------------------------------------------- rules


def dev_split(projects, rho_dev):
    """projects: list of project ids. Returns (dev_projects, test_projects), both sorted."""
    order = sorted(projects, key=lambda p: sha(p, rho_dev, "dev"))
    k = math.ceil(RULES["dev_fraction"] * len(order))
    return sorted(order[:k]), sorted(order[k:])


def _tier_moves(stratum):
    pdk, tier = stratum.split("/")
    other = "sg13g2" if pdk == "sky130" else "sky130"
    moves = [f"{other}/{tier}"]
    for t in RULES["adjacent"][tier]:
        moves.append(f"{pdk}/{t}")
    for t in RULES["adjacent"][tier]:
        moves.append(f"{other}/{t}")
    return moves


def draw_test(cells, candidates_sha256, rho_test, test_projects):
    """cells: list of dicts with id, project, author, mvp_stratum. Returns dict(sample, fills, moves, quota)."""
    seed = sha(candidates_sha256, rho_test, "test")
    pool = [c for c in cells if c.get("mvp_stratum") and c["project"] in set(test_projects)]
    perm = sorted(pool, key=lambda c: sha(seed, c["id"]))
    quota = dict(RULES["quota"])
    taken, per_proj, per_auth = [], collections.Counter(), collections.Counter()
    in_sample = set()
    fills = collections.Counter()

    def one_pass():
        for c in perm:
            s = c["mvp_stratum"]
            if c["id"] in in_sample or fills[s] >= quota.get(s, 0):
                continue
            if per_proj[c["project"]] >= RULES["caps"]["per_project"]:
                continue
            if per_auth[c["author"]] >= RULES["caps"]["per_author"]:
                continue
            taken.append(dict(id=c["id"], stratum=s))
            in_sample.add(c["id"])
            fills[s] += 1
            per_proj[c["project"]] += 1
            per_auth[c["author"]] += 1

    one_pass()
    moves = []
    for s in RULES["strata"]:
        deficit = quota[s] - fills[s]
        if deficit <= 0:
            continue
        quota[s] = fills[s]
        for target in _tier_moves(s):
            if deficit <= 0:
                break
            before = fills[target]
            quota[target] = quota.get(target, 0) + deficit
            one_pass()
            got = fills[target] - before
            quota[target] = fills[target]  # unused quota does not stay with the target
            if got:
                moves.append(dict(from_=s, to=target, n=got))
                deficit -= got
        if deficit > 0:
            moves.append(dict(from_=s, to=None, n=deficit))
    return dict(sample=taken, fills=dict(fills), moves=moves, quota=RULES["quota"], seed=seed)


# ----------------------------------------------------------------------------------------------- aggregate modes


def capacity(cells):
    """Per-stratum supply without randomness: cells, projects, authors, and the cap-limited maximum if the stratum
    were filled alone."""
    out = {}
    for s in RULES["strata"]:
        cs = [c for c in cells if c.get("mvp_stratum") == s]
        by_auth = collections.defaultdict(collections.Counter)
        for c in cs:
            by_auth[c["author"]][c["project"]] += 1
        cap_max = sum(min(RULES["caps"]["per_author"], sum(min(RULES["caps"]["per_project"], n)
                                                           for n in projs.values()))
                      for projs in by_auth.values())
        out[s] = dict(cells=len(cs), projects=len({c["project"] for c in cs}), authors=len(by_auth),
                      cap_limited_max=cap_max, quota=RULES["quota"][s])
    return out


def simulate(cells, projects, n, seed=12345):
    rng = random.Random(seed)
    fill_dist = collections.defaultdict(collections.Counter)
    move_counter = collections.Counter()
    sizes = collections.Counter()
    for _ in range(n):
        rho_d = "%064x" % rng.getrandbits(256)
        rho_t = "%064x" % rng.getrandbits(256)
        _, test_p = dev_split(projects, rho_d)
        r = draw_test(cells, "synthetic", rho_t, test_p)
        for s in RULES["strata"]:
            fill_dist[s][r["fills"].get(s, 0)] += 1
        for m in r["moves"]:
            move_counter[(m["from_"], m["to"])] += m["n"]
        sizes[len(r["sample"])] += 1
    return dict(n=n, sample_size=dict(sorted(sizes.items())),
                fills={s: dict(sorted(v.items())) for s, v in fill_dist.items()},
                mean_moves={f"{a}->{b}": round(v / n, 3) for (a, b), v in sorted(move_counter.items(),
                                                                                 key=lambda kv: str(kv[0]))})


def selftest():
    rng = random.Random(7)
    cells = []
    for p in range(40):
        author = f"a{p // 3}"
        for k in range(rng.randint(1, 6)):
            pdk = "sky130" if p % 3 else "sg13g2"
            st = rng.choice(["S", "M", "L", "H", None])
            cells.append(dict(id=f"c{p}_{k}", project=f"p{p}", author=author,
                              mvp_stratum=f"{pdk}/{st}" if st else None))
    projects = sorted({c["project"] for c in cells})
    dev, test = dev_split(projects, "00" * 32)
    assert len(dev) == math.ceil(0.15 * len(projects)) and not set(dev) & set(test)
    assert dev_split(projects, "00" * 32) == (dev, test), "dev split must be deterministic"
    r = draw_test(cells, "x", "11" * 32, test)
    pp = collections.Counter(next(c["project"] for c in cells if c["id"] == s["id"]) for s in r["sample"])
    aa = collections.Counter(next(c["author"] for c in cells if c["id"] == s["id"]) for s in r["sample"])
    assert max(pp.values()) <= 2 and max(aa.values()) <= 4, "caps violated"
    assert all(next(c["project"] for c in cells if c["id"] == s["id"]) in test for s in r["sample"])
    assert len(r["sample"]) <= sum(RULES["quota"].values())
    assert draw_test(cells, "x", "11" * 32, test) == r, "draw must be deterministic"
    print("selftest ok:", len(r["sample"]), "cells;", r["fills"], "moves", r["moves"])


# ----------------------------------------------------------------------------------------------- main


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_freeze_tags(repo):
    missing = []
    for t in RULES["freeze_tags"]:
        p = subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{t}"], cwd=repo, capture_output=True)
        if p.returncode != 0:
            missing.append(t)
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidates", required=False)
    ap.add_argument("--capacity", action="store_true")
    ap.add_argument("--simulate", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--rho-dev")
    ap.add_argument("--rho-test")
    ap.add_argument("--round-dev", type=int)
    ap.add_argument("--round-test", type=int)
    ap.add_argument("--t1", type=int, help="unix time of T1 (push of the commit with candidates.sha256)")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    data = load(a.candidates)
    cells = data["candidates"]
    projects = sorted({c["project"] for c in cells})
    if a.capacity:
        print(json.dumps(capacity(cells), indent=1, sort_keys=True))
        return
    if a.simulate:
        print(json.dumps(simulate(cells, projects, a.simulate), indent=1, sort_keys=True))
        return
    # ---- the real draw (only after the freezes and both beacon rounds)
    if not (a.rho_dev and a.rho_test and a.round_dev and a.round_test and a.t1 and a.out):
        raise SystemExit("the real draw needs --rho-dev --rho-test --round-dev --round-test --t1 --out")
    want_dev = beacon_round(a.t1 + 86400)
    if a.round_dev != want_dev:
        raise SystemExit(f"R_dev must be {want_dev} (T1 + 24 h), got {a.round_dev}")
    import datetime as dt
    t_test = int(dt.datetime.fromisoformat(RULES["beacon"]["t_test_utc"].replace("Z", "+00:00")).timestamp())
    if a.round_test < beacon_round(t_test):
        raise SystemExit(f"R_test must be >= {beacon_round(t_test)}")
    missing = check_freeze_tags(a.repo)
    if missing:
        raise SystemExit(f"freeze tags missing: {missing}; the test sample is drawn only after all freezes")
    cand_path = os.path.abspath(a.candidates)
    with open(cand_path, "rb") as f:
        cand_sha = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(os.path.dirname(cand_path), "candidates.sha256"), encoding="ascii") as f:
        if f.read().split()[0] != cand_sha:
            raise SystemExit("candidates.json does not match candidates.sha256")
    dev, test = dev_split(projects, a.rho_dev)
    r = draw_test(cells, cand_sha, a.rho_test, test)
    out = dict(schema=SCHEMA, rules=RULES, candidates_sha256=cand_sha, round_dev=a.round_dev, rho_dev=a.rho_dev,
               round_test=a.round_test, rho_test=a.rho_test, dev_projects=dev, **r)
    with open(a.out, "w", encoding="ascii", newline="\n") as f:
        f.write(json.dumps(out, sort_keys=True, indent=1) + "\n")
    print("manifest written:", a.out)


if __name__ == "__main__":
    main()
