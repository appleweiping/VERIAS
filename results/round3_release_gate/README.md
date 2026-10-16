# Final saved-file compatibility gate

This gate reads **122 existing saved drawings** with the final integrated source.
It performs no search, layout, candidate selection, or API calls, and does not
replace the original experiments. Per-file certificates, source/deck/drawing
hashes, and X/Lw/J/bends/wire-length/area measurements are preserved here.

The combined gate passes: zero exceptions, zero regressions among previously
verified files, zero visibility regressions, and zero recorded geometry changes.
The five original switched-capacitor filter drawings gain the expected OPTION
card fix; their original frozen result rows remain untouched. Five known
`rule_default` failures remain failures. Thus this is **117/122 verified**, not a
claim that every output verifies. **52/122 have visible_full=True**; electrical
fidelity and full visible readability are different conditions.

| Population | Files | Verified after replay | Visible full |
|---|---:|---:|---:|
| Main search | 80 | 80 | 34 |
| Rule default | 12 | 7 | 3 |
| Latency | 6 | 6 | 4 |
| Equal actual candidate count supplement | 16 | 16 | 8 |
| Soft-constraint comparator reproduction | 2 | 2 | 2 |
| OPTION repair reproduction | 5 | 5 | 0 |
| Explicit model-mode smoke | 1 | 1 | 1 |

`SUMMARY.json` records the precise gate and retained failures. `results.json`
contains every complete certificate and comparison; `certificates/` has the
same records individually. `artifact_manifest.json` identifies the unchanged
saved files. `final_sources.json` hashes the 98 Python/SKILL-backend source files
included by the replay script. Combined source SHA-256:
`153e405b1472ee4d821b91594f683b32ea7edcc58e01127a99cd34220bc39069`.
The source snapshot also includes test fixtures and the acceptance runner.

From the independent final runtime (`hierarchy_tree`) on the server:

```sh
PYTHONPATH=src:. N2S_REPO=$PWD N2S_DEV=$PWD N2S_PROFILE=r3 \
PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
python scripts/replay_release_certificates.py --base .. \
  --out ../release_certificates --expected-sources ../release_final_sources.json
```

Use a new output directory for a reproduction; the script refuses to overwrite
an earlier replay. The original frozen runtime and all original artifacts are
retained. Reader-only isolated replay evidence is stored with the original main
and equal-candidate campaigns; this combined gate additionally includes the
final contract, symmetry, and display code.
