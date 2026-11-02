"""Display rule and visibility checks (WP-B; ROUND3_PLAN.md §2.4 parts S==D and V; I1 §4.7).

DISPLAY RULE "distinguish + legend" (policy 'dl'; 'topology' = round-2 labels, name only; 'all' = every key on the
device, used when no circuit context is given):
  * device text: line 1 = instance name; lines 2+ = the remaining tokens in canonical order (model, value, w, l, nfin,
    nf, m, mult, others A-Z), packed into lines of <= 16 characters; '(+k)' when k layout keys (ad as pd ps nrd nrs
    sa sb sd sca scb scc) are hidden. Values in SPICE units (spice.numbers.format_eng), expressions as written
    (whitespace removed), identifiers as written.
  * single-valued kinds (R C L V I E G F H, K, generic boxes) show every key on the device: the value bare ('1k',
    'DC 0 AC 1 SIN(0,1,1k)', F/H '2·I(Vsense)'), a model as 'model=<name>'.
  * other kinds (MOS, BJT, diode, subcircuit instances): a key goes to the LEGEND iff it has one canonical value on
    every device of the same FAMILY (MOS = nmos+pmos, BJT = npn+pnp, else the kind), an absent key counting as its
    per-kind default. Legend lines are grouped per (kind, model): '<model> (<kind>): k=v ...'.
    Refinement of I1 §4.7 (which groups by (kind, model) only), forced by test_I1_contract_r3.py E: in the ALIGN
    5T OTA, m (8/16/16 on nmos, 4/4 on pmos) must be on EVERY device, because it tells MOS apart across polarity.
  * the model token is on the device iff the kind has more than one model in the drawing (absent counts as one) or
    kind_source == 'heuristic'; otherwise it is the legend line's header. Footer line: LEGEND_FOOTER.
  * parse_text is the inverse (display grammar). S==D holds iff parse(visible) == parse(render(D)) - semantic, so a
    benign re-spelling ('1000' for '1k', <div>/&nbsp; wrapping) is accepted and a typed literal ('R2 5k' on one line,
    '3k' over stored 2k) is not.

GEOMETRIC VISIBILITY (per text LINE that carries an attribute; I1 §4.7 table, thresholds pre-registered):
  G1 not hidden  cell and ancestors visible, no noLabel=1, fontColor not none/transparent, textOpacity > 0,
                 opacity > 0, no display:none / visibility:hidden / color:transparent in the HTML, on page 1
  G2 legible     effective font size >= 6 px; WCAG contrast of the (opacity-blended) font colour against the
                 background (labelBackgroundColor, else the page background, else white) >= 3:1
  G3 text box    draw.io label rules (labelPosition, verticalLabelPosition, align, verticalAlign, spacing*, offset,
                 parent-relative geometry); width = chars x 0.6 x font size, height = lines x 1.2 x font size;
                 rotation 90/270 or horizontal=0 swaps the box, any other rotation is not assessable (not visible)
  G4 owned       device text: distance to its own symbol body <= 40 px and (nearest other body - own) >= 4 px
  G5 collision   the line box (shrunk by 1 px) meets no wire segment, no other symbol body, no other text line
  G6 on page     inside the page bounds when the diagram has page="1"
Duplicate style keys: draw.io takes the last value; for G1/G2 this check takes the LEAST visible of the values, so a
conflicting duplicate is never counted visible on the strength of the later one (conservative claim).

SCENE CONTRACT (input of check_visible / visibility_report): `Scene(texts, bodies, wires, page_bounds, background)`
with `TextCell`s (id, role, dev, lines, html, style, geom absolute (x, y, w, h), offset, visible chain, page, body).
`scene_from_drawio(xml)` is the reference adapter (mxfile/mxGraphModel, compressed diagrams, <object>/<UserObject>,
placeholders, parent-relative geometry, visibility chains, pages); the draw.io reader (WP-D) may attach it as
`sch.meta['scene']` for pipeline.evaluate (WP-K).
"""
from __future__ import annotations

import base64
import html as _html
import math
import re
import urllib.parse
import zlib
from dataclasses import dataclass, field

from . import semantics as S
from .semantics import Canon
from .spice.numbers import CASE_SENSITIVE, classify
from .verdict import make_issue

TEXT_POLICIES = ("topology", "dl", "all")   # round-2 labels | distinguish + legend | everything on the device
CANONICAL_KEY_ORDER = ("model", "value", "w", "l", "nfin", "nf", "m", "mult")
OWN_MAX_PX = 40.0                           # G4 (pre-registered)
OWN_MARGIN_PX = 4.0
MIN_FONT_PX = 6.0                           # G2
MIN_CONTRAST = 3.0
MAX_LINE_CHARS = 16
DEFAULT_FONT_PX = 11.0                      # draw.io mxConstants.DEFAULT_FONTSIZE
CHAR_W = 0.6                                # G3 estimator: width = chars x 0.6 x font size
# round 7 (generality review): Arial / Helvetica advance widths (1/1000 em, the standard AFM metrics) for ASCII 32-126.
# The per-line checks (check_lines: G4-G6) take a line's width as the larger of the pre-registered estimate
# (chars x 0.6) and this sum, so a box never shrinks: capitals are wider than 0.6 em (M 0.83, W 0.94, D 0.72) and a wire
# through 'M7_DUMMY' passed the G5 check unseen. text_box / the G3 estimator itself stay as pre-registered (the
# writer's label boxes, realize._label_box, are equal to it).
_ARIAL_W = dict(zip(
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~",
    (278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
     556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667,
     556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556,
     556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722,
     500, 500, 500, 334, 260, 334, 584)))


def text_width_em(line: str) -> float:
    """Width of one line in em: max(chars x CHAR_W, the Arial advance widths) (unknown characters: 0.6 em)."""
    return max(len(line) * CHAR_W, sum(_ARIAL_W.get(ch, 600) for ch in line) / 1000.0)
LINE_H = 1.2                                #               height = lines x 1.2 x font size
COLLISION_TOL_PX = 1.0                      # G5
LEGEND_FOOTER = "values: SPICE units (m = 1e-3, Meg = 1e6)"
VALUE_KINDS = frozenset({"res", "cap", "ind", "vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs", "coupling", "generic"})
FAMILY = {"nmos": "mos", "pmos": "mos", "npn": "bjt", "pnp": "bjt"}
TEXT_ROLES = frozenset({"netlabel", "annot", "legend", "directives", "header", "alias", "text"})
ATTR_TEXT_ROLES = frozenset({"device", "legend", "directives"})
DOT = "·"                              # F/H value: '2·I(Vsense)'


