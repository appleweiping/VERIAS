"""Display rule and visibility checks (WP-B; ROUND3_PLAN.md §2.4 parts S==D and V; I1 §4.7).

Display rule "distinguish + legend": for each (kind, model) group the keys equal on every member go to one legend line
'<model> (<kind>): k=v ...'; every other electrical token is shown on the device (line 1 = instance name, lines 2+ in
canonical order model, w, l, nfin, nf, m, mult, others, lines of <= 16 characters, '(+k)' for k hidden layout keys).
Checks V1-V4 and S==D; geometric visibility G1 not hidden, G2 legible (>= 6 px, contrast >= 3:1), G3 text box
(calibrated against draw.io SVG export), G4 owned (<= 40 px, margin >= 4 px), G5 collision-free, G6 on page.

WP0 skeleton: signatures only.
"""
from __future__ import annotations

TEXT_POLICIES = ("topology", "dl")          # round-2 labels | distinguish + legend
CANONICAL_KEY_ORDER = ("model", "w", "l", "nfin", "nf", "m", "mult")
OWN_MAX_PX = 40.0                           # G4 (pre-registered)
OWN_MARGIN_PX = 4.0
MIN_FONT_PX = 6.0                           # G2
MIN_CONTRAST = 3.0
MAX_LINE_CHARS = 16


def legend(c) -> dict:
    """{(kind, model): {key: Canon}} - keys constant over every member of the group."""
    raise NotImplementedError("WP-B: display.legend (I1 §4.7)")


def shown_keys(c) -> dict:
    """{device name: [keys shown on the device]} under the display rule."""
    raise NotImplementedError("WP-B: display.shown_keys (I1 §4.7)")


def render_text(dev, c=None, policy: str = "dl") -> list:
    """Visible text lines of a device cell rendered from its stored data (the S of S == render(D))."""
    raise NotImplementedError("WP-B: display.render_text (I1 §4.7, I7 §3 authority rule)")


def parse_text(lines: list, kind: str, dialect: str = "spice") -> dict:
    """Inverse of render_text: (name, {key: Canon}) parsed from visible lines with the display grammar."""
    raise NotImplementedError("WP-B: display.parse_text (I1 §4.7 V1)")


def check_visible(c, cells) -> list:
    """V1-V4, S==D and G1-G6 over the electrical cells; returns list[verdict.Issue]."""
    raise NotImplementedError("WP-B: display.check_visible (I1 §4.7)")


def text_box(cell, style: dict, geometry) -> tuple | None:
    """(x0, y0, x1, y1) of a cell's text from draw.io label rules; None = not assessable (counted not visible)."""
    raise NotImplementedError("WP-B: display.text_box (I1 §4.7 G3)")


__all__ = ["TEXT_POLICIES", "CANONICAL_KEY_ORDER", "OWN_MAX_PX", "OWN_MARGIN_PX", "MIN_FONT_PX", "MIN_CONTRAST",
           "MAX_LINE_CHARS", "legend", "shown_keys", "render_text", "parse_text", "check_visible", "text_box"]
