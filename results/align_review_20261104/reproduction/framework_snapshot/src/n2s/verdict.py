"""Verification vocabulary shared by every checker: issues, the issue-code registry, the policy and the verdict.

WP0 (ROUND3_PLAN.md §2.4, §3.2 row WP0). Pure data: no checker lives here. Producers:
  binding.verify_file (WP-C; I2 §4.5) · graph.verify (WP-B; I1 §4.5) · display.check_visible (WP-B; I1 §4.7)
  extract / drawio reader lint (WP-D; I7 §4.6) · reverify (WP-E; I7 §4.9) · containers.quotient_check (WP-H; I6 §4.13).
Owners after WP0: WP-C (VerifyPolicy, Verdict), every producer may add codes to ISSUE_CODES through WP-C.

The registry is the union of the codes named in I1, I2 and I7 (plus the I6 quotient codes and the I7 typed-diff
codes). `part` names the contract part of §2.4 (I T B P A R C SD V L Q, or 'diff' for diagnostics that never decide a
verdict); `sound=True` means the code makes `exact_bound` False (I2 §3.9).
"""
from __future__ import annotations

from dataclasses import dataclass, field

SEVERITIES = ("error", "warning", "info")
PARTS = ("I", "T", "B", "P", "A", "R", "C", "SD", "V", "L", "Q", "diff")


@dataclass(frozen=True)
class IssueCode:
    code: str
    part: str                 # one of PARTS
    severity: str             # default severity (SEVERITIES)
    sources: tuple            # issue designs that define it, e.g. ('I2', 'I7')
    sound: bool = False       # True: any occurrence makes exact_bound False (I2 §3.9 soundness error)
    doc: str = ""


def _c(code, part, severity, sources, sound=False, doc=""):
    return IssueCode(code, part, severity, tuple(sources.split()), sound, doc)