# ================================================================================================ display plan
def _dialect(c, dialect=None):
    return dialect or getattr(c, "dialect", None) or "spice"


def _fold(s, dialect):
    return s if dialect in CASE_SENSITIVE else s.lower()


def _order(keys):
    rank = {k: i for i, k in enumerate(CANONICAL_KEY_ORDER)}
    return sorted(keys, key=lambda k: (rank.get(k, len(rank)), k))


def _default(kind, key):
    return {**S.DEFAULTS.get("*", {}), **S.DEFAULTS.get(kind, {})}.get(key)


@dataclass
class Plan:
    """What every device shows under a policy (computed once per circuit)."""
    policy: str
    dialect: str
    model: dict = field(default_factory=dict)       # dev -> Canon | None
    params: dict = field(default_factory=dict)      # dev -> {key: Canon} displayable (no layout keys)
    hidden: dict = field(default_factory=dict)      # dev -> number of hidden layout keys
    refs: dict = field(default_factory=dict)        # dev -> raw refs
    kind: dict = field(default_factory=dict)        # dev -> kind
    shown: dict = field(default_factory=dict)       # dev -> [keys on the device] ('model' included)
    group: dict = field(default_factory=dict)       # dev -> (kind, model label | None)
    legend: dict = field(default_factory=dict)      # (kind, model label | None) -> {key: Canon}
    legend_model: dict = field(default_factory=dict)  # (kind, model label | None) -> Canon | None
    size_text: bool = False                         # round 7 (generality): plain-number w / l shown as written
    bare_colon: bool = True                         # round 7 (generality): False = a key-less legend line has no ':'


# round 7 (generality): w / l written as a plain number carry the deck's own length unit (sky130 decks give W=0.515
# in micrometres, the PDK models scale by 1e-6); SPICE units would show 'w=515m', which reads as millimetres
SIZE_TEXT_KEYS = frozenset({"w", "l"})
_PLAIN_NUMBER = re.compile(r"[+-]?(?:\d+\.\d*|\.\d+|\d+)")


# round 7 (generality, Repr.quiet_cards): `.model` type word -> the device kind it declares
CARD_KIND = {"nmos": "nmos", "pmos": "pmos", "npn": "npn", "pnp": "pnp", "r": "res", "res": "res", "c": "cap",
             "cap": "cap", "l": "ind", "ind": "ind", "d": "diode"}


def type_only_cards(c) -> dict:
    """{model name: type} of the circuit's type-only `.model` cards (no parameter, no level: `.model sg13_lv_nmos nmos`,
    the PDK converter's polarity cards) whose type declares the kind of every device of that model (>= 1 device).
    Such a card says nothing the drawing does not show: each of those devices shows its model (on the device or as its
    legend line's header) and its kind (the symbol). Round 7 (generality, Repr.quiet_cards): such cards are carried
    by the devices (attribute n2s_model_type) instead of a directives box line."""
    out = {}
    for name, m in (getattr(c, "models", None) or {}).items():
        if getattr(m, "params_raw", None) or getattr(m, "params", None) or getattr(m, "level", None) is not None:
            continue
        kind = CARD_KIND.get(str(getattr(m, "type", "") or "").lower())
        users = [d for d in c.devices if str(getattr(d.model, "text", d.model) or "").strip().lower()
                 == str(name).lower()]
        if kind and users and all(d.kind == kind for d in users):
            out[str(name)] = str(m.type)
    return out


def shown_value(key, val: Canon, size_text: bool = False) -> str:
    """One value as the drawing shows it: S.display_value, except (size_text) a w / l written as a plain number,
    which is shown as written (the display grammar reads both spellings as the same number)."""
    if size_text and key in SIZE_TEXT_KEYS and val.kind == "num" and val.value is not None:
        t = (val.text or "").strip()
        if _PLAIN_NUMBER.fullmatch(t):
            return t
    return S.display_value(val)


def display_plan(c, policy: str = "dl", dialect: str | None = None, *, size_text: bool = False,
                 bare_colon: bool = True) -> Plan:
    if policy not in TEXT_POLICIES:
        raise ValueError(f"unknown text policy {policy!r}; known {TEXT_POLICIES}")
    d0 = _dialect(c, dialect)
    p = Plan(policy, d0, size_text=size_text, bare_colon=bare_colon)
    for dev in c.devices:
        d = getattr(dev, "dialect", None) or d0
        prm = S.canon_params(dev, d, c=c)
        # A flat drawing has no instance-local parameter namespace. Render the effective bound value while the
        # IR retains its original expression/scope; otherwise two different instances could both display p1.
        bound_keys = S.specialized_param_keys(dev)
        prm = {k: Canon("num", str(v.value), v.value, v.scope, d)
               if k in bound_keys and v.value is not None and v.kind != "src" else v for k, v in prm.items()}
        p.kind[dev.name] = dev.kind
        p.model[dev.name] = S.canon_model(getattr(dev, "model", None), dev.kind, d)
        p.params[dev.name] = {k: v for k, v in prm.items() if k not in S.LAYOUT_KEYS}
        p.hidden[dev.name] = sum(1 for k in prm if k in S.LAYOUT_KEYS) + \
            sum(len(r) for r in S.pin_records(dev, d).values())
        p.refs[dev.name] = S.raw_refs(dev)
        m = p.model[dev.name]
        p.group[dev.name] = (dev.kind, m.label if m is not None else None)
    if policy == "topology":
        p.shown = {n: [] for n in p.kind}
        return p
    models_per_kind = {}
    for n, k in p.kind.items():
        models_per_kind.setdefault(k, set()).add(p.group[n][1])
    heur = {dev.name for dev in c.devices if getattr(dev, "kind_source", "") == "heuristic"}
    legend_keys = {}                                   # family -> {key: Canon}
    if policy == "dl":
        fams = {}
        for n, k in p.kind.items():
            if k not in VALUE_KINDS:
                fams.setdefault(FAMILY.get(k, k), []).append(n)
        for fam, names in fams.items():
            keys = set().union(*(p.params[n] for n in names))
            const = {}
            for key in keys:
                vals = [p.params[n].get(key, _default(p.kind[n], key)) for n in names]
                if all(v is not None for v in vals) and all(v == vals[0] for v in vals[1:]):
                    const[key] = next(p.params[n][key] for n in names if key in p.params[n])
            legend_keys[fam] = const
    for n, k in p.kind.items():
        fam = FAMILY.get(k, k)
        in_legend = legend_keys.get(fam, {}) if (policy == "dl" and k not in VALUE_KINDS) else {}
        keys = [key for key in p.params[n] if key not in in_legend]
        show_model = p.model[n] is not None and (policy == "all" or k in VALUE_KINDS or len(models_per_kind[k]) > 1
                                                 or n in heur)
        p.shown[n] = _order((["model"] if show_model else []) + keys)
        if policy == "dl" and k not in VALUE_KINDS:
            g = p.group[n]
            if in_legend or (p.model[n] is not None and not show_model):
                p.legend.setdefault(g, {}).update({key: v for key, v in in_legend.items() if key in p.params[n]})
                p.legend_model[g] = p.model[n]
    return p


