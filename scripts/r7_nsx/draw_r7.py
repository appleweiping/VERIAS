"""Round 7: draw the NSX-v1 generality sample with the locked round-3 rules (refine-logs/round7/GENERALITY_PROTOCOL.md).

The rules are those of the locked `scripts/nsx_tools/draw.py` (`dev_split`, `draw_test`, RULES), imported unchanged.
Differences from `draw.py`'s own entry point, recorded in the protocol (§3) before the draw:
  - the freeze is the tag `r7-generality-freeze` (the v3 freeze tags were never made), and it must be pushed:
    the tag must exist locally and on `origin`, or (deviation 5: this session cannot push tags) the tagged commit
    must be on the pushed working branch and carry the marker file data/locked/nsx_v1/r7_freeze.json;
  - R_dev = round(T1 + 86400) with T1 = the committer time of 65b62d4 (the candidate-hash commit);
  - R_test = the first quicknet round at or after the freeze push time + 600 s (`--freeze-push-utc`, the time
    printed by the push); the round must already exist (its randomness is fetched and verified here).
Randomness comes from drand quicknet (https://api.drand.sh); each beacon's round number is checked and its randomness
must equal sha256(signature) (quicknet's unchained scheme), so a wrong or forged value is refused.

usage:
  python scripts/r7_nsx/draw_r7.py --freeze-push-utc 2026-11-02T10:00:00Z --out data/locked/nsx_v1/r7_sample.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "nsx_tools"))
import draw as D  # noqa: E402  (the locked round-3 sampling rules)

FREEZE_TAG = "r7-generality-freeze"
BRANCH = "claude/stoic-goodall-lxvczv"                  # the session's working branch (protocol deviation 5)
MARKER = "data/locked/nsx_v1/r7_freeze.json"
T1_COMMIT = "65b62d41a6d19137935009c8e554038d4152169a"
DELAY_S = 600
DRAND = "https://api.drand.sh/" + D.QUICKNET["chain"] + "/public/{}"


def utc(s):
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def beacon(rnd):
    with urllib.request.urlopen(DRAND.format(rnd), timeout=30) as r:
        b = json.loads(r.read().decode())
    if int(b["round"]) != rnd:
        raise SystemExit(f"beacon round mismatch: asked {rnd}, got {b['round']}")
    if hashlib.sha256(bytes.fromhex(b["signature"])).hexdigest() != b["randomness"]:
        raise SystemExit(f"beacon {rnd}: randomness != sha256(signature)")
    return b


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freeze-push-utc", required=True, help="UTC time at which the freeze tag push completed")
    ap.add_argument("--out", required=True)
    ap.add_argument("--freeze-tag", default=FREEZE_TAG, help="protocol §6: r7-generality-freeze-2 for the second sample")
    ap.add_argument("--marker", default=MARKER, help="marker file of the freeze commit (deviation 5)")
    ap.add_argument("--exclude-sample", default="", help="protocol §6: a drawn manifest whose cells are removed from "
                                                         "the frame first (the second sample is drawn from the rest)")
    a = ap.parse_args()
    tag_name, marker_path = a.freeze_tag, a.marker
    # the freeze must exist and be pushed
    if git("rev-parse", "-q", "--verify", f"refs/tags/{tag_name}").returncode != 0:
        raise SystemExit(f"tag {tag_name} missing: the sample is drawn only after the freeze")
    freeze_commit = git("rev-list", "-n", "1", tag_name).stdout.strip()
    remote = git("ls-remote", "--tags", "origin", tag_name).stdout.strip()
    pushed_via = "tag"
    if not remote:
        # protocol deviation 5 (recorded before the draw): this session's git proxy refuses tag pushes; the freeze
        # commit must then be on the pushed working branch (fetched here), with the marker file naming the tag
        git("fetch", "-q", "origin", BRANCH)
        if git("merge-base", "--is-ancestor", freeze_commit, f"origin/{BRANCH}").returncode != 0:
            raise SystemExit(f"tag {tag_name} is not on origin and {freeze_commit[:10]} is not on origin/{BRANCH}: "
                             "push it first")
        marker = git("show", f"{freeze_commit}:{marker_path}")
        if marker.returncode != 0 or tag_name not in marker.stdout:
            raise SystemExit(f"the freeze commit has no {marker_path} naming {tag_name}")
        pushed_via = f"branch {BRANCH} (marker {marker_path})"
    t1 = int(git("show", "-s", "--format=%ct", T1_COMMIT).stdout.strip())
    r_dev = D.beacon_round(t1 + 86400)
    t_push = utc(a.freeze_push_utc)
    if t_push < int(git("show", "-s", "--format=%ct", freeze_commit).stdout.strip()):
        raise SystemExit("the push time is earlier than the freeze commit")
    r_test = D.beacon_round(t_push + DELAY_S)
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    if D.beacon_round(int(now)) <= r_test:
        raise SystemExit(f"R_test = {r_test} does not exist yet (wait until "
                         f"{dt.datetime.fromtimestamp(t_push + DELAY_S, dt.timezone.utc).isoformat()})")
    b_dev, b_test = beacon(r_dev), beacon(r_test)
    cand = os.path.join(REPO, "data", "locked", "nsx_v1", "candidates.json")
    with open(cand, "rb") as f:
        cand_sha = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(os.path.dirname(cand), "candidates.sha256"), encoding="ascii") as f:
        if f.read().split()[0] != cand_sha:
            raise SystemExit("candidates.json does not match candidates.sha256")
    data = D.load(cand)
    cells = data["candidates"]
    excluded = []
    if a.exclude_sample:          # protocol §6: the second sample is drawn from the frame cells not in the first
        with open(a.exclude_sample, encoding="utf-8") as f:
            excluded = sorted(c["id"] for c in json.load(f)["sample"])
        cells = [c for c in cells if c["id"] not in set(excluded)]
    projects = sorted({c["project"] for c in cells})
    dev, test = D.dev_split(projects, b_dev["randomness"])
    r = D.draw_test(cells, cand_sha, b_test["randomness"], test)
    out = dict(schema="nsx-v1-draw-r7/1", rules=D.RULES, protocol="refine-logs/round7/GENERALITY_PROTOCOL.md",
               freeze_tag=tag_name, freeze_commit=freeze_commit, freeze_push_utc=a.freeze_push_utc,
               excluded_first_sample=excluded,
               freeze_pushed_via=pushed_via,
               delay_s=DELAY_S, t1_commit=T1_COMMIT, t1_unix=t1, candidates_sha256=cand_sha,
               round_dev=r_dev, beacon_dev=b_dev, round_test=r_test, beacon_test=b_test,
               dev_projects=dev, **r)
    with open(a.out, "w", encoding="ascii", newline="\n") as f:
        f.write(json.dumps(out, sort_keys=True, indent=1) + "\n")
    print(f"sample: {len(r['sample'])} cells; fills {r['fills']}; moves {r['moves']}; manifest {a.out}")


if __name__ == "__main__":
    main()
