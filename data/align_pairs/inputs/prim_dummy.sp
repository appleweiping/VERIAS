* n2s round-6 generation input for prim_dummy
* source: data/align_pairs/prim_dummy/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template DUMMY1_NMOS_S; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt DUMMY1_NMOS_S S
* @: Generator(name='MOS')
M1 S S S S NMOS w=w l=90n
.ends DUMMY1_NMOS_S
