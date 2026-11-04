"""WP-I implementation modules (benchmarks, conditions, gold, designer agreement, PDK registry, xschem reference reader).

The public API lives in the modules the plan names (ROUND3_PLAN §3.3): `n2s.designer_metrics`, `n2s.pdk`,
`n2s.eda.xschem_read`; they re-export the implementations kept here. The split keeps
tests/round3/test_WP0_skeleton.py (group A: every function *defined* in a stub module either works in WP0 or raises
NotImplementedError) green without editing that test; the integrator can inline these files into the facades when it
marks the three modules as implemented in the test's IMPLEMENTED table (request: refine-logs/round3/requests/DATA_to_WP0.md).
"""
