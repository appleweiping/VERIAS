* n2s round-6 generation input for prim_switch
* source: data/align_pairs/prim_switch/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template NMOS_S; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt NMOS_S  D G S
* @: Generator(name='MOS')
M1 D G S S NMOS w=w1 l=l1
.ends NMOS_S
