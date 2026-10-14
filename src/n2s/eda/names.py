"""Per-format spellings of instance and net names (WP-E; I7 §4.3; ROUND3_PLAN.md §2.1 item 1).

emit_name(dev_or_net, fmt) is the identity when the name is legal in the format and starts with the right letter.
Otherwise flattened paths become '<letter>.<path joined by '.'>' (ngspice's own spelling, e.g. 'm.xi0.mn0'),
AnalogGenie Spectre instances get the letter prefix ('I5' -> 'XI5'), and collisions are rejected at write time. Each
format stores the map: SPICE as '*n2s:map inst XI5 I5' pragmas; draw.io as n2s_name + n2s_emit on each cell; xschem as
the instance name plus a sidecar '<cell>.n2s.json'.

WP0 skeleton: NameMap is data; functions raise NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass, field

FORMATS = ("spice", "ngspice", "hspice", "ltspice", "spectre", "drawio", "xschem")
MAP_PRAGMA = "*n2s:map"


@dataclass
class NameMap:
    """IR name -> emitted spelling, per kind (one map per written file)."""
    fmt: str = "spice"
    inst: dict = field(default_factory=dict)     # device path (tuple) or name -> emitted instance name
    net: dict = field(default_factory=dict)      # IR net name -> emitted net name

    def inverse(self) -> tuple:
        """(emitted -> IR) maps for instances and nets."""
        raise NotImplementedError("WP-E: eda.names.NameMap.inverse (I7 §4.3)")


def emit_name(dev_or_net, fmt: str) -> str:
    """Spelling of a device (by its letter and path) or a net name in format `fmt`."""
    raise NotImplementedError("WP-E: eda.names.emit_name (I7 §4.3)")


def build_map(c, fmt: str) -> NameMap:
    """NameMap for every device and net of a circuit; raises on a collision."""
    raise NotImplementedError("WP-E: eda.names.build_map (I7 §4.3)")


def map_pragmas(name_map: NameMap) -> list:
    """'*n2s:map inst <emitted> <ir>' / '*n2s:map net ...' comment lines."""
    raise NotImplementedError("WP-E: eda.names.map_pragmas (I7 §4.3)")


__all__ = ["FORMATS", "MAP_PRAGMA", "NameMap", "emit_name", "build_map", "map_pragmas"]
