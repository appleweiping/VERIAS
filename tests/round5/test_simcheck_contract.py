"""Fail-closed numerical evidence; mocked outputs exercise failures independent of tool availability."""
from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from n2s import simcheck as SC


DECK = "* divider\nV1 in 0 DC 1 AC 1\nR1 in out 1k\nR2 out 0 1k\n.end"
PLOTS = {"op": "Operating Point", "ac": "AC Analysis", "tran": "Transient Analysis"}


def raw(analysis="op", names=("v(out)",), points=((0.5,),), flags="real"):
    rows = ["Title: test", f"Plotname: {PLOTS[analysis]}", f"Flags: {flags}",
            f"No. Variables: {len(names)}", f"No. Points: {len(points)}", "Variables:"]
    rows += [f"\t{i}\t{name}\tvoltage" for i, name in enumerate(names)]
    rows += ["Values:"]
    for i, point in enumerate(points):
        rows += [f"{i}\t{point[0]}"] + [f"\t{v}" for v in point[1:]]
    return "\n".join(rows) + "\n"


def fake_runs(monkeypatch, source, other=None):
    outputs = iter((source, source if other is None else other))
    monkeypatch.setattr(SC, "_run", lambda *args, **kwargs: ("mock ngspice", next(outputs)))


def complete_raw(analysis):
    if analysis == "op":
        return raw()
    axis, stop = ("frequency", 1e9) if analysis == "ac" else ("time", 100e-9)
    start = 1 if analysis == "ac" else 0
    return raw(analysis, names=(axis, "v(out)"), points=((start, 0.5), (stop, 0.5)))


def check(**kwargs):
    return SC.sim_agree(DECK, DECK, models="* explicit no-model resistor circuit", **kwargs)


def test_finite_requested_plots_agree(monkeypatch):
    fake_runs(monkeypatch, {a: complete_raw(a) for a in PLOTS})
    rep = check()
    assert rep["agree"] and rep["compared"] == 9 and not rep["errors"]


@pytest.mark.parametrize("side", ("source", "other"))
def test_partial_requested_analysis_cannot_agree(monkeypatch, side):
    full = {a: complete_raw(a) for a in PLOTS}
    partial = {"op": raw()}
    fake_runs(monkeypatch, partial if side == "source" else full,
              partial if side == "other" else full)
    rep = check()
    assert not rep["agree"] and any(side in e and "ac" in e for e in rep["errors"])


@pytest.mark.parametrize("output", [
    {}, {"op": "not a raw plot"}, {"op": raw("ac")},
    {"op": raw(points=())}, {"op": raw(names=(), points=())},
    {"op": raw(names=("time",))},
    {"op": raw().replace("No. Points: 1", "No. Points: 2")},
    {"op": raw(names=("v(out)", "v(out)"), points=((0.5, 0.5),))},
])
def test_missing_empty_wrong_or_truncated_evidence_fails(monkeypatch, output):
    fake_runs(monkeypatch, output)
    rep = check(analyses=("op",))
    assert not rep["agree"] and rep["errors"]


@pytest.mark.parametrize("value,flags", [("nan", "real"), ("inf", "real"), ("-inf", "real"),
                                          ("0.5,nan", "complex"), ("inf,0", "complex")])
def test_nonfinite_real_or_complex_vectors_fail(monkeypatch, value, flags):
    fake_runs(monkeypatch, {"op": raw(points=((value,),), flags=flags)})
    rep = check(analyses=("op",))
    assert not rep["agree"] and any("nonfinite" in e for e in rep["errors"])


@pytest.mark.parametrize("extra_in", ("source", "other"))
def test_vector_set_comparison_is_symmetric(monkeypatch, extra_in):
    plain = {"op": raw()}
    extra = {"op": raw(names=("v(out)", "v(extra)"), points=((0.5, 1),))}
    fake_runs(monkeypatch, extra if extra_in == "source" else plain,
              extra if extra_in == "other" else plain)
    rep = check(analyses=("op",))
    assert not rep["agree"] and any("v(extra)" in s for s in rep["missing"])


def test_rename_collision_cannot_hide_an_extra_vector(monkeypatch):
    fake_runs(monkeypatch, {"op": raw()},
              {"op": raw(names=("v(out)", "v(alias)"), points=((0.5, 0.5),))})
    rep = check(analyses=("op",), rename={"alias": "out"})
    assert not rep["agree"] and any("collision" in e for e in rep["errors"])


def test_bijective_rename_and_real_difference(monkeypatch):
    fake_runs(monkeypatch, {"op": raw()}, {"op": raw(names=("v(native)",))})
    assert check(analyses=("op",), rename={"native": "out"})["agree"]
    fake_runs(monkeypatch, {"op": raw()}, {"op": raw(points=((0.6,),))})
    rep = check(analyses=("op",))
    assert not rep["agree"] and rep["worst"] is not None


