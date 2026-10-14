"""Independent oracles for the round-3 validation experiments (WP-V; ROUND3_PLAN §3.2 WP-V, V1-V6).

  ngspice_dump   ngspice-41 `listing e` + `show all` dump of a deck and a dump comparator (I1 X2/X3/X4)
  netgen_lvs     netgen LVS through ${N2S_ROOT}/tools/netgen_lvs.sh, plus an IR -> LVS-netlist writer (I5 E3, I2 E5)
  drawio_runner  draw.io desktop headless re-save / SVG / PNG export (I1 X1 B1, X7; I7 E3c)
  weave_verify   Weave's own `cli/verify.js` reader/comparator (I1 X3 GUARD, I5 §2.4 F)
Every wrapper degrades to an explicit 'UNAVAILABLE' result when its tool is missing (never a silent pass). Tool
locations come from the environment (tools/eda_env.sh) with the pw-server paths of refine-logs/round3/TOOLCHAIN.md as
defaults.
"""
from __future__ import annotations

import os
from pathlib import Path

N2S_ROOT = Path(os.environ.get("N2S_ROOT", "/media/lenovo/data2/netlist2schematic"))
TOOLS = N2S_ROOT / "tools"


def tool(env: str, default: Path) -> Path:
    return Path(os.environ.get(env) or default)


def clean_env(drop=("LD_LIBRARY_PATH", "DISPLAY")) -> dict:
    """Environment for external tools: the n2s Python env's LD_LIBRARY_PATH must not leak into Electron / Tcl tools."""
    return {k: v for k, v in os.environ.items() if k not in drop}