def legend(c, dialect: str | None = None) -> dict:
    """{(kind, model text | None): {key: Canon}} - the legend lines of the drawing (family-constant keys; a line also
    exists, possibly empty, when the model is not shown on the device)."""
    p = display_plan(c, "dl", dialect)
    return {(g[0], p.legend_model[g].text if p.legend_model.get(g) is not None else None): dict(v)
            for g, v in p.legend.items()}


def shown_keys(c, policy: str = "dl", dialect: str | None = None) -> dict:
    """{device name: [keys shown on the device]} under the display rule ('model' included when shown)."""
    return {n: list(v) for n, v in display_plan(c, policy, dialect).shown.items()}


# ================================================================================================ rendering
def _token(key, val: Canon, kind: str, refs: dict, size_text: bool = False) -> str:
    v = shown_value(key, val, size_text)
    if key == "model":
        return f"model={val.text.strip()}" if kind in VALUE_KINDS else val.text.strip()
    if key == "value" and kind in VALUE_KINDS:
        if kind in ("cccs", "ccvs") and refs.get("ctrl"):
            return f"{v}{DOT}I({refs['ctrl']})"
        return v
    if key == "k" and kind == "coupling":
        return v
    return f"{key}={v}"


def _pack(tokens: list) -> list:
    lines, cur = [], ""
    for t in tokens:
        if not cur:
            cur = t
        elif len(cur) + 1 + len(t) <= MAX_LINE_CHARS:
            cur += " " + t
        else:
            lines.append(cur)
            cur = t
    if cur:
        lines.append(cur)
    return lines


def _device_tokens(name: str, p: Plan) -> list:
    kind, refs = p.kind[name], p.refs[name]
    toks = []
    for key in p.shown.get(name, []):
        if key == "model":
            toks.append(_token("model", p.model[name], kind, refs))
        else:
            toks.append(_token(key, p.params[name][key], kind, refs, p.size_text))
    if kind in ("cccs", "ccvs") and refs.get("ctrl") and "value" not in p.shown.get(name, []):
        toks.append(f"I({refs['ctrl']})")
    if kind == "coupling" and refs.get("l"):
        toks.append(",".join(refs["l"]))
    if p.hidden.get(name) and p.policy != "topology":
        toks.append(f"(+{p.hidden[name]})")
    return toks


def render_text(dev, c=None, policy: str = "dl", plan: Plan | None = None, dialect: str | None = None) -> list:
    """Visible text lines of a device cell rendered from its stored data (the S of S == render(D)). Without a
    circuit (c None) the 'dl' policy has no legend and behaves as 'all'."""
    if plan is None:
        if c is None:
            from .netlist import Circuit
            c = Circuit(name="_one", devices=[dev], dialect=dialect)
            policy = "all" if policy == "dl" else policy
        plan = display_plan(c, policy, dialect)
    if dev.name not in plan.kind:
        raise KeyError(f"{dev.name} is not a device of the planned circuit")
    if plan.policy == "topology":
        return [dev.name]
    return [dev.name] + _pack([x for t in _device_tokens(dev.name, plan) for x in t.split(" ")])


def legend_lines(c, plan: Plan | None = None, dialect: str | None = None) -> list:
    """Lines of the legend cell ('<model> (<kind>): k=v ...' per group, then LEGEND_FOOTER); [] without legend."""
    p = plan or display_plan(c, "dl", dialect)
    out = []
    for g in sorted(p.legend, key=lambda g: (g[0], g[1] or "")):
        m = p.legend_model.get(g)
        toks = [f"{k}={shown_value(k, p.legend[g][k], p.size_text)}" for k in _order(p.legend[g])]
        # round 7 (generality): without keys the line names the model only ('sg13_lv_nmos (nmos)'), no bare colon
        colon = ":" if toks or p.bare_colon else ""
        out.append(((m.text.strip() + " ") if m is not None else "") + f"({g[0]}){colon}" + ("" if not toks else " " + " ".join(toks)))
    return out + [LEGEND_FOOTER] if out else []


# ================================================================================================ parsing (display grammar)
_F_RE = re.compile(r"^(.*?)[" + DOT + r"*]?I\(([^)]+)\)$")
# round 7 (generality): a legend line without keys may omit the colon ('sg13_lv_nmos (nmos)'; Repr.quiet_cards)
_LEG_RE = re.compile(r"^(?:(\S+)\s+)?\(([A-Za-z][\w:]*)\)(?::\s*(.*)|\s*)$")
_HIDDEN_RE = re.compile(r"^\(\+(\d+)\)$")


def _dcanon(text: str, dialect: str) -> Canon:
    """A value in the display grammar: numbers in SPICE units, expressions/identifiers with the source case rule."""
    st, v, _ = classify(text, "spice")
    if st == "num":
        return Canon("num", text, v, None, dialect)
    if st == "ambiguous":
        return Canon("text", text, None, None, dialect)
    return Canon("expr", text, None, None, dialect)


