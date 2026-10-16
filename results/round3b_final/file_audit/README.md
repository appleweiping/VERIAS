# Independent audit of the final saved files

The auditor ran from server repository commit `825cbc25dd5df3b630c17757b33f57cf19bdf862`, after all 48 primary and 12 default jobs completed. It independently reopened both raw and display draw.io files, checked the input and engine hashes against the frozen manifest, and evaluated the actual saved geometry and data. Display files also passed the explicit junction-dot check. No model requests, searches, layout generation or threshold changes were made. Latency-only runs are outside this fixed 120-file denominator.

| Files | Planned / present | Electrically verified | Full visibility | Severe-free |
| --- | --- | --- | --- | --- |
| Primary raw | 48 / 48 | 48 | 48 | 48 |
| Primary display | 48 / 48 | 48 | 48 | 48 |
| Default raw | 12 / 12 | 12 | 11 | 11 |
| Default display | 12 / 12 | 12 | 11 | 11 |
| Total | 120 / 120 | 120 | 118 | 118 |

All 60 display files have their actual branch junctions marked. There are no missing files or electrical failures. The two visibility failures are the raw/display versions of `al_switched_capacitor_filter / rule_default / seed 0`: all three lines of `dev_m12` have a G4 ownership margin of -2.0 px, below the unchanged 4 px requirement. They remain severe failures; electrical verification does not erase them. No warning-only failures were found.

`summary.json` is the original auditor output; each `*.certificate.json` contains a saved-file hash, complete certificate and any junction report. `breakdown.json` groups those existing certificates and records the exact visibility failures. `audit.log` and `exit_code.txt` preserve the invocation's successful completion. Exit code 0 means every planned file passed electrical/junction verification, not that every file passed full visibility.

Frozen manifest SHA-256: `afae227eb47f17763db459bc9aacd3b152374a53209ac0b06411ed77739d3efe`.

Auditor SHA-256: `2aa33238a5facad972d05c074541ac1fc42feb54fe423310dc91a355025ba03f`.

Reproduce from the locked repository, using a new audit output directory:

```sh
export PYTHONPATH=src:.:scripts N2S_PROFILE=r3
export N2S_REPO="$PWD" N2S_DEV="$PWD" N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1 PYTHONHASHSEED=0
/media/lenovo/data2/anaconda3/envs/n2s/bin/python scripts/audit_align_delivery.py \
  --run /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment/formal_v4 \
  --out /new/empty/formal_v4_fileaudit
```

The actual server output remains at `/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment/formal_v4_fileaudit`. The frozen run's original files and result table were not modified.
