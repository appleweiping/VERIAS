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
    # round-3 (WP0 skeleton, ROUND3_PLAN.md §2.3): the stored attribute layer of an electrical cell
    # (n2s_name, n2s_emit, n2s_kind, n2s_letter, n2s_model, n2s_p_<k>, n2s_v_<k>, n2s_x_<k>, n2s_ref_*, n2s_expr,
    # n2s_bulk, n2s_src, ...). Filled by realize (WP-G) and the reader (WP-D); empty and unused in round 2.
    attrs: dict = field(default_factory=dict)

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
class Container:
    """A block container (I6 §4.13): one stage leaf drawn as an expanded draw.io swimlane. WP0 skeleton; emitted by
    realize (WP-G), read by drawio (WP-D), checked by containers.quotient_check / view_check (WP-H)."""
    id: str
    label: str = ""             # role word only ('input stage'), no device names (E5 leakage control)
    role: str = ""              # bias | input | gain | output | other | testbench
    block: str = ""             # HNode.id of the owning hierarchy node
    path: tuple = ()            # instance path for genuine .subckt instances
    x: float = 0
    y: float = 0
    w: float = 0
    h: float = 0
    parent: str | None = None   # enclosing container id (nested blocks), None = root
    members: list = field(default_factory=list)   # Inst ids owned by this container (devices, local rails, labels)
    collapsed: bool = False     # draw.io collapsed="1" (a view state; see containers.view_check)


@dataclass
class HPort:
    """A boundary port cell on a container border (I6 §4.13): a junction for extraction plus a name binding."""
    id: str
    container: str              # Container.id
    net: str                    # bound net name (visible value)
    x: float = 0
    y: float = 0


@dataclass
class Schematic:
    name: str
    insts: dict = field(default_factory=dict)       # id -> Inst
    wires: list = field(default_factory=list)
    dots: dict = field(default_factory=dict)        # id -> (x, y, net)
    netlabels: list = field(default_factory=list)   # (inst_id) of role netlabel
    meta: dict = field(default_factory=dict)
    # round-3 (WP0 skeleton): hierarchy containers and their boundary ports; empty and unused in round 2
    containers: dict = field(default_factory=dict)  # id -> Container
    hports: dict = field(default_factory=dict)      # id -> HPort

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
