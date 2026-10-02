"""Schematic intermediate representation (geometry) shared by all back-ends and metrics."""
from __future__ import annotations

from dataclasses import dataclass, field

from .symbols import LIB, Symbol


@dataclass
class Inst:
    id: str
    sym: Symbol
    x: int                      # top-left, px
    y: int
    flipH: bool = False
    flipV: bool = False
    label: str = ""
    role: str = "device"        # device | gnd | vdd | port | netlabel | dot
    net: str | None = None      # for rail/port/netlabel symbols
    dev: str | None = None      # device name for role=device
    pin_map: dict = field(default_factory=dict)   # symbol pin role -> device pin role (device role names)

    def pin_xy(self, role):
        return self.sym.pin(role, self.x, self.y, self.flipH, self.flipV)

    def bbox(self):
        return (self.x, self.y, self.x + self.sym.w, self.y + self.sym.h)


@dataclass
class Wire:
    net: str
    pts: list                   # polyline [(x,y), ...] axis-aligned
    a: tuple | None = None      # endpoint attachments: ('pin', inst_id, role) | ('dot', id) | ('wire',) | None
    b: tuple | None = None


@dataclass
class Schematic:
    name: str
    insts: dict = field(default_factory=dict)       # id -> Inst
    wires: list = field(default_factory=list)
    dots: dict = field(default_factory=dict)        # id -> (x, y, net)
    netlabels: list = field(default_factory=list)   # (inst_id) of role netlabel
    meta: dict = field(default_factory=dict)

    def add(self, inst: Inst):
        self.insts[inst.id] = inst
        return inst

    def bounds(self):
        xs, ys = [], []
        for i in self.insts.values():
            x0, y0, x1, y1 = i.bbox()
            xs += [x0, x1]
            ys += [y0, y1]
        for w in self.wires:
            for x, y in w.pts:
                xs.append(x)
                ys.append(y)
        if not xs:
            return (0, 0, 0, 0)
        return (min(xs), min(ys), max(xs), max(ys))
