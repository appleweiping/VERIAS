"""draw.io desktop runner (WP-V; I1 §7 X1 B1 re-save, X7 SVG export; I7 E3c): the real draw.io application, headless.

  resave(src, dst)          draw.io re-save: `drawio -x -f xml --uncompressed` (the file as draw.io writes it)
  export_svg(src, dst)      SVG export (text extents for the G3 estimator calibration, scripts/i1_textcal.py)
  export_png(src, dst, s)   PNG export at scale s
Each returns {'ok', 'out', 'log', 'cmd'}; a missing app gives ok=False with 'UNAVAILABLE'. On pw-server the app is
the extracted AppImage tools/drawio-app/drawio run under `xvfb-run -a` (no visible window); on a Windows hub set
N2S_DRAWIO to draw.io.exe (it is started with the same CLI flags, which do not open a window). The n2s env's
LD_LIBRARY_PATH is removed for the Electron process (as in test_I1_contract_r3::test_GUARD_drawio_resave_still_verifies).

  python scripts/oracles/drawio_runner.py resave in.drawio out.xml
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from oracles import TOOLS, clean_env, tool  # noqa: E402

DRAWIO = tool("N2S_DRAWIO", TOOLS / "drawio-app" / "drawio")


def available() -> bool:
    return DRAWIO.exists() and (os.name == "nt" or shutil.which("xvfb-run") is not None)


def _run(args, dst: Path, timeout: int):
    if not available():
        return {"ok": False, "out": None, "log": f"UNAVAILABLE: draw.io app not found ({DRAWIO}) or no xvfb-run",
                "cmd": None}
    cmd = ([str(DRAWIO)] if os.name == "nt" else ["timeout", str(timeout), "xvfb-run", "-a", str(DRAWIO),
                                                   "--no-sandbox", "--disable-gpu"]) + args
    dst = Path(dst)
    if dst.exists():
        dst.unlink()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 30, env=clean_env(("LD_LIBRARY_PATH",)))
    ok = dst.exists() and dst.stat().st_size > 0
    return {"ok": ok, "out": str(dst) if ok else None, "log": ((p.stdout or "") + (p.stderr or ""))[-2000:], "cmd": cmd}


def resave(src, dst, timeout: int = 120) -> dict:
    return _run(["-x", "-f", "xml", "--uncompressed", "-o", str(dst), str(src)], Path(dst), timeout)


def export_svg(src, dst, timeout: int = 120) -> dict:
    return _run(["-x", "-f", "svg", "-o", str(dst), str(src)], Path(dst), timeout)


def export_png(src, dst, scale: float = 1.0, timeout: int = 180) -> dict:
    return _run(["-x", "-f", "png", "-s", str(scale), "-b", "10", "-o", str(dst), str(src)], Path(dst), timeout)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("action", choices=("resave", "svg", "png"))
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args(argv)
    r = resave(a.src, a.dst) if a.action == "resave" else export_svg(a.src, a.dst) if a.action == "svg" else \
        export_png(a.src, a.dst, a.scale)
    print("OK" if r["ok"] else "FAILED", r["out"] or r["log"][-300:])
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
