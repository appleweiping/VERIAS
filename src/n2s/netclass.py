"""Net classes by name: rail_supply | rail_ground | clk | in | out | bias | other | internal.

One definition shared by the studio brief (n2s.studio.brief re-exports CLOCK_RE, is_clock and net_class), the learned
conventions (scripts/r7/learn_conventions.py fits the label rates per class through the brief) and the engine's label
policy (n2s.labelpolicy), which must not depend on the studio modules. Moved here unchanged from studio/brief.py
(readability step s3).
"""
from __future__ import annotations

import re

from .netlist import is_ground, is_supply
from .recognize import classify_port

CLOCK_RE = re.compile(r"clk|phi|ph\d|^ck|clock|^en$|^enb$|^en_|_en$|^rst|reset|^sample|^samp|^track|^hold|^trk",
                      re.I)


def _rail(n) -> bool:
    return bool(n) and (is_ground(n) or is_supply(n))


def is_clock(net: str | None) -> bool:
    return bool(net) and not _rail(net) and (classify_port(net) == "clk" or bool(CLOCK_RE.search(net)))


def net_class(net: str) -> str:
    """rail_supply | rail_ground | bias | clk | in | out | other (named, unclassified) | internal (auto name)."""
    if is_ground(net):
        return "rail_ground"
    if is_supply(net):
        return "rail_supply"
    if is_clock(net):
        return "clk"
    c = classify_port(net)
    return "internal" if c is None else c
