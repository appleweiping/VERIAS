"""WP0 -- skeleton & integration (ROUND3_PLAN.md §2.1-§2.4, §3.2-§3.3, §3.5; ROUND3_DECISIONS.md).

  A. every new round-3 module imports; every unimplemented API raises NotImplementedError (no silent no-op)
  B. the round-2 dataclasses keep their positional fields; the new IR fields have round-2-compatible defaults
  C. config: profile 'r2' equals the constants hard-coded in the round-2 engine; from_env / generic flags
  D. schema 3: compose_verified / compose_levels / normalize_row / check_row; verdict registry
The r2 bit-identity smoke (12 circuits x {rules, rules_bon}) is a server run, see tests/round3/ACCEPTANCE.md (WP0).

Run: PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_WP0_skeleton.py
"""
from __future__ import annotations

import dataclasses
import importlib
import inspect
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

NEW_MODULES = [
    "n2s.verdict", "n2s.schema", "n2s.config",
    "n2s.spice", "n2s.spice.lexer", "n2s.spice.grammar", "n2s.spice.params", "n2s.spice.ledger", "n2s.spice.numbers",
    "n2s.semantics", "n2s.display", "n2s.names", "n2s.binding", "n2s.railspec",
    "n2s.eda", "n2s.eda.names", "n2s.eda.spice_out", "n2s.eda.ltspice", "n2s.eda.xschem", "n2s.eda.xschem_read",
    "n2s.reverify", "n2s.simcheck", "n2s.cli", "n2s.eco", "n2s.placers", "n2s.routers", "n2s.contacts", "n2s.roles",
    "n2s.canon", "n2s.recognize_legacy", "n2s.hierarchy", "n2s.containers", "n2s.labels", "n2s.search",
    "n2s.comprehension", "n2s.stimuli", "n2s.pdk", "n2s.designer_metrics",
]
# helpers implemented in WP0 (everything else in a stub module must raise NotImplementedError)
IMPLEMENTED = {"n2s.verdict": {"_c", "make_issue", "is_error", "issues_field"},
               "n2s.schema": {"_f", "compose_verified", "compose_levels", "normalize_row", "check_row"},
               "n2s.config": {"profile", "apply_flags", "_conv", "_router", "_repr", "_set"},
               "n2s.labels": {"current_gate"}, "n2s.placers": {"register"}, "n2s.routers": {"register"},
               "n2s.recognize_legacy": None,          # None: verbatim round-2 code, not a stub module
               "n2s.spice.numbers": None, "n2s.semantics": None, "n2s.display": None,   # implemented by WP-B/FE1
               "n2s.comprehension": None, "n2s.stimuli": None}   # implemented by WP-L/EVAL-A
IMPLEMENTED_METHODS = {"EngineConfig": "*", "Verdict": {"errors", "codes"}}
IMPLEMENTED["n2s.search"] = {"arrangement_context", "run_arrangement"}

# The implementation branches have now been integrated. Keep import/API checks;
# asserting that implemented functions still raise would test the old skeleton.
for _module in (
    "spice.lexer", "spice.grammar", "spice.params", "spice.ledger", "names", "binding", "railspec",
    "eda", "eda.names", "eda.spice_out", "eda.ltspice", "eda.xschem", "eda.xschem_read",
    "reverify", "simcheck", "cli", "eco", "placers", "routers", "contacts", "roles", "canon",
    "hierarchy", "containers", "pdk", "designer_metrics", "config",
):
    IMPLEMENTED["n2s." + _module] = None


# --------------------------------------------------------------------------------------------- A. modules and stubs
@pytest.mark.parametrize("name", NEW_MODULES)
def test_new_module_imports_and_exports(name):
    m = importlib.import_module(name)
    missing = [x for x in getattr(m, "__all__", ()) if not hasattr(m, x)]
    assert not missing, f"{name}.__all__ lists missing names {missing}"


@pytest.mark.parametrize("name", [n for n in NEW_MODULES if IMPLEMENTED.get(n, set()) is not None])
def test_unimplemented_functions_raise_not_implemented(name):
    m = importlib.import_module(name)
    keep = IMPLEMENTED.get(name, set())
    silent = []
    for fname, fn in inspect.getmembers(m, inspect.isfunction):
        if fn.__module__ != name or fname in keep:
            continue
        if "raise NotImplementedError" not in inspect.getsource(fn):
            silent.append(fname)
    for cname, cls in inspect.getmembers(m, inspect.isclass):
        if cls.__module__ != name or issubclass(cls, (BaseException, tuple)):
            continue
        allowed = IMPLEMENTED_METHODS.get(cname, set())
        if allowed == "*":
            continue
        for fname, attr in vars(cls).items():
            fn = attr.__func__ if isinstance(attr, (classmethod, staticmethod)) else \
                attr.fget if isinstance(attr, property) else attr
            if not inspect.isfunction(fn) or fname in allowed:
                continue
            if fname.startswith("__") and fname not in ("__init__", "__call__"):
                continue
            if fname == "__init__" and dataclasses.is_dataclass(cls):
                continue                                   # generated
            if "raise NotImplementedError" not in inspect.getsource(fn):
                silent.append(f"{cname}.{fname}")
    assert not silent, f"{name}: functions that neither work (WP0) nor raise NotImplementedError: {silent}"