@pytest.mark.parametrize("kwargs", [
    {"analyses": ()}, {"analyses": ("op", "noise")}, {"analyses": "op"},
    {"analyses": None}, {"analyses": 1},
    {"rel": -1}, {"abs_": -1}, {"rel": float("nan")}, {"abs_": float("inf")},
])
def test_invalid_configuration_is_an_explicit_error(kwargs):
    with pytest.raises(ValueError):
        check(**kwargs)


def test_zero_tolerance_means_exact_comparison(monkeypatch):
    fake_runs(monkeypatch, {"op": raw()})
    assert check(analyses=("op",), rel=0, abs_=0)["agree"]
    fake_runs(monkeypatch, {"op": raw()}, {"op": raw(points=((0.6,),))})
    assert not check(analyses=("op",), rel=0, abs_=0)["agree"]


def test_vector_length_mismatch_fails(monkeypatch):
    fake_runs(monkeypatch, {"op": raw()}, {"op": raw(points=((0.5,), (0.5,)))})
    rep = check(analyses=("op",))
    assert not rep["agree"] and any("length" in e for e in rep["missing"])


@pytest.mark.parametrize("error", [FileNotFoundError("missing simulator"),
                                   subprocess.TimeoutExpired("ngspice", 1),
                                   subprocess.CalledProcessError(1, "ngspice")])
def test_execution_errors_return_failed_agreement(monkeypatch, error):
    def fail(*args, **kwargs):
        raise error
    monkeypatch.setattr(SC, "_run", fail)
    rep = check(analyses=("op",))
    assert not rep["agree"] and rep["errors"] and rep["compared"] == 0


def test_nonzero_process_cannot_be_accepted_even_with_raw_output(monkeypatch):
    def process(args, cwd, **kwargs):
        Path(cwd, "op.raw").write_text(raw())
        return subprocess.CompletedProcess(args, 7, "partial output", "failed analysis")
    monkeypatch.setattr(SC.subprocess, "run", process)
    rep = check(analyses=("op",), exe="fake-ngspice")
    assert not rep["agree"] and any("exit status 7" in e for e in rep["errors"])


def test_listing_only_controls_get_explicit_success_exit(monkeypatch):
    def process(args, cwd, **kwargs):
        text = Path(cwd, "deck.cir").read_text()
        assert "listing e\nquit 0\n.endc" in text
        return subprocess.CompletedProcess(args, 0, "listing", "")
    monkeypatch.setattr(SC.subprocess, "run", process)
    assert SC._run(DECK, ["listing e"], "fake-ngspice") == ("listing", {})


@pytest.mark.skipif(not SC.find_ngspice(), reason="ngspice not installed on this host")
def test_native_failed_analysis_cannot_reuse_a_previous_plot(monkeypatch):
    # ngspice can exit 0 and write the previous OP plot as ac.raw after an invalid control.
    monkeypatch.setattr(SC, "AC_SWEEP", "not_an_analysis")
    rep = check(analyses=("op", "ac"))
    assert not rep["agree"] and rep["errors"]


@pytest.mark.parametrize("analysis,names,points", [
    ("tran", ("time", "v(out)"), ((0, 1), (50e-9, 1))),
    ("tran", ("time", "v(out)"), ((1e-9, 1), (100e-9, 1))),
    ("tran", ("time", "v(out)"), ((0, 1), (0, 1), (100e-9, 1))),
    ("tran", ("time", "v(out)"), ((0, 1), (90e-9, 1), (50e-9, 1), (100e-9, 1))),
    ("ac", ("frequency", "v(out)"), ((1, 1), (1e6, 1))),
    ("ac", ("frequency", "v(out)"), ((10, 1), (1e9, 1))),
    ("ac", ("frequency", "v(out)"), ((1, 1), (1e9, 1), (1e9, 1))),
    ("tran", ("v(out)",), ((1,), (1,))),
    ("op", ("temperature",), ((27,),)),
])
def test_incomplete_or_invalid_sweep_coordinates_fail(monkeypatch, analysis, names, points):
    fake_runs(monkeypatch, {analysis: raw(analysis, names=names, points=points)})
    rep = check(analyses=(analysis,))
    assert not rep["agree"] and rep["errors"]


@pytest.mark.parametrize("log", ["Error: bad expression", "Fatal: failed", "tran simulation(s) aborted",
                                  "doAnalyses: TRAN: Timestep too small"])
def test_explicit_simulation_error_rejects_even_complete_finite_raw(monkeypatch, log):
    monkeypatch.setattr(SC, "_run", lambda *a, **kw: (log, {"op": raw()}))
    rep = check(analyses=("op",))
    assert not rep["agree"] and any("ngspice reported an error" in e for e in rep["errors"])


