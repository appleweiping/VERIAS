#!/usr/bin/env bash
set -euo pipefail
TASK_SCRIPTS=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$TASK_SCRIPTS/env.sh"
test "$(uname -s)/$(uname -m)" = Linux/x86_64 || { echo 'The EDA lock requires Linux x86_64' >&2; exit 2; }
mkdir -p "$N2S_CLOUD_PREFIX/bootstrap" "$N2S_CLOUD_PREFIX/eda-cache"
# Verify the fixed bootstrap archive before extracting or executing it.
python3 - "$TASK_SCRIPTS/bootstrap.lock.json" "$N2S_CLOUD_PREFIX/bootstrap" <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path
row = json.loads(Path(sys.argv[1]).read_text())["micromamba"]
base = Path(sys.argv[2])
archive = base / "micromamba.tar.bz2"
if not archive.exists():
    subprocess.run(["curl", "--fail", "--location", "--retry", "2", "--connect-timeout", "20",
                    "--max-time", "120", "--proto", "=https", "--proto-redir", "=https",
                    "--tlsv1.2", row["url"], "--output", str(archive)], check=True)
if hashlib.sha256(archive.read_bytes()).hexdigest() != row["sha256"]:
    raise SystemExit("micromamba archive checksum mismatch; refusing to extract")
subprocess.run(["tar", "-xjf", str(archive), "-C", str(base), "bin/micromamba"], check=True)
PY
if [ ! -d "$N2S_CLOUD_PREFIX/eda/conda-meta" ]; then
  # Upstream explicit URL fragments pin MD5; SHA256 is independently checked below.
  "$N2S_CLOUD_PREFIX/bootstrap/bin/micromamba" --no-rc --root-prefix "$N2S_CLOUD_PREFIX/eda-cache" \
    create --yes --always-copy --prefix "$N2S_CLOUD_PREFIX/eda" --file "$TASK_SCRIPTS/eda-explicit.txt"
fi
python3 "$TASK_SCRIPTS/verify-eda-packages.py" --prefix "$N2S_CLOUD_PREFIX"
python3 "$TASK_SCRIPTS/configure-eda.py" --prefix "$N2S_CLOUD_PREFIX" --repo "$N2S_REPO"