def test_invalid_deliverable_fails_closed():
    from n2s import binding, search
    from n2s.netlist import parse_netlist
    c = parse_netlist("R1 a 0 1k\n.end", "t")
    with pytest.raises(ValueError, match="empty drawing"):
        binding.verify_file(c, "")
    with pytest.raises(NotImplementedError):
        search.CandidateEvaluator(c)


def test_binding_reexports_the_verdict_records():
    from n2s import binding, verdict
    assert binding.VerifyPolicy is verdict.VerifyPolicy and binding.Verdict is verdict.Verdict
    p = binding.VerifyPolicy(timeout_s=0.0, force_path="vf2")
    assert (p.timeout_s, p.force_path, p.mode, p.orbit_cap) == (0.0, "vf2", "strict", 64)


def test_legacy_recognizer_is_a_verbatim_copy():
    """recognize_legacy.py == recognize.py at HEAD except its docstring (prompt-hint freeze, I6 §4.11)."""
    a = (ROOT / "src" / "n2s" / "recognize.py").read_text(encoding="utf-8")
    b = (ROOT / "src" / "n2s" / "recognize_legacy.py").read_text(encoding="utf-8")
    if a[a.index("from __future__"):] != b[b.index("from __future__"):]:
        pytest.skip("recognize.py changed after WP0 (WP-H): the legacy copy is now frozen on its own; "
                    "test_I6_final_contract.py::test_legacy_hint_text_frozen guards it")


# --------------------------------------------------------------------------------------------- B. IR fields
def test_round2_positional_fields_are_unchanged():
    from n2s.netlist import Circuit, Device
    from n2s.schematic import Inst, Schematic, Wire
    assert [f.name for f in dataclasses.fields(Device)][:5] == ["name", "kind", "pins", "model", "params"]
    assert [f.name for f in dataclasses.fields(Circuit)][:4] == ["name", "devices", "ports", "subckts"]
    assert [f.name for f in dataclasses.fields(Inst)][:10] == ["id", "sym", "x", "y", "flipH", "flipV", "label",
                                                               "role", "net", "dev"]
    assert [f.name for f in dataclasses.fields(Wire)] == ["net", "pts", "a", "b"]
    assert [f.name for f in dataclasses.fields(Schematic)][:6] == ["name", "insts", "wires", "dots", "netlabels",
                                                                   "meta"]


def test_new_ir_fields_have_round2_compatible_defaults():
    from decimal import Decimal

    from n2s.netlist import Circuit, Device, Interface
    from n2s.schematic import Schematic
    d = Device("M1", "nmos", {"d": "a", "g": "b", "s": "0", "b": "0"}, "nch", {"w": "1u"})
    c = Circuit("t", [d])
    assert d.path == () and d.mult == Decimal(1) and d.params_raw == {} and d.refs == {} and not d.oriented
    assert d.dialect is None and d.src is None and not d.blackbox and not d.generic
    assert isinstance(c.interface, Interface) and c.interface.ports == [] and c.interface.ground == "0"
    assert c.globals == {"0"} and c.ledger is None and c.name_map is None and c.hierarchy == {} and c.requires == set()
    s = Schematic(name="x")
    assert s.containers == {} and s.hports == {}
    # mutable defaults are per instance
    c2 = Circuit("u", [])
    c2.globals.add("vdd!")
    assert c.globals == {"0"}


# --------------------------------------------------------------------------------------------- C. config
def test_profile_r2_equals_the_round2_engine_constants():
    from n2s import config
    r2 = config.profile("r2")
    assert config.EngineConfig() == r2 and r2.profile == "r2"
    place_src = (ROOT / "src" / "n2s" / "place.py").read_text(encoding="utf-8")
    m = re.search(r"W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = ([\d, ]+)\n", place_src)
    if m is None:
        pytest.skip("place.py weights now come from EngineConfig (WP-P); regression gate R-3 covers the r2 profile")
    vals = [int(x) for x in m.group(1).split(",")]
    cw = r2.conv
    assert vals == [cw.order, cw.rail, cw.stack, cw.sym, cw.hpwl, cw.vspan, cw.port, cw.plan, cw.width]
    assert re.search(r"W_GND = %d\n" % cw.gnd, place_src) and re.search(
        r"W_BLOCK, W_BORDER = %d, %d\n" % (cw.block, cw.border), place_src)
    assert "max_time_in_seconds = %d * time_limit" % r2.wall_cap_factor in place_src
    import n2s.route as R
    rk = inspect.signature(R.Router.__init__).parameters
    rc = r2.router
    assert (rk["bend_cost"].default, rk["cross_cost"].default, rk["near_cost"].default, rk["par_cost"].default) == \
        (rc.bend_cost, rc.cross_cost, rc.near_cost, rc.par_cost)
    assert inspect.signature(R.route_all).parameters["rrr_iters"].default == rc.rrr_iters
    import n2s.place as P
    pk = inspect.signature(P.place).parameters
    assert pk["workers"].default == r2.workers and pk["time_limit"].default == r2.det_time and pk["islands"].default