def test_circuit_title_containing_error_words_is_not_an_error_log(monkeypatch):
    monkeypatch.setattr(SC, "_run", lambda *a, **kw: (
        "Circuit: * demonstration of timestep too small / error / simulation(s) aborted", {"op": raw()}))
    assert check(analyses=("op",))["agree"]


@pytest.mark.skipif(not SC.find_ngspice(), reason="ngspice not installed on this host")
@pytest.mark.parametrize("mutate", (False, True))
def test_native_aborted_finite_transient_is_not_complete(tmp_path, mutate):
    source = "* failed transient\nB1 out 0 v={sqrt(50n-time)}\nR1 out 0 1k\n.end"
    other = source.replace("sqrt(50n-time)", "sqrt(50n-time)+(time>60n?1:0)") if mutate else source
    evidence = tmp_path / "run"
    rep = SC.sim_agree(source, other, models="* no models", analyses=("tran",), evidence_dir=evidence)
    assert not rep["agree"] and rep["errors"] and rep["compared"] == 0
    for side in ("source", "other"):
        saved = evidence / side
        plot = SC.parse_raw_ascii((saved / "tran.raw").read_text())[0]
        assert plot["points"] and plot["points"][-1][plot["vars"].index("time")] < 51e-9
        assert "simulation(s) aborted" in (saved / "stderr.log").read_text()
        assert json.loads((saved / "process.json").read_text())["returncode"] == 0


@pytest.mark.parametrize("returncode", (0, 7))
def test_evidence_keeps_success_and_failure_outputs(monkeypatch, tmp_path, returncode):
    def process(args, cwd, **kwargs):
        Path(cwd, "op.raw").write_text(raw())
        return subprocess.CompletedProcess(args, returncode, "partial output", "process diagnostic")
    monkeypatch.setattr(SC.subprocess, "run", process)
    evidence = tmp_path / "run"
    rep = check(analyses=("op",), exe="fake-ngspice", evidence_dir=evidence)
    assert rep["agree"] == (returncode == 0)
    for side in ("source", "other"):
        saved = evidence / side
        assert (saved / "deck.cir").read_text().startswith("* divider")
        assert (saved / "op.raw").read_text() == raw()
        assert (saved / "stdout.log").read_text() == "partial output"
        assert (saved / "stderr.log").read_text() == "process diagnostic"
        assert json.loads((saved / "process.json").read_text())["returncode"] == returncode
    with pytest.raises(ValueError, match="must be empty"):
        check(analyses=("op",), evidence_dir=evidence)


def test_timeout_evidence_preserves_partial_logs(monkeypatch, tmp_path):
    def process(args, cwd, **kwargs):
        raise subprocess.TimeoutExpired(args, 1, output=b"started", stderr=b"not finished")
    monkeypatch.setattr(SC.subprocess, "run", process)
    evidence = tmp_path / "run"
    rep = check(analyses=("op",), exe="fake-ngspice", evidence_dir=evidence)
    assert not rep["agree"]
    assert (evidence / "source/stdout.log").read_text() == "started"
    assert (evidence / "source/stderr.log").read_text() == "not finished"


@pytest.mark.skipif(not SC.find_ngspice(), reason="ngspice not installed on this host")
def test_native_fatal_model_error_is_a_failed_result():
    other = DECK.replace("R2 out 0 1k", "M1 out in 0 0 undefined_model")
    rep = SC.sim_agree(DECK, other, models="* explicit missing model", analyses=("op",))
    assert not rep["agree"] and any("CalledProcessError" in e for e in rep["errors"])


@pytest.mark.parametrize("error", [FileNotFoundError("ngspice missing"), RuntimeError("raw unavailable")])
def test_reverify_simulation_exception_is_an_error(monkeypatch, error):
    from n2s.eda import xschem
    from n2s import graph
    from n2s import reverify as RV
    from n2s.binding import effective_interface
    from n2s.netlist import parse_netlist
    source = parse_netlist(DECK, "divider")
    ren = copy.deepcopy(source)
    ren.interface = effective_interface(source)
    ren.meta["xschem_netlist"] = DECK
    monkeypatch.setattr(xschem, "renetlist", lambda text: ren)
    monkeypatch.setattr(RV, "_name_pinned_sch", lambda *args: True)
    monkeypatch.setattr(graph, "verify", lambda *args: SimpleNamespace(verified=True, issues=[]))
    def fail(*args, **kwargs):
        raise error
    monkeypatch.setattr(SC, "sim_agree", fail)
    assert RV.reverify("mock", source=source, fmt="sch", sim=False).verified
    report = RV.reverify("mock", source=source, fmt="sch", sim=True)
    assert not report.verified and report.lint["sim"]["agree"] is False
    assert report.lint["sim_error"] == str(error)
    assert any(i.severity == "error" and "ngspice check failed" in i.detail for i in report.issues)
