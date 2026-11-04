"""Frozen fixtures and oracles for tests/round3/test_M3_*.py (embedded netlists: no benchmark data needed)."""
from __future__ import annotations

from collections import deque

FIX = {
    # two-stage Miller op-amp (round-2 handmade hm_twostage): diff pair + mirror load, tail, second stage, Miller cap
    "fx_twostage": """* two-stage Miller op-amp
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
Cc n2 vout 1p
CL vout 0 2p
.end""",
    # 5T OTA (round-2 handmade hm_ota5t)
    "fx_ota5": """* 5T OTA
M1 out1 vinp tail 0 nmos
M2 vout vinn tail 0 nmos
M3 out1 out1 vdd vdd pmos
M4 vout out1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.end""",
    # source-driven CS stage with a bias generator and a mirror-loaded second stage
    "fx_srcbias": """* sources + bias generator + two stages
V1 vin 0 0.6
I1 vdd nb 10u
M10 nb nb 0 0 nmos
M1 n1 vin 0 0 nmos
M2 n1 n1 vdd vdd pmos
M3 vout n1 vdd vdd pmos
M4 vout nb 0 0 nmos
R1 vout 0 10k
.end""",
    # folded-cascode-like OTA with bias chain (more stages / blocks for arrangement tests)
    "fx_multi": """* two-stage OTA with separate bias generator, CMFB-like branch and output buffer
I1 vdd nb1 20u
M20 nb1 nb1 0 0 nmos
M21 nb2 nb1 0 0 nmos
M22 nb2 nb2 vdd vdd pmos
M1 n1 vinp ntail 0 nmos
M2 n2 vinn ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail nb1 0 0 nmos
M6 n3 n2 vdd vdd pmos
M7 n3 nb1 0 0 nmos
M8 vout n3 0 0 nmos
M9 vout nb2 vdd vdd pmos
Cc n2 n3 1p
R1 vout n4 1k
C1 n4 0 1p
.end""",
}


def circuit(name):
    from n2s.datasets import load_spice_top
    return load_spice_top(FIX[name], name)


def item(name):
    return {"id": name, "circuit": circuit(name), "caption": None, "source": "fixture"}


def ctx_of(name, cfg=None, craw=True):
    from .config import ProbeConfig
    from .context import build_ctx
    return build_ctx(item(name), cfg or ProbeConfig(), craw=craw)


# ------------------------------------------------------------------ oracle: r3/judge2/J1_lvl.py (verbatim logic)
def j1_bfs_levels(c, starts):
    """r3/judge2/J1_lvl.py::bfs_levels, verbatim (sha256 eaff78e6...)."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    net_devs = {}
    for d in c.devices:
        for n in d.pins.values():
            if is_ground(n) or is_supply(n) or n == "0":
                continue
            net_devs.setdefault(n, []).append(d.name)
    dn = {d.name: d for d in c.devices}
    dist = {s: 0 for s in starts}
    q = deque(starts)
    while q:
        u = q.popleft()
        for n in dn[u].pins.values():
            if is_ground(n) or is_supply(n) or n == "0":
                continue
            for v in net_devs.get(n, []):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
    mx = max(dist.values()) if dist else 0
    return {d.name: dist.get(d.name, mx + 1) for d in c.devices}


def j1_arms(c):
    """ZL and ZS exactly as J1_lvl.py builds them (job(), lines 'starts = ...' to 'arms["ZS"] = ...'); returns
    (ZL, ZS, loose)."""
    from n2s.recognize import classify_port

    from ._vendor.common_I6r import declared, refine_blocks
    from ._vendor.common_I6r import structures as i6_structures
    from ._vendor.proto_I6 import analyze
    g, s = declared(c)
    res = analyze(c, g, s)
    st6, groups, selfs = i6_structures(c, res)
    blocks, loose = refine_blocks(c, res)
    fb = [sorted(b["devices"]) for b in blocks] + [[d] for d in loose]
    starts = [d.name for d in c.devices if d.kind in ("vsrc", "isrc")]
    ins = {n for n in c.nets() if classify_port(n) == "in"}
    starts += [d.name for d in c.devices if d.name not in starts and any(n in ins for n in d.pins.values())]
    lv = j1_bfs_levels(c, starts)
    for grp in groups:
        for p in grp:
            a, b = p[0], p[1]
            if a in lv and b in lv:
                m = min(lv[a], lv[b])
                lv[a] = lv[b] = m
    levels = sorted(set(lv.values()))
    ZL = [sorted(d for d in lv if lv[d] == L) for L in levels]
    ZS = sorted([sorted(b) for b in fb], key=lambda b: (sum(lv[d] for d in b) / len(b), b[0]))
    return ZL, ZS, list(loose), lv


__all__ = ["FIX", "circuit", "item", "ctx_of", "j1_bfs_levels", "j1_arms"]