ISSUE_CODES: dict[str, IssueCode] = {c.code: c for c in (
    # ---- I. input completeness (I7 §4.2) -----------------------------------------------------------------------
    _c("RejectedStatement", "I", "error", "I7", doc="statement outside the supported subset (file:line: reason)"),
    _c("TitleAmbiguity", "I", "error", "I7", doc="first line parses as an element/directive under title='auto'"),
    # ---- B. binding / naming (I2 §3.2-3.9) ---------------------------------------------------------------------
    _c("UnknownName", "B", "error", "I2", True, "visible name denotes no reference net (incl. ground_glyph_not_node0)"),
    _c("AliasConflict", "B", "error", "I2", True, "two different names on one drawn net, not parser aliases"),
    _c("TextlessSupplyGlyph", "B", "error", "I2", True, "text-less supply glyph without a declared global supply"),
    _c("FloatingLabel", "B", "error", "I2", True, "typed netlabel whose anchor touches nothing"),
    _c("DeviceTextGrammar", "B", "error", "I2", True, "device label line 1 is not a single instance-name token"),
    _c("CaseCollision", "B", "error", "I2", True, "case-folded comparison meets case-colliding reference names"),
    _c("DeviceUnknown", "B", "error", "I2", True),
    _c("DeviceMissing", "B", "error", "I2", True),
    _c("DeviceDuplicate", "B", "error", "I2", True),
    _c("DeviceUnnamed", "B", "error", "I2", True),
    _c("DeviceKindMismatch", "B", "error", "I2", True, "kind (and cell name for subcircuits) differs"),
    _c("ImpliedBulkUnresolved", "B", "error", "I2 I7", True, "3-terminal MOS whose implied bulk resolves to no rail"),
    _c("RoleShapeMismatch", "B", "error", "I2", True, "n2s role disagrees with the glyph shape"),
    _c("HiddenVisibleMismatch", "B", "error", "I2 I7", True, "hidden attribute contradicts visible content (n2s files)"),
    _c("NoCorrespondence", "B", "error", "I2", True, "no correspondence under the anchors"),
    _c("VerifyUndecided", "B", "error", "I2", True, "correspondence search hit its limit; never verified"),
    _c("UntypedText", "B", "warning", "I2", doc="text cell without a type; never a name, never connects"),
    _c("HiddenMismatchLegacy", "B", "warning", "I2", doc="legacy round-2 file: hidden n2snet disagrees (reported)"),
    # ---- P. interface completeness (I2 §3.7) -------------------------------------------------------------------
    _c("PortMissing", "P", "error", "I2", doc="required port not visible by name"),
    _c("PortMisbound", "P", "error", "I2", doc="required port visible on another net"),
    _c("RailMissing", "P", "error", "I2", doc="rail domain not visible by name"),
    _c("PortDirectionMismatch", "P", "error", "I2", True, "declared directions differ"),
    # ---- A/R/C/SD/V. attributes, relations, cards, display (I1 §3-4, I7 §4.9) ----------------------------------
    _c("AttrMismatch", "A", "error", "I1", doc="model / parameter / pin-attached record differs on a bound pair"),
    _c("ExprNotPreserved", "A", "error", "I1", doc="evaluated value equal but expression text frozen or changed"),
    _c("RefUnresolved", "R", "error", "I1 I7", doc="F/H/W ctrl, K member, B/VALUE or testbench reference unresolved"),
    _c("RefWrongKind", "R", "error", "I1 I7", doc="reference resolves to a disallowed kind (REF_KINDS)"),
    _c("CardMismatch", "C", "error", "I1", doc="C1 card (param/model/subckt/global/option/temp/ic) or C2 text differs"),
    _c("StaleValue", "SD", "error", "I1", doc="n2s_v_<k> cache differs from the re-evaluated n2s_p_<k>"),
    _c("VisibleTextMismatch", "SD", "error", "I1 I7", doc="visible text != render(stored data)"),
    _c("NotVisible", "V", "error", "I1 I7", doc="attribute required by the display policy fails G1-G6"),
    # ---- L. lint (I7 §4.9 step 2; ROUND3_PLAN §2.4 L) ----------------------------------------------------------
    _c("UnrecognizedElectricalCell", "L", "error", "I2 I7", True),
    _c("UnattachedPin", "L", "error", "I1 I2 I7", True),
    _c("DanglingWireEnd", "L", "error", "I1 I7"),
    _c("LabelConflict", "L", "error", "I7"),
    _c("NetNameConflict", "L", "error", "I7", doc="two n2s_net values in one drawn net"),
    _c("NetNameSplit", "L", "error", "I7", doc="one n2s_net value on two disconnected drawn nets"),
    _c("DuplicateInstance", "L", "error", "I7"),
    _c("KindSymbolMismatch", "L", "error", "I7"),
    _c("ParamUnparseable", "L", "error", "I7"),
    _c("ExtraPageWithElectricalCells", "L", "error", "I7"),
    _c("FreeTextNearWire", "L", "warning", "I1 I2 I7"),
    _c("NetAnnotationMismatch", "L", "error", "R4",
       doc="a node-name text (n2s_annot=net) sits beside a wire of another net, or of several nets"),
    _c("NetAnnotationDetached", "L", "error", "R4", doc="a node-name text is not beside any wire"),
    _c("NetRenamed", "L", "info", "I7", doc="edited file: net name not recoverable (error if referenced)"),
    # ---- Q. container quotient (I6 §4.13) ----------------------------------------------------------------------
    _c("QuotientMismatch", "Q", "error", "I6"),
    _c("UnportedCrossing", "Q", "error", "I6", doc="wire crosses a container border without an hport"),
    _c("TransitCrossing", "Q", "error", "I6", doc="net transits a container it has no member in"),
    _c("MembershipMismatch", "Q", "error", "I6", doc="device-to-container membership != hierarchy ownership"),
    _c("CollapsedContainer", "Q", "warning", "I6", doc="designer-collapsed container (view_check fails)"),
    # ---- typed diff (I7 §4.9 step 6; diagnostics, never decide the verdict) ------------------------------------
    *(_c(k, "diff", "info", "I7") for k in (
        "DeviceAdded", "DeviceRemoved", "KindChanged", "ModelChanged", "ParamChanged", "RefChanged",
        "PinMoved", "NetsMerged", "NetSplit", "PortRebound")),
)}

