"""Method-independent evaluations that do not reuse our structure-recognition rules.

1. Visual round-trip ("can the picture be read back?"): a VLM sees ONLY the rendered image and writes a
   SPICE netlist; we compare it with the input netlist (bulk-agnostic exact match, GED similarity, pin F1).
   This mirrors the image->netlist task of Masala-CHAI / AMSNet / Image2Net.
2. Blind pairwise preference: a VLM judge sees two renderings of the same netlist (A/B, both orders) and
   picks the more readable, more conventional drawing; position bias is cancelled by evaluating both orders.
"""
from __future__ import annotations

import random
import re

from .graph import connection_f1, equivalent, ged_similarity
from .llm import chat, extract_json, image_part
from .netlist import Circuit, parse_netlist

READ_PROMPT = """This image is a transistor-level circuit schematic. Write its SPICE netlist.
Rules: one line per device using the device names printed in the drawing; MOSFET lines as `NAME drain gate source bulk NMOS|PMOS`
(if the bulk terminal is not drawn, repeat the source node); BJTs `NAME collector base emitter NPN|PNP`; R/C/L/D/V/I as usual.
Name nodes by the labels/ports shown in the drawing (supply and ground by their symbol labels, ground = 0); invent names
like n1, n2 for unlabeled nodes. Two wires that cross without a dot are NOT connected. Output only the netlist inside ```spice``` fences."""


def visual_roundtrip(png: bytes, c: Circuit, model: str = "gpt-6-astra", tag="vrt", sample_id=0):
    r = chat(model, [{"role": "user", "content": [{"type": "text", "text": READ_PROMPT}, image_part(png)]}],
             temperature=0.0, max_tokens=8000, tag=tag, sample_id=sample_id)
    txt = r["text"]
    m = re.search(r"```(?:spice)?\s*(.*?)```", txt, re.S)
    body = m.group(1) if m else txt
    try:
        rc = parse_netlist(body, name="read")
    except Exception:  # noqa: BLE001
        rc = Circuit(name="read", devices=[])
    out = {"vrt_model": model, "vrt_n_read": len(rc.devices), "vrt_in": r["usage"]["in"], "vrt_out": r["usage"]["out"]}
    if not rc.devices:
        out.update(vrt_exact=False, vrt_ged=0.0, vrt_f1=0.0)
        return out
    out["vrt_exact"] = equivalent(c, rc, "nobulk")
    out["vrt_ged"] = 100.0 if out["vrt_exact"] else ged_similarity(c, rc, "nobulk")
    out["vrt_f1"] = 1.0 if out["vrt_exact"] else connection_f1(c, rc, "nobulk")
    return out


JUDGE_PROMPT = """You are an experienced analog IC designer. Drawings A and B show the SAME circuit.
Which drawing would you rather use in a textbook or a design review? Use your own judgement of readability.
Ignore differences in symbol artwork. Reply with JSON only: {"winner": "A" | "B" | "tie", "reason": "<one sentence>"}"""


def pairwise(png_a: bytes, png_b: bytes, model: str, tag="judge", sample_id=0):
    content = [{"type": "text", "text": JUDGE_PROMPT + "\n\nDrawing A:"}, image_part(png_a),
               {"type": "text", "text": "Drawing B:"}, image_part(png_b)]
    r = chat(model, [{"role": "user", "content": content}], temperature=0.0, max_tokens=600, tag=tag, sample_id=sample_id)
    try:
        w = str(extract_json(r["text"]).get("winner", "tie")).strip().upper()
    except Exception:  # noqa: BLE001
        w = "TIE"
    return {"A": "A", "B": "B"}.get(w, "tie"), r["usage"]


def preference(png_x: bytes, png_y: bytes, model: str, tag="judge"):
    """Both orders. Returns score for X in {1 (win), 0.5 (tie/inconsistent), 0 (loss)} and the raw votes."""
    v1, _ = pairwise(png_x, png_y, model, tag=tag, sample_id=0)       # X is A
    v2, _ = pairwise(png_y, png_x, model, tag=tag, sample_id=1)       # X is B
    x1 = 1.0 if v1 == "A" else 0.0 if v1 == "B" else 0.5
    x2 = 1.0 if v2 == "B" else 0.0 if v2 == "A" else 0.5
    return (x1 + x2) / 2, (v1, v2)
