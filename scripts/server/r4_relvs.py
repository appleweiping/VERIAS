"""Re-run the independent check of the round-4 drawings with the updated name-bound comparison (extra-instance guard).
The updated r4_native_lvs is imported first so the cached module is the one every forked worker uses."""
import runpy
import sys
X = "/root/autodl-tmp/n2s/dev3/x"
F = "/root/autodl-tmp/n2s/runs/r4_final"
sys.path.insert(0, X)
import r4_native_lvs  # noqa: E402,F401  (cached: later imports resolve to this module)
which = sys.argv[1]
if which == "designer":
    sys.argv = ["r4_lvs_selected.py", "--run", F + "/designer", "--out", F + "/lvs_designer2", "--workers", "6"]
    runpy.run_path("/root/autodl-tmp/n2s/repo/scripts/r4_lvs_selected.py", run_name="__main__")
else:
    sys.argv = ["r4_native_lvs.py", "--out", F + "/lvs_review2", "--glob", F + "/review/*/*.drawio"]
    runpy.run_path(X + "/r4_native_lvs.py", run_name="__main__")
