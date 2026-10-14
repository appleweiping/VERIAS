"""PDK primitive registry (WP-I; I8 §4.2 "PDK registry"; plugs into the front end's registry hook
`lookup(model) -> (kind, pin_order)`, I7 §4.2; ROUND3_DECISIONS.md U1: open_pdks sky130A 1.0.471 subset, IHP sg13g2
at a pinned tag; amendment 4: sky130/sg13g2 devices map to PDK symbols where the PDK provides them).

Rules (design, to be filled by WP-I and checked against the pinned .sym files):
  sky130: sky130_fd_pr__(n|p)fet_* -> mos (d g s b); sky130_fd_pr__res_* -> res (p n [b]); sky130_fd_pr__cap_mim_* ->
          cap; diodes; pnp_05v5
  sg13g2: sg13_(lv|hv)_(n|p)mos -> mos; rhigh|rppd|rsil -> res (with body); cap_cmim -> cap; npn13G2* -> npn
  gf180 (full version): (n|p)fet_0[35]v[03] -> mos; resistors and capacitors
Multiplicity keys m, mult, nf, ng with PDK-specific semantics.

WP0 skeleton: DeviceRule is data; PDK_MAPS is empty until WP-I fills it; lookup raises NotImplementedError.
"""
from __future__ import annotations

from dataclasses import dataclass

PDKS = ("sky130", "sg13g2", "gf180")


@dataclass(frozen=True)
class DeviceRule:
    pattern: str              # regex on the model / cell name
    prim: str                 # IR kind: nmos | pmos | res | cap | diode | npn | pnp
    pins: tuple               # pin roles in the PDK's terminal order
    param_keys: tuple = ()
    mult_keys: tuple = ()


PDK_MAPS: dict = {}   # pdk -> list[DeviceRule]; WP-I


def lookup(model: str, pdk: str | None = None) -> tuple | None:
    """(kind, pin_order) of an X-called PDK primitive, or None if no rule matches (I7 registry hook)."""
    raise NotImplementedError("WP-I: pdk.lookup (I8 §4.2)")


def detect_pdk(models) -> str | None:
    """PDK of a deck from its model names (sky130_fd_pr__*, sg13_*, ...)."""
    raise NotImplementedError("WP-I: pdk.detect_pdk (I8 §4.2)")


__all__ = ["PDKS", "DeviceRule", "PDK_MAPS", "lookup", "detect_pdk"]
