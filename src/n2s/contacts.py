"""Contact audit of drawings from external routers (WP-F; I5 §5.4.8; plan §2.5 #20: metrics.py re-exports it).

contact_audit(sch, c=None) -> {t_contact, pin_touch, overlap, pin_coincide, by_origin}. Ported from
fx_elk_diag.diagnose. An end-on-segment event between collinear segments counts once as an overlap, not as a
T-contact; proper crossings are not contacts.

WP0 skeleton: signature only.
"""
from __future__ import annotations

KEYS = ("t_contact", "pin_touch", "overlap", "pin_coincide", "by_origin")


def contact_audit(sch, c=None) -> dict:
    raise NotImplementedError("WP-F: contacts.contact_audit (I5 §5.4.8)")


__all__ = ["KEYS", "contact_audit"]
