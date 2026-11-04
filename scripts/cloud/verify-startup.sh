#!/usr/bin/env bash
# Default: cheap startup checks. Optional --native or --generation does more work.
set -euo pipefail
TASK_SCRIPTS=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$TASK_SCRIPTS/env.sh"
source "$TASK_SCRIPTS/eda-env.sh"
source "$TASK_SCRIPTS/pdk-env.sh"
cd "$N2S_REPO"
case "${1:-}" in ''|--native|--generation) ;; *) echo 'usage: verify-startup.sh [--native|--generation]' >&2; exit 2 ;; esac
uv pip check --python "$PYTHON"
python - "$TASK_SCRIPTS/python-constraints.txt" <<'PY'
import importlib.metadata, io, sys
from pathlib import Path
import cairosvg, defusedxml, matplotlib, networkx, numpy, ortools, pandas, PIL, pytest, scipy
from pptx import Presentation
from n2s import netlist, search
from n2s.datasets import DATA
assert sys.version_info[:3] == (3, 11, 17), sys.version
for line in Path(sys.argv[1]).read_text().splitlines():
    if line and not line.startswith('#'):
        name, version = line.split('==')
        assert importlib.metadata.version(name) == version, line
assert DATA.is_dir(), DATA
png = cairosvg.svg2png(bytestring=b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10" fill="white"/></svg>')
assert png.startswith(b'\x89PNG\r\n\x1a\n')
presentation = Presentation()
stream = io.BytesIO()
presentation.save(stream)
assert stream.getvalue().startswith(b'PK')
print('Python 3.11.17, 34 constrained packages, dataset path, CairoSVG and PPTX writer ready')
PY
for task_tool in "$N2S_XSCHEM" "$N2S_NGSPICE" "$N2S_NETGEN" "$N2S_NETGEN_LVS" "$N2S_EDA_TOOLS/xschem_netlist.sh"; do
  test -x "$task_tool" || { printf 'Missing executable: %s\n' "$task_tool" >&2; exit 1; }
done
python - <<'PY'
import os, subprocess
tool_env = dict(os.environ)
tool_env.pop('DISPLAY', None)
run = subprocess.run([os.environ['N2S_XSCHEM'], '--version'], env=tool_env,
                     text=True, capture_output=True, timeout=20)
output = run.stdout + run.stderr
# This pinned Xschem build deliberately returns 1 for its version-only command.
assert run.returncode in (0, 1) and 'XSCHEM V3.4.5' in output, (run.returncode, output)
print(output.strip())
PY
timeout 20 "$N2S_NGSPICE" --version
env -u DISPLAY timeout 20 "$N2S_NETGEN" -batch </dev/null
python "$TASK_SCRIPTS/install-pdk-symbols.py" --verify-only
case "${1:-}" in
  --native)
    task_check_dir=$(mktemp -d "$N2S_CLOUD_PREFIX/native-startup.XXXXXX")
    python scripts/run_native_smoke.py --out "$task_check_dir/flat"
    python scripts/run_hierarchy_native_smoke.py --out "$task_check_dir/hierarchy"
    python -m pytest -q tests/round3/test_EDA_xschem.py -k pdk_devices --junitxml="$task_check_dir/pdk-symbols.xml"
    printf 'Native startup evidence: %s\n' "$task_check_dir"
    ;;
  --generation)
    task_check_dir=$(mktemp -d "$N2S_CLOUD_PREFIX/generation-startup.XXXXXX")
    python scripts/r4_run_designer.py --out "$task_check_dir" --arms rules --ids five_transistor_ota --seeds 0 --workers 1
    python - "$task_check_dir" <<'PY'
import json, sys
from pathlib import Path
import cairosvg
from PIL import Image
from n2s.drawio import read_drawio
from n2s.junctions import write_presentation
from n2s.reverify import reverify
from run_align_deepseek import load_item
out = Path(sys.argv[1])
job = out / 'al_five_transistor_ota__rules__s0'
row = json.loads((job / 'row.json').read_text())
assert row['verified'] and row['n_unique'] == 24, row
deck = Path('results/round3b_final/formal_v4/inputs/five_transistor_ota.sp')
circuit = load_item(deck)['circuit']
sch = read_drawio((job / 'selected.drawio').read_text(), row['cid'], scene=True)
destination = out / 'five_transistor_ota.drawio'
report = write_presentation(circuit, sch, destination)
assert report['presentation_ok'] and report['after']['visible_full'], report
verdict = reverify(str(destination), source=str(deck))
assert verdict.verified, verdict.issues
cairosvg.svg2png(url=str(destination.with_suffix('.svg')), write_to=str(destination.with_suffix('.png')),
                output_width=1400, background_color='white')
with Image.open(destination.with_suffix('.png')) as image:
    image.load()
    assert image.width == 1400 and image.height > 0
print('24 candidates; presentation, saved-file verification and PNG passed:', out)
PY
    ;;
esac
