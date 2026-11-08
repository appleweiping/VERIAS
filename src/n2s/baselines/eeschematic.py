"""Baseline: EEschematic (Liu & Chitnis, arXiv 2510.17002) -- MLLM agent with Visual Chain-of-Thought,
re-implemented from the official code (MIT; refs/EEschematic, commit 71c6c78) on our shared IR.

README
======
Source of truth. The release is a set of Jupyter notebooks; the final pipeline lives in
``netlist_to_schema/test_action_test_{inv,ota1,tel1}.ipynb``. This module ports
``test_action_test_ota1.ipynb`` (the most complete variant) cell by cell; iteration caps follow the paper /
the tel1 run (<=10 placement VCoT rounds; <=20 wiring rounds, which the authors ran as 4 restarts of a
5-round loop -- we restart the image history every ``wire_chunk``=5 rounds the same way).

Pipeline (faithful)
  1. place      LLM: place_prompt_new.txt + netlist -> JSON ``componentInstances``
                ({typeName nFET|pFET|VDD|GND|resistor.., name, value, origin{x,y} (grid, y up, +-60),
                rotation "0", flip none|horizontal|vertical}).
  2. optimise   LLM: sub-circuit query, then optimise_prompt.txt (six few-shot sub-circuits) + schema + node
                table -> flipped/rotated schema.
  3. ports      ``place_port``: one port per non-supply V source, 15 grid left (right if the FET is flipped)
                of the gate of the first transistor touching the source's + node; named ``pV<node>``.
     wiring     ``extract_wire_connections``: per net a hub chosen by priority VDD > GND > G > D > S > B >
                pos > neg > io/other, star wires hub->pin, then the conflict post-processing (hub with >2
                distinct ends keeps same-type ends + the first other end; D/S ends are chained pairwise).
                ``connection``: 3-leg orthogonal route start -> start_ex -> end_ex -> end (h before v) using
                the "extended" points 2 grid outside each pin; ``clean_and_merge_paths``.
     +4 shift   horizontally-flipped nFET/pFET move +4 grid (``position_modify``), then re-wire.
  4. placement VCoT (<= max_place_iters): describe place_bad/place_good.png -> verify the render history
                (<= 3 images, last = current) -> stop unless the reply's '''code''' block is exactly 'Modify'
                -> suggestion (images; modify_prompt.txt; told to move only VDD/GND/ports) -> JSON action
                (text) -> re-wire -> re-render.
  5. wiring     device-overlap pass (``check_segment_device_overlap``; 2 LLM calls per violating wire),
     VCoT       then loop (<= max_wire_iters): describe wiring_bad/good.png -> identify wires to fix (python
                list; images bad, good, render history; prompt lists wires with >4 segments) -> per wire:
                describe G-D examples + correction (segment list JSON, wire_correction.txt) ->
                ``wire_correction_action`` replaces the matching wire -> re-render. Stops on an empty list.
  6. junctions  ``check_segment_segment_overlap`` + ``update_wires_to_junctions`` (Step 7 of the notebook).
  7. sources    ``source_placement``: a vdc + GND + port/VDD column per V source left of the circuit.

What is verbatim: all prompt files (optimise_prompt.txt, modify_prompt.txt, wire_correction.txt, the
place prompt) and every inline f-string prompt (extracted through the Python AST into
eeschematic_assets/notebook_prompts.json), the example images, and the deterministic functions above
(line-by-line ports; see tests/test_eeschematic_offline.py, which replays the OTA run printed in the
notebook and reproduces its ports, wires, junctions and source column exactly). Pin model
(``get_device_info``): nFET D(+2,+5) B(+2,0) S(+2,-5) G(-3,0); pFET S/D swapped; flip horizontal mirrors x,
flip vertical mirrors y, rotation 180 rotates; all other FET orientations get *no* pins (left unwired, as in
the original). VDD pin = origin, GND pin = origin+(0,1), vdc pos/neg = origin+(0,+-4), port io = origin;
their model ignores rotation/flip for these, so we draw them unrotated (art and pins agree).

Adapted (necessary)
  * Backbone: Gemini-2.0-flash -> ``model`` through ``llm.chat`` (one user message, images first; temperature
    0.5 text / 1.0 image as in ota1; max_tokens 16000/8000 instead of 20000/5000 for reasoning models;
    ``sample_id`` = call index so repeated identical prompts inside a run are fresh samples, as the
    original's stochastic calls were, while reruns hit the cache).
    Round 6b: with ``client=`` (an n2s.model client, e.g. the 'claude-code-opus' profile = ``claude -p``) every
    call is instead one ModelRequest: the same single user message (prompt text verbatim + the images, written
    to temp PNG files), ``sample`` = call index (the replay cache keeps samples apart, reruns replay them),
    temperature / max_tokens as above (providers that cannot set them ignore them), ``json_output`` off (their
    own parsers read the reply), system text CLIENT_SYSTEM (one neutral line: Claude Code needs one; the
    original sent none). ``call=(req, kind) -> response`` lets the engineering loop record every call
    (n2s.engineer.loop: arm 'eeschematic'). ``max_seconds`` is a wall-clock guard next to ``max_llm_calls``.
    As with the round-2 chat cache, the key is (request, call index), not the circuit: the circuit-independent
    example-description calls (verify_examples / wire_examples / wire_examples_gd: fixed text + the released
    images) at the same call index are one request, so a shared replay cache answers them for every later
    circuit (the first verify_examples is always call 3). Session records count them as calls (cached=True).
  * Renderer: EEcircuit + Playwright screenshots -> our IR rendered with ``render.to_png`` (white background,
    our line art drawn to EEcircuit's terminal geometry; 1 grid = 10 px, y flipped). Their device-name text
    labels (``add_text``) become instance labels.
  * Input netlist = ``c.to_spice()`` after normalising to the conventions the code hard-codes (its step-0
    generator enforced them): ground net -> '0'; supply net -> 'vdd' with a source named 'vdd' (a helper
    'vdd vdd 0 1.8' is added if the circuit has none and dropped from the output); other V sources renamed
    V<+node> (port lookup is 'io_pV'+node); nets lower-cased alphanumeric, device names alphanumeric (the code
    splits keys on '_'). All names are mapped back in the IR.
  * Missing release files: place_prompt_new.txt (used by all final notebooks) was recovered byte-exact from
    the printed prompt in test_action_test_ota1.ipynb (``place_prompt="original"`` selects the shipped
    place_prompt.txt); G-D-BAD.png / G-D-GOOD.png (wire_correction) are not released -> wiring_bad/good.png;
    netname_prompt.txt is missing and the final net-naming step reads a file the flow never writes -> skipped.
  * Notebook glue (file names between cells) is replaced by in-memory state. Where a cell passed a stale file
    by accident of the manual workflow (pre-loop wire correction was shown current_placement0.png) we pass the
    current render; stale reads hard-coded inside functions are kept (``position_modify_prompt`` shows the node
    table of the pre-loop schematic).
  * Robustness: no exception escapes ``run``; JSON fallbacks (``extract_json``, trailing commas, Python
    literals); a failed/unparsable step keeps the previous schematic (logged in info['errors']); one bad
    corrected segment is skipped instead of aborting the batch; set iteration made deterministic (sorted /
    first-occurrence; the original order is hash-randomised); budget guard ``max_llm_calls``.

Extension (not in the release; ``extend_devices=True``): the code only models MOSFETs, V sources, VDD, GND
and ports ("#todo: add c,r"). For R/C/L/D we add a 2-pin model (pins (-+4,0), extended points 2 further out,
rotation clockwise on screen, so their rotation "90" resistor is vertical), I sources (vertical, (0,+-4)) and
BJTs (FET geometry without bulk, pins c/b/e). Wiring uses their own 'pin<i>_<name>' keys; these devices get no
area in ``calculate_component_area`` (the original would crash). I sources are still usually missing because
the placement prompt says to ignore supply sources ("V1, Vdd, I1...").

Ambiguities / quirks of the original that we keep
  * ota1 vs tel1/inv differ: port offset 15 vs 10 grid, segment threshold >4 vs >3, history 3 vs 4 images,
    wiring description call on/off, device-overlap check inside the wiring loop (tel1 only). We use ota1.
  * place_port uses the gate of the first transistor touching the source node (also via D/S/B); nets touched
    only by non-MOS devices get no port, so their source label floats.
  * The conflict post-processing can drop hub ends (bulk/io/passive ends that are not first) -> open nets.
  * Deterministic wiring ignores other devices: wires may run over pins/bodies (shorts in our extractor);
    fixing them is the job of the wiring VCoT loop, exactly as in the paper.
  * Rotations are compared as ints after the pandas CSV round trip; port areas therefore never use their
    rotated variants. Verification "passes" whenever the reply's code block is not exactly 'Modify'.
  * One GND ('0') and one VDD only: further ground/supply nets of a circuit stay plain nets (info['extra_rails']).
  * Ports exist only for nets driven by V sources (their generated netlists always had them); for source-free
    netlists (e.g. AnalogGenie topologies) I/O nets are drawn as plain wires without labels.

IR mapping: nFET/pFET -> 'nmos_ee'/'pmos_ee' (4 pins d,g,s,b; their FET has an explicit bulk terminal that is
wired per the netlist, so no implied bulk); R/C/L/D -> '<k>_ee_h|v'; I -> 'isrc_ee'; Q -> 'npn_ee'/'pnp_ee';
vdc -> 'vsrc_ee' (extract.SYM_KIND maps all of them; the names start with our base kind so the shared
label/draw.io code treats them like our symbols, but differ from LIB names because the geometry differs).
VDD/GND -> role 'vdd'/'gnd' (label = supply net / ''); ports -> role 'netlabel' with the net name. Junction
wire ends get dots. Every wire keeps its exact polyline from its start terminal; a corrected path that does
not reach its target stays dangling (the tel1 prompt indicates EEcircuit flags such wires, too).

info: llm_calls/llm_cached/llm_failed/llm_in/llm_out/llm_latency (+'usage' {'in','out'}), cost_usd (client
path), calls_by_step, budget_hit (None | 'max_llm_calls' | 'max_seconds'), place_iters,
place_modifications, place_check_passed, wire_iters, wire_corrections_applied, wire_check_passed,
check_passed (= both of their own checks passed before the caps), device_overlaps_initial, json_fallbacks,
json_failures, errors, render_errors, unsupported_devices, extended_devices, helper_supply, extra_rails,
stage, n_components, n_wires, netlist (normalised input), schema (final EEschematic JSON).
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import re
import shutil
import tempfile
import time
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from ..llm import chat, extract_json, image_part
from ..netlist import Circuit, Device, is_ground, is_supply
from ..schematic import Inst, Schematic, Wire
from ..symbols import C, F, L, T, Symbol

ASSETS = Path(__file__).resolve().parent / "eeschematic_assets"
S = 10                     # px per EEschematic grid unit (their canvas is +-60 grid)
PORT_OFFSET = 15           # ota1 (inv used 10)
SEG_THRESHOLD = 4          # identify_num_seg: wires with more than this many segments (ota1/tel1; inv: 3)
HISTORY = 3                # placement loop keeps the last 3 renders (ota1; tel1: 4)


def _read_text(name):
    try:
        return (ASSETS / name).read_text(encoding="utf-8")   # universal newlines (files ship with CRLF)
    except OSError:
        return None


PROMPTS = {
    "place_new": _read_text("place_prompt_new.txt"),
    "place_original": _read_text("place_prompt.txt"),
    "optimise": _read_text("optimise_prompt.txt"),
    "modify": _read_text("modify_prompt.txt"),
    "wire_correction": _read_text("wire_correction.txt"),
}
try:
    TEMPLATES = json.loads((ASSETS / "notebook_prompts.json").read_text(encoding="utf-8"))["templates"]
except (OSError, ValueError, KeyError):  # pragma: no cover
    TEMPLATES = {}


@lru_cache(maxsize=None)
def _image(name: str) -> bytes:
    return (ASSETS / name).read_bytes()


def _fill(tpl: str, values: dict) -> str:
    """Single-pass substitution of the notebook f-string placeholders ({expr} -> str(value))."""
    return re.sub(r"\{([^{}]+)\}", lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0), tpl)


# =============================================================================== faithful helpers
def extract_code(text):
    """Verbatim port of the notebook's extract_code (fenced ''' / ``` blocks, comment stripping)."""
    text = text or ""
    matches1 = re.findall(r"'''(.+?)'''", text, re.DOTALL)
    matches2 = re.findall(r"```(.+?)```", text, re.DOTALL)
    extracted_code = "\n".join(matches1 + matches2)
    cleaned_lines = []
    for line in extracted_code.split("\n"):
        if "*" in line:
            line = line.split("*")[0].strip()
        elif "#" in line:
            line = line.split("#")[0].strip()
        elif ";" in line:
            line = line.split(";")[0].strip()
        elif line.startswith("verilog") or line.startswith("json") or line.startswith("python"):
            line = "\n"
        if line:
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def clean_and_merge_paths(wires):
    """Verbatim: drop zero-length steps, merge consecutive steps of the same direction (in place)."""
    for wire in wires:
        cleaned_paths = []
        for path in wire.get("relativePaths", []):
            if path["length"] == 0:
                continue
            if cleaned_paths and cleaned_paths[-1]["direction"] == path["direction"]:
                cleaned_paths[-1]["length"] += path["length"]
            else:
                cleaned_paths.append(path)
        wire["relativePaths"] = cleaned_paths
    return wires


def _num(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None


def _rot_val(v):
    """position.csv -> pandas: '0' becomes int 0; anything non-numeric stays a string."""
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return str(v)


def _rows(comps):
    """The position.csv rows (instance, x, y, flip, rotation, type) of a componentInstances list."""
    rows = []
    for comp in comps or []:
        if not isinstance(comp, dict) or "name" not in comp or not isinstance(comp.get("origin"), dict):
            continue
        x, y = _num(comp["origin"].get("x")), _num(comp["origin"].get("y"))
        if x is None or y is None:
            continue
        f = comp.get("flip", "none")
        rows.append({"instance": str(comp["name"]), "x": x, "y": y, "flip": "none" if f is None else str(f),
                     "rotation": _rot_val(comp.get("rotation", "0")), "type": str(comp.get("typeName", "")),
                     "comp": comp})
    return rows


# their FET pin table: terminal, pin, extended ("reserved") point -- insertion order as in get_device_info
_FET = {"n": (("D", (2, 5), (2, 7)), ("B", (2, 0), (4, 0)), ("S", (2, -5), (2, -7)), ("G", (-3, 0), (-5, 0))),
        "p": (("S", (2, 5), (2, 7)), ("B", (2, 0), (4, 0)), ("D", (2, -5), (2, -7)), ("G", (-3, 0), (-5, 0)))}
_FET_XF = {(0, "none"): lambda x, y: (x, y), (0, "horizontal"): lambda x, y: (-x, y),
           (0, "vertical"): lambda x, y: (x, -y), (180, "none"): lambda x, y: (-x, -y)}
# extension (not in the release): pin, extended point at rotation 0
_EXT = {"two": (("pin1", (-4, 0), (-6, 0)), ("pin2", (4, 0), (6, 0))),
        "isrc": (("pin1", (0, 4), (0, 6)), ("pin2", (0, -4), (0, -6))),
        "npn": (("pin1", (2, 5), (2, 7)), ("pin2", (-3, 0), (-5, 0)), ("pin3", (2, -5), (2, -7))),
        "pnp": (("pin1", (2, -5), (2, -7)), ("pin2", (-3, 0), (-5, 0)), ("pin3", (2, 5), (2, 7)))}
EXT_KINDS = ("res", "cap", "ind", "diode", "isrc", "npn", "pnp")


def _ext_group(kind):
    return "two" if kind in ("res", "cap", "ind", "diode") else kind


def _xf(p, rot, flip):
    """General orientation: rotation clockwise on screen (y-up coords), then flip."""
    x, y = p
    r = rot if rot in (0, 90, 180, 270) else 0
    x, y = {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]
    if flip == "horizontal":
        x = -x
    elif flip == "vertical":
        y = -y
    return x, y


def get_device_info(comps, ext_kind=None):
    """Port of get_device_info: node table {key: (x, y, x_ex, y_ex)} (keys like 'D_M1', 'VDD_VDD',
    'GND_GND', 'pos_vin', 'io_pVin') + the position rows. ``ext_kind(row) -> kind|None`` enables the
    extension for devices the original does not model."""
    rows = _rows(comps)
    calc, res = {}, {}
    for r in rows:
        name, x, y, f, rot, t = r["instance"], r["x"], r["y"], r["flip"], r["rotation"], r["type"]
        if name.startswith(("M", "m")):
            if t.strip() != "":
                pol = "n" if t.startswith(("N", "n")) else "p" if t.startswith(("P", "p")) else None
                xf = _FET_XF.get((rot, f)) if isinstance(rot, int) else None
                if pol and xf:
                    for term, p, e in _FET[pol]:
                        (px, py), (ex, ey) = xf(*p), xf(*e)
                        calc[f"{term}_{name}"] = (x + px, y + py)
                        res[f"{term}_{name}"] = (x + ex, y + ey)
        elif name.startswith(("VDD", "vdd")):
            calc[f"VDD_{name.upper()}"] = (x, y)
            res[f"VDD_{name.upper()}"] = (x, y - 3)
        elif name.lower().startswith("v") and name.lower() != "vdd":
            calc[f"pos_{name}"] = res[f"pos_{name}"] = (x, y + 4)
            calc[f"neg_{name}"] = res[f"neg_{name}"] = (x, y - 4)
        elif name.lower().startswith("p"):
            calc[f"io_{name}"] = res[f"io_{name}"] = (x, y)
        elif name.startswith("GND"):
            calc[f"GND_{name}"] = (x, y + 1)
            res[f"GND_{name}"] = (x, y + 3)
        elif ext_kind is not None:
            k = ext_kind(r)
            if k:
                for term, p, e in _EXT[_ext_group(k)]:
                    (px, py), (ex, ey) = _xf(p, rot, f), _xf(e, rot, f)
                    calc[f"{term}_{name}"] = (x + px, y + py)
                    res[f"{term}_{name}"] = (x + ex, y + ey)
    return {k: (*calc[k], *res[k]) for k in calc}, rows


_PD = []


def _df_str(nodes) -> str:
    """str(pd.read_csv(nodes_positions.csv)) -- what the prompts embed as 'Node Position: {df}'."""
    rows = [(k, v[0], v[1], v[2], v[3]) for k, v in nodes.items()]
    cols = ["node", "X", "Y", "X_ex", "Y_ex"]
    if not _PD:
        try:
            import pandas as pd  # noqa: PLC0415
            _PD.append(pd)
        except Exception:  # noqa: BLE001
            _PD.append(None)
    if _PD[0] is not None:
        return str(_PD[0].DataFrame(rows, columns=cols))
    if not rows:
        return "Empty DataFrame\nColumns: [node, X, Y, X_ex, Y_ex]\nIndex: []"
    n = len(rows)
    show = list(range(n)) if n <= 60 else list(range(5)) + [None] + list(range(n - 5, n))
    cells = [[str(v) for v in rows[i]] if i is not None else ["..."] * 5 for i in show]
    idx = [str(i) if i is not None else ".." for i in show]
    iw = max(len(s) for s in idx)
    w = [max(len(cols[j]), max(len(r[j]) for r in cells)) for j in range(5)]
    lines = [" " * iw + "".join("  " + cols[j].rjust(w[j]) for j in range(5))]
    lines += [s.ljust(iw) + "".join("  " + r[j].rjust(w[j]) for j in range(5)) for s, r in zip(idx, cells)]
    return "\n".join(lines) + (f"\n\n[{n} rows x 5 columns]" if n > 60 else "")


def _lines(netlist):
    for line in netlist.split("\n"):
        line = line.strip()
        if not line or line.startswith("*") or line.startswith("."):
            continue
        yield line.split()


def _node_coords(nodes):
    out = {}
    for node, (x, y, xe, ye) in nodes.items():
        if node.lower() == "vdd_vdd":
            node = node.upper()
        out[node] = (int(float(x)), int(float(y)), int(float(xe)), int(float(ye)))
    return out


_PRIORITY = (("VDD_VDD", 0), ("GND_GND", 1), ("G", 2), ("D", 3), ("S", 4), ("B", 5), ("pos", 6), ("neg", 7), ("io", 8))


def _priority(pin):
    for prefix, pr in _PRIORITY:
        if pin.startswith(prefix):
            return pr
    return 8


def extract_wire_connections(netlist, nodes):
    """Port of extract_wire_connections -> (startlocation, endlocation) lists of (key, x, y, x_ex, y_ex)."""
    node_coords = _node_coords(nodes)
    vdd_node = None
    components = []
    for parts in _lines(netlist):
        if parts[0].startswith(("V", "v")):
            if len(parts) < 3:
                continue
            components.append(("source", parts[0], parts[1], parts[2]))
            if parts[0].lower().startswith("vdd"):
                vdd_node = parts[1]
        else:
            components.append(("component", parts[0], parts[1:5]))
    node_connections = defaultdict(list)
    node_connections["GND_GND"].append("GND_GND")
    node_connections["VDD_VDD"].append("VDD_VDD")
    for comp in components:
        if comp[0] == "component":
            name, nets = comp[1], comp[2]
            for i, node in enumerate(nets):
                if node == "0":
                    node = "GND_GND"
                if node.lower() == vdd_node:
                    node = "VDD_VDD"
                pin = f"{'DGSB'[i]}_{name}" if name.startswith(("M", "m")) else f"pin{i + 1}_{name}"
                node_connections[node].append(pin)
        else:
            _, sname, n1, n2 = comp
            n1 = "GND_GND" if n1 == "0" else n1
            n2 = "GND_GND" if n2 == "0" else n2
            n1 = "VDD_VDD" if n1.lower() == "vdd" else n1
            n2 = "VDD_VDD" if n2.lower() == "vdd" else n2
            if sname.lower() == "vdd":
                node_connections["VDD_VDD"].append("VDD_VDD")
            else:
                node_connections[n1].append(f"io_pV{n1.lower()}")
    start, end, seen = [], [], set()

    def add(p1, p2):
        if (p1, p2) not in seen and (p2, p1) not in seen:
            seen.add((p1, p2))
            if p1 in node_coords and p2 in node_coords:
                start.append((p1, *node_coords[p1]))
                end.append((p2, *node_coords[p2]))

    # original iterates a set (hash-randomised order); we use insertion order
    for node in [n for n, pins in node_connections.items() if len(pins) >= 2]:
        pins = node_connections[node]
        hub = next((p for p in sorted(pins, key=_priority) if p in node_coords), None)
        if hub is None:
            continue
        for pin in pins:
            if pin != hub and pin in node_coords:
                add(hub, pin)
    # conflict post-processing for hubs with > 2 distinct ends
    connection_map, index_map = defaultdict(list), defaultdict(list)
    for idx, (s, e) in enumerate(zip(start, end)):
        connection_map[s].append(e)
        index_map[s].append(idx)
    to_remove, valid_pairs = set(), []
    for s, ends in connection_map.items():
        unique_ends = sorted(set(ends))       # original: set iteration order (random); sorted is deterministic
        matching = []
        if len(unique_ends) > 2 and s[0] not in ("GND_GND", "VDD_VDD"):
            s_prefix = s[0][0]
            valid = 0
            for e, idx in zip(unique_ends, index_map[s]):
                if e[0][0] == s_prefix:
                    matching.append((s, e))
                    to_remove.add(idx)
                elif valid == 0:
                    matching.append((s, e))
                    valid = 1
                    to_remove.add(idx)
                elif valid == 1:
                    to_remove.add(idx)
            for i in range(len(ends)):
                for j in range(i + 1, len(ends)):
                    if ends[i][0][0] in ("D", "S") and ends[j][0][0] in ("D", "S"):
                        matching.append((ends[i], ends[j]))
            valid_pairs.extend(matching)
    s_out = [s for i, s in enumerate(start) if i not in to_remove] + [p[0] for p in valid_pairs]
    e_out = [e for i, e in enumerate(end) if i not in to_remove] + [p[1] for p in valid_pairs]
    return s_out, e_out


def _term(key):
    return {"instanceName": key.split("_")[-1] if "_" in key else None, "terminalName": key.split("_")[0] if "_" in key else None}


def connection(start, end):
    """Port of connection(): start -> start_ex -> end_ex -> end, each leg h then v."""
    wires = []
    for s, e in zip(start, end):
        sn, sx, sy, sxe, sye = s
        en, ex, ey, exe, eye = e
        legs = [(sxe - sx, sye - sy), (exe - sxe, eye - sye), (ex - exe, ey - eye)]
        paths = []
        for dx, dy in legs:
            paths += [{"direction": "h", "length": dx}, {"direction": "v", "length": dy}]
        net = sn.split("_")[-1] if sn in ("VDD_VDD", "GND_GND") else sn
        wires.append({"startLocation": {"type": "terminal", "prop": _term(sn)}, "relativePaths": paths,
                      "endLocation": {"type": "terminal", "prop": _term(en)}, "netName": net})
    return clean_and_merge_paths(wires)


def place_port(netlist, nodes, rows, schema, offset=PORT_OFFSET):
    """Port of place_port: append one 'port' per non-supply V source (see module doc)."""
    node_coords = _node_coords(nodes)
    device_coords = {r["instance"]: (int(r["x"]), int(r["y"]), str(r["flip"]), str(r["rotation"])) for r in rows}
    sources, comps, vdd_source = [], [], None
    for parts in _lines(netlist):
        if parts[0].startswith(("V", "v")):
            if len(parts) < 3:
                continue
            sources.append(("source", parts[0], parts[1], parts[2]))
            if parts[0].lower().startswith("vdd"):
                vdd_source = parts[0]
        else:
            p = parts + [""] * (5 - len(parts))     # original indexes parts[1..4] (IndexError for R/C lines)
            comps.append(("component", p[0], p[1], p[2], p[3], p[4]))
    ports, usage = [], defaultdict(int)
    for src in sources:
        label, pos = src[1], src[2]
        for comp in comps:
            cname, cnodes = comp[1], comp[2:]
            if pos in cnodes and label != vdd_source:
                gk = f"G_{cname}"
                if gk in node_coords and cname in device_coords:
                    x, y, _, _ = node_coords[gk]
                    _, _, f_d, r_d = device_coords[cname]
                    if f_d == "none" or r_d == "none":
                        xp, yp, rp, fp = x - offset, y, "0", "none"
                    elif f_d == "vertical":
                        xp, yp, rp, fp = x - offset, y, "0", "none"
                    elif f_d == "horizontal" or r_d == "180":
                        xp, yp, rp, fp = x + offset, y, "0", "horizontal"
                    else:
                        xp, yp, rp, fp = x, y, "0", "none"
                    usage[pos] += 1
                    if usage[pos] == 1:
                        port = {"typeName": "port", "name": f"p{label}", "value": pos, "origin": {"x": xp, "y": yp},
                                "rotation": rp, "flip": fp}
                    else:
                        break
                    ports.append(port)
    out = copy.deepcopy(schema)
    out.setdefault("componentInstances", []).extend(ports)
    return out


def position_modify_shift(schema):
    """Port of position_modify(): wires cleared, horizontally-flipped nFET/pFET moved +4 grid."""
    s = copy.deepcopy(schema)
    s["wires"] = []
    for comp in s.get("componentInstances", []):
        if isinstance(comp, dict) and comp.get("typeName") in ["pFET", "nFET"] and comp.get("flip") == "horizontal":
            x = _num((comp.get("origin") or {}).get("x"))
            if x is not None:
                comp["origin"]["x"] = x + 4
    return s


def calculate_component_area(nodes_data, component_name, data):
    """Port of calculate_component_area (ota1 variant). nodes_data: key -> (x, y); data: instance -> (x, y, flip, rot)."""
    node_types = {"M": ["D", "G", "S", "B"], "m": ["D", "G", "S", "B"], "v": ["pos", "neg"], "GND": ["GND"], "VDD": ["VDD"], "p": ["io"]}
    matched = False
    for prefix, types in node_types.items():
        if prefix in ["M", "m", "GND", "VDD", "p"] and component_name.startswith(prefix):
            matched = True
        elif prefix == "v" and component_name.lower().startswith("v") and component_name != "VDD":
            matched = True
        if matched:
            if prefix in ("M", "m"):
                coords = [nodes_data.get(f"{t}_{component_name}") for t in types]
                coords = [c for c in coords if c is not None]
                if not coords:
                    return None
                xs, ys = [c[0] for c in coords], [c[1] for c in coords]
                return {"device": component_name, "min_x": min(xs), "max_x": max(xs), "min_y": min(ys), "max_y": max(ys)}
            if prefix == "v":
                pos, neg = nodes_data.get(f"pos_{component_name}"), nodes_data.get(f"neg_{component_name}")
                if pos is None or neg is None:
                    return None
                return {"device": component_name, "min_x": pos[0] - 2, "max_x": pos[0] + 2,
                        "min_y": min(pos[1], neg[1]), "max_y": max(pos[1], neg[1])}
            if prefix == "GND":
                c = nodes_data.get(f"GND_{component_name}")
                return None if c is None else {"device": component_name, "min_x": c[0] - 2, "max_x": c[0] + 2,
                                               "min_y": c[1] - 3, "max_y": c[1]}
            if prefix == "VDD":
                c = nodes_data.get(f"VDD_{component_name}")
                return None if c is None else {"device": component_name, "min_x": c[0] - 2, "max_x": c[0] + 2,
                                               "min_y": c[1], "max_y": c[1] + 2}
            if prefix == "p":
                c = nodes_data.get(f"io_{component_name}")
                info = data.get(component_name)
                if c is None or info is None:
                    return None
                f, r = info[2], info[3]
                if f == "horizontal" or r == "180":      # r is an int after the CSV round trip -> never '180'
                    return {"device": component_name, "min_x": c[0] + 4, "max_x": c[0], "min_y": c[1] - 1, "max_y": c[1] + 1}
                if r == "90":
                    return {"device": component_name, "min_x": c[0] - 1, "max_x": c[0] + 1, "min_y": c[1], "max_y": c[1] + 4}
                return {"device": component_name, "min_x": c[0] - 4, "max_x": c[0], "min_y": c[1] - 1, "max_y": c[1] + 1}
            break
    return None


def _key(loc):
    return f"{loc['prop']['terminalName']}_{loc['prop']['instanceName']}"


def check_segment_device_overlap(wires, start_locations, end_locations, devices):
    """Port: list of 'Wire start from terminal X, end at terminal Y overlap device {...}'."""
    info = []
    for seg in wires:
        try:
            sk = _key(seg["startLocation"])
        except (KeyError, TypeError):
            continue
        try:
            ek = _key(seg["endLocation"])
        except (KeyError, TypeError):
            ek = "unknown"
        sx = sy = None
        for loc in start_locations + end_locations:
            if loc[0] == sk:
                sx, sy = loc[1], loc[2]
                break
        if sx is None:
            continue
        cx, cy = sx, sy
        pts = [(cx, cy)]
        for p in seg.get("relativePaths", []):
            d, ln = p.get("direction", ""), p.get("length", 0)
            if d == "h":
                cx += ln
            elif d == "v":
                cy += ln
            pts.append((cx, cy))
        hit = set()
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            x1, x2 = sorted([x1, x2])
            y1, y2 = sorted([y1, y2])
            for dev in devices:
                if dev is None:
                    continue
                if x1 == x2 and (dev["min_x"] < x1 < dev["max_x"]):
                    if not (y2 <= dev["min_y"] or y1 >= dev["max_y"]):
                        hit.add(dev["device"])
                elif y1 == y2 and (dev["min_y"] < y1 < dev["max_y"]):
                    if not (x2 <= dev["min_x"] or x1 >= dev["max_x"]):
                        hit.add(dev["device"])
        info.append([sk, ek, hit])
    return [f"Wire start from terminal {a}, end at terminal {b} overlap device {h}" for a, b, h in info if h != set()]


def identify_num_seg(schema, threshold=SEG_THRESHOLD):
    out = []
    for w in schema.get("wires", []):
        try:
            if len(w.get("relativePaths", [])) > threshold:
                s, e = w["startLocation"]["prop"], w["endLocation"]["prop"]
                out.append(f"Wire from {s['terminalName']} _ {s['instanceName']} to {e['terminalName']}_{e['instanceName']} "
                           f"has more than 4 segments, which you should care about to see if some modification should be done.")
        except (KeyError, TypeError):
            continue
    return out


def replace_wire_in_schema(wires, new_wires):
    out = []
    for w in wires:
        for nw in new_wires:
            if w.get("startLocation") == nw["startLocation"] and w.get("endLocation") == nw["endLocation"]:
                out.append(nw)
                break
        else:
            out.append(w)
    return out


def wire_correction_action(segments, schema, errors=None):
    """Port: LLM segment lists -> relativePaths; replaces the wire with the same start/end terminals.
    Returns (schema, n_parsed)."""
    schema = copy.deepcopy(schema)
    wires = []
    if segments != []:
        for seg_text in segments:
            try:
                segment = json.loads(seg_text) if isinstance(seg_text, str) else seg_text
                start_node = segment[0]["startlocation"]
                netname = start_node.split("_")[-1] if start_node in ["VDD_VDD", "GND_GND"] else start_node
                end_node = segment[-1]["endlocation"]
                rel = []
                for seg in segment:
                    sx, sy = seg["start"]
                    ex, ey = seg["end"]
                    dx, dy = ex - sx, ey - sy
                    if dx != 0:
                        rel.append({"direction": "h", "length": dx})
                    elif dy != 0:
                        rel.append({"direction": "v", "length": dy})

                def term(n):
                    return {"instanceName": n.split("_")[1] if "_" in n else "1", "terminalName": n.split("_")[0] if "_" in n else n}
                wires.append({"startLocation": {"type": "terminal", "prop": term(start_node)}, "relativePaths": rel,
                              "endLocation": {"type": "terminal", "prop": term(end_node)}, "netName": netname})
            except Exception as e:  # noqa: BLE001  (original: the whole action raises)
                if errors is not None:
                    errors.append(f"wire_correction_action: {e!r}"[:200])
        schema["wires"] = clean_and_merge_paths(replace_wire_in_schema(schema.get("wires", []), wires))
    return schema, len(wires)


def expand_path_segments(path):
    points = []
    for i in range(1, len(path)):
        x1, y1 = path[i - 1]
        x2, y2 = path[i]
        x1, y1, x2, y2 = round(x1), round(y1), round(x2), round(y2)
        if x1 == x2:
            points += [(x1, y) for y in range(min(y1, y2), max(y1, y2) + 1)]
        elif y1 == y2:
            points += [(x, y1) for x in range(min(x1, x2), max(x1, x2) + 1)]
    return points


def _find_xy(start_locations, end_locations, sk, ek):
    """The original's lookup loop (note the early break on the end key)."""
    sx = sy = ex = ey = None
    for loc in start_locations + end_locations:
        if loc[0] == sk:
            sx, sy = loc[1], loc[2]
        if loc[0] == ek:
            ex, ey = loc[1], loc[2]
            break
    return sx, sy, ex, ey


def check_segment_segment_overlap(wires, start_locations, end_locations):
    """Port of Step 7a: shared turning points between wires -> junction candidates."""
    wires_info, results = [], []
    for seg in wires:
        try:
            sk = _key(seg["startLocation"])
        except (KeyError, TypeError):
            continue
        try:
            ek = _key(seg["endLocation"])
        except (KeyError, TypeError):
            ek = "unknown"
        sx, sy, ex, ey = _find_xy(start_locations, end_locations, sk, ek)
        if sx is None:
            continue
        cx, cy = sx, sy
        points, turning, prev = [(cx, cy)], [], None
        for p in seg.get("relativePaths", []):
            d, ln = p.get("direction", ""), p.get("length", 0)
            if d == "h":
                cx += ln
            elif d == "v":
                cy += ln
            points.append((cx, cy))
            if prev and prev != d and cx != sx and cy != sy:
                turning.append(points[-2])
            prev = d
        exp = expand_path_segments(points)
        wires_info.append({"start": sk, "startlocation": (sx, sy), "end": ek, "endlocation": (ex, ey),
                           "points": exp, "length": len(exp), "turning_points": turning})
    for i in range(len(wires_info)):
        for j in range(i + 1, len(wires_info)):
            a, b = wires_info[i], wires_info[j]
            seg1, seg2 = (b, a) if len(a["points"]) < len(b["points"]) else (a, b)
            common = set(seg1["points"]).intersection(set(seg2["points"]))
            tj = None
            if common:
                cands = [p for p in common if p in seg1["turning_points"] or p in seg2["turning_points"]]
                if cands:
                    if len(cands) > 1:
                        x0, y0 = b["startlocation"]
                        tj = max(cands, key=lambda pt: abs(pt[0] - x0) + abs(pt[1] - y0))
                    else:
                        tj = cands[0]
                if tj:
                    results.append({"segment1": (seg1["start"], seg1["end"]), "segment2": (seg2["start"], seg2["end"]),
                                    "overlap_points": common, "turning_junction": [tj], "new_start_terminal": seg2["end"],
                                    "count": len(common)})
    count, items = defaultdict(int), defaultdict(list)
    for it in results:
        k = tuple(it["turning_junction"])
        count[k] += 1
        items[k].append(it)
    used_seg2, unique = set(), []
    for k, _ in sorted(count.items(), key=lambda x: x[1]):
        sel = next((it for it in items[k] if it["segment2"] not in used_seg2), None)
        if sel is None:
            continue
        used_seg2.add(sel["segment2"])
        unique.append(dict(sel))
    seg_count = defaultdict(int)
    for r in unique:
        seg_count[r["segment1"]] += 1
        seg_count[r["segment2"]] += 1
    repeated = {s for s, c in seg_count.items() if c > 1}
    for r in unique:
        if r["segment1"] in repeated and r["segment2"] not in repeated:
            r["segment1"], r["segment2"] = r["segment2"], r["segment1"]
    return unique


def update_wires_to_junctions(wires, start_locations, end_locations, junctions):
    """Port of Step 7b: re-route segment2 of each single junction from its END terminal to the junction."""
    updated, jsets = [], []
    jmap = defaultdict(list)
    for j in junctions:
        for tp in j.get("turning_junction", []):
            jmap[tp].append((j["segment1"], j["segment2"]))
    for k, v in jmap.items():
        if len(v) != 1:
            continue
        for seg1, seg2 in v:
            seg1_start = seg1[0]
            start2 = seg2[1]
            netname = seg1_start.split("_")[0] if seg1_start in ["VDD_VDD", "GND_GND"] else seg1_start
            jsets.append(seg2)
            for wire in wires:
                try:
                    sk, ek = _key(wire["startLocation"]), _key(wire["endLocation"])
                    sx, sy, ex, ey = _find_xy(start_locations, end_locations, sk, ek)
                    if sx is None:
                        continue
                    if seg2 == (sk, ek):
                        rev = [{"direction": s["direction"], "length": -s["length"]} for s in reversed(wire["relativePaths"])]
                        jx, jy = k
                        cx, cy = ex, ey
                        rel = []
                        for p in rev:
                            d, ln = p.get("direction"), p.get("length", 0)
                            px, py = cx, cy
                            if d == "h":
                                cx += ln
                                lo, hi = sorted([px, cx])
                                if lo <= jx <= hi and cy == jy:
                                    rel.append({"direction": "h", "length": jx - px})
                                    break
                                rel.append(p)
                            elif d == "v":
                                cy += ln
                                lo, hi = sorted([py, cy])
                                if lo <= jy <= hi and cx == jx:
                                    rel.append({"direction": "v", "length": jy - py})
                                    break
                                rel.append(p)
                        updated.append({"startLocation": {"type": "terminal", "prop": {
                            "instanceName": start2.split("_")[1] if "_" in start2 else "1",
                            "terminalName": start2.split("_")[0] if "_" in start2 else start2}},
                            "relativePaths": rel,
                            "endLocation": {"type": "junction", "prop": {"junctionPosition": {"x": jx, "y": jy}}},
                            "netName": netname})
                except (KeyError, TypeError):
                    continue
    for wire in wires:
        try:
            sk, ek = _key(wire["startLocation"]), _key(wire["endLocation"])
            sx, _, _, _ = _find_xy(start_locations, end_locations, sk, ek)
            if sx is None:
                continue
            if (sk, ek) not in jsets:
                updated.append(wire)
        except (KeyError, TypeError):
            continue
    return updated


def source_placement(netlist, nodes, schema, skip=(), errors=None):
    """Port of source_placement: vdc + GND + port (VDD for the 'vdd' source) per V source, left of the circuit."""
    xs = [int(v[0]) for v in nodes.values()]
    ys = [int(v[1]) for v in nodes.values()]
    out = copy.deepcopy(schema)
    if not xs:
        return out
    x_min, y_max, y_min = min(xs), max(ys), min(ys)
    x_start = x_min - 15
    sources = [("v", p[0], p[1], p[2]) for p in _lines(netlist) if p[0].startswith(("V", "v")) and len(p) >= 3 and p[0] not in skip]
    interval = (y_max - y_min + 1) // 5
    lines_y = [y_min, y_max] + [int(y_min + i * interval) for i in range(1, 5)]
    n = len(sources)
    lines_x = [x_start] if n == 1 else [x_start] + [x_start - i * 10 for i in range(1, n // 2 + 1)]
    c_gnd, c_src, c_port = [], [], []
    for i in lines_x:
        for j in lines_y:
            if j == y_min or j == y_min + 3 * interval:
                c_gnd.append((i, j))
            elif j == y_min + 1 * interval or j == y_min + 4 * interval:
                c_src.append((i, j))
            elif j == y_min + 2 * interval or j == y_max:
                c_port.append((i, j))
    key = lambda t: (-t[0], t[1])  # noqa: E731
    c_gnd, c_src, c_port = sorted(c_gnd, key=key), sorted(c_src, key=key), sorted(c_port, key=key)
    places = []
    for src in sources:
        i = sources.index(src)
        try:
            places.append((src[1], c_gnd[i], c_src[i], c_port[i]))
        except IndexError:
            if errors is not None:
                errors.append(f"source_placement: no slot for {src[1]}")
    comps, wires = [], []
    for place in places:
        sname = place[0].lower()
        sx, sy = place[2]
        pos_y, neg_y = sy + 4, sy - 4
        px, py = place[3]
        gidx = places.index(place)
        gname = f"GND{gidx}"
        gx, gy = place[1]
        comps.append({"typeName": "vdc", "name": sname, "value": "DC 0.9", "origin": {"x": sx, "y": sy}, "rotation": "0", "flip": "none"})
        comps.append({"typeName": "GND", "name": gname, "value": "", "origin": {"x": gx, "y": gy}, "rotation": "0", "flip": "none"})
        if place[0].lower() == "vdd":
            pname, tname = f"{place[0]}1", "VDD"
            comps.append({"typeName": "VDD", "name": pname, "value": "1.8", "origin": {"x": px, "y": py}, "rotation": "0", "flip": "none"})
        else:
            pname, tname = f"p{place[0]}_1", "io"
            comps.append({"typeName": "port", "name": pname, "value": place[0][1:], "origin": {"x": px, "y": py}, "rotation": "270", "flip": "none"})
        wires += [{"startLocation": {"type": "terminal", "prop": {"instanceName": pname, "terminalName": tname}},
                   "relativePaths": [{"direction": "v", "length": pos_y - py}, {"direction": "h", "length": sx - px}],
                   "endLocation": {"type": "terminal", "prop": {"instanceName": sname, "terminalName": "pos"}}, "netName": sname},
                  {"startLocation": {"type": "terminal", "prop": {"instanceName": sname, "terminalName": "neg"}},
                   "relativePaths": [{"direction": "v", "length": gy + 1 - neg_y}, {"direction": "h", "length": gx - sx}],
                   "endLocation": {"type": "terminal", "prop": {"instanceName": gname, "terminalName": "GND"}}, "netName": gname}]
    out.setdefault("componentInstances", []).extend(comps)
    out.setdefault("wires", []).extend(clean_and_merge_paths(wires))
    return out


# =============================================================================== input normalisation
_LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L", "diode": "D",
           "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H", "subckt": "X"}


@dataclass
class Ctx:
    name: str
    netlist: str
    dev_back: dict = field(default_factory=dict)      # EEschematic device name -> original
    net_back: dict = field(default_factory=dict)      # EEschematic net name -> original
    kinds: dict = field(default_factory=dict)         # lower(EEschematic device name) -> kind
    helpers: set = field(default_factory=set)         # helper sources (not in the input circuit)
    supply_label: str = "VDD"
    extend: bool = True
    unsupported: list = field(default_factory=list)
    extended: list = field(default_factory=list)
    extra_rails: list = field(default_factory=list)    # ground/supply nets beyond the first of each

    def orig_dev(self, name):
        if name in self.dev_back:
            return self.dev_back[name]
        low = {k.lower(): v for k, v in self.dev_back.items()}
        return low.get(str(name).lower(), name)

    def orig_net(self, net):
        net = str(net)
        return self.net_back.get(net, self.net_back.get(net.lower(), net))

    def ext_kind(self, row):
        if not self.extend:
            return None
        k = self.kinds.get(row["instance"].lower())
        if k in EXT_KINDS:
            return k
        t = row["type"].lower()
        for word, kind in (("res", "res"), ("cap", "cap"), ("ind", "ind"), ("diode", "diode"), ("isource", "isrc"),
                           ("current", "isrc"), ("idc", "isrc"), ("isrc", "isrc"), ("npn", "npn"), ("pnp", "pnp")):
            if word in t:
                return kind
        return None


def normalize(c: Circuit, extend: bool = True) -> Ctx:
    """Rename nets/devices to the conventions the EEschematic code relies on (see module doc)."""
    nets = c.nets()
    # their code knows exactly one ground (node '0') and one supply (node 'vdd'); further rails stay plain nets
    gnds = sorted((n for n in nets if is_ground(n)), key=lambda n: (n != "0", n.lower() not in ("gnd", "gnd!"), nets.index(n)))
    sups = sorted((n for n in nets if is_supply(n) and n not in gnds), key=lambda n: (n.lower() not in ("vdd", "vdd!"), nets.index(n)))
    fwd = {gnds[0]: "0"} if gnds else {}
    if sups:
        fwd[sups[0]] = "vdd"
    used = {"0", "vdd"}
    for n in nets:
        if n in fwd:
            continue
        base = re.sub(r"[^0-9a-z]", "", n.lower()) or "n"
        cand, k = base, 1
        while cand in used:
            cand, k = f"{base}x{k}", k + 1
        fwd[n] = cand
        used.add(cand)
    ctx = Ctx(name=c.name, netlist="", extend=extend, supply_label=sups[0] if sups else "VDD")
    ctx.extra_rails = gnds[1:] + sups[1:]
    ctx.net_back = {"0": gnds[0] if gnds else "0", "vdd": sups[0] if sups else "vdd"}
    ctx.net_back.update({v: k for k, v in fwd.items() if v not in ("0", "vdd")})
    devs, taken, supply_src = [], set(), False
    for d in c.devices:
        pins = {r: fwd.get(n, n) for r, n in d.pins.items()}
        if d.kind == "vsrc":
            p, nn = pins.get("p"), pins.get("n")
            if not supply_src and p == "vdd" and nn == "0":
                nm, supply_src = "vdd", True
            else:
                nm = "V" + (p if p != "0" else (nn or "x"))
        else:
            nm = re.sub(r"[^0-9A-Za-z]", "", d.name) or "x"
            letter = _LETTER.get(d.kind, "X")
            if nm[0].upper() != letter:
                nm = letter + nm
        base, k = nm, 1
        while nm.lower() in taken:
            nm, k = f"{base}x{k}", k + 1
        taken.add(nm.lower())
        ctx.dev_back[nm] = d.name
        ctx.kinds[nm.lower()] = d.kind
        if d.kind in EXT_KINDS:
            (ctx.extended if extend else ctx.unsupported).append(d.name)
        elif d.kind not in ("nmos", "pmos", "vsrc"):
            ctx.unsupported.append(d.name)
        devs.append(Device(nm, d.kind, pins, d.model, dict(d.params)))
    if sups and not supply_src:
        nm = "vdd" if "vdd" not in taken else "vddx"
        devs.append(Device(nm, "vsrc", {"p": "vdd", "n": "0"}, "", {"value": "1.8"}))
        ctx.helpers.add(nm)
        ctx.kinds[nm] = "vsrc"
    ctx.netlist = Circuit(name=c.name, devices=devs).to_spice()
    return ctx


# =============================================================================== IR conversion
def _fet_art(pol):
    a = [L((-3, 0), (-1.2, 0) if pol == "n" else (-1.9, 0)), L((-1.2, -2), (-1.2, 2)), L((-0.6, -2.5), (-0.6, 2.5)),
         L((-0.6, 2), (2, 2), (2, 5)), L((-0.6, -2), (2, -2), (2, -5)), L((-0.6, 0), (2, 0))]
    if pol == "n":
        a.append(F((1.5, -2), (0.7, -1.6), (0.7, -2.4)))
    else:
        a += [C(-1.55, 0, 3.5), F((-0.3, 2), (0.5, 2.4), (0.5, 1.6))]
    return a


def _bjt_art(pol):
    a = [L((-3, 0), (-1, 0)), L((-1, -2), (-1, 2)), L((-1, 0.8), (2, 2.5), (2, 5)), L((-1, -0.8), (2, -2.5), (2, -5))]
    a.append(F((1.7, -2.3), (0.7, -2.2), (1.3, -1.5)) if pol == "npn" else F((-0.8, 0.9), (0.2, 1.0), (-0.2, 1.7)))
    return a


_ZIG = ((-2.5, 0), (-2.1, 0.8), (-1.3, -0.8), (-0.4, 0.8), (0.4, -0.8), (1.3, 0.8), (2.1, -0.8), (2.5, 0))


def _bumps():
    pts = [(-4, 0), (-2.4, 0)]
    for k in range(4):
        x0 = -2.4 + 1.2 * k
        pts += [(x0 + 0.15, 0.45), (x0 + 0.6, 0.6), (x0 + 1.05, 0.45), (x0 + 1.2, 0)]
    return [L(*pts, (4, 0))]


# art in grid units, y up, origin-relative; pins: role -> (their terminal, grid point)
_ART = {
    "nfet": (_fet_art("n"), {"d": ("D", (2, 5)), "g": ("G", (-3, 0)), "s": ("S", (2, -5)), "b": ("B", (2, 0))}),
    "pfet": (_fet_art("p"), {"s": ("S", (2, 5)), "g": ("G", (-3, 0)), "d": ("D", (2, -5)), "b": ("B", (2, 0))}),
    "vdd": ([L((0, 0), (0, 2)), L((-2, 2), (2, 2))], {"t": ("VDD", (0, 0))}),
    "gnd": ([L((0, 1), (0, 0)), L((-2, 0), (2, 0)), L((-1.3, -0.7), (1.3, -0.7)), L((-0.6, -1.4), (0.6, -1.4))], {"t": ("GND", (0, 1))}),
    "vdc": ([L((0, 4), (0, 2.5)), C(0, 0, 25), L((0, -2.5), (0, -4)), T(0, 1.2, "+", 12), T(0, -1.2, "−", 12)],
            {"p": ("pos", (0, 4)), "n": ("neg", (0, -4))}),
    "isrc": ([L((0, 4), (0, 2.5)), C(0, 0, 25), L((0, -2.5), (0, -4)), L((0, 1.5), (0, -0.8)), F((0, -1.6), (-0.5, -0.7), (0.5, -0.7))],
             {"p": ("pin1", (0, 4)), "n": ("pin2", (0, -4))}),
    "res": ([L((-4, 0), *_ZIG, (4, 0))], {"p": ("pin1", (-4, 0)), "n": ("pin2", (4, 0))}),
    "cap": ([L((-4, 0), (-0.4, 0)), L((-0.4, -1.5), (-0.4, 1.5)), L((0.4, -1.5), (0.4, 1.5)), L((0.4, 0), (4, 0))],
            {"p": ("pin1", (-4, 0)), "n": ("pin2", (4, 0))}),
    "ind": (_bumps(), {"p": ("pin1", (-4, 0)), "n": ("pin2", (4, 0))}),
    "diode": ([L((-4, 0), (-0.8, 0)), F((-0.8, -1), (-0.8, 1), (0.8, 0)), L((0.8, -1), (0.8, 1)), L((0.8, 0), (4, 0))],
              {"a": ("pin1", (-4, 0)), "k": ("pin2", (4, 0))}),
    "npn": (_bjt_art("npn"), {"c": ("pin1", (2, 5)), "b": ("pin2", (-3, 0)), "e": ("pin3", (2, -5))}),
    "pnp": (_bjt_art("pnp"), {"e": ("pin3", (2, 5)), "b": ("pin2", (-3, 0)), "c": ("pin1", (2, -5))}),
}
_FIXED = ("vdd", "gnd", "vdc")       # their pin model ignores rotation/flip for these


def _sym_name(cls, rot):
    if cls in ("nfet", "pfet"):
        return "nmos_ee" if cls == "nfet" else "pmos_ee"
    if cls in ("res", "cap", "ind", "diode"):
        return f"{cls}_ee_{'h' if rot in (0, 180) else 'v'}"
    return {"npn": "npn_ee", "pnp": "pnp_ee", "isrc": "isrc_ee", "vdc": "vsrc_ee", "vdd": "vdd_ee", "gnd": "gnd_ee"}[cls]


@lru_cache(maxsize=None)
def _symbol(cls, rot):
    """Symbol with the rotation baked in (flips stay on the Inst). In _ART, circle radii are given in
    tenths of a grid unit (C(0, 0, 25) = radius 2.5 grid)."""
    art, pins = _ART[cls]

    def rp(p):
        return _xf(p, rot, "none")
    pts = [rp(p) for _, p in pins.values()]
    prims = []
    for kind, data in art:
        if kind in ("line", "fill"):
            q = [rp(p) for p in data]
            pts += q
            prims.append((kind, q))
        elif kind == "circle":
            cx, cy, r10, fill = data
            r = r10 / 10.0
            (x, y) = rp((cx, cy))
            pts += [(x - r, y - r), (x + r, y + r)]
            prims.append(("circle", (x, y, r, fill)))
        elif kind == "text":
            x, y, s, size = data
            prims.append(("text", (*rp((x, y)), s, size)))
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)

    def loc(x, y):
        return (round((x - minx) * S, 1), round((maxy - y) * S, 1))
    out = []
    for kind, data in prims:
        if kind in ("line", "fill"):
            out.append((kind, tuple(loc(*p) for p in data)))
        elif kind == "circle":
            x, y, r, fill = data
            out.append(("circle", (*loc(x, y), r * S, fill)))
        else:
            x, y, s, size = data
            out.append(("text", (*loc(x, y), s, size)))
    spins = {role: loc(*rp(p)) for role, (_, p) in pins.items()}
    w, h = round((maxx - minx) * S, 1), round((maxy - miny) * S, 1)
    return Symbol(_sym_name(cls, rot), max(w, 1), max(h, 1), spins, out), (minx, maxx, miny, maxy)


def _classify(row, ctx):
    t = row["type"].strip().lower()
    if t[:1] in ("n", "p") and ("fet" in t or "mos" in t):
        return "nfet" if t[0] == "n" else "pfet"
    if t.startswith("vdd"):
        return "vdd"
    if t.startswith("gnd") or t == "ground":
        return "gnd"
    if t.startswith("port"):
        return "port"
    if t in ("vdc", "vsource", "vsrc", "voltage", "dc", "vac"):
        return "vdc"
    k = ctx.ext_kind(row)
    if k:
        return k
    kind = ctx.kinds.get(row["instance"].lower())
    return {"nmos": "nfet", "pmos": "pfet", "vsrc": "vdc"}.get(kind)


def _netlabel(text, px, py, rot, flip, iid):
    w = max(20, 10 * ((len(text) * 7 + 9) // 10))
    sym = Symbol(f"netlabel_{w}", w, 10, {"t": (0, 10)}, [], label_xy=(2, 0))
    dx, dy = _xf((-1, 0), rot if isinstance(rot, int) else 0, flip)
    if dx < 0:                       # port body to the left of io -> text left of the pin
        return Inst(id=iid, sym=sym, x=px - w, y=py - 10, flipH=True, role="netlabel", net=text, label=text)
    if dy < 0:                       # body below -> text below
        return Inst(id=iid, sym=sym, x=px, y=py, flipV=True, role="netlabel", net=text, label=text)
    return Inst(id=iid, sym=sym, x=px, y=py - 10, role="netlabel", net=text, label=text)


def _px(p):
    return (p[0] * S, -p[1] * S)


def to_schematic(schema: dict, ctx: Ctx, name: str | None = None) -> Schematic:
    """EEschematic JSON (componentInstances + wires, grid y-up) -> shared IR (px, y-down)."""
    sch = Schematic(name=name or ctx.name)
    terms = {}
    comps = (schema or {}).get("componentInstances") or []
    for k, r in enumerate(_rows(comps)):
        cls = _classify(r, ctx)
        nm, rot, flip = r["instance"], r["rotation"], r["flip"]
        ox, oy = r["x"], r["y"]
        iid = f"ee{k}_{nm}"
        if cls is None:
            sch.meta.setdefault("ee_unsupported", []).append(f"{nm}:{r['type']}")
            continue
        if cls == "port":
            terms.setdefault(nm, {})["io"] = (ox, oy)
            text = ctx.orig_net(r["comp"].get("value", nm))
            sch.add(_netlabel(text, ox * S, -oy * S, rot, flip, iid))
            continue
        fixed = cls in _FIXED
        rot_eff = 0 if fixed or not isinstance(rot, int) or rot not in (0, 90, 180, 270) else rot
        fh = (not fixed) and flip == "horizontal"
        fv = (not fixed) and flip == "vertical"
        sym, (minx, maxx, miny, maxy) = _symbol(cls, rot_eff)
        x = round((ox - maxx) * S if fh else (ox + minx) * S, 1)
        y = round((miny - oy) * S if fv else -(oy + maxy) * S, 1)
        tmap = {}
        for role, (tname, p) in _ART[cls][1].items():
            q = (p[0], p[1]) if fixed else _xf(p, rot_eff, flip)
            tmap[tname] = (ox + q[0], oy + q[1])
        terms.setdefault(nm, {}).update(tmap)
        if cls == "vdd":
            inst = Inst(id=iid, sym=sym, x=x, y=y, role="vdd", net=ctx.supply_label, label=ctx.supply_label)
        elif cls == "gnd":
            inst = Inst(id=iid, sym=sym, x=x, y=y, role="gnd", net=ctx.net_back.get("0", "0"), label="")
        else:
            dev = ctx.orig_dev(nm)
            inst = Inst(id=iid, sym=sym, x=x, y=y, flipH=fh, flipV=fv, role="device", dev=dev, label=dev,
                        pin_map={r_: r_ for r_ in sym.pins})
        sch.add(inst)
    nodes, _ = get_device_info(comps, ctx.ext_kind)

    def resolve(loc):
        if not isinstance(loc, dict):
            return None
        prop = loc.get("prop") or {}
        if loc.get("type") == "junction":
            jp = prop.get("junctionPosition") or {}
            try:
                return (float(jp["x"]), float(jp["y"]))
            except (KeyError, TypeError, ValueError):
                return None
        inst, term = str(prop.get("instanceName")), str(prop.get("terminalName"))
        if term in terms.get(inst, {}):
            return terms[inst][term]
        for kk in (f"{term}_{inst}", f"{term}_{inst}".upper()):
            if kk in nodes:
                return nodes[kk][:2]
        return None

    nd = 0
    for w in (schema or {}).get("wires") or []:
        if not isinstance(w, dict):
            continue
        p0 = resolve(w.get("startLocation"))
        if p0 is None:
            sch.meta["ee_unresolved_wires"] = sch.meta.get("ee_unresolved_wires", 0) + 1
            continue
        pts = [p0]
        cx, cy = p0
        for step in w.get("relativePaths") or []:
            try:
                ln = float(step.get("length", 0))
            except (TypeError, ValueError, AttributeError):
                continue
            if step.get("direction") == "h":
                cx += ln
            elif step.get("direction") == "v":
                cy += ln
            else:
                continue
            if (cx, cy) != pts[-1]:
                pts.append((cx, cy))
        if len(pts) >= 2:
            sch.wires.append(Wire(net=str(w.get("netName", "")), pts=[_px(p) for p in pts]))
        end = w.get("endLocation")
        if isinstance(end, dict) and end.get("type") == "junction":
            jp = resolve(end) or pts[-1]
            nd += 1
            sch.dots[f"j{nd}"] = (jp[0] * S, -jp[1] * S, None)
    sch.meta["eeschematic_schema"] = schema
    return sch


# =============================================================================== the agent
class _Budget(Exception):
    pass


CLIENT_SYSTEM = "You are a helpful assistant."    # client path: the original sends no system text (see README)


def _default_call(client, req, kind):
    """One request through an n2s.model client; a provider exception becomes a failed response (never raised)."""
    try:
        return client.complete(req)
    except Exception as e:  # noqa: BLE001
        from ..model.base import ModelResponse  # noqa: PLC0415
        return ModelResponse("", getattr(client, "provider", "?"), getattr(client, "model", ""),
                             error=f"{type(e).__name__}: {str(e)[:300]}")


class _EE:
    def __init__(self, c, model, tag, extend_devices=True, place_prompt="new", max_llm_calls=400,
                 temperature_text=0.5, temperature_image=1.0, max_tokens_text=16000, max_tokens_image=8000,
                 wire_chunk=5, port_offset=PORT_OFFSET, use_cache=True, render_fn=None, client=None, call=None,
                 system=CLIENT_SYSTEM, max_seconds=None):
        if client is not None and model in (None, "", "-"):
            model = getattr(client, "model", "") or "client"
        self.model, self.tag = model, tag
        self.client, self.call, self.system = client, call, system
        self.max_seconds, self.t0 = max_seconds, time.perf_counter()
        self.img_dir = None                       # client path: temp PNG files of the images (removed by run())
        self.ctx = normalize(c, extend_devices)
        self.netlist = self.ctx.netlist
        self.place_prompt = PROMPTS["place_new" if place_prompt == "new" else "place_original"]
        self.max_calls, self.wire_chunk, self.port_offset, self.use_cache = max_llm_calls, wire_chunk, port_offset, use_cache
        self.t_txt, self.t_img, self.mt_txt, self.mt_img = temperature_text, temperature_image, max_tokens_text, max_tokens_image
        self.render_fn = render_fn
        self.k = 0
        self.best = None
        self.info = {"method": "eeschematic", "model": model, "llm_calls": 0, "llm_cached": 0, "llm_failed": 0,
                     "llm_in": 0, "llm_out": 0, "llm_latency": 0.0, "cost_usd": 0.0, "calls_by_step": {},
                     "budget_hit": None, "place_iters": 0, "place_modifications": 0,
                     "place_check_passed": False, "wire_iters": 0, "wire_corrections_applied": 0,
                     "wire_check_passed": False, "check_passed": False, "device_overlaps_initial": None,
                     "json_fallbacks": 0, "json_failures": 0, "errors": [], "render_errors": 0,
                     "unsupported_devices": list(self.ctx.unsupported), "extended_devices": list(self.ctx.extended),
                     "helper_supply": bool(self.ctx.helpers), "extra_rails": list(self.ctx.extra_rails),
                     "stage": "start", "netlist": self.netlist}

    # ------------------------------------------------------------------ plumbing
    def err(self, where, e):
        self.info["errors"].append(f"{where}: {e!r}"[:300])

    def llm(self, prompt, images=None, what=""):
        if self.info["llm_calls"] >= self.max_calls:
            self.info["budget_hit"] = self.info["budget_hit"] or "max_llm_calls"
            raise _Budget(f"max_llm_calls={self.max_calls} reached")
        if self.max_seconds is not None and time.perf_counter() - self.t0 >= self.max_seconds:
            self.info["budget_hit"] = self.info["budget_hit"] or "max_seconds"
            raise _Budget(f"max_seconds={self.max_seconds:g} reached")
        if self.client is not None:
            return self._client_llm(prompt, images, what)
        if images is not None:
            content = [image_part(b) for b in images if b] + [{"type": "text", "text": prompt}]
            temp, mt = self.t_img, self.mt_img
        else:
            content, temp, mt = prompt, self.t_txt, self.mt_txt
        try:
            r = chat(self.model, [{"role": "user", "content": content}], temperature=temp, max_tokens=mt,
                     sample_id=self.k, tag=f"{self.tag}:{what}", use_cache=self.use_cache)
        except Exception:
            self.info["llm_failed"] += 1
            raise
        self.k += 1
        i = self.info
        i["llm_calls"] += 1
        i["calls_by_step"][what] = i["calls_by_step"].get(what, 0) + 1
        i["llm_cached"] += bool(r.get("cached"))
        i["llm_in"] += r["usage"]["in"]
        i["llm_out"] += r["usage"]["out"]
        i["llm_latency"] += 0.0 if r.get("cached") else float(r.get("latency") or 0.0)
        text = r.get("text") or ""
        return text if images is not None else " " + text   # their text helper starts from " "

    def _png(self, data) -> str:
        """Image bytes -> a temp PNG file (one file per distinct content) for a ModelRequest."""
        if self.img_dir is None:
            self.img_dir = Path(tempfile.mkdtemp(prefix="n2s_ee_img_"))
        p = self.img_dir / f"{hashlib.sha256(data).hexdigest()[:20]}.png"
        if not p.exists():
            p.write_bytes(data)
        return str(p)

    def _sample(self) -> int:
        """Sample index of the current call: the call index within this circuit's run, keyed by the circuit (its tag),
        so the circuit-independent requests (the example-image descriptions) are fresh calls for every circuit, as in
        a run of the original pipeline, instead of one circuit's replies replayed for the next."""
        import zlib  # noqa: PLC0415
        return (zlib.crc32(str(self.tag).encode()) % 1_000_000) * 1000 + self.k + 1

    def _client_llm(self, prompt, images, what):
        """Client path (round 6b): the chat call as an n2s.model ModelRequest - the same single user message (text
        and the images, as PNG files), the call index as the sample index (fresh samples within a run, replayed by a
        rerun, like sample_id of the chat path), json_output off (their own parsers read the reply), tag
        'ee_<step>:<tag>'. `call(req, kind)` (the loop's recorder) or the client itself runs it; a failed response
        raises like a failed chat call."""
        from ..model.base import Message, ModelRequest  # noqa: PLC0415
        paths = [self._png(b) for b in images if b] if images is not None else []
        temp, mt = (self.t_img, self.mt_img) if images is not None else (self.t_txt, self.mt_txt)
        req = ModelRequest(system=self.system, messages=[Message("user", prompt, images=paths)], max_tokens=mt,
                           temperature=temp, json_output=False, tag=f"ee_{what}:{self.tag}", sample=self._sample(),
                           meta={"baseline": "eeschematic", "step": what, "call": self.k})
        r = self.call(req, f"ee_{what}") if self.call is not None else _default_call(self.client, req, f"ee_{what}")
        if not r.ok:
            self.info["llm_failed"] += 1
            raise RuntimeError(f"model call failed ({what}): {r.error}")
        self.k += 1
        i = self.info
        u = r.usage or {}
        i["llm_calls"] += 1
        i["calls_by_step"][what] = i["calls_by_step"].get(what, 0) + 1
        i["llm_cached"] += bool(r.cached)
        i["llm_in"] += int(u.get("input_tokens", 0) or 0) + int(u.get("cache_read", 0) or 0) + \
            int(u.get("cache_write", 0) or 0)
        i["llm_out"] += int(u.get("output_tokens", 0) or 0)
        i["llm_latency"] += 0.0 if r.cached else float(r.latency_s or 0.0)
        i["cost_usd"] = round(i["cost_usd"] + float(r.cost_usd or 0.0), 6)    # as Session.finalize sums it
        text = r.text or ""
        return text if images is not None else " " + text   # their text helper starts from " "

    def cleanup(self):
        if self.img_dir is not None:
            shutil.rmtree(self.img_dir, ignore_errors=True)
            self.img_dir = None

    def parse(self, cleaned, raw, where):
        def ok(o):
            return isinstance(o, dict) and isinstance(o.get("componentInstances"), list)
        try:
            o = json.loads(cleaned)
            if ok(o):
                return o, cleaned
        except ValueError:
            pass
        self.info["json_fallbacks"] += 1
        cands = []
        try:
            cands.append(extract_json(raw))
        except Exception:  # noqa: BLE001
            pass
        blocks = re.findall(r"```(?:json|python)?\s*(.*?)```", raw or "", re.S)
        s, e = (raw or "").find("{"), (raw or "").rfind("}")
        texts = blocks + ([raw[s:e + 1]] if 0 <= s < e else [])
        for t in texts:
            t2 = re.sub(r",(\s*[}\]])", r"\1", t)
            for f in (json.loads, ast.literal_eval):
                try:
                    cands.append(f(t2))
                except Exception:  # noqa: BLE001
                    pass
        for o in cands:
            if ok(o):
                return o, json.dumps(o, indent=2)
        self.info["json_failures"] += 1
        self.err(where, "unparsable JSON reply")
        return None, None

    def devinfo(self, schema):
        return get_device_info(schema.get("componentInstances", []), self.ctx.ext_kind)

    def rewire(self, schema):
        nodes, _ = self.devinfo(schema)
        schema["wires"] = connection(*extract_wire_connections(self.netlist, nodes))
        return schema

    def render(self, schema):
        try:
            if self.render_fn is None:
                from ..render import to_png  # noqa: PLC0415
                self.render_fn = to_png
            return self.render_fn(to_schematic(schema, self.ctx))
        except Exception as e:  # noqa: BLE001
            self.info["render_errors"] += 1
            if self.info["render_errors"] == 1:
                self.err("render", e)
            return None

    # ------------------------------------------------------------------ LLM steps (prompts verbatim)
    def step_place(self):
        out = self.llm(_fill(TEMPLATES["place"], {"prompt_for_placing": self.place_prompt,
                                                  "netlist_generated_clean": self.netlist}), what="place")
        return self.parse(extract_code(out), out, "place")

    def step_optimise(self, schema_text, nodes):
        q = _fill(TEMPLATES["optimise_query"], {"user_input": self.netlist, "schema": schema_text})
        output_query = self.llm(q, what="optimise_query")
        chk = _fill(TEMPLATES["optimise_check"], {"prompt_for_optimising": PROMPTS["optimise"], "schema": schema_text,
                                                  "output_query": output_query, "df": _df_str(nodes)})
        out = self.llm(chk, what="optimise")
        return self.parse(extract_code(out), out, "optimise")

    def verify_image(self, image_path):
        ex = self.llm(TEMPLATES["verify_examples"], images=[_image("place_bad.png"), _image("place_good.png")], what="verify_examples")
        return self.llm(_fill(TEMPLATES["verify"], {"correction_output": ex}), images=image_path, what="verify")

    def position_modify_prompt(self, prompt_for_modifying, schema_in, image_path, df_stale):
        schema = copy.deepcopy(schema_in)
        schema["wires"] = []
        sug = _fill(TEMPLATES["modify_suggest"], {"prompt_for_modifying": prompt_for_modifying, "user_input": self.netlist,
                                                  "df": df_stale})
        output_cleaned = extract_code(self.llm(sug, images=image_path, what="modify_suggest"))
        act = _fill(TEMPLATES["modify_action"], {"schema": str(schema), "output_cleaned": output_cleaned})
        out = self.llm(act, what="modify_action")
        return self.parse(extract_code(out), out, "modify")[0]

    def wire_correction(self, violations, circuit_text, image_path, df, areas):
        out = []
        for v in violations:
            # G-D-BAD.png / G-D-GOOD.png are not in the release -> the wiring examples
            ex = self.llm(TEMPLATES["wire_examples_gd"], images=[_image("wiring_bad.png"), _image("wiring_good.png")],
                          what="wire_examples_gd")
            cp = _fill(TEMPLATES["wire_correct"], {"violations_information[i]": v, "df": df, "areas": areas,
                                                   "circuit": circuit_text, "correction_output": ex,
                                                   "prompt_for_wire_correction": PROMPTS["wire_correction"]})
            out.append(extract_code(self.llm(cp, images=image_path, what="wire_correct")))
        return out

    def wire_modify_inloop(self, schema, image_path, error_feedback, df):
        ex = self.llm(TEMPLATES["wire_examples"], images=[_image("wiring_bad.png"), _image("wiring_good.png")], what="wire_examples")
        p = _fill(TEMPLATES["wire_identify"], {"correction_output": ex, "error_feedback": error_feedback, "df": df})
        return extract_code(self.llm(p, images=image_path, what="wire_identify"))

    # ------------------------------------------------------------------ pipeline
    def pipeline(self, max_place_iters, max_wire_iters):
        try:
            schema, text = self.step_place()
        except Exception as e:  # noqa: BLE001
            self.err("place", e)
            return
        if schema is None:
            return
        self.info["stage"] = "place"
        self.best = schema
        try:
            nodes0, _ = self.devinfo(schema)
            opt, _ = self.step_optimise(text, nodes0)
            if opt is not None:
                schema = opt
                self.info["stage"] = "optimise"
        except Exception as e:  # noqa: BLE001
            self.err("optimise", e)
        # ports + deterministic wiring + the +4 shift of flipped FETs
        nodes_o, rows_o = self.devinfo(schema)
        complete = place_port(self.netlist, nodes_o, rows_o, schema, self.port_offset)
        complete = self.rewire(complete)
        df_stale = _df_str(self.devinfo(complete)[0])
        cur = self.rewire(position_modify_shift(complete))
        self.best = cur
        self.info["stage"] = "wired"
        cur = self.placement_loop(cur, max_place_iters, df_stale)
        self.best = cur
        cur = self.wiring_loop(cur, max_wire_iters)
        self.best = cur
        self.info["stage"] = "wiring"

    def placement_loop(self, cur, iters, df_stale):
        image_path = [self.render(cur)]
        for _ in range(iters):
            try:
                verify_message = self.verify_image([i for i in image_path if i])
            except Exception as e:  # noqa: BLE001
                self.err("verify", e)
                break
            self.info["place_iters"] += 1
            if str(extract_code(verify_message)) != "Modify":
                self.info["place_check_passed"] = True
                break
            try:
                new = self.position_modify_prompt(verify_message + PROMPTS["modify"], cur, [i for i in image_path if i], df_stale)
            except Exception as e:  # noqa: BLE001
                self.err("modify", e)
                break
            if new is None:
                continue
            cur = self.rewire(new)
            self.info["place_modifications"] += 1
            self.best = cur
            img = self.render(cur)
            if len(image_path) >= HISTORY:
                image_path.pop(0)
            image_path.append(img)
        self.info["stage"] = "placement_loop"
        return cur

    def wiring_loop(self, cur, iters):
        nodes, rows = self.devinfo(cur)
        nodes_xy = {k: v[:2] for k, v in nodes.items()}
        data = {r["instance"]: (r["x"], r["y"], r["flip"], r["rotation"]) for r in rows}
        comps = sorted({k.split("_", 1)[1] for k in nodes if "_" in k})
        areas = [a for a in (calculate_component_area(nodes_xy, comp, data) for comp in comps) if a is not None]
        start, end = extract_wire_connections(self.netlist, nodes)
        df = _df_str(nodes)
        overlapping = check_segment_device_overlap(cur.get("wires", []), start, end, areas)
        self.info["device_overlaps_initial"] = len(overlapping)
        try:
            img = self.render(cur)
            corr = self.wire_correction(overlapping, json.dumps(cur, indent=2), [img] if img else [], df, areas)
            cur, n = wire_correction_action(corr, cur, self.info["errors"])
            self.info["wire_corrections_applied"] += n
            self.best = cur
        except Exception as e:  # noqa: BLE001
            self.err("wire_correction_initial", e)
            return cur
        bad, good = _image("wiring_bad.png"), _image("wiring_good.png")
        image_path = [bad, good, self.render(cur)]
        for n_it in range(iters):
            if n_it and n_it % self.wire_chunk == 0:          # the authors restarted the 5-round loop
                image_path = [bad, good, image_path[-1]]
            try:
                identified = self.wire_modify_inloop(cur, [i for i in image_path if i], identify_num_seg(cur), df)
            except Exception as e:  # noqa: BLE001
                self.err("wire_identify", e)
                break
            self.info["wire_iters"] += 1
            cleaned = identified.strip("`").replace("```python", "").replace("```", "").strip()
            try:
                found = ast.literal_eval(cleaned)
            except Exception:  # noqa: BLE001
                found = []
            found = list(found) if isinstance(found, (list, tuple)) else ([found] if found else [])
            if not found:
                self.info["wire_check_passed"] = True
                break
            try:
                out = self.wire_correction(found, json.dumps(cur, indent=2), [i for i in image_path if i], df, areas)
            except Exception as e:  # noqa: BLE001
                self.err("wire_correction", e)
                break
            cur, n = wire_correction_action(out, cur, self.info["errors"])
            self.info["wire_corrections_applied"] += n
            self.best = cur
            image_path.append(self.render(cur))
        return cur

    def finish(self, schema):
        """Step 7 (junctions) + source column; deterministic."""
        cur = copy.deepcopy(schema)
        cur.setdefault("wires", [])
        try:
            nodes, _ = self.devinfo(cur)
            start, end = extract_wire_connections(self.netlist, nodes)
            junctions = check_segment_segment_overlap(cur["wires"], start, end)
            cur["wires"] = clean_and_merge_paths(update_wires_to_junctions(cur["wires"], start, end, junctions))
            cur = source_placement(self.netlist, nodes, cur, skip=self.ctx.helpers, errors=self.info["errors"])
            self.info["stage"] = "final"
        except Exception as e:  # noqa: BLE001
            self.err("finish", e)
        return cur