def test_from_env_flags_profiles_and_generic_switches():
    from n2s.config import EngineConfig, profile
    c = EngineConfig.from_env({"N2S_ABL": "nosym,method_v3_component_x", "N2S_CPSAT_WORKERS": "2",
                               "N2S_CPSAT_DET": "1"})
    assert c.symmetry == "off" and c.has("method_v3_component_x") and c.workers == 2 and c.deterministic
    assert c.abl == ("nosym", "method_v3_component_x")
    assert EngineConfig.from_env({"N2S_PROFILE": "r3"}) == profile("r3")
    assert EngineConfig.from_env({}) == profile("r2")
    r3 = profile("r3")
    assert r3.gate == "cert" and r3.label_gate == "g_free" and not r3.islands and r3.wall_cap_factor is None
    assert hash(r3) and r3.key() != profile("r2").key()
    assert r3.replace(params={"beam": 3}).get("beam") == 3
    with pytest.raises(ValueError):
        profile("r9")


# --------------------------------------------------------------------------------------------- D. schema and verdict
def _row(**kw):
    base = dict(input_complete=True, exact_bound=True, interface_complete=True, exact_attr=None, lint_clean=True,
                verify_undecided=False, exact_topo=True)
    base.update(kw)
    return base


def test_compose_verified_and_levels():
    from n2s.schema import compose_levels, compose_verified
    assert compose_verified(_row()) and compose_verified(_row(exact_attr=True))
    for k, v in (("exact_attr", False), ("verify_undecided", True), ("input_complete", False),
                 ("exact_bound", False), ("interface_complete", False), ("lint_clean", False)):
        assert not compose_verified(_row(**{k: v})), k
    assert compose_levels(_row()) == {"verified": True, "exact_full": None, "visible_full": None,
                                      "verify_level": "bound"}
    assert compose_levels(_row(exact_attr=True), visible=False)["visible_full"] is False
    assert compose_levels(_row(exact_attr=True), visible=True) == {"verified": True, "exact_full": True,
                                                                   "visible_full": True, "verify_level": "full"}
    assert compose_levels(_row(exact_attr=True), flat=True)["verify_level"] == "full_flat"
    assert compose_levels(_row(exact_attr=False))["verify_level"] == "topo"
    assert compose_levels(_row(exact_attr=False, exact_topo=False))["verify_level"] == "fail"


def test_normalize_row_maps_schema2_and_never_invents_a_verdict():
    from n2s.schema import check_row, normalize_row
    old = {"id": "ag0001", "exact_strict": True, "exact_nobulk": True, "ports_named": 3, "crossings": 2}
    new = normalize_row(old)
    assert new == {"id": "ag0001", "exact_topo": True, "exact_topo_nobulk": True, "ports_shown": 3, "crossings": 2,
                   "schema": 2}
    assert "verified" not in new and "exact_bound" not in new and "exact_strict" in old
    assert normalize_row({"schema": 3, "verified": False}) == {"schema": 3, "verified": False}
    assert any("forbidden" in p for p in check_row({"schema": 3, "exact_strict": True}))


def test_issue_registry_is_the_union_of_the_designs():
    from n2s.verdict import ISSUE_CODES, SOUNDNESS_CODES, Verdict, issues_field, make_issue
    i1 = {"StaleValue", "VisibleTextMismatch", "RefUnresolved", "RefWrongKind", "DanglingWireEnd", "FreeTextNearWire",
          "UnattachedPin"}
    i2 = {"UnknownName", "AliasConflict", "TextlessSupplyGlyph", "FloatingLabel", "DeviceTextGrammar", "CaseCollision",
          "DeviceUnknown", "DeviceMissing", "DeviceDuplicate", "DeviceUnnamed", "DeviceKindMismatch",
          "ImpliedBulkUnresolved", "RoleShapeMismatch", "UnrecognizedElectricalCell", "PortDirectionMismatch",
          "HiddenVisibleMismatch", "UntypedText"}
    i7 = {"LabelConflict", "NetNameConflict", "NetNameSplit", "DuplicateInstance", "KindSymbolMismatch",
          "ParamUnparseable", "ExtraPageWithElectricalCells", "NotVisible", "NetRenamed"}
    assert (i1 | i2 | i7) <= set(ISSUE_CODES)
    assert {"UnknownName", "ImpliedBulkUnresolved", "HiddenVisibleMismatch"} <= SOUNDNESS_CODES
    assert "UntypedText" not in SOUNDNESS_CODES and ISSUE_CODES["FreeTextNearWire"].severity == "warning"
    v = Verdict(issues=[make_issue("UntypedText", cell="t1"), make_issue("ImpliedBulkUnresolved", ref="M1")])
    assert [i.code for i in v.errors()] == ["ImpliedBulkUnresolved"]
    assert issues_field(v.issues) == "ImpliedBulkUnresolved;UntypedText"
    with pytest.raises(KeyError):
        make_issue("NotACode")
