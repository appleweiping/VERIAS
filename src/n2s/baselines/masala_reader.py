"""Inverse-tool reader: Masala-CHAI V2 (arXiv 2411.14299) schematic image -> SPICE netlist.

Runs the authors' V2 single-image pipeline (``python -m agents_v2.run --image ...``) in a
subprocess, from the trimmed copy on the experiment server. This module runs on the server, so all
paths are server paths.

The copy lives in ``/media/lenovo/data2/netlist2schematic/tools/masala_chai``. Its ``CHANGES.md``
lists every deviation from upstream; in short:
  * Detection uses the built-in fallback of ``agents_v2/run.py``: YOLOv8 ``yolov8_best.pt`` on CPU,
    ``cv2.HoughLinesP`` and ``utils.node_detector``. The primary path needs the Google-Drive Hough
    model, which is unavailable.
  * The LLM is our OpenAI-compatible endpoint. The stock ``OpenAI()`` client reads
    ``OPENAI_BASE_URL`` and ``OPENAI_API_KEY``; model ``gpt-6-astra`` replaces upstream's ``gpt-5.2``.
  * Three upstream NameErrors are fixed minimally; without the fixes no ``.sp`` is ever written.
  * Agent 3 simulates each netlist with ngspice 41 (``tools/masala_chai/bin/ngspice``).
  * Upstream sends no image to any LLM and never assigns terminal->node connectivity. The netlist
    is therefore inferred from the YOLO component list, not traced from the drawing.
    ``pass_image=True`` sets ``MASALA_PASS_IMAGE=1``, an opt-in that is OFF by default. It hands the
    image to Agent 1, Agent 2 and the Judge through their existing parameters.

Cost and timing, measured on the server with gpt-6-astra in Oct 2026:
  * With ngspice (the default), every transistor circuit takes the maximal path: 14 successful
    chat calls, plus 3 failed caption attempts (the hard-coded gpt-4o-mini returns 503 on our
    endpoint). This is because ngspice 41's ``.op`` dump contains ``<<NAN, error = 7>>``, which
    upstream's ``"error" in stdout`` check reads as a failed simulation; see ``use_ngspice``.
    Runtime was 290-680 s per image.
  * With ``use_ngspice=False``: 6 successful calls, about 130 s.

Keep ``timeout`` at or above the 900 s default.

Usage (on the server)::

    from n2s.baselines.masala_reader import read_png
    r = read_png("/.../ag0813__rules__rules.png", "/.../masala_out")
    r["netlist"], r["ok"], r["log_tail"]

    # CLI: python -m n2s.baselines.masala_reader <png> <workdir> [--model M] [--pass-image]
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

MASALA_DIR = os.environ.get("N2S_MASALA_DIR", "/media/lenovo/data2/netlist2schematic/tools/masala_chai")
MASALA_PYTHON = os.environ.get("N2S_MASALA_PYTHON", "/media/lenovo/data2/anaconda3/envs/n2s/bin/python")
ENV_FILE = os.path.expanduser(os.environ.get("N2S_ENV_FILE", "~/.n2s_env"))

# httpx logs one INFO line per HTTP request; agents_v2/run.py configures logging at INFO level.
_CHAT_REQ = re.compile(r"HTTP Request: POST \S*/chat/completions.*")


def _read_env_file(path: str) -> dict:
    """Parse KEY=VALUE lines. Optional 'export ' prefix, '#' comments and surrounding quotes are allowed."""
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[len("export "):].lstrip()
                k, v = line.split("=", 1)
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
                    v = v[1:-1]
                out[k.strip()] = v
    except OSError:
        pass
    return out


def _subprocess_env(workdir: Path, pass_image: bool, use_ngspice: bool) -> dict:
    env = dict(os.environ)
    for k, v in _read_env_file(ENV_FILE).items():  # existing env wins
        if not env.get(k):
            env[k] = v
    tmp = workdir / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    pp = env.get("PYTHONPATH", "")
    path = env.get("PATH", "")
    if use_ngspice:
        path = str(Path(MASALA_DIR) / "bin") + os.pathsep + path  # ngspice 41 wrapper
    env.update({
        # opencv-python-headless 4.10.0.84 (upstream's pin) shadows the env's cv2 5.0; under cv2 5.0
        # HoughLinesP returns (N,4) instead of (N,1,4) and upstream's line parsing breaks.
        "PYTHONPATH": str(Path(MASALA_DIR) / "pydeps") + (os.pathsep + pp if pp else ""),
        "PATH": path,
        "TMPDIR": str(tmp),                       # ngspice temp netlists (root disk is full)
        "MPLCONFIGDIR": str(Path(MASALA_DIR) / ".mplconfig"),
        "YOLO_CONFIG_DIR": str(Path(MASALA_DIR) / ".ultralytics"),
        "YOLO_OFFLINE": "true",
        "YOLO_AUTOINSTALL": "false",
        "CUDA_VISIBLE_DEVICES": "",               # YOLOv8 on CPU (torch is the CPU build anyway)
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUNBUFFERED": "1",
    })
    if pass_image:
        env["MASALA_PASS_IMAGE"] = "1"
    else:
        env.pop("MASALA_PASS_IMAGE", None)
    return env


def _has_element_lines(netlist: str) -> bool:
    """True if the SPICE text has at least one element line. A non-empty .sp is not enough:
    upstream saves Agent 3's *last* reply, which can be all comments, e.g. "* Circuit topology
    underspecified ..."."""
    for line in netlist.splitlines():
        s = line.strip()
        if s and s[0].isalpha() and len(s.split()) >= 3:
            return True
    return False


