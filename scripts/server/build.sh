set -e
B=/media/lenovo/data2/netlist2schematic/paper_build
mkdir -p $B
tar xzf /tmp/paper.tgz -C $B
cd /media/lenovo/data2/netlist2schematic/dev
if [ "${REGEN:-0}" = 1 ]; then
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python figures/make_figures.py > /dev/null
  cp ../runs/figures/scalability.pdf $B/figs/
fi
cd $B
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex > build.log 2>&1 || { tail -40 build.log; exit 1; }
grep -E "Warning|Overfull|undefined|Citation" main.log | grep -v "Font shape" | head -30
pdfinfo main.pdf | grep Pages
