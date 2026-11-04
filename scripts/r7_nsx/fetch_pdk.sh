#!/bin/bash
# Round 7 (NSX generality test): fetch the pinned PDK symbol libraries that stage-2 netlisting used
# (refine-logs/round3/TOOLCHAIN.md section 2 and 3.2/3.3) into an open_pdks layout:
#   $NSX/pdk/sky130A/libs.tech/xschem/...      open_pdks sky130A 1.0.471 (litex-hub conda package, sha256 checked)
#   $NSX/pdk/ihp-sg13g2/libs.tech/xschem/...   IHP-Open-PDK v0.3.0 (sparse, blob-less clone, commit checked)
# Only what xschem netlisting needs is kept (the PDK xschem libraries and xschemrc, the netgen setup files, the
# licence/provenance files); the 1.3 GB sky130 archive is deleted after extraction.
#
# usage: bash scripts/r7_nsx/fetch_pdk.sh [NSX_DIR]        (default /tmp/claude-0/r7/nsx)
# Every download lands in its own directory under $NSX/dl/; nothing from a download is executed or sourced.
set -euo pipefail
NSX=${1:-/tmp/claude-0/r7/nsx}
DL=$NSX/dl
PDK_ROOT=$NSX/pdk
mkdir -p "$DL" "$PDK_ROOT"

# ------------------------------------------------------------------ pins (TOOLCHAIN.md section 2)
SKY_URL=https://conda.anaconda.org/litex-hub/noarch/open_pdks.sky130a-1.0.471_0_g97d0844-20240223_100318.tar.bz2
SKY_SHA256=37736ab56036733eaaff5f8f77a42c98caf75c82bc6b5dae59a727d24eabdd83
SKY_MD5=3f9dab167b1bac3a6636f3f4311eb17e
SKY_BYTES=1317557998
IHP_URL=https://github.com/IHP-GmbH/IHP-Open-PDK.git
IHP_TAG=v0.3.0
IHP_COMMIT=5cccb161f7492697cfa52eb14dc03beb00bdca9e

log() { echo "[fetch_pdk $(date -u +%H:%M:%S)] $*"; }

# ------------------------------------------------------------------ sky130A (open_pdks 1.0.471 conda package)
if [ -f "$PDK_ROOT/sky130A/PROVENANCE.txt" ] && [ -f "$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc" ]; then
  log "sky130A already present ($PDK_ROOT/sky130A)"
else
  D=$DL/sky130a_conda
  mkdir -p "$D"
  A=$D/open_pdks.sky130a-1.0.471_0_g97d0844-20240223_100318.tar.bz2
  if [ ! -f "$A" ] || [ "$(stat -c %s "$A")" != "$SKY_BYTES" ]; then
    log "downloading $SKY_URL"
    curl -sS -L -C - --retry 5 --retry-delay 5 -o "$A" "$SKY_URL"
  fi
  got=$(sha256sum "$A" | cut -d' ' -f1)
  gotmd5=$(md5sum "$A" | cut -d' ' -f1)
  log "sha256 $got  md5 $gotmd5  bytes $(stat -c %s "$A")"
  [ "$got" = "$SKY_SHA256" ] || { echo "sha256 mismatch: $got != $SKY_SHA256" >&2; exit 1; }
  [ "$gotmd5" = "$SKY_MD5" ] || { echo "md5 mismatch: $gotmd5 != $SKY_MD5" >&2; exit 1; }
  X=$D/extract
  rm -rf "$X"; mkdir -p "$X"
  log "extracting the xschem / netgen subset (one bzip2 pass over the 9.4 GB stream)"
  # same subset as pw-server for these directories (TOOLCHAIN.md 3.2), minus ngspice models (not needed to netlist)
  tar -xjf "$A" -C "$X" --no-same-owner --wildcards \
      'share/pdk/sky130A/libs.tech/xschem/*' 'share/pdk/sky130A/libs.tech/netgen/*' \
      'share/pdk/sky130A/.config/*' 'info/index.json' 'info/about.json' 'info/git' 'info/has_prefix' \
      'info/recipe/meta.yaml'
  rm -rf "$X/share/pdk/sky130A/libs.tech/xschem/mips_cpu" "$X/share/pdk/sky130A/libs.tech/xschem/xschem_verilog_import"
  rm -rf "$PDK_ROOT/sky130A"
  mv "$X/share/pdk/sky130A" "$PDK_ROOT/sky130A"
  mkdir -p "$PDK_ROOT/sky130A/.conda_info"
  mv "$X/info/"* "$PDK_ROOT/sky130A/.conda_info/" 2>/dev/null || true
  cat > "$PDK_ROOT/sky130A/PROVENANCE.txt" <<EOF
