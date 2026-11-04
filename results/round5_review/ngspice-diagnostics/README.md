# Saved-drawing native verification

Implementation: `/workspace/Netlist2Schematic/scripts/verify_align_ngspice.py`.
Tests: `tests/round5/test_native_review_harness.py` plus
`tests/round5/test_native_registry_context.py` (63 passed, zero skipped with restored EDA tools after the named-pin, ground and undeclared-boundary fixes).

## Batch API

```python
from pathlib import Path
from scripts.verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed

report = verify_saved_drawing(
    source_circuit, saved_drawio,
    source_deck=Path(normalized_dut_path).read_text(),
    top=selected_top,
    out_dir=fresh_output_directory,
    testbench=None,
)
native_required_ok = required_structural_checks_passed(report)
```

`source_deck` is the independent audited source DUT text. It is never synthesized
from the project's `write_spice`. The saved drawing is read, its actual attributes
and geometry are exported, and xschem's actual native netlister supplies the other
simulation deck. Only actual typed port/supply terminals enter native membership;
the source declaration supplies their order and cannot recreate missing ports.

The additive `n2s.native-review.v1` result contains separate `drawing`, `native`,
`legacy_graph`, `pin_fidelity`, `structure`, `name_bound`, `ports`,
`inferred_native_boundary`, and `simulation` statuses. There is no aggregate
`verified` bit. Batch consumers must inspect every required status. Absent an
explicit Testbench, numerical status is `not_simulatable` with a blocker, even if
all structural checks pass. A structural failure cannot be overridden by a
numerical pass. Ordered ports are independently checked: deleting a port can
leave the device graph unchanged while its port contract fails.

Only a source interface explicitly marked inferred with both port lists empty
gets `ports.status=not_declared`. This is N/A, not a source-port pass. In that
case `inferred_native_boundary` must match the current saved drawing's actual
typed export boundary and ordering to the actual native header, and every
boundary net must already exist in the source. `verify_saved_drawing` supplies
that drawing automatically. A standalone `verify_native_bundle` requires its
optional `boundary_drawing` path for this obligation; without it the boundary
stays `not_checked` and the shared helper returns false. Explicit declared
zero-port cells still require an exactly empty native header. Global rail glyphs
are not promoted to inferred formal ports. A real unnamed typed ground means
node 0, and is a formal terminal only when 0 is actually declared by the source;
ordinary labels cannot substitute for ground or port terminals.

The shared helper requires native extraction, strict structure, name-bound and
pin-fidelity success, followed by either strict source-port success or source
ports N/A with a checked saved-drawing boundary. Saved drawing and presentation
success remain the caller's separate acceptance gates. Failed/unknown/unchecked
obligations cannot pass. The CLI uses this same helper.

Both verification APIs accept optional `registry=None` and forward an explicitly
supplied generic primitive registry to the native parser. The default continues
to leave unknown X masters as subcircuits. A registry supplies primitive meaning,
never device values, model cards or numerical readiness.

`pin_fidelity` binds devices by actual recovered identity and checks every named
pin role against the source without a net permutation: MOS d/g/s/b, passive p/n,
controlled-source cp/cn, BJT c/b/e, and supported generic/subcircuit roles. It also
compares kind, canonical model, all canonical electrical parameters including
explicit defaults, pin-attached records on their original role, and typed
references. Bare built-in MOS keywords retain existing canonicalization, while
named models may not disappear. `structure` requires both the existing graph
contract and this strict contract. The existing electrical-symmetry verdict is
retained in `legacy_graph`; graph/reverify semantics were not changed.

For numerical evidence, construct `Testbench(label, body, models, analyses,
scope)`. Supply exactly one `Xdut ... {dut}` in body, explicit model text (a comment
for a passive-only bench), and the applicable subset of op/ac/tran. Scope is
`explicit_models` or `diagnostic_generic`; neither claims PDK signoff. No `nfin`
or `nf` removal or missing sizing context is performed. The source DUT must be an
explicit selected `.subckt`. Flat source numerical checks remain blocked until
an audited DUT scope is provided. Use absolute model include paths because the
simulator runs in an isolated temporary directory.

