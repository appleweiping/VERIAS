"""Result schema 3: the field registry, the level composition and the schema-2 shim (WP0; ROUND3_PLAN.md §2.4).

Every table prints "undecided counts as not verified" (UNDECIDED_FOOTNOTE).

  compose_verified(row)  -> bool       verified = input_complete AND exact_bound AND interface_complete AND
                                        exact_attr != False AND lint_clean AND NOT verify_undecided
  compose_levels(row)    -> dict        verified, exact_full, visible_full, verify_level from the part fields
  normalize_row(row)     -> dict        schema-2 rows -> schema-3 names (exact_strict -> exact_topo, exact_nobulk ->
                                        exact_topo_nobulk, ports_named -> ports_shown); schema-3 rows unchanged
  check_row(row)         -> list[str]   problems of a schema-3 row (missing core fields, forbidden round-2 names)

Owners: WP0 creates; WP-K owns behaviour (pipeline.evaluate writes these rows). Pure functions on dicts: nothing in
the round-2 pipeline imports this module.
"""
from __future__ import annotations

from dataclasses import dataclass

SCHEMA_VERSION = 3
UNDECIDED_FOOTNOTE = "undecided counts as not verified"

# round-2 names that schema 3 never emits (I2 D2 / plan decision D-9) and their schema-3 meaning
LEGACY_RENAMES = {"exact_strict": "exact_topo", "exact_nobulk": "exact_topo_nobulk", "ports_named": "ports_shown"}
NOT_EMITTED = frozenset(LEGACY_RENAMES)

VERIFY_LEVELS = ("full", "full_flat", "bound", "topo", "fail")


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str          # 'bool' | 'bool|None' | 'int' | 'float' | 'str' | 'list' | 'dict'
    part: str          # contract part (§2.4) or 'counter' / 'diag' / 'meta'
    definition: str
    na_rule: str = ""
    owner: str = ""    # producing work package


def _f(name, typ, part, definition, na_rule="", owner=""):
    return FieldSpec(name, typ, part, definition, na_rule, owner)