def parse_text(lines: list, kind: str, dialect: str = "spice") -> dict:
    """Inverse of render_text with the display grammar. Returns {'name': str | None, 'model': Canon | None,
    'params': {key: Canon}, 'refs': {...}, 'hidden': int, 'errors': [str]}; `name` is case folded per dialect."""
    lines = [ln for ln in (str(x).strip() for x in lines) if ln]
    res = {"name": None, "model": None, "params": {}, "refs": {}, "hidden": 0, "errors": []}
    if not lines:
        res["errors"].append("no text")
        return res
    first = lines[0].split()
    if len(first) != 1:
        res["errors"].append(f"line 1 is not a single instance name: {lines[0]!r}")
    else:
        res["name"] = _fold(first[0], dialect)
    bare = []
    for tok in " ".join(lines[1:]).split():
        h = _HIDDEN_RE.match(tok)
        if h:
            res["hidden"] += int(h.group(1))
        elif "=" in tok and not tok.startswith(("{", "'", '"')):
            k, v = tok.split("=", 1)
            k = k.strip().lower()
            if k == "model":
                res["model"] = Canon("id", v, None, None, dialect)
            elif k in res["params"]:
                res["errors"].append(f"duplicate key {k}")
            else:
                res["params"][k] = _dcanon(v, dialect)
        else:
            bare.append(tok)
    if kind in ("vsrc", "isrc"):
        if bare:
            res["params"]["value"] = S.canon_source(" ".join(bare), "spice")
    elif kind in ("cccs", "ccvs"):
        for tok in bare:
            m = _F_RE.match(tok)
            if m:
                res["refs"]["ctrl"] = _fold(m.group(2), dialect)
                if m.group(1):
                    res["params"]["value"] = _dcanon(m.group(1), dialect)
            elif "value" not in res["params"]:
                res["params"]["value"] = _dcanon(tok, dialect)
            else:
                res["errors"].append(f"extra token {tok!r}")
    elif kind == "coupling":
        for tok in bare:
            if "," in tok:
                res["refs"]["l"] = tuple(sorted(_fold(x, dialect) for x in tok.split(",") if x))
            elif "k" not in res["params"]:
                res["params"]["k"] = _dcanon(tok, dialect)
            else:
                res["errors"].append(f"extra token {tok!r}")
    elif kind in VALUE_KINDS:
        for tok in bare:
            if "value" not in res["params"]:
                res["params"]["value"] = _dcanon(tok, dialect)
            else:
                res["errors"].append(f"extra token {tok!r}")
    else:
        for tok in bare:
            if res["model"] is None:
                res["model"] = Canon("id", tok, None, None, dialect)
            else:
                res["errors"].append(f"extra token {tok!r}")
    return res


def parse_legend(lines: list, dialect: str = "spice") -> dict:
    """{(kind, folded model | None): {key: Canon}} from legend-cell lines (the footer and other lines are ignored)."""
    out = {}
    for ln in lines:
        m = _LEG_RE.match(str(ln).strip())
        if not m:
            continue
        model = _fold(m.group(1), dialect) if m.group(1) else None
        prm = {}
        for tok in (m.group(3) or "").split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                prm[k.lower()] = _dcanon(v, dialect)
        out[(m.group(2), model)] = prm
    return out


def text_matches(dev, lines: list, c=None, policy: str = "dl", plan: Plan | None = None,
                 dialect: str | None = None) -> tuple:
    """(ok, detail): S == D for one device cell - the visible lines parse to what the stored data renders to."""
    if plan is None and c is not None:
        plan = display_plan(c, policy, dialect)
    want = render_text(dev, c, policy, plan, dialect)
    d = (plan.dialect if plan else None) or dialect or getattr(dev, "dialect", None) or "spice"
    a, b = parse_text(lines, dev.kind, d), parse_text(want, dev.kind, d)
    if a["errors"]:
        return False, f"{dev.name}: visible text {list(lines)!r} does not parse: {a['errors'][0]}"
    for k in ("name", "model", "params", "refs", "hidden"):
        if a[k] != b[k]:
            return False, f"{dev.name}: visible {k} {_show(a[k])} != stored {_show(b[k])} (visible {list(lines)!r})"
    return True, ""


def _show(x):
    if isinstance(x, dict):
        return "{" + ", ".join(f"{k}={v.display() if isinstance(v, Canon) else v}" for k, v in sorted(x.items())) + "}"
    if isinstance(x, Canon):
        return x.display()
    return repr(x)


# ================================================================================================ labels and styles
def decode_label(text: str, html: bool = True) -> list:
    """Visible lines of a draw.io label: <br>/<div>/<p> breaks, tags dropped, entities and &nbsp; decoded, whitespace
    collapsed, empty lines dropped. Plain (html=0) labels split on newlines only."""
    t = text or ""
    if html:
        t = re.sub(r"(?i)<br\s*/?>|</div\s*>|<div[^>]*>|</p\s*>|<p[^>]*>|</li\s*>", "\n", t)
        t = re.sub(r"<[^>]+>", "", t)
        t = _html.unescape(t)
    t = t.replace("\xa0", " ")
    return [" ".join(ln.split()) for ln in t.split("\n") if ln.strip()]


def style_items(style: str) -> list:
    """[(key, value)] in order; a bare first token (e.g. 'text', 'ellipse') becomes ('shape', token)."""
    out = []
    for i, part in enumerate((style or "").split(";")):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            out.append((k.strip(), v.strip()))
        elif i == 0:
            out.append(("shape", part))
    return out


def style_dict(style: str) -> dict:
    """draw.io semantics: the last value of a key wins."""
    return dict(style_items(style))


def _style_all(style) -> dict:
    out = {}
    items = style_items(style) if isinstance(style, str) else list(style.items())
    for k, v in items:
        out.setdefault(k, []).append(v)
    return out


_NAMED = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 128, 0),
          "blue": (0, 0, 255), "gray": (128, 128, 128), "grey": (128, 128, 128), "yellow": (255, 255, 0)}


def parse_color(s):
    """(r, g, b) or None for none/transparent/default/unknown."""
    if s is None:
        return None
    t = str(s).strip().lower()
    if t in ("", "none", "transparent", "default", "inherit"):
        return None
    if t in _NAMED:
        return _NAMED[t]
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", t)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*[\d.]+\s*)?\)", t)
    if m:
        return tuple(min(255, int(x)) for x in m.groups())
    return None


def _lum(rgb):
    def ch(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg) -> float:
    """WCAG 2 contrast ratio of two (r, g, b) colours."""
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _blend(fg, bg, alpha):
    return tuple(round(alpha * f + (1 - alpha) * b) for f, b in zip(fg, bg))


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


# ================================================================================================ scene
@dataclass
class TextCell:
    """One text-bearing cell as the file shows it (absolute geometry)."""
    id: str
    role: str = "annot"                 # device | legend | directives | netlabel | port | gnd | vdd | ... | annot
    dev: str | None = None              # bound instance name (role device)
    lines: list = field(default_factory=list)
    html: str = ""                      # raw label (G1 html checks)
    style: object = ""                  # style string (or dict)
    geom: tuple = (0.0, 0.0, 0.0, 0.0)  # absolute x, y, w, h
    offset: tuple = (0.0, 0.0)          # <mxPoint as="offset">
    visible: bool = True                # the cell and every ancestor have visible != "0"
    page: int = 1
    body: bool = False                  # the cell itself is a symbol body (its label is the symbol's text)


