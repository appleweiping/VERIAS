* n2s round-6 generation input for prim_cmfb
* source: data/align_pairs/prim_cmfb/cascode_current_mirror_ota.v module CMFB_NMOS (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: verilog_module; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
* primitives expanded with their official template bodies (data/align_pairs/prim_cmfb/basic_template.sp): DCL_NMOS = DCL_NMOS_S, Switch_NMOS = NMOS_S
.subckt CMFB_NMOS DA S DB GB
M0 DA DA S S NMOS w=w l=90n
M1 DB GB S S NMOS w=w1 l=l1
.ends CMFB_NMOS
