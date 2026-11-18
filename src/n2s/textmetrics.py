"""Text extents of xschem's own text rendering (readability step s5, spec C8: the engine reserves the text the xschem
writer actually draws).

Calibrated with xschem 3.4.4 under a virtual X server (cairo text, the font the renders use): `xschem instance_bbox`
of label symbols that carry only one text record, every printable character repeated ten times, at the two text
sizes the house symbols use (0.2: device names and values, ground-marker names; 0.25: net labels, ports, supply
markers). A text record at (tx, ty) with no hcenter / vcenter covers x in [tx, tx + width] and y in [ty, ty + height]
(height 13 at 0.2, 16 at 0.25); xschem mirrors and turns that box with the instance (rot 2 flip 1: up from the anchor).
Widths are the sum of the per-character advances (no kerning: the calibration strings measure within 0.1 of the sum,
e.g. "XM1234" 41, "VDD" 23, "abcdefghij" 52). Other sizes scale linearly from the nearer table.
"""
from __future__ import annotations

# per-character advance at size 0.2 (schematic units)
_W20 = {
    "!": 3, '"': 4, "#": 7, "$": 7, "%": 10, "&": 7, "'": 3, "(": 4, ")": 4, "*": 5, "+": 7, ",": 3, "-": 5, ".": 3,
    "/": 4, "0": 7, "1": 4, "2": 6, "3": 7, "4": 7, "5": 6, "6": 7, "7": 6, "8": 7, "9": 7, ":": 3, ";": 3, "<": 7,
    "=": 7, ">": 7, "?": 5, "A": 7.1, "B": 7, "C": 8, "D": 8, "E": 6, "F": 6, "G": 8, "H": 8, "I": 3, "J": 6, "K": 7,
    "L": 6, "M": 10, "N": 8, "O": 8, "P": 7, "Q": 8, "R": 7, "S": 7, "T": 7, "U": 8, "V": 7.1, "W": 10.1, "X": 7.1,
    "Y": 7, "Z": 7, "[": 4, "]": 4, "^": 5, "_": 5, "a": 6, "b": 6, "c": 6, "d": 6, "e": 6, "f": 4, "g": 6, "h": 6,
    "i": 3, "j": 3.1, "k": 6, "l": 3, "m": 9, "n": 6, "o": 6, "p": 6, "q": 6, "r": 4, "s": 6, "t": 4, "u": 6, "v": 6,
    "w": 9, "x": 6, "y": 6, "z": 6, "|": 4, "~": 7, " ": 3}
# per-character advance at size 0.25
_W25 = {
    "!": 4, '"': 5, "#": 8.1, "$": 8, "%": 13, "&": 9, "'": 4, "(": 5, ")": 5, "*": 7, "+": 9, ",": 4, "-": 6, ".": 4,
    "/": 5, "0": 8, "1": 5, "2": 8, "3": 8, "4": 9, "5": 8, "6": 8, "7": 7, "8": 8, "9": 8, ":": 4, ";": 4, "<": 9,
    "=": 9, ">": 9, "?": 7, "A": 9, "B": 9, "C": 10, "D": 9, "E": 8, "F": 8, "G": 10, "H": 10, "I": 4, "J": 7, "K": 9,
    "L": 7, "M": 12, "N": 10, "O": 10, "P": 8, "Q": 10, "R": 8, "S": 8, "T": 8, "U": 10, "V": 9, "W": 13, "X": 9,
    "Y": 9, "Z": 8, "[": 5, "]": 5, "^": 6, "_": 6.1, "a": 7, "b": 8, "c": 8, "d": 8, "e": 8, "f": 5, "g": 8, "h": 8,
    "i": 3, "j": 3.1, "k": 7.1, "l": 3, "m": 12, "n": 8, "o": 8, "p": 8, "q": 8, "r": 5, "s": 7, "t": 4.1, "u": 8,
    "v": 7.1, "w": 11, "x": 7, "y": 7.1, "z": 7, "|": 5, "~": 9, " ": 4}
_WIDE = {0.2: 10.0, 0.25: 13.0}           # an unknown character counts as the widest one
_H = {0.2: 13.0, 0.25: 16.0}              # line height


def text_extent(text, size: float = 0.2) -> tuple[float, float]:
    """(width, height) of `text` drawn by xschem at text size `size` (several lines: the widest, stacked)."""
    size = float(size or 0.2)
    base = 0.25 if abs(size - 0.25) < abs(size - 0.2) else 0.2
    table = _W25 if base == 0.25 else _W20
    k = size / base
    rows = str(text or "").split("\n")
    w = max(sum(table.get(ch, _WIDE[base]) for ch in r) for r in rows) * k
    return float(w), float(len(rows) * _H[base] * k)


def text_box(text, tx: float, ty: float, size: float = 0.2, hcenter: bool = False, vcenter: bool = False,
             flip: bool = False) -> tuple:
    """Box (x0, y0, x1, y1) of a text record at (tx, ty) in its symbol's own coordinates (before the instance
    transform). `flip`: the record's own flip (the text extends to the left of its anchor)."""
    w, h = text_extent(text, size)
    if hcenter:
        x0, x1 = tx - w / 2.0, tx + w / 2.0
    elif flip:
        x0, x1 = tx - w, tx
    else:
        x0, x1 = tx, tx + w
    y0, y1 = (ty - h / 2.0, ty + h / 2.0) if vcenter else (ty, ty + h)
    return (x0, y0, x1, y1)