@dataclass
class Scene:
    texts: list = field(default_factory=list)       # [TextCell]
    bodies: dict = field(default_factory=dict)      # cell id -> (x0, y0, x1, y1) symbol bodies on page 1
    wires: list = field(default_factory=list)       # polylines [[(x, y), ...]] on page 1
    page_bounds: tuple | None = None                # (x0, y0, x1, y1) when page="1"
    background: str | None = None                   # mxGraphModel background


def _style_of(cell: TextCell) -> dict:
    return style_dict(cell.style) if isinstance(cell.style, str) else dict(cell.style)


def text_box(cell, style: dict | None = None, geometry=None) -> tuple | None:
    """(x0, y0, x1, y1) of a cell's whole text block from draw.io's label rules, or None when not assessable
    (rotation other than 0/90/180/270, no text)."""
    boxes = line_boxes(cell, style, geometry)
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def line_boxes(cell, style: dict | None = None, geometry=None, glyphs: bool = False) -> list | None:
    """Per-line boxes [(x0, y0, x1, y1)] of a TextCell (G3 estimator), or None when not assessable. glyphs=True
    (the per-line checks): each width at least the Arial advance widths of its characters (text_width_em)."""
    width = text_width_em if glyphs else (lambda ln: len(ln) * CHAR_W)
    st = style if style is not None else _style_of(cell)
    x, y, w, h = geometry if geometry is not None else cell.geom
    lines = list(cell.lines)
    if not lines:
        return None
    fs = _num(st.get("fontSize"), DEFAULT_FONT_PX)
    sp = _num(st.get("spacing"), 2.0)
    sl, sr = sp + _num(st.get("spacingLeft"), 0.0), sp + _num(st.get("spacingRight"), 0.0)
    stp, sb = sp + _num(st.get("spacingTop"), 0.0), sp + _num(st.get("spacingBottom"), 0.0)
    lp, vlp = st.get("labelPosition", "center"), st.get("verticalLabelPosition", "middle")
    bx = x + {"left": -w, "right": w}.get(lp, 0.0)
    by = y + {"top": -h, "bottom": h}.get(vlp, 0.0)
    tw = max(width(ln) for ln in lines) * fs
    th = len(lines) * LINE_H * fs
    al, va = st.get("align", "center"), st.get("verticalAlign", "middle")
    tx = bx + sl if al == "left" else (bx + w - sr - tw if al == "right" else bx + (w - tw) / 2.0)
    ty = by + stp if va == "top" else (by + h - sb - th if va == "bottom" else by + (h - th) / 2.0)
    ox, oy = cell.offset if cell.offset else (0.0, 0.0)
    tx, ty = tx + ox, ty + oy
    boxes = []
    for i, ln in enumerate(lines):
        lw = width(ln) * fs
        lx = tx if al == "left" else (tx + tw - lw if al == "right" else tx + (tw - lw) / 2.0)
        ly = ty + i * LINE_H * fs
        boxes.append((lx, ly, lx + lw, ly + LINE_H * fs))
    rot = _num(st.get("rotation"), 0.0) % 360
    if rot not in (0.0, 90.0, 180.0, 270.0):
        return None                                     # any other rotation: not assessable (counted not visible)
    if st.get("horizontal") == "0":
        rot = (rot + 270.0) % 360                       # draw.io vertical text reads bottom-to-top
    if rot == 0.0:
        return boxes
    cx, cy = x + w / 2.0, y + h / 2.0
    out = []
    for x0, y0, x1, y1 in boxes:
        if rot == 90.0:
            out.append((cx - (y1 - cy), cy + (x0 - cx), cx - (y0 - cy), cy + (x1 - cx)))
        elif rot == 180.0:
            out.append((2 * cx - x1, 2 * cy - y1, 2 * cx - x0, 2 * cy - y0))
        else:
            out.append((cx + (y0 - cy), cy - (x1 - cx), cx + (y1 - cy), cy - (x0 - cx)))
    return out


def _norm_box(b):
    return (min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3]))


def rect_distance(a, b) -> float:
    dx = max(b[0] - a[2], a[0] - b[2], 0.0)
    dy = max(b[1] - a[3], a[1] - b[3], 0.0)
    return math.hypot(dx, dy)


def _overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _seg_hits_rect(p, q, r) -> bool:
    """Liang-Barsky: does segment p-q meet the open rectangle r?"""
    x0, y0, x1, y1 = r
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq <= 0:
                return False
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 >= t1:
            return False
    return True


_HTML_HIDE_RE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|color\s*:\s*transparent", re.I)
_HTML_FS_RE = re.compile(r"font-size\s*:\s*([\d.]+)\s*px", re.I)
_HTML_FONT_RE = re.compile(r"<font[^>]*\bsize\s*=\s*[\"']?(\d)", re.I)
_FONT_TAG_PX = {1: 10.0, 2: 13.0, 3: 16.0, 4: 18.0, 5: 24.0, 6: 32.0, 7: 48.0}


def g1_hidden(cell: TextCell) -> str | None:
    """Reason the cell's text is hidden (G1), or None."""
    if not cell.visible:
        return "visible=0 on the cell or an ancestor"
    if cell.page != 1:
        return f"on page {cell.page}"
    al = _style_all(cell.style)
    if "1" in al.get("noLabel", []):
        return "noLabel=1"
    if any(str(v).strip().lower() in ("none", "transparent") for v in al.get("fontColor", [])):
        return "fontColor none"
    for key in ("textOpacity", "opacity"):
        if any(_num(v, 100.0) <= 0 for v in al.get(key, [])):
            return f"{key}=0"
    if _HTML_HIDE_RE.search(cell.html or ""):
        return "hidden by HTML style"
    return None


def g2_illegible(cell: TextCell, background: str | None = None) -> str | None:
    """Reason the text is not legible (G2: font size >= 6 px, contrast >= 3:1), or None."""
    al = _style_all(cell.style)
    sizes = [_num(v, DEFAULT_FONT_PX) for v in al.get("fontSize", [])] or [DEFAULT_FONT_PX]
    sizes += [float(x) for x in _HTML_FS_RE.findall(cell.html or "")]
    sizes += [_FONT_TAG_PX[int(x)] for x in _HTML_FONT_RE.findall(cell.html or "") if int(x) in _FONT_TAG_PX]
    if min(sizes) < MIN_FONT_PX:
        return f"font size {min(sizes):g} px < {MIN_FONT_PX:g}"
    bg = None
    for v in al.get("labelBackgroundColor", []):
        bg = parse_color(v) or bg
    bg = bg or parse_color(background) or (255, 255, 255)
    alpha = 1.0
    for key in ("textOpacity", "opacity"):
        vals = al.get(key, [])
        if vals:
            alpha *= min(_num(v, 100.0) for v in vals) / 100.0
    worst = None
    for fc in (al.get("fontColor") or ["#000000"]):
        rgb = parse_color(fc) or (0, 0, 0)
        cr = contrast_ratio(_blend(rgb, bg, max(0.0, min(1.0, alpha))), bg)
        worst = cr if worst is None else min(worst, cr)
    if worst is not None and worst < MIN_CONTRAST:
        return f"contrast {worst:.2f}:1 < {MIN_CONTRAST:g}:1"
    return None


