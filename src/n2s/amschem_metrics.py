"""AMSchem's readability metrics (arXiv:2611.12333, Eq. 14-16), computed on our Drawing IR for every method alike.

AMSchem's definitions, and how each is computed here:
  * Valid: connectivity preserved, schema / legal references, wiring rules, renders, and no wire crossing an unrelated
    device body. Here: the arm's own gate verdict (xschem save / reopen / netlist, name-bound compare + isomorphism:
    `deliverable`) AND R_overlap == 0 (`valid_amschem`). Schema, references and rendering are implied by a
    deliverable xschem file.
  * R_overlap: the number of wire crossings through unrelated device bodies. Here: the drawcheck findings
    `wire_through_device` of severity warning (a segment through a device box inset by 0.15 grid, the wire's net on
    none of the device's pins).
  * S_cross = 1 - |C - C*| / max(1, C, C*), S_bend likewise, with C the non-connective wire crossings
    (drawcheck.crossing_points: segments of different nets crossing) and B the Manhattan bends
    (drawcheck.bend_points), of the candidate S and the reference S*.
  * S_rel: over the comparable pairs P of matched instances (matched by netlist instance id), the share whose
    relative relation (left / right / above / below) equals the reference's. A pair's relation is read from the device
    centres along the dominant axis of their displacement (|dx| >= |dy|: left / right). A pair whose reference centres
    coincide (no relation) is not comparable.
  * S_orient: over the matched instances, the share whose orientation (rotation and mirroring) equals the
    reference's. Our drawings and the references use different symbol libraries, so orientation is compared through
    the symbol-independent pin-geometry descriptor (n2s.drawing.orientation_descriptor: MOS drain direction and gate
    side; BJT collector direction and base side; a two-terminal part's axis and, for polar parts, which pin leads).
    Opaque blocks are oriented by the side of their first pin and the turning sense of their first three pins.
    Instances without a descriptor in the reference are not counted.
  * Dataset level: an invalid output scores 0 on S_cross, S_bend, S_rel and S_orient (`aggregate`).

Not specified by AMSchem and fixed here, so the same rule scores every method: comparable pairs = every pair of matched
instances; ties |dx| == |dy| read as left / right; orientation through pin geometry rather than symbol rotation.

    scores(cand, ref, deliverable=True, dmap=None) -> dict   (ref None: reference-free counts only)
    aggregate(rows, key) -> {"n", "valid", <metric>: mean with invalid = 0}
"""
from __future__ import annotations

from .drawcheck import bend_points, check, crossing_points
from .drawing import Drawing, orientation_descriptor

S_KEYS = ("S_cross", "S_bend", "S_rel", "S_orient")


def s_count(x: int, x_ref: int) -> float:
    return 1.0 - abs(x - x_ref) / max(1, x, x_ref)


def _relation(a, b, eps: float = 1e-6):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if max(abs(dx), abs(dy)) <= eps:
        return None
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "below" if dy > 0 else "above"            # y grows downwards in every drawing of the IR


def block_descriptor(dev) -> dict:
    """Orientation of an opaque block from its pins p0, p1, p2 (netlist order): the side of p0 relative to the pin
    centroid and the turning sense p0 -> p1 -> p2 (mirroring flips it)."""
    pins = [dev.pins[k] for k in sorted(dev.pins, key=lambda r: (len(r), r))]
    if len(pins) < 2:
        return {}
    cx = sum(p.x for p in pins) / len(pins)
    cy = sum(p.y for p in pins) / len(pins)
    p0 = pins[0]
    side = _relation((cx, cy), (p0.x, p0.y))
    out = {"p0": side}
    if len(pins) >= 3:
        a, b = pins[1], pins[2]
        cr = (a.x - p0.x) * (b.y - p0.y) - (a.y - p0.y) * (b.x - p0.x)
        out["turn"] = "cw" if cr > 0 else ("ccw" if cr < 0 else None)
    return out


def descriptor(dev) -> dict:
    d = orientation_descriptor(dev)
    return d if d else block_descriptor(dev)


def r_overlap(d: Drawing) -> int:
    return sum(1 for f in check(d) if f.get("code") == "wire_through_device" and f.get("severity") == "warning")


def scores(cand: Drawing, ref: Drawing | None, deliverable: bool = True, dmap: dict | None = None) -> dict:
    if ref is None:                  # a reference-free pair (benchmark B3): the absolute counts, no S_* score
        cx, cb, ov = len(crossing_points(cand)), len(bend_points(cand)), r_overlap(cand)
        return {"deliverable": bool(deliverable), "R_overlap": ov, "valid_amschem": bool(deliverable) and ov == 0,
                "crossings": cx, "crossings_ref": None, "bends": cb, "bends_ref": None,
                **{k: None for k in S_KEYS}, "n_pairs": 0, "n_orient": 0, "n_matched": 0, "n_ref": None}
    dmap = dmap or {n: n for n in cand.devices if n in ref.devices}
    common = [(c, r) for c, r in dmap.items() if c in cand.devices and r in ref.devices]
    cc = {c: cand.devices[c].center() for c, _ in common}
    rc = {r: ref.devices[r].center() for _, r in common}
    n_pairs = agree = 0
    for i in range(len(common)):
        for j in range(i + 1, len(common)):
            (ci, ri), (cj, rj) = common[i], common[j]
            want = _relation(rc[ri], rc[rj])
            if want is None:
                continue
            n_pairs += 1
            agree += _relation(cc[ci], cc[cj]) == want
    n_or = agree_or = 0
    for c, r in common:
        dr = descriptor(ref.devices[r])
        if not dr:
            continue
        n_or += 1
        agree_or += descriptor(cand.devices[c]) == dr
    cx, rx = len(crossing_points(cand)), len(crossing_points(ref))
    cb, rb = len(bend_points(cand)), len(bend_points(ref))
    ov = r_overlap(cand)
    return {"deliverable": bool(deliverable), "R_overlap": ov, "valid_amschem": bool(deliverable) and ov == 0,
            "crossings": cx, "crossings_ref": rx, "bends": cb, "bends_ref": rb,
            "S_cross": s_count(cx, rx), "S_bend": s_count(cb, rb),
            "n_pairs": n_pairs, "S_rel": agree / n_pairs if n_pairs else None,
            "n_orient": n_or, "S_orient": agree_or / n_or if n_or else None,
            "n_matched": len(common), "n_ref": len(ref.devices)}


def aggregate(rows: list, valid_key: str = "valid_amschem") -> dict:
    """Dataset-level means as AMSchem reports them: an invalid output (or a failed run: row None) counts 0 on every
    S metric; R_overlap is averaged over the rendered (non-None) outputs."""
    n = len(rows)
    out = {"n": n, "valid": sum(1 for r in rows if r and r.get(valid_key)) / n if n else None}
    for k in S_KEYS:
        vals = [(r.get(k) or 0.0) if (r and r.get(valid_key)) else 0.0 for r in rows]
        out[k] = sum(vals) / n if n else None
    ov = [r["R_overlap"] for r in rows if r]
    out["R_overlap"] = sum(ov) / len(ov) if ov else None
    return out