def finish_from_placement(c: Circuit, schema: dict, optimised: bool = True, extend_devices: bool = True,
                          port_offset: int = PORT_OFFSET):
    """LLM-free part of the pipeline for a given (optimised) placement JSON: ports, wiring, +4 shift,
    junctions, source column. Returns (Schematic, final JSON). Used by the offline tests."""
    ee = _EE(c, model="-", tag="offline", extend_devices=extend_devices, port_offset=port_offset)
    nodes, rows = ee.devinfo(schema)
    complete = ee.rewire(place_port(ee.netlist, nodes, rows, schema, port_offset))
    cur = ee.rewire(position_modify_shift(complete)) if optimised else complete
    final = ee.finish(cur)
    return to_schematic(final, ee.ctx), final


def cannot_express(c: Circuit, extend_devices: bool = True) -> list:
    """Devices of ``c`` this pipeline has no model for (round 6b; the arm records them as the baseline's failure
    instead of drawing the circuit without them): kinds outside nFET/pFET/V source (+ the extension kinds when
    ``extend_devices``), and BJTs whose substrate is a real pin (the extension's BJT has c/b/e only; a substrate on
    node 0 is SPICE's default and is netlisted as written). Returns ['<name> (<reason>)', ...]."""
    from .. import railspec  # noqa: PLC0415
    iface = getattr(c, "interface", None)
    out = []
    for d in c.devices:
        if d.kind in ("nmos", "pmos", "vsrc"):
            continue
        if d.kind not in EXT_KINDS:
            out.append(f"{d.name} ({d.kind}: no EEschematic device model)")
        elif not extend_devices:
            out.append(f"{d.name} ({d.kind}: not modelled by the release; extension off)")
        elif d.kind in ("npn", "pnp") and "s" in d.pins and not railspec.default_substrate(d, iface):
            out.append(f"{d.name} ({d.kind}: substrate on net {d.pins['s']!r}; the 3-pin BJT has no substrate pin)")
    return out


