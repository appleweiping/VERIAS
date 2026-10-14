"""Re-verification of an edited file (WP-E; I7 §4.9; ROUND3_PLAN.md §2.1 item 3 authority rule).

  1. read (decode, wrappers, pages; n2s mode when the provenance header is present);
  2. lint (errors): UnrecognizedElectricalCell, UnattachedPin, DanglingWireEnd, LabelConflict, NetNameConflict,
     NetNameSplit, DuplicateInstance, KindSymbolMismatch, ImpliedBulkUnresolved, ParamUnparseable,
     ExtraPageWithElectricalCells; warning FreeTextNearWire;
  3. visible consistency: shown text vs display.render_text(stored data) -> VisibleTextMismatch / NotVisible;
  4. re-netlist with attributes and names; the directives box is parsed with its own ledger;
  5. references: RefUnresolved / RefWrongKind, unresolved B/VALUE V()/I(), testbench v(x)/i(Vx);
  6. verdict only from graph.verify(source, ren) with binding (I1/I2); a typed diff (DeviceAdded/Removed/KindChanged/
     ModelChanged/ParamChanged/RefChanged, PinMoved/NetsMerged/NetSplit/PortRebound/NetRenamed) for diagnostics;
  7. verified = no error issue and the I1/I2 verdict; sim=True adds ngspice on the xschem path (simcheck).
Repairs are explicit: relabel (regenerate S from D) and adopt_visible (parse S into D, report the change).

WP0 skeleton: records and signatures.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .verdict import Issue  # noqa: F401  (Report.issues holds verdict.Issue records)


@dataclass
class CircuitDiff:
    """Typed diff by identity (devices by n2s_name, nets through (device, pin role) incidences)."""
    items: list = field(default_factory=list)      # list[Issue] with part 'diff' codes
    heuristic: bool = False                        # True for files without identities (inexact matching)


@dataclass
class Report:
    verified: bool = False
    issues: list = field(default_factory=list)     # list[verdict.Issue]
    diff: CircuitDiff | None = None
    renetlist: object = None                       # netlist.Circuit re-netlisted from the file
    lint: dict = field(default_factory=dict)


def reverify(file_or_text, source=None, fmt: str = "auto", sim: bool = False) -> Report:
    """Re-verify a .drawio or .sch file (path or text) against its source (Circuit, deck text/path, or None = the
    provenance recorded in the file)."""
    raise NotImplementedError("WP-E: reverify.reverify (I7 §4.9)")


def relabel(file_text: str) -> str:
    """Regenerate every visible text from the stored data (after an intended Edit-Data change)."""
    raise NotImplementedError("WP-E: reverify.relabel (I7 §3 authority rule)")


def adopt_visible(file_text: str, cell: str) -> tuple:
    """Parse the visible text of `cell` into its stored data; returns (new_text, list of changes)."""
    raise NotImplementedError("WP-E: reverify.adopt_visible (I7 §3 authority rule)")


__all__ = ["CircuitDiff", "Report", "reverify", "relabel", "adopt_visible"]