@dataclass
class LineCheck:
    cell: str
    index: int
    text: str
    box: tuple | None
    reasons: list = field(default_factory=list)      # failed checks ('G1: ...', 'G4: ...')

    @property
    def ok(self) -> bool:
        return not self.reasons


class _Grid:
    """Uniform bucket grid over axis-aligned boxes (G5 candidate lookup)."""

    def __init__(self, size: float = 64.0):
        self.size, self.cells = size, {}

    def _span(self, b):
        s = self.size
        return range(int(math.floor(b[0] / s)), int(math.floor(b[2] / s)) + 1), \
            range(int(math.floor(b[1] / s)), int(math.floor(b[3] / s)) + 1)

    def add(self, b, item):
        xs, ys = self._span(b)
        for i in xs:
            for j in ys:
                self.cells.setdefault((i, j), []).append(item)

    def query(self, b):
        xs, ys = self._span(b)
        seen, out = set(), []
        for i in xs:
            for j in ys:
                for it in self.cells.get((i, j), ()):
                    if id(it) not in seen:
                        seen.add(id(it))
                        out.append(it)
        return out


def check_lines(scene: Scene) -> dict:
    """{cell id: [LineCheck]} for every text cell of the scene (G1-G6 per line)."""
    out = {}
    per_cell = {}
    gtext, gseg, gbody = _Grid(), _Grid(), _Grid()
    for t in scene.texts:
        bxs = line_boxes(t, glyphs=True)
        per_cell[t.id] = bxs
        for b in bxs or ():
            gtext.add(b, (t.id, b))
    for pl in scene.wires:
        for p, q in zip(pl, pl[1:]):
            gseg.add((min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])), (p, q))
    for bid, rb in scene.bodies.items():
        gbody.add(rb, (bid, rb))
    for t in scene.texts:
        res = []
        h1 = g1_hidden(t)
        h2 = None if h1 else g2_illegible(t, scene.background)
        bxs = per_cell[t.id]
        own_fail = None
        if bxs and t.role == "device" and t.id in scene.bodies:
            whole = (min(b[0] for b in bxs), min(b[1] for b in bxs), max(b[2] for b in bxs), max(b[3] for b in bxs))
            d_own = rect_distance(whole, scene.bodies[t.id])
            others = [rect_distance(whole, r) for i, r in scene.bodies.items() if i != t.id]
            d_other = min(others) if others else math.inf
            if d_own > OWN_MAX_PX:
                own_fail = f"G4: {d_own:.1f} px from its own symbol (> {OWN_MAX_PX:g})"
            elif d_other - d_own < OWN_MARGIN_PX:
                own_fail = f"G4: nearer to another symbol (margin {d_other - d_own:.1f} px < {OWN_MARGIN_PX:g})"
        for i, ln in enumerate(t.lines):
            r = []
            if h1:
                r.append("G1: " + h1)
            if h2:
                r.append("G2: " + h2)
            b = bxs[i] if bxs else None
            if b is None:
                r.append("G3: text box not assessable")
            else:
                if own_fail:
                    r.append(own_fail)
                tol = COLLISION_TOL_PX
                sb = (b[0] + tol, b[1] + tol, b[2] - tol, b[3] - tol)
                if sb[0] < sb[2] and sb[1] < sb[3]:
                    hit = None
                    for (p, q) in gseg.query(sb):
                        if _seg_hits_rect(p, q, sb):
                            hit = "wire"
                            break
                    if not hit:
                        for bid, rb in sorted(gbody.query(sb)):
                            if bid != t.id and _overlap(sb, rb):
                                hit = f"symbol {bid}"
                                break
                    if not hit:
                        for cid, ob in sorted(gtext.query(sb)):
                            if cid != t.id and _overlap(sb, ob):
                                hit = f"text of {cid}"
                                break
                    if hit:
                        r.append(f"G5: collides with {hit}")
                pb = scene.page_bounds
                if pb is not None and not (b[0] >= pb[0] and b[1] >= pb[1] and b[2] <= pb[2] and b[3] <= pb[3]):
                    r.append("G6: outside the page")
            res.append(LineCheck(t.id, i, ln, b, r))
        out[t.id] = res
    return out


# ================================================================================================ report
def _line_of(lines: list, token: str):
    for i, ln in enumerate(lines):
        if token in ln.split():
            return i
    return None


def visual_diagnostics(checks: dict) -> dict:
    """Classify the unchanged G1-G6 checks, including ports and node names.

    A nonnegative G4 ownership margin below four pixels is conservative spacing,
    while actual overlap, hidden/clipped text and ambiguous ownership are severe.
    This classification does not turn a failed visibility certificate into a pass.
    """
    severe, warnings, details = 0, 0, []
    for cell, lines in checks.items():
        for line in lines:
            if not line.reasons:
                continue
            significant = []
            for reason in line.reasons:
                margin = re.search(r"^G4:.*margin (-?[0-9.]+) px", reason)
                if margin is None or float(margin.group(1)) < 0:
                    significant.append(reason)
            level = "severe" if significant else "warning"
            severe += level == "severe"
            warnings += level == "warning"
            details.append({"cell": cell, "line": line.index, "text": line.text,
                            "box": line.box, "severity": level, "reasons": list(line.reasons)})
    return {"visual_severe": severe, "visual_warnings": warnings, "visual_details": details}


