"""Name-bound binding contract (WP-C; ROUND3_PLAN.md §2.4 parts B and P; I2 §3-4.5).

verify_file(ref, file_or_sch, policy) -> Verdict:
  1. read and type the cells (I2 §3.2: typed cells only; foreign files typed by the published rule); extract_drawn;
  2. resolve each drawn net's name with railspec.resolve, alias cells checked against ref.interface;
  3. device bijection by canonical instance name (DeviceUnknown/Missing/Duplicate/Unnamed/KindMismatch); implied bulks
     through implied_bulk (ImpliedBulkUnresolved);
  4. cross-check hidden data (policy.enforce_hidden);
  5. run the engine (graph.verify, WP-B) with the anchors: fast path, then anchored VF2 under policy.timeout_s,
     enumerating the orbit up to policy.orbit_cap; a timeout gives undecided;
  6. diagnostics per anchor;
  7. completeness (native and annotated) and port directions.
`VerifyPolicy` and `Verdict` live in verdict.py (WP0) and are re-exported here (tests import them from n2s.binding).

WP0 skeleton: signatures only (API freeze 10-22).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .verdict import Issue, Verdict, VerifyPolicy  # noqa: F401  (re-exported API)


@dataclass
class Binding:
    """Anchors of one comparison: devices by canonical instance name, nets by visible name; internal nets free."""
    devices: dict = field(default_factory=dict)      # drawn device id -> reference device name
    nets: dict = field(default_factory=dict)         # drawn net id -> anchored reference net name (None = free)
    ports: dict = field(default_factory=dict)        # reference port -> drawn net id
    mode: str = "n2s"                                # 'n2s' | 'foreign'

    @classmethod
    def interface(cls, a, b) -> "Binding":
        """Binding for two netlists: devices by canonical name; the union of both interfaces (declared ports in order,
        else inferred; all rails; parser aliases) anchored by name; internal nets free (I2 §4.8)."""
        raise NotImplementedError("WP-C: binding.Binding.interface (I2 §4.8)")


def implied_bulk(kind: str, drawn_rails: dict) -> str | None:
    """drawn_rails = {name: 'low'|'high'} for every NAMED drawn net that carries >= 1 rail glyph (class from the glyph
    shape: gnd/vneg -> 'low', vdd -> 'high'; a text-less ground glyph counts under its resolved name). Returns the
    unique candidate of the MOS polarity class, else None (I2 §3.6)."""
    raise NotImplementedError("WP-C: binding.implied_bulk (I2 §3.6)")


def three_terminal_ok(dev, planned_rails: dict) -> bool:
    """Generator side of the shared bulk rule: dev.kind in (nmos, pmos) and implied_bulk(dev.kind, planned_rails) ==
    dev.pins['b'] (I2 §3.6)."""
    raise NotImplementedError("WP-C: binding.three_terminal_ok (I2 §3.6)")


def required_names(ref) -> tuple:
    """(ports: list[PortDecl], rails: dict[str, RailDecl], ports_source) the drawing must show (I2 §3.7)."""
    raise NotImplementedError("WP-C: binding.required_names (I2 §3.7)")


def type_cells(sch, mode: str = "auto") -> dict:
    """Typed cells of a read drawing (I2 §3.2): {cell id: n2s_role}; untyped text -> 'annot' (UntypedText warning);
    foreign files typed by the published rule (counted as typed_by_rule)."""
    raise NotImplementedError("WP-C: binding.type_cells (I2 §3.2)")


def verify_file(ref, file_or_sch, policy: VerifyPolicy | None = None) -> Verdict:
    """The name-bound verdict of one drawing (text or Schematic) against the reference circuit (I2 §4.5)."""
    raise NotImplementedError("WP-C: binding.verify_file (I2 §4.5)")


def orbit_metrics(verdict: Verdict, fn) -> tuple:
    """(min, max) of a convention metric fn(mapping) over the verdict's orbit (I2 §3.8)."""
    raise NotImplementedError("WP-C: binding.orbit_metrics (I2 §3.8)")


__all__ = ["Issue", "Verdict", "VerifyPolicy", "Binding", "implied_bulk", "three_terminal_ok", "required_names",
           "type_cells", "verify_file", "orbit_metrics"]
