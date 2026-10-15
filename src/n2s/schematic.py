"""Schematic intermediate representation (geometry) shared by all back-ends and metrics.

Round 3 (WP-D; ROUND3_PLAN.md §2.3 "Schematic IR"). A drawing holds
  * `insts`      symbols (`Inst`): devices (`attrs` = the stored attribute layer of the device record), rail glyphs
                 (gnd / vdd / vneg / body), ports, net labels, and TEXT CELLS (role in TEXT_ROLES: legend, directives,
                 alias, header, annot) whose `sym` has no pins and whose `label` holds the visible lines ('\\n'-joined);
  * `wires`      polylines; `Wire.net` is the net the generator routed. A round-3 file stores it as the `n2s_net`
                 attribute, read back for NAMING AND IDENTITY RECOVERY ONLY (never connectivity, never an anchor;
                 plan §2.5 #5);
  * `dots`       junction dots; `containers` / `hports` (I6 §4.13), absolute page coordinates;
  * `header`     the provenance record written as data on the diagram root cell (n2s_version, n2s_source_sha256,
                 n2s_dialect, n2s_ir, n2s_ledger_summary, n2s_name_map); never visible, never semantic;
  * `meta`       free-form; the draw.io reader fills 'mode' ('n2s' | 'foreign' | 'legacy'), 'annotations',
                 'free_text', 'unrecognized_cells', 'issues', 'collapsed', 'wire_ids', 'hidden_cells', 'pages'.
Untyped text never becomes an Inst: it is an annotation (sch.meta), never a name and never connectivity.

Round-2 compatibility: the positional fields of Inst / Wire / Schematic are unchanged (WP0 test B), every field added
here has an empty default and no round-2 code path reads the helpers, so a round-2 drawing is the same object.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .symbols import LIB, Symbol  # noqa: F401  (LIB kept importable from here for round-2 callers)

TEXT_ROLES = ("legend", "directives", "alias", "header", "annot")   # text cells: no pins, never a name, never connect
RAIL_ROLES = ("gnd", "vdd", "vneg", "body")                          # rail glyphs (railspec rows, I2 §3.5)
NAME_ROLES = ("netlabel", "port") + RAIL_ROLES                        # cells whose visible text names a net
LOW_RAIL_ROLES = ("gnd", "vneg")                                      # implied-bulk class 'low' (I2 §3.6)
HIGH_RAIL_ROLES = ("vdd",)                                            # implied-bulk class 'high'


@dataclass
class Inst:
    id: str
    sym: Symbol
    x: int                      # top-left, px
    y: int
    flipH: bool = False
    flipV: bool = False
    label: str = ""
    role: str = "device"        # device | gnd | vdd | vneg | body | port | netlabel | dot | legend | directives | ...
    net: str | None = None      # for rail/port/netlabel symbols
    dev: str | None = None      # device name for role=device
    pin_map: dict = field(default_factory=dict)   # symbol pin role -> device pin role (device role names)
    # round-3 (WP0 skeleton, ROUND3_PLAN.md §2.3): the stored attribute layer of an electrical cell
    # (n2s_name, n2s_emit, n2s_kind, n2s_letter, n2s_model, n2s_p_<k>, n2s_v_<k>, n2s_x_<k>, n2s_ref_*, n2s_expr,
    # n2s_bulk, n2s_src, ...). Filled by realize (WP-G) and the reader (WP-D); the round-2 writer ignores it.
    attrs: dict = field(default_factory=dict)

    def pin_xy(self, role):
        return self.sym.pin(role, self.x, self.y, self.flipH, self.flipV)

    def bbox(self):
        return (self.x, self.y, self.x + self.sym.w, self.y + self.sym.h)

    # ---- round-3 helpers (no round-2 caller) ----------------------------------------------------------------------
    def lines(self) -> list:
        """Visible text lines of the cell (`label` split on newlines, blank lines dropped)."""
        return [ln for ln in (self.label or "").split("\n") if ln.strip()]

    @property
    def is_text(self) -> bool:
        """A text cell (legend, directives, alias, header, annot): no pins, never a name, never connects."""
        return self.role in TEXT_ROLES

    @property
    def is_rail(self) -> bool:
        return self.role in RAIL_ROLES


@dataclass
class Wire:
    net: str
    pts: list                   # polyline [(x,y), ...] axis-aligned
    a: tuple | None = None      # endpoint attachments: ('pin', inst_id, role) | ('dot', id) | ('wire',) | None
    b: tuple | None = None


@dataclass
class Container:
    """A block container (I6 §4.13): one stage leaf drawn as an expanded draw.io swimlane. WP0 skeleton; emitted by
    realize (WP-G), written and read by drawio (WP-D), checked by containers.quotient_check / view_check (WP-H).
    Geometry is absolute (page coordinates); the writer converts it to parent-relative draw.io geometry."""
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

    def box(self):
        return (self.x, self.y, self.x + self.w, self.y + self.h)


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
    # round-3 (WP-D): provenance written as data on the diagram root cell (never visible, never semantic)
    header: dict = field(default_factory=dict)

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
        for ct in self.containers.values():          # round 3 only (no containers in round 2)
            xs += [ct.x, ct.x + ct.w]
            ys += [ct.y, ct.y + ct.h]
        if not xs:
            return (0, 0, 0, 0)
        return (min(xs), min(ys), max(xs), max(ys))

    # ---- round-3 helpers (no round-2 caller) ----------------------------------------------------------------------
    def devices(self) -> list:
        """Device instances in insertion order."""
        return [i for i in self.insts.values() if i.role == "device"]

    def text_cells(self, role: str | None = None) -> list:
        """Text cells (legend, directives, alias, header, annot), optionally of one role."""
        return [i for i in self.insts.values() if i.role in TEXT_ROLES and (role is None or i.role == role)]

    def container_depth(self, cid: str) -> int:
        """Nesting depth of a container (0 = child of the root)."""
        d, seen = 0, {cid}
        p = self.containers[cid].parent if cid in self.containers else None
        while p is not None and p in self.containers and p not in seen:
            seen.add(p)
            d += 1
            p = self.containers[p].parent
        return d

    def container_of(self, inst_id: str) -> str | None:
        """Innermost container whose `members` list holds `inst_id` (None = root)."""
        best, depth = None, -1
        for cid, ct in self.containers.items():
            if inst_id in (ct.members or ()):
                d = self.container_depth(cid)
                if d > depth:
                    best, depth = cid, d
        return best


__all__ = ["TEXT_ROLES", "RAIL_ROLES", "NAME_ROLES", "LOW_RAIL_ROLES", "HIGH_RAIL_ROLES", "Inst", "Wire",
           "Container", "HPort", "Schematic"]
