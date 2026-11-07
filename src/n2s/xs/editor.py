"""Headless xschem editor session (round 6): the drawing is created and changed BY XSCHEM through Tcl scripts.

A session owns one work directory:
    <dir>/xschemrc            library path = this directory (generated n2s_*.sym) + xschem's stock devices
    <dir>/n2s_*.sym           house symbols (n2s.xs.house)
    <dir>/<cell>.sch          the current drawing, always the file xschem itself saved last
    <dir>/<cell>.n2s.json     sidecar (name map, source incidences) for naming xschem nets back
    <dir>/n2s_edit.tcl        helper procs available to every edit script (n2s.xs.tcl_lib)
    <dir>/runs/NNN_*.tcl|log  every script xschem executed, with its log (the edit history)

Every operation is one xschem process that LOADS the saved file (so each step re-opens what was saved), runs the
script and saves through `xschem saveas`. `netlist()` uses xschem's own netlister on the saved file; `render()` prints
xschem's own SVG of the saved file (pin boxes removed, white background) and converts it to PNG. The sha256 of the
.sch is recorded with every artefact so the image the model sees, the netlist that is checked and the delivered file
are provably the same drawing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import tcl_lib


def sha256_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def xschem_exe() -> str:
    exe = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
    if not exe:
        raise FileNotFoundError("xschem not found (install xschem or set N2S_XSCHEM)")
    return exe


def sharedir() -> str:
    if os.environ.get("XSCHEM_SHAREDIR"):
        return os.environ["XSCHEM_SHAREDIR"]
    exe = Path(xschem_exe()).resolve()
    for cand in (exe.parent.parent / "share" / "xschem", Path("/usr/share/xschem"), Path("/usr/local/share/xschem")):
        if cand.is_dir():
            return str(cand)
    raise FileNotFoundError("xschem share directory not found (set XSCHEM_SHAREDIR)")


RC = """# n2s session rc (generated)
set XSCHEM_LIBRARY_PATH {}
append XSCHEM_LIBRARY_PATH :[file dirname [file normalize [info script]]]
append XSCHEM_LIBRARY_PATH :$env(XSCHEM_SHAREDIR)/xschem_library/devices
append XSCHEM_LIBRARY_PATH :$env(XSCHEM_SHAREDIR)/xschem_library
set bespice_listen_port {}
set dark_colorscheme 0
set color_ps 0
set transparent_svg 0
set netlist_dir [file dirname [file normalize [info script]]]
"""


class XschemError(RuntimeError):
    pass


class Editor:
    def __init__(self, workdir, cell: str = "cell"):
        self.dir = Path(workdir).resolve()
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "runs").mkdir(exist_ok=True)
        self.cell = cell
        (self.dir / "xschemrc").write_text(RC, encoding="utf-8")
        (self.dir / "n2s_edit.tcl").write_text(tcl_lib.TCL, encoding="utf-8")
        self.n_runs = len(list((self.dir / "runs").glob("*.tcl")))
        self.home = Path(tempfile.mkdtemp(prefix="n2s_xshome_"))

    # ------------------------------------------------------------------------------------------- basics
    @property
    def sch(self) -> Path:
        return self.dir / f"{self.cell}.sch"

    def write_symbols(self, symbols: dict):
        for fn, text in symbols.items():
            (self.dir / fn).write_text(text, encoding="utf-8", newline="\n")

    def write_sidecar(self, sidecar: dict):
        (self.dir / f"{self.cell}.n2s.json").write_text(json.dumps(sidecar, indent=1, sort_keys=True), encoding="utf-8")

    def sidecar(self) -> dict:
        p = self.dir / f"{self.cell}.n2s.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def _env(self):
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        env["HOME"] = str(self.home)
        env["XSCHEM_SHAREDIR"] = sharedir()
        return env

    def run_script(self, body: str, tag: str, load: bool = True, save_to: Path | None = None,
                   timeout: float = 120, save: bool = True) -> dict:
        """Run one Tcl script in a fresh xschem process. With load=True the saved drawing is loaded first and saved
        back (to save_to, default the session's .sch) at the end. Returns {'ok', 'log', 'script', 'seconds', 'sha'}."""
        self.n_runs += 1
        stem = f"{self.n_runs:03d}_{re.sub(r'[^A-Za-z0-9_]+', '_', tag)[:40]}"
        target = Path(save_to) if save_to else self.sch
        parts = [f"source {{{self.dir / 'n2s_edit.tcl'}}}"]
        if load:
            if not self.sch.exists():
                raise XschemError("no saved drawing to load")
            parts.append(f"xschem load {{{self.sch}}}")
        parts.append("set n2s_status ok")
        parts.append("if {[catch {\n" + body.rstrip() + "\n} n2s_err]} {puts \"N2S_SCRIPT_ERROR: $n2s_err\"; "
                     "set n2s_status error}")
        if save and (load or save_to is not None):
            parts.append(f"if {{$n2s_status eq \"ok\"}} {{xschem saveas {{{target}}}}}")
        parts.append("puts \"N2S_DONE $n2s_status\"")
        parts.append("xschem exit closewindow force")
        script = "\n".join(parts) + "\n"
        sp = self.dir / "runs" / f"{stem}.tcl"
        sp.write_text(script, encoding="utf-8")
        before = sha256_file(target) if target.exists() else None
        t0 = time.perf_counter()
        try:
            p = subprocess.run([xschem_exe(), "-q", "-x", "--rcfile", str(self.dir / "xschemrc"), "--script", str(sp)],
                               cwd=str(self.dir), env=self._env(), capture_output=True, text=True, timeout=timeout)
            log = (p.stdout or "") + (p.stderr or "")
            rc = p.returncode
        except subprocess.TimeoutExpired as e:
            log, rc = f"TIMEOUT after {timeout}s\n{e.stdout or ''}", -9
        dt = time.perf_counter() - t0
        (self.dir / "runs" / f"{stem}.log").write_text(log, encoding="utf-8")
        ok = "N2S_DONE ok" in log and "FATAL" not in log
        err = ""
        m = re.search(r"N2S_SCRIPT_ERROR: (.*)", log)
        if m:
            err = m.group(1)
        elif "FATAL" in log:
            err = "xschem crashed: " + log[log.find("FATAL"):][:200]
        elif not ok:
            err = f"xschem rc={rc}: {log[-300:]}"
        after = sha256_file(target) if target.exists() else None
        return {"ok": ok, "error": err, "log": log[-2000:], "script": str(sp), "seconds": round(dt, 3),
                "sha_before": before, "sha": after, "changed": before != after}

    # ------------------------------------------------------------------------------------------- operations
    def build(self, doc, tag: str = "build") -> dict:
        """Create the drawing of an XDoc (n2s.xs.house) inside xschem from an empty schematic."""
        from .house import objects_to_tcl
        self.write_symbols(doc.symbols)
        self.write_sidecar(doc.sidecar)
        body = objects_to_tcl(doc, str(self.sch))
        body = "\n".join(ln for ln in body.splitlines() if not ln.startswith("xschem saveas"))
        return self.run_script(body, tag, load=False, save_to=self.sch)

    def apply(self, tcl: str, tag: str = "edit") -> dict:
        """Run an edit script on the saved drawing (helpers of n2s_edit.tcl available) and save it."""
        return self.run_script(tcl, tag, load=True)

    def netlist(self, lvs: bool = True) -> str:
        """xschem's own SPICE netlist of the saved drawing (LVS mode: .subckt with the drawn ports)."""
        from ..eda.xschem import run_xschem
        return run_xschem(self.sch, lvs=lvs, use_wrapper=False)

    def render(self, png: Path | None = None, svg: Path | None = None, scale: float = 2.0) -> dict:
        """Picture of the SAVED drawing (n2s.xs.render reads the .sch and its symbols; sha256 recorded)."""
        from .render import render_sch
        png = Path(png) if png else self.dir / f"{self.cell}.png"
        return render_sch(self.sch, png=png, svg=Path(svg) if svg else png.with_suffix(".svg"), scale=scale)

    def print_xschem(self, svg: Path) -> dict:
        """xschem's own SVG print of the saved drawing (reference only: xschem estimates text widths in batch mode)."""
        body = f"xschem zoom_full\nxschem print svg {{{Path(svg).resolve()}}} 2400 1800"
        r = self.run_script(body, "print", load=True, save=False)
        if Path(svg).exists():
            Path(svg).write_text(clean_svg(Path(svg).read_text(encoding="utf-8", errors="replace")), encoding="utf-8")
        return r

    def reopen_check(self) -> dict:
        """Load the saved drawing and save it again elsewhere: a faithful file re-opens to identical bytes."""
        tmp = self.dir / "runs" / "_reopen.sch"
        r = self.run_script("", "reopen", load=True, save_to=tmp)
        same = tmp.exists() and sha256_file(tmp) == sha256_file(self.sch)
        if tmp.exists():
            tmp.unlink()
        return {"ok": r["ok"] and same, "identical": same, "error": r["error"]}

    def snapshot(self, dest_dir, name: str) -> Path:
        dest = Path(dest_dir) / f"{name}.sch"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.sch, dest)
        return dest

    def close(self):
        shutil.rmtree(self.home, ignore_errors=True)


_SQUARE = re.compile(r'<path class="l5" d="M([\d.]+) ([\d.]+)L([\d.]+) \2L\3 ([\d.]+)L\1 \4L\1 \2z"/>\n?')


def clean_svg(text: str) -> str:
    """Remove pin boxes (small layer-5 squares), make the background white, keep everything else as printed."""
    def drop(m):
        x1, y1, x2, y2 = (float(m.group(i)) for i in (1, 2, 3, 4))
        return "" if abs((x2 - x1) - (y2 - y1)) < 0.5 and abs(x2 - x1) < 40 else m.group(0)
    text = _SQUARE.sub(drop, text)
    text = text.replace('<rect class="l0"', '<rect fill="#ffffff" stroke="none"', 1)
    return text


__all__ = ["Editor", "XschemError", "clean_svg", "sha256_file", "xschem_exe", "sharedir"]