def visibility_report(c, scene: Scene, policy: str = "dl", dialect: str | None = None) -> dict:
    """Parts S==D and V of the contract for circuit `c` drawn as `scene`.
    `c` should be the stored-data circuit D of the file (S==D proper); the reference N gives the same result
    whenever part A holds. Device cells are bound by TextCell.dev (case folded per dialect).
    Returns counters attr_total, attr_shown (text present and S==D), attr_visible (and G1-G6), text_collisions,
    own_violations, hidden_text, n_text_lines, legend_entries, text_block_area, sd_ok, visible_ok, plus 'issues'
    (verdict.Issue: VisibleTextMismatch, NotVisible) and 'lines' ({cell: [LineCheck]})."""
    p = display_plan(c, policy, dialect)
    d = p.dialect
    checks = check_lines(scene)
    issues = []
    devcell = {}
    for t in scene.texts:
        if t.role == "device" and t.dev:
            devcell.setdefault(_fold(t.dev, d), t)
    legend_cells = [t for t in scene.texts if t.role == "legend"]
    # legend S==D (V2): the visible legend equals the computed one
    want_leg = parse_legend(legend_lines(c, p), d)
    got_leg, leg_line = {}, {}
    for t in legend_cells:
        for i, ln in enumerate(t.lines):
            one = parse_legend([ln], d)
            for g, prm in one.items():
                got_leg[g] = prm
                leg_line[g] = (t, i)
    legend_ok = got_leg == want_leg
    if want_leg and not legend_ok:
        issues.append(make_issue("VisibleTextMismatch", ref="legend", cell=legend_cells[0].id if legend_cells else None,
                                 detail=f"legend shows {sorted(map(str, got_leg))} expected {sorted(map(str, want_leg))}"))
    tot = shown = vis = 0
    for dev in c.devices:
        n = dev.name
        dd = getattr(dev, "dialect", None) or d
        attrs = S.device_attr_count(dev, dd)
        tot += attrs
        if not attrs:
            continue
        cell = devcell.get(_fold(n, d))
        if cell is None:
            issues.append(make_issue("NotVisible", ref=n, detail=f"{n}: no device text cell"))
            continue
        ok, why = text_matches(dev, cell.lines, c, policy, p, d)
        if not ok:
            issues.append(make_issue("VisibleTextMismatch", ref=n, cell=cell.id, detail=why))
            continue
        lc = checks.get(cell.id, [])
        items = []                                          # one LineCheck (or None: not displayed) per attribute
        kind = p.kind[n]
        refs = p.refs[n]
        g = p.group[n]
        for key in ["model"] + list(p.params[n]):
            if key == "model":
                if p.model[n] is None or not S.model_counts(dev, dd):
                    continue
                if "model" in p.shown[n]:
                    tok = _token("model", p.model[n], kind, refs)
                    li = _line_of(cell.lines, tok.split(" ")[0])
                    items.append(lc[li] if li is not None and li < len(lc) else None)
                else:
                    t_i = leg_line.get((g[0], _fold(p.model[n].text.strip(), d)))
                    items.append(checks[t_i[0].id][t_i[1]] if (t_i and legend_ok) else None)
                continue
            if key in p.shown[n]:
                tok = _token(key, p.params[n][key], kind, refs).split(" ")[0]
                li = _line_of(cell.lines, tok)
                if li is None:                              # round 7 (generality): a size shown as written
                    li = _line_of(cell.lines, _token(key, p.params[n][key], kind, refs, True).split(" ")[0])
                if li is None:                              # wrapped differently: the line of any rendered part
                    li = next((i for i, ln in enumerate(cell.lines) if tok in ln), None)
                items.append(lc[li] if li is not None and li < len(lc) else None)
            else:
                mod = p.legend_model.get(g)
                t_i = leg_line.get((g[0], _fold(mod.text.strip(), d) if mod is not None else None))
                items.append(checks[t_i[0].id][t_i[1]] if (t_i and legend_ok) else None)
        nh = p.hidden[n]
        if nh:
            li = _line_of(cell.lines, f"(+{nh})")
            chk = lc[li] if li is not None and li < len(lc) else None
            items.extend([chk] * nh)
        shown += attrs
        good = sum(1 for x in items if x is not None and x.ok)
        vis += good
        if good < len(items):
            bad = next((x for x in items if x is None or not x.ok), None)
            why = "not displayed" if bad is None else "; ".join(bad.reasons)
            issues.append(make_issue("NotVisible", ref=n, cell=cell.id, detail=f"{n}: {why}"))
    n_lines = sum(len(v) for v in checks.values())
    attr_cells = [t for t in scene.texts if t.role in ATTR_TEXT_ROLES]
    collisions = sum(1 for t in attr_cells for x in checks.get(t.id, []) if any(r.startswith("G5") for r in x.reasons))
    own = sum(1 for t in attr_cells if t.role == "device"
              and any(any(r.startswith("G4") for r in x.reasons) for x in checks.get(t.id, [])))
    hidden = sum(1 for t in attr_cells for x in checks.get(t.id, [])
                 if any(r.startswith(("G1", "G2")) for r in x.reasons))
    area = 0.0
    for t in scene.texts:
        if t.role in ("legend", "directives"):
            b = text_box(t)
            if b:
                area += (b[2] - b[0]) * (b[3] - b[1])
    return {"attr_total": tot, "attr_shown": shown, "attr_visible": vis, "text_collisions": collisions,
            "own_violations": own, "hidden_text": hidden, "n_text_lines": n_lines,
            "legend_entries": sum(len(v) for v in p.legend.values()), "text_block_area": round(area, 1),
            "sd_ok": not any(i.code == "VisibleTextMismatch" for i in issues),
            "visible_ok": vis == tot and not issues, "issues": issues, "lines": checks,
            **visual_diagnostics(checks)}


def check_visible(c, cells, policy: str = "dl", dialect: str | None = None) -> list:
    """V1-V4, S==D and G1-G6 over the electrical cells; returns list[verdict.Issue]. `cells` is a Scene, a draw.io
    text (converted with scene_from_drawio) or a list of TextCells."""
    if isinstance(cells, str):
        scene = scene_from_drawio(cells)
    elif isinstance(cells, Scene):
        scene = cells
    else:
        scene = Scene(texts=list(cells), bodies={t.id: _abs_rect(t.geom) for t in cells if t.body})
    return visibility_report(c, scene, policy, dialect)["issues"]


# ================================================================================================ draw.io adapter
def _abs_rect(g):
    x, y, w, h = g
    return (x, y, x + w, y + h)


def _parse_xml(text: str):
    try:
        import defusedxml.ElementTree as ET
    except ImportError:                                 # pragma: no cover
        import xml.etree.ElementTree as ET
    return ET.fromstring(text)


def _inflate(data: str) -> str:
    raw = base64.b64decode(data.strip())
    try:
        xml = zlib.decompress(raw, -15).decode("utf-8")
    except zlib.error:
        xml = zlib.decompress(raw).decode("utf-8")
    return urllib.parse.unquote(xml)


def _models(root):
    if root.tag == "mxGraphModel":
        return [root]
    out = []
    for dg in root.iter("diagram"):
        m = dg.find("mxGraphModel")
        if m is None and (dg.text or "").strip():
            m = _parse_xml(_inflate(dg.text))
        if m is not None:
            out.append(m)
    return out


