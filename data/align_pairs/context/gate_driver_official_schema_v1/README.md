# Adopted gate-driver structural signature

These unchanged upstream texts come from ALIGN-public commit
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18` (BSD-3-Clause; LICENSE included).
The adjacent `gate_driver_official_schema_v1.json` records exact source paths,
Git blobs and SHA256 hashes. `align_inputs.registry_for` rechecks these bytes
when loading the opt-in profile.

Only `PCH_HVT -> PMOS [D,G,S,B]` is adopted, for the exact gate-driver source
and image recorded by the descriptor. The MockPDK model card is type evidence:
its numeric defaults are never parsed into the circuit or used for simulation.
`models.sp:25`, `library.py:47` and `model.py:55–65` form the declaration chain;
`read_library.py:15–29` shows that upstream callers explicitly select a PDK.
This original circuit contains no such library binding.

This is an official-MockPDK-schema-supported, image-corroborated structural
supplement. It is not a recovered original PDK, numerical model, voltage rating
or a full named-pin correspondence to the unlabelled reference image. Strict
source admission remains blocked. Spectre literal gnd remains distinct from0;
all10 source devices and40 ordered roles, M5 m=5, and M4/M6 lr/wr/nr survive.

Recreate runtime-local preparation metadata in a fresh output directory from
an initialized checkout (`scripts/cloud/{env,eda-env,pdk-env}.sh`):

```python
import json
from pathlib import Path
from n2s.align_inputs import prepare_gate_driver_supplement

out = Path('/tmp/n2s-gate-driver-prepared')
manifest = prepare_gate_driver_supplement(Path('data/align_pairs'), out)
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
```

For an actual saved drawing, the existing helper CLI uses the same validated
profile. Supply the freshly generated metadata and a fresh output path:

```bash
python scripts/verify_align_supplement.py \
  --metadata /tmp/n2s-gate-driver-prepared/manifest.json \
  --id cdb_pm_gate_driver_dldo \
  --drawing tests/round7/fixtures/gate_driver_bulk4.drawio \
  --out /tmp/n2s-gate-driver-native
```

The fixture is an exact copy of the corrected production saved artifact, not a
hand-built schematic. Its tests reread actual saved mutations and actual native
bundles. This helper verifies structural obligations only; presentation and
original numerical-model validation remain separate.
