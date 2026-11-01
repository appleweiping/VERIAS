* n2s round-6 generation input for prim_cm
* source: data/align_pairs/prim_cm/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template SCM_NMOS; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt SCM_NMOS DA DB S
* @: Generator(name='MOS')
M1 DA DA S S NMOS w=w l=90n
M2 DB DA S S NMOS w=w l=90n
.ends SCM_NMOS