Numerical outputs retain the actual source/other `deck.cir`, `process.json`,
stdout/stderr and each requested ASCII raw under `ngspice/`. Use fresh output
directories; the simulator rejects preexisting evidence directories rather than
mixing old raw files into new results. Simulation windows remain the existing
simcheck defaults; the two recorded fixtures explicitly choose applicable analyses.

## Reproduction

```bash
cd /workspace/Netlist2Schematic
source /workspace/n2s-cloud/env.sh
source /workspace/n2s-cloud/eda-env.sh
python -m pytest -q tests/round5/test_native_review_harness.py
python scripts/verify_align_ngspice.py --diagnostic-fixture divider --out /new/empty/divider
python scripts/verify_align_ngspice.py --diagnostic-fixture five_transistor --out /new/empty/ota
```

CLI exit codes: 0 for all requested checks passed, 1 for a structural/native
failure, 2 for numerical failure/unsupported. `--structure-only` explicitly omits
numerical acceptance. Batch runners should use the full report instead of only
the command exit code.

## Actual retained evidence

The fixture evidence below predates the additive strict-pin axis; all fixture
positive/mutation cases were also rerun successfully under the strict code in
the accumulated suite. The new review counterexample and its original source were
independently materialized under
`/workspace/n2s-cloud/CAMPAIGN_REVIEW_EVIDENCE/tia_ordered_pin_fix/`: original,
independently recreated N0 vertical flip, and reviewer-supplied flipped drawing.
Original passes all axes. Both flips retain legacy graph/name-bound/ports success
but fail `pin_fidelity` and strict `structure`, identifying N0.d vout→n1 and
N0.s n1→vout. See that directory's `summary.json` and actual xschem netlists.

- `/workspace/n2s-cloud/ground-port-probe/harness_fix_r1/`: real run-01 telescopic
  drawing retains all 10 declared ports and 40 pins; deletion and label-only
  controls cannot recreate the explicit zero port. The clean native iopin-to-label
  edit retains all pins/attributes but fails the interface.
- `/workspace/n2s-cloud/inferred-boundary-harness/`: real run-01 whole-deck
  cascode has source ports N/A and a checked six-terminal drawing boundary.
  Four native header mutations (delete output, add existing internal net, add
  unknown net, exchange terminal order) all preserve 94 device pins/attributes
  yet fail the boundary and required profile. Standalone without a saved drawing
  remains not_checked and fails the profile. Source port N/A never counts as pass.
- `/workspace/n2s-cloud/registry-harness/`: the same actual six-MOS bundle passes
  with the explicit prepared-input registry and fails strict device/pin checks
  under the unchanged default; neither result claims numerical simulation.

- `divider_numeric/report.json`: saved draw.io → actual xschem netlist → ngspice
  op/ac/tran, 631 compared values, normalized error 0, no substituted models.
- `five_transistor_numeric/report.json`: explicitly constructed long-channel
  diagnostic five-transistor OTA, op/ac, 239 compared values, max normalized
  error 1.2169e-7, no substituted models. This is **not** a simulation of the
  original ALIGN FinFET sizing and is not a dataset performance result.
- `align_five_transistor/report.json`: real original ALIGN five-transistor
  source and previously saved framework deliverable, drawing/native/device
  attributes/name/ordered-port checks pass; nfin/nf retained; numerical status
  `not_simulatable` because no compatible model and bench were supplied.
- `mutation_controls/`: direct edits to actual saved native files. R2 2k→2.1k
  fails both attributes and numerical comparison. Removing its lower rail wire
  fails structure/interface and blocks numerical acceptance. Removing the
  actual output port fails ordered ports and blocks numerical acceptance;
  sidecar/source metadata does not restore it. Summary: `controls.json`.
- `/workspace/n2s-cloud/run-native-harness-controls.py` reproduces the fixed
  evidence controls after positive fixture outputs exist, using fresh control
  directories. It does not replace normal batch input preparation.

These checks establish bounded electrical consistency and mutation rejection.
They do not judge official-image arrangement or cover all 39 data pairs.