FIELDS: tuple[FieldSpec, ...] = (
    _f("schema", "int", "meta", "3", owner="WP-K"),
    _f("exact_topo", "bool|None", "T", "round-2 anonymous kind+role isomorphism, unchanged semantics (WL-pruned VF2, "
       "identical verdicts); printed 'topology-exact'", "None on timeout", "WP-B"),
    _f("exact_topo_nobulk", "bool|None", "T", "as exact_topo without MOS bulk pins", "None on timeout", "WP-B"),
    _f("input_complete", "bool", "I", "ledger.complete (no rejected statement; exact line/char/token coverage)",
       owner="WP-A"),
    _f("exact_bound", "bool", "B", "sound: T and B, no soundness error", owner="WP-C"),
    _f("interface_complete", "bool", "P", "every declared (else inferred) port and rail domain visible by name and "
       "bound; directions match when both declare", owner="WP-C"),
    _f("interface_complete_native", "bool", "P", "interface_complete without shared baseline annotation cells",
       owner="WP-C"),
    _f("exact_attr", "bool|None", "A", "A and R and C and S==D",
       "None iff attr_total + ref_total + ctx_total == 0 (all AnalogGenie)", "WP-B"),
    _f("lint_clean", "bool", "L", "no lint error (verdict.ISSUE_CODES part L)", owner="WP-D"),
    _f("verify_undecided", "bool", "B", "correspondence search hit its limit (30 s default)", owner="WP-C"),
    _f("verified", "bool", "level", "input_complete and exact_bound and interface_complete and exact_attr != False "
       "and lint_clean and not verify_undecided", owner="WP-K"),
    _f("exact_full", "bool|None", "level", "verified if exact_attr is not None", "None as exact_attr", "WP-K"),
    _f("visible_full", "bool|None", "level", "exact_full and V (G1-G6)", "None as exact_full", "WP-K"),
    _f("verify_level", "str", "level", "full (exact_full) > bound (verified) > topo (exact_topo) > fail; "
       "full_flat for a hierarchical drawing verified flat (I1 §4.6); without instance names at most topo",
       owner="WP-K"),
    _f("quotient_ok", "bool|None", "Q", "container quotient check (I6 §4.13)", "None without containers", "WP-H"),
    _f("view_ok", "bool|None", "Q", "view_check; fails on designer-collapsed containers", "None without containers",
       "WP-H"),
    _f("verified_sch", "bool|None", "level", "the contract on xschem's own netlist of the .sch",
       "None without native target", "WP-E"),
    _f("netgen_agree_L1", "bool|None", "diag", "netgen LVS agreement via the xschem netlist (never in the verdict)",
       owner="WP-V"),
    _f("netgen_agree_L2", "bool|None", "diag", "netgen LVS agreement via our extraction (never in the verdict)",
       owner="WP-V"),
    _f("issues", "str", "diag", "';'-joined sorted issue codes (verdict.issues_field)", owner="WP-C"),
    # counters (§2.4 last row; I1 §3.2, I2 §4.7, I7 §4.13)
    *(_f(k, "int", "counter", "counter", owner="WP-B") for k in (
        "attr_total", "attr_preserved", "attr_shown", "attr_visible", "ref_total", "ref_preserved", "ctx_total",
        "ctx_preserved", "tb_total", "tb_preserved", "expr_total", "expr_preserved")),
    *(_f(k, "int", "counter", "counter", owner="WP-C") for k in (
        "ports_total", "ports_bound", "ports_native", "ports_misbound", "ports_shown", "rails_total", "rails_bound",
        "devices_bound", "typed_by_rule", "orbit_size")),
    _f("ports_source", "str", "diag", "declared | inferred | mixed", owner="WP-C"),
    _f("ports_missing", "str", "diag", "comma-joined missing required ports", owner="WP-C"),
    _f("rails_missing", "str", "diag", "comma-joined missing rails", owner="WP-C"),
    _f("exact_bound_nets_only", "bool", "diag", "anchored nets-only check for drawings without instance names",
       owner="WP-C"),
    _f("hidden_mismatch", "int", "diag", "legacy files: hidden n2snet disagreements (warning)", owner="WP-C"),
    _f("orbit_capped", "bool", "diag", "orbit enumeration hit orbit_cap", owner="WP-C"),
    _f("convention_score", "float|None", "diag", "minimum over the orbit; only on sound drawings", owner="WP-K"),
    _f("convention_score_max", "float|None", "diag", "maximum over the orbit", owner="WP-K"),
    *(_f(k, "list", "diag", "first 5 (part, where, expected, got)", owner="WP-B") for k in ("attr_mismatches",)),
    *(_f(k, "float", "diag", "attribute triples over bound devices", owner="WP-B") for k in (
        "attr_precision", "attr_recall")),
    *(_f(k, "int", "diag", "text metrics (I1 §4.9)", owner="WP-B") for k in (
        "text_collisions", "own_violations", "hidden_text")),
    _f("verify_path", "str", "diag", "fast | vf2", owner="WP-C"),
    _f("verify_ms", "float", "diag", "verification wall time", owner="WP-C"),
    *(_f(k, "bool", "diag", "I7 §3 components", owner="WP-E") for k in (
        "identity_kept_drawio", "identity_kept_sch", "renetlist_exact_drawio", "renetlist_exact_sch",
        "refs_resolved", "visible_consistent")),
)

FIELD_NAMES = frozenset(f.name for f in FIELDS)
# fields every schema-3 row must carry (I2 r3b F: test_result_schema_3_fields; I1 levels)
CORE_FIELDS = ("schema", "exact_topo", "exact_topo_nobulk", "exact_bound", "interface_complete",
               "interface_complete_native", "exact_attr", "verified", "verify_undecided", "verify_level",
               "ports_source", "ports_total", "ports_bound", "ports_native", "ports_missing", "rails_total",
               "rails_bound", "devices_bound", "issues", "orbit_size", "convention_score_max")


