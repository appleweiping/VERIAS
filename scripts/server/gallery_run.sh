set -e
cd /media/lenovo/data2/netlist2schematic/dev
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
OUT=/media/lenovo/data2/netlist2schematic/examples_out_v2
OLD=/media/lenovo/data2/netlist2schematic/tmp_gallery_work_$$
mkdir -p "$OLD"
[ -d "$OUT" ] && mv "$OUT" "$OLD/prev"
$PY scripts/make_gallery.py --out "$OUT"
mkdir -p "$OUT/_png"
bash scripts/drawio_export.sh "$OUT/_drawio" "$OUT/_png" png 1.5 > /dev/null 2>&1
$PY scripts/make_gallery.py --out "$OUT" --readme | tail -1
mv "$OUT/_drawio" "$OUT/_png" "$OLD/"
du -sh "$OUT"; ls "$OUT"