def run(c: Circuit, model: str | None, max_place_iters: int = 10, max_wire_iters: int = 20, tag: str = "eesch",
        **opts):
    """EEschematic on circuit ``c`` with LLM ``model``. Returns (Schematic, info). Never raises.
    opts: extend_devices, place_prompt ('new'|'original'), max_llm_calls, temperature_text, temperature_image,
    max_tokens_text, max_tokens_image, wire_chunk, port_offset, use_cache, render_fn; round 6b: client (an
    n2s.model client: every call becomes a ModelRequest instead of llm.chat; model may then be None), call
    ((req, kind) -> ModelResponse, e.g. the engineering loop's recorder), system (client path system text),
    max_seconds (wall-clock guard like max_llm_calls)."""
    try:
        ee = _EE(c, model, tag, **opts)
    except Exception as e:  # noqa: BLE001
        return Schematic(name=c.name), {"method": "eeschematic", "errors": [f"init: {e!r}"[:300]], "llm_calls": 0,
                                        "llm_in": 0, "llm_out": 0, "usage": {"in": 0, "out": 0}, "check_passed": False}
    try:
        ee.pipeline(max_place_iters, max_wire_iters)
    except Exception as e:  # noqa: BLE001
        ee.err("pipeline", e)
    finally:
        ee.cleanup()
    sch = Schematic(name=c.name)
    if ee.best is not None:
        final = ee.finish(ee.best) if ee.info["stage"] not in ("start", "place", "optimise") else ee.best
        try:
            sch = to_schematic(final, ee.ctx)
            ee.info["schema"] = final
        except Exception as e:  # noqa: BLE001
            ee.err("to_schematic", e)
    i = ee.info
    i["check_passed"] = bool(i["place_check_passed"] and i["wire_check_passed"])
    i["usage"] = {"in": i["llm_in"], "out": i["llm_out"]}
    i["n_components"] = len((i.get("schema") or {}).get("componentInstances") or [])
    i["n_wires"] = len(sch.wires)
    return sch, i