def compose_verified(row: dict) -> bool:
    """§2.4: input_complete AND exact_bound AND interface_complete AND exact_attr != False AND lint_clean AND NOT
    verify_undecided. A missing part counts as not satisfied (False), except exact_attr whose absence means N/A."""
    return bool(row.get("input_complete") is True and row.get("exact_bound") is True
                and row.get("interface_complete") is True and row.get("exact_attr", None) is not False
                and row.get("lint_clean") is True and not row.get("verify_undecided", False))


def compose_levels(row: dict, *, visible: bool | None = None, flat: bool = False) -> dict:
    """verified, exact_full, visible_full and verify_level from the part fields of `row`.
    `visible` = part V (G1-G6 on every attribute line); None = not assessed (visible_full stays None).
    `flat` = hierarchical drawing verified after flattening (I1 §4.6): the top level is reported as 'full_flat'."""
    verified = compose_verified(row)
    exact_attr = row.get("exact_attr", None)
    exact_full = None if exact_attr is None else bool(verified)
    if exact_full is None or visible is None:
        visible_full = None
    else:
        visible_full = bool(exact_full and visible)
    if exact_full:
        level = "full_flat" if flat else "full"
    elif verified:
        level = "bound"
    elif row.get("exact_topo"):
        level = "topo"
    else:
        level = "fail"
    return {"verified": verified, "exact_full": exact_full, "visible_full": visible_full, "verify_level": level}


def normalize_row(row: dict, *, keep_legacy: bool = False) -> dict:
    """Map a result row to schema-3 names. Schema-2 rows (no 'schema' key, or schema < 3) get exact_strict ->
    exact_topo, exact_nobulk -> exact_topo_nobulk, ports_named -> ports_shown and 'schema': 2 is recorded. The legacy
    keys are dropped unless keep_legacy. Schema-3 rows are returned as a copy, unchanged. Never invents a schema-3
    verdict: a schema-2 row has no 'verified' / 'exact_bound' / 'exact_full' key afterwards (KeyError, not a silent
    topology value)."""
    out = dict(row)
    if int(out.get("schema", 2) or 2) >= 3:
        return out
    for old, new in LEGACY_RENAMES.items():
        if old in out:
            if new not in out:
                out[new] = out[old]
            if not keep_legacy:
                del out[old]
    out["schema"] = 2
    return out


def check_row(row: dict) -> list:
    """Problems of a schema-3 row: missing core fields, forbidden round-2 names, inconsistent levels."""
    probs = []
    if row.get("schema") != SCHEMA_VERSION:
        probs.append(f"schema={row.get('schema')!r} (expected {SCHEMA_VERSION})")
    probs += [f"missing {k}" for k in CORE_FIELDS if k not in row]
    probs += [f"forbidden round-2 name {k}" for k in sorted(NOT_EMITTED & set(row))]
    if all(k in row for k in ("input_complete", "exact_bound", "interface_complete", "lint_clean", "verified")):
        if bool(row["verified"]) != compose_verified(row):
            probs.append("verified != compose_verified(row)")
    if row.get("verify_level") not in (None, *VERIFY_LEVELS):
        probs.append(f"verify_level={row.get('verify_level')!r}")
    if row.get("verify_undecided") and row.get("verified"):
        probs.append("undecided row marked verified")
    return probs


__all__ = ["SCHEMA_VERSION", "UNDECIDED_FOOTNOTE", "LEGACY_RENAMES", "NOT_EMITTED", "VERIFY_LEVELS", "FieldSpec",
           "FIELDS", "FIELD_NAMES", "CORE_FIELDS", "compose_verified", "compose_levels", "normalize_row", "check_row"]