SOUNDNESS_CODES = frozenset(k for k, v in ISSUE_CODES.items() if v.sound)

# Codes whose NAME was chosen by WP0 for a condition the designs describe without a code name (I2 §3.7-3.9 "no
# correspondence", undecided, missing/misbound ports; I1 A/C mismatches; I7 rejected statements; I6 quotient
# failures). Owners may rename them before the 10-22 binding API freeze; every other code is spelled as in its design.
WP0_NAMED = frozenset({"RejectedStatement", "TitleAmbiguity", "NoCorrespondence", "VerifyUndecided",
                       "HiddenMismatchLegacy", "PortMissing", "PortMisbound", "RailMissing", "AttrMismatch",
                       "ExprNotPreserved", "CardMismatch", "QuotientMismatch", "UnportedCrossing", "TransitCrossing",
                       "MembershipMismatch", "CollapsedContainer"})


@dataclass(frozen=True)
class Issue:
    """One finding (I7 §4.9 `Issue(code, severity, ref, cell, detail)`). `code` must be in ISSUE_CODES."""
    code: str
    severity: str = "error"
    ref: str | None = None        # reference-side object (device path, net, card)
    cell: str | None = None       # drawing-side cell id
    detail: str | None = None     # human-readable detail (expected vs got)


def make_issue(code: str, ref: str | None = None, cell: str | None = None, detail: str | None = None,
               severity: str | None = None) -> Issue:
    """Issue with the registry's default severity. Raises KeyError for an unregistered code."""
    spec = ISSUE_CODES[code]
    return Issue(code, severity or spec.severity, ref, cell, detail)


def is_error(issue: Issue) -> bool:
    return issue.severity == "error"


def issues_field(issues) -> str:
    """Schema-3 'issues' column: ';'-joined codes, sorted, unique (I2 §4.7)."""
    return ";".join(sorted({i.code for i in issues}))


@dataclass
class VerifyPolicy:
    """Policy of one verification (I2 §4.5, extended by I1 §4.5 `attrs/cards/visible`)."""
    ground_glyph: str = "node0"          # 'node0' (contract) | 'single_ground' (round-2 convention; comparison only)
    require_devices: bool = True
    require_named_nets: bool = False
    mode: str = "strict"                 # 'strict' | 'nobulk'
    attrs: bool = True                   # I1 attributes inside the correspondence when the IR carries them
    cards: bool = True                   # I1 part C
    visible: bool = True                 # I1 part V (geometric visibility)
    timeout_s: float = 30.0
    orbit_cap: int = 64
    force_path: str | None = None        # 'fast' | 'vf2' (tests only)
    enforce_hidden: str = "header"       # 'header' (n2s-header files) | 'always' | 'never'


@dataclass
class Verdict:
    """Result of binding.verify_file / graph.verify (I2 §4.5). `issues` holds Issue records."""
    sound: bool = False                  # exact_bound
    complete: bool = False               # interface_complete
    complete_native: bool = False        # interface_complete_native
    verified: bool = False
    undecided: bool = False              # verify_undecided
    exact_attr: bool | None = None       # None iff nothing beyond topology (attr+ref+ctx totals 0)
    mapping: dict | None = None          # drawn net -> reference net (first element of the orbit)
    device_map: dict | None = None
    orbit: list = field(default_factory=list)
    orbit_size: int | None = None
    orbit_capped: bool = False
    ports: dict = field(default_factory=dict)
    rails: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)   # path ('fast'|'vf2'), t_ms, typed_by_rule, mode ('n2s'|'foreign') ...

    def errors(self) -> list:
        return [i for i in self.issues if i.severity == "error"]

    def codes(self) -> set:
        return {i.code for i in self.issues}


__all__ = ["SEVERITIES", "PARTS", "IssueCode", "ISSUE_CODES", "SOUNDNESS_CODES", "WP0_NAMED", "Issue", "make_issue", "is_error",
           "issues_field", "VerifyPolicy", "Verdict"]
