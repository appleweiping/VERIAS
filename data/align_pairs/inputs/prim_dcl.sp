* n2s round-6 generation input for prim_dcl
* source: data/align_pairs/prim_dcl/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template DCL_NMOS_S; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt DCL_NMOS_S D S
* @: Generator(name='MOS')
M1 D D S S NMOS w=w l=90n
.ends DCL_NMOS_S
