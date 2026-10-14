"""PDK primitive registry (WP-I; I8 §4.2 "PDK registry"; plugs into the front end's registry hook
`lookup(model) -> (kind, pin_order)`, I7 §4.2; ROUND3_DECISIONS.md U1: open_pdks sky130A 1.0.471 subset, IHP sg13g2
at a pinned tag; amendment 4: sky130/sg13g2 devices map to PDK symbols where the PDK provides them).

Rules (checked against the pinned .sym files on pw-server; see n2s/wpi/pdk.py for the per-rule symbol):
  sky130: sky130_fd_pr__(n|p)fet_* -> mos (d g s b); sky130_fd_pr__res_* -> res (p n [b]); sky130_fd_pr__cap_mim_* ->
          cap; cap_var (p n b); vpp caps; diodes (a k); npn_05v5 (c b e [s]); pnp_05v5 (c b e)
  sg13g2: sg13_(lv|hv)_(n|p)mos -> mos; rhigh|rppd|rsil -> res (with body); cap_cmim -> cap; cap_rfcmim (p n b);
          npn13G2* -> npn (c b e [s] [t]); pnpMPA; dantenna/dpantenna; schottky_nbl1; ntap1/ptap1
  gf180 (full version): (n|p)fet_0[35]v[03] -> mos; resistors and capacitors
Multiplicity keys m, mult, nf, ng, MF, Nx with PDK-specific semantics (DeviceRule.mult_keys).

`to_primitive_spice(text)` is the PDK-to-primitive converter for the probe engine (METHOD_V3 §6.1): X-called PDK
primitives of an xschem simulation-mode netlist become primitive M/R/C/D/Q/L lines with explicit `.model` polarity
cards; nothing is dropped silently (report).

The implementation is in n2s/wpi/pdk.py (see n2s/wpi/__init__.py for why); this module is the API.
"""
from __future__ import annotations

from .wpi.pdk import (PDK_MAPS, PDKS, DeviceRule, convert_devices, detect_pdk, drawing_name,  # noqa: F401
                      logical_lines, lookup, rule_for, to_primitive_spice, tokenize_line)

__all__ = ["PDKS", "DeviceRule", "PDK_MAPS", "lookup", "detect_pdk", "rule_for", "to_primitive_spice",
           "convert_devices", "tokenize_line", "logical_lines", "drawing_name"]
