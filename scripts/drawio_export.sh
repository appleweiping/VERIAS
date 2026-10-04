#!/usr/bin/env bash
# Headless draw.io export on the server.  Usage: drawio_export.sh <in.drawio|dir> <out.png|dir> [png|svg|pdf] [scale]
set -euo pipefail
IN="$1"; OUT="$2"; FMT="${3:-png}"; SCALE="${4:-2}"
DRAWIO=/media/lenovo/data2/netlist2schematic/tools/drawio-app/drawio
EXTRA=()
[ -d "$IN" ] && EXTRA+=(-r)
[ "$FMT" = "png" ] && EXTRA+=(-s "$SCALE" -b 10)
[ "$FMT" = "pdf" ] && EXTRA+=(--crop)
timeout 900 xvfb-run -a "$DRAWIO" --no-sandbox --disable-gpu -x -f "$FMT" "${EXTRA[@]}" -o "$OUT" "$IN" 2>&1 \
  | grep -v -E "Fontconfig|dbus|GPU|gpu_|Gtk|libva|viz_main|ERROR:bus" || true