def _placeholders(holder, text):
    return re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), text)


def scene_from_drawio(text: str) -> Scene:
    """Reference adapter: draw.io XML (mxfile or bare mxGraphModel; compressed diagrams accepted) -> Scene.
    Page 1 is the first diagram; cells of later diagrams are TextCells with page > 1 and contribute no bodies/wires."""
    root = _parse_xml(text)
    models = _models(root)
    scene = Scene()
    for pi, model in enumerate(models, start=1):
        if pi == 1:
            if model.get("page") == "1":
                pw, ph = _num(model.get("pageWidth"), 827.0), _num(model.get("pageHeight"), 1169.0)
                scene.page_bounds = (0.0, 0.0, pw, ph)
            scene.background = model.get("background")
        rt = model.find("root")
        if rt is None:
            continue
        idx = {}
        for el in rt:
            if el.tag in ("object", "UserObject"):
                inner = el.find("mxCell")
                if inner is not None:
                    idx[el.get("id")] = (el, inner)
            elif el.tag == "mxCell" and el.get("id") is not None:
                idx[el.get("id")] = (el, el)

        def geom_of(cell):
            g = cell.find("mxGeometry")
            if g is None or g.get("relative") == "1" and cell.get("edge") != "1":
                return None
            return (_num(g.get("x"), 0.0), _num(g.get("y"), 0.0), _num(g.get("width"), 0.0), _num(g.get("height"), 0.0))

        absc = {}

        def origin(cid, depth=0):
            """absolute origin of the coordinate system of cell `cid`'s children."""
            if cid is None or cid not in idx or depth > 64:
                return (0.0, 0.0)
            if cid in absc:
                return absc[cid]
            h, cell = idx[cid]
            g = geom_of(cell) if cell.get("vertex") == "1" else None
            if g is None:
                o = (0.0, 0.0)
            else:
                po = origin(cell.get("parent"), depth + 1)
                o = (po[0] + g[0], po[1] + g[1])
            absc[cid] = o
            return o

        def chain_visible(cid, depth=0):
            if cid is None or cid not in idx or depth > 64:
                return True
            h, cell = idx[cid]
            if cell.get("visible") == "0" or h.get("visible") == "0":
                return False
            return chain_visible(cell.get("parent"), depth + 1)

        for cid, (h, cell) in idx.items():
            style = cell.get("style") or ""
            sd = style_dict(style)
            if cell.get("edge") == "1":
                if pi != 1:
                    continue
                g = cell.find("mxGeometry")
                if g is None:
                    continue
                po = origin(cell.get("parent"))
                pts = []
                sp = next((p for p in g.findall("mxPoint") if p.get("as") == "sourcePoint"), None)
                tp = next((p for p in g.findall("mxPoint") if p.get("as") == "targetPoint"), None)
                if sp is not None:
                    pts.append((_num(sp.get("x"), 0.0) + po[0], _num(sp.get("y"), 0.0) + po[1]))
                arr = g.find("Array")
                if arr is not None:
                    pts.extend((_num(p.get("x"), 0.0) + po[0], _num(p.get("y"), 0.0) + po[1]) for p in arr.findall("mxPoint"))
                if tp is not None:
                    pts.append((_num(tp.get("x"), 0.0) + po[0], _num(tp.get("y"), 0.0) + po[1]))
                if len(pts) >= 2:
                    scene.wires.append(pts)
                continue
            if cell.get("vertex") != "1":
                continue
            g = geom_of(cell)
            if g is None:
                continue
            po = origin(cell.get("parent"))
            ag = (g[0] + po[0], g[1] + po[1], g[2], g[3])
            role = sd.get("n2s") or h.get("n2s_role") or ("annot" if sd.get("shape") == "text" else "")
            container = role == "container" or sd.get("container") == "1"
            text_only = sd.get("shape") in ("text", "edgeLabel", "label") or role in TEXT_ROLES or container
            body = not text_only and ag[2] > 0 and ag[3] > 0
            if body and pi == 1:
                scene.bodies[cid] = _abs_rect(ag)
            if container:
                # An expanded block frame surrounds its devices; its transparent interior is not a competing
                # symbol body. Keep the visible frame strokes in collision checks and assess the swimlane title
                # in its header strip, where draw.io actually renders it.
                x, y, w, hh = ag
                header_h = min(hh, _num(sd.get("startSize"), 20.0))
                if pi == 1:
                    scene.wires.append([(x, y), (x + w, y), (x + w, y + hh), (x, y + hh), (x, y)])
                    scene.wires.append([(x, y + header_h), (x + w, y + header_h)])
                ag = (x, y, w, header_h)
            raw = h.get("label") if h is not cell else cell.get("value")
            raw = raw or ""
            if h is not cell and h.get("placeholders") == "1":
                raw = _placeholders(h, raw)
            lines = decode_label(raw, html=sd.get("html") == "1")
            if not lines:
                continue
            off = (0.0, 0.0)
            gg = cell.find("mxGeometry")
            for p in gg.findall("mxPoint") if gg is not None else []:
                if p.get("as") == "offset":
                    off = (_num(p.get("x"), 0.0), _num(p.get("y"), 0.0))
            dev = None
            if role == "device":
                dev = h.get("n2s_name") or (lines[0].split()[0] if lines and len(lines[0].split()) == 1 else None)
            scene.texts.append(TextCell(id=cid, role=role or ("annot" if text_only else "symbol"), dev=dev,
                                        lines=lines, html=raw, style=style, geom=ag, offset=off,
                                        visible=chain_visible(cid), page=pi, body=body))
    return scene


__all__ = ["TEXT_POLICIES", "CANONICAL_KEY_ORDER", "OWN_MAX_PX", "OWN_MARGIN_PX", "MIN_FONT_PX", "MIN_CONTRAST",
           "MAX_LINE_CHARS", "DEFAULT_FONT_PX", "CHAR_W", "LINE_H", "COLLISION_TOL_PX", "LEGEND_FOOTER", "VALUE_KINDS",
           "FAMILY", "Plan", "display_plan", "legend", "shown_keys", "render_text", "legend_lines", "parse_text",
           "parse_legend", "text_matches", "decode_label", "style_items", "style_dict", "parse_color",
           "contrast_ratio", "TextCell", "Scene", "text_box", "line_boxes", "rect_distance", "g1_hidden",
           "g2_illegible", "LineCheck", "check_lines", "visibility_report", "check_visible", "scene_from_drawio"]