open_pdks sky130A 1.0.471 subset (round 7, scripts/r7_nsx/fetch_pdk.sh, $(date -u +%Y-%m-%dT%H:%M:%SZ))
source  $SKY_URL
sha256  $SKY_SHA256 (checked)   md5 $SKY_MD5 (checked)   bytes $SKY_BYTES
kept    libs.tech/xschem (without mips_cpu/, xschem_verilog_import/), libs.tech/netgen, .config, conda info files
the archive was deleted after extraction
EOF
  rm -rf "$X" "$A"
  rmdir "$D" 2>/dev/null || true
  log "sky130A ready: $(du -sh "$PDK_ROOT/sky130A" | cut -f1), $(find "$PDK_ROOT/sky130A" -type f | wc -l) files"
fi

# ------------------------------------------------------------------ IHP-Open-PDK v0.3.0 (sparse, blob-less)
if [ -f "$PDK_ROOT/ihp-sg13g2/PROVENANCE.txt" ] && [ -f "$PDK_ROOT/ihp-sg13g2/libs.tech/xschem/xschemrc" ]; then
  log "ihp-sg13g2 already present ($PDK_ROOT/ihp-sg13g2)"
else
  G=$DL/ihp_open_pdk
  rm -rf "$G"
  log "sparse clone $IHP_URL $IHP_TAG"
  git -c core.autocrlf=false clone --quiet --depth 1 --branch "$IHP_TAG" --filter=blob:none --no-checkout "$IHP_URL" "$G"
  git -C "$G" config core.autocrlf false
  git -C "$G" sparse-checkout set --cone ihp-sg13g2/libs.tech/xschem ihp-sg13g2/libs.tech/netgen
  git -C "$G" checkout --quiet "$IHP_TAG"
  head=$(git -C "$G" rev-parse HEAD)
  log "HEAD $head"
  [ "$head" = "$IHP_COMMIT" ] || { echo "IHP commit mismatch: $head != $IHP_COMMIT" >&2; exit 1; }
  rm -rf "$PDK_ROOT/ihp-sg13g2"
  mkdir -p "$PDK_ROOT/ihp-sg13g2/libs.tech"
  cp -a "$G/ihp-sg13g2/libs.tech/xschem" "$PDK_ROOT/ihp-sg13g2/libs.tech/xschem"
  [ -d "$G/ihp-sg13g2/libs.tech/netgen" ] && cp -a "$G/ihp-sg13g2/libs.tech/netgen" "$PDK_ROOT/ihp-sg13g2/libs.tech/netgen"
  for f in LICENSE README.md versions.txt; do
    [ -f "$G/$f" ] && cp -a "$G/$f" "$PDK_ROOT/ihp-sg13g2/IHP-Open-PDK.$f"
  done
  cat > "$PDK_ROOT/ihp-sg13g2/PROVENANCE.txt" <<EOF
IHP-Open-PDK $IHP_TAG subset (round 7, scripts/r7_nsx/fetch_pdk.sh, $(date -u +%Y-%m-%dT%H:%M:%SZ))
source  $IHP_URL  tag $IHP_TAG  commit $head (checked against $IHP_COMMIT)
kept    ihp-sg13g2/libs.tech/xschem, ihp-sg13g2/libs.tech/netgen, top-level LICENSE/README/versions.txt (renamed IHP-Open-PDK.*)
EOF
  # the clone keeps only commit/tree objects and the checked-out blobs; it is not needed after the copy
  rm -rf "$G"
  log "ihp-sg13g2 ready: $(du -sh "$PDK_ROOT/ihp-sg13g2" | cut -f1), $(find "$PDK_ROOT/ihp-sg13g2" -type f | wc -l) files"
fi

# sanity: the PDK device symbols that stage 2 resolved
for f in sky130A/libs.tech/xschem/sky130_fd_pr/nfet_01v8.sym ihp-sg13g2/libs.tech/xschem/sg13g2_pr/sg13_lv_nmos.sym; do
  [ -f "$PDK_ROOT/$f" ] || { echo "missing $PDK_ROOT/$f" >&2; exit 1; }
done
log "PDK_ROOT=$PDK_ROOT  total $(du -sh "$PDK_ROOT" | cut -f1)"