def _tail(path: Path, n_lines: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(lines[-n_lines:])


def read_png(png_path: str, workdir: str, model: str = "gpt-6-astra", timeout: int = 900, *,
             judge_model: str | None = None, pass_image: bool = False, use_ngspice: bool = True,
             log_lines: int = 60) -> dict:
    """Read one schematic image with Masala-CHAI V2 and return its SPICE netlist.

    ``use_ngspice=False`` hides ngspice from ``PATH``. Upstream then takes its own "ngspice not
    found - skipping simulation" branch, which counts the simulation as passed. This matters
    because with ngspice 41 every netlist that has a MOSFET or BJT model fails upstream's check
    ``"error" not in stdout``: the batch ``.op`` dump prints ``kf <<NAN, error = 7>>``. C1 then
    always fails, and the run takes the maximal path of 14 LLM calls, about 11 minutes with
    gpt-6-astra.

    Outputs go to ``<workdir>``: ``spice/<stem>.sp``, ``agents/<stem>/``, ``detection/<stem>/`` and
    ``logs/<stem>.log``, laid out as by ``agents_v2.run``. A previous ``.sp`` for the same stem is
    deleted first, so a failed run never returns a stale netlist.

    Returns a dict with:
      * ``netlist``: the SPICE text exactly as the pipeline saved it, or "" if none was produced.
      * ``ok``: True iff that text contains at least one element line. The judge's verdict
        (``status``) does not affect ``ok``.
      * ``log_tail``: the last ``log_lines`` lines of the combined stdout/stderr.
      * Extras: ``status`` (SUCCESS/PARTIAL/FAILED from the pipeline, ERROR, or TIMEOUT),
        ``confidence``, ``n_components`` (components after Agent 1), ``llm_calls`` (chat
        requests actually sent), ``llm_calls_failed`` (the non-2xx ones; normally the three
        caption attempts), ``pipeline_llm_calls`` (the pipeline's own counter), ``tokens``,
        ``runtime_s``, ``returncode``, ``sp_path``, ``log_path`` and ``cmd``.
    """
    png = Path(png_path).resolve()
    wd = Path(workdir).resolve()
    stem = png.stem
    log_dir = wd / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{stem}.log"
    sp_main = wd / "spice" / f"{stem}.sp"
    agents_dir = wd / "agents" / stem
    sp_agent = agents_dir / f"{stem}.sp"
    agents_json = agents_dir / f"{stem}_agents.json"

    res = {"netlist": "", "ok": False, "log_tail": "", "status": "ERROR", "confidence": None,
           "n_components": None, "llm_calls": 0, "llm_calls_failed": 0, "pipeline_llm_calls": None,
           "tokens": None, "runtime_s": 0.0,
           "returncode": None, "sp_path": "", "log_path": str(log_path), "cmd": []}
    if not png.is_file():
        res["log_tail"] = f"input image not found: {png}"
        return res

    for stale in (sp_main, sp_agent, agents_json):
        try:
            stale.unlink()
        except FileNotFoundError:
            pass

    cmd = [MASALA_PYTHON, "-m", "agents_v2.run", "--image", str(png), "--output", str(wd),
           "--agent-model", model, "--judge-model", judge_model or model]
    res["cmd"] = cmd
    env = _subprocess_env(wd, pass_image, use_ngspice)

    t0 = time.time()
    timed_out = False
    with open(log_path, "w", encoding="utf-8") as logf:
        logf.write(f"# cmd: {' '.join(cmd)}\n# cwd: {MASALA_DIR}\n"
                   f"# pass_image: {pass_image}  use_ngspice: {use_ngspice}\n")
        logf.flush()
        proc = subprocess.Popen(cmd, cwd=MASALA_DIR, env=env, stdout=logf, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            res["returncode"] = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)  # also kills a running ngspice child
            except ProcessLookupError:
                pass
            res["returncode"] = proc.wait()
    res["runtime_s"] = round(time.time() - t0, 1)

    sp = sp_main if sp_main.is_file() else sp_agent
    if sp.is_file():
        res["netlist"] = sp.read_text(encoding="utf-8", errors="replace")
        res["sp_path"] = str(sp)
    res["ok"] = _has_element_lines(res["netlist"])

    try:
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        log_text = ""
    reqs = _CHAT_REQ.findall(log_text)
    res["llm_calls"] = len(reqs)
    # Non-2xx requests, e.g. the caption request to gpt-4o-mini (503 on our endpoint) and its retries.
    res["llm_calls_failed"] = sum(1 for r in reqs if not re.search(r'HTTP/[\d.]+ 2\d\d', r))
    if agents_json.is_file():
        try:
            a = json.loads(agents_json.read_text(encoding="utf-8"))
            res["status"] = a.get("overall_status", res["status"])
            res["confidence"] = a.get("overall_confidence")
            perf = a.get("performance", {})
            res["pipeline_llm_calls"] = perf.get("llm_calls")
            res["tokens"] = perf.get("tokens")
            # 0 means YOLO found nothing, or upstream's fallback detector failed silently.
            res["n_components"] = len(a.get("components", []))
        except (OSError, ValueError):
            pass
    if timed_out:
        res["status"] = "TIMEOUT"
    res["log_tail"] = _tail(log_path, log_lines)
    return res


def _main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("png")
    ap.add_argument("workdir")
    ap.add_argument("--model", default="gpt-6-astra")
    ap.add_argument("--judge-model", default=None)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--pass-image", action="store_true", help="opt-in, see CHANGES.md #4 (default off)")
    ap.add_argument("--no-ngspice", action="store_true", help="hide ngspice (upstream then skips the simulation)")
    a = ap.parse_args(argv)
    r = read_png(a.png, a.workdir, a.model, a.timeout, judge_model=a.judge_model, pass_image=a.pass_image,
                 use_ngspice=not a.no_ngspice)
    tail = r.pop("log_tail")
    print(json.dumps(r, indent=2))
    print("----- log tail -----")
    print(tail)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(_main())
