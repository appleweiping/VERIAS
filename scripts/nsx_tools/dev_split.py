"""NSX-dev-B draw: the development split only (stage 2 addition, WP-I; imports nothing from n2s).

METHOD_V3 §4.4 needs NSX-dev-B (whole projects drawn by the beacon) as development data before the method freeze
(NSX-dev-C = P0-C + NSX-dev-B, composition frozen 10-22). draw.py holds the rule but runs the dev split only together
with the test sample, after all freezes. This tool applies the SAME rule (`draw.dev_split`, imported, so the rule
cannot drift) to the SAME beacon round R_dev = first drand quicknet round at or after T1 + 24 h, and writes only the
development split. It never computes, prints or writes the NSX-v1 test sample (no rho_test is read; the test sample
needs the freeze tags and R_test, draw.py).

  python dev_split.py --candidates ../../data/locked/nsx_v1/candidates.json --t1 <unix time of the push of the commit
         holding candidates.sha256> --out nsx_dev_b.json [--rho-dev <hex> | fetch from api.drand.sh]
  python dev_split.py --selftest

Checks before drawing: candidates.json matches candidates.sha256; R_dev = round(T1 + 86400); the round is in the
past (its randomness exists). The output records the rule, T1, R_dev, rho_dev and the drand response (round,
randomness, signature) so anyone can re-verify the round against the chain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import QUICKNET, RULES, beacon_round, dev_split  # noqa: E402  (same directory; standard library only)

SCHEMA = "nsx-v1-devsplit/1"
DRAND_URL = "https://api.drand.sh/{chain}/public/{round}"


def fetch_round(rnd: int) -> dict:
    url = DRAND_URL.format(chain=QUICKNET["chain"], round=rnd)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception:  # noqa: BLE001
            time.sleep(2 * (attempt + 1))
    raise SystemExit(f"could not fetch drand round {rnd} from {url}")


def split_cells(cells, rho_dev):
    projects = sorted({c["project"] for c in cells})
    dev, test = dev_split(projects, rho_dev)
    dset = set(dev)
    dev_cells = sorted(c["id"] for c in cells if c["project"] in dset)
    return dev, dev_cells, len(projects)


def selftest():
    import random
    rng = random.Random(11)
    cells = [dict(id=f"c{p}_{k}", project=f"p{p}") for p in range(41) for k in range(rng.randint(1, 4))]
    dev, dev_cells, n = split_cells(cells, "ab" * 32)
    assert len(dev) == math.ceil(RULES["dev_fraction"] * n), "dev fraction"
    assert split_cells(cells, "ab" * 32) == (dev, dev_cells, n), "deterministic"
    assert split_cells(cells, "cd" * 32)[0] != dev, "depends on rho_dev"
    assert all(c.split("_")[0][1:] in {p[1:] for p in dev} for c in dev_cells), "whole projects"
    print("selftest ok:", len(dev), "dev projects of", n, ";", len(dev_cells), "dev cells")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidates")
    ap.add_argument("--t1", type=int, help="unix time of T1 (push of the commit with candidates.sha256)")
    ap.add_argument("--rho-dev", help="randomness of R_dev (hex); fetched from api.drand.sh when omitted")
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not (a.candidates and a.t1 and a.out):
        raise SystemExit("the dev split needs --candidates --t1 --out")
    cand_path = os.path.abspath(a.candidates)
    raw = open(cand_path, "rb").read()
    cand_sha = hashlib.sha256(raw).hexdigest()
    with open(os.path.join(os.path.dirname(cand_path), "candidates.sha256"), encoding="ascii") as f:
        if f.read().split()[0] != cand_sha:
            raise SystemExit("candidates.json does not match candidates.sha256")
    r_dev = beacon_round(a.t1 + 86400)
    t_round = QUICKNET["genesis"] + (r_dev - 1) * QUICKNET["period"]
    if time.time() < t_round:
        raise SystemExit(f"R_dev = {r_dev} is published at unix {t_round}; it does not exist yet")
    resp = None
    if a.rho_dev:
        rho = a.rho_dev.lower()
    else:
        resp = fetch_round(r_dev)
        if int(resp.get("round", -1)) != r_dev:
            raise SystemExit(f"drand returned round {resp.get('round')}, expected {r_dev}")
        rho = resp["randomness"].lower()
    cells = json.loads(raw)["candidates"]
    dev, dev_cells, n = split_cells(cells, rho)
    out = dict(schema=SCHEMA, rule=RULES["dev_order"], dev_fraction=RULES["dev_fraction"],
               beacon=dict(QUICKNET, r_dev_rule=RULES["beacon"]["r_dev"]), candidates_sha256=cand_sha, t1=a.t1,
               round_dev=r_dev, rho_dev=rho, drand_response=resp, n_projects=n, dev_projects=dev,
               dev_cells=dev_cells, note="development split only; the NSX-v1 test sample is drawn by draw.py after "
                                         "all freezes")
    with open(a.out, "w", encoding="ascii", newline="\n") as f:
        f.write(json.dumps(out, sort_keys=True, indent=1) + "\n")
    print(f"NSX-dev-B: {len(dev)} of {n} projects, {len(dev_cells)} cells -> {a.out}")


if __name__ == "__main__":
    main()
