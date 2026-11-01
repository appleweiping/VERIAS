* n2s round-6 generation input for prim_ls
* source: data/align_pairs/prim_ls/basic_template_b143b125.sp (ALIGN-public b143b12, BSD-3-Clause)
* recipe: template LS_NMOS; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt LS_NMOS DA DB SA SB
M0 (DA DA SA SA) NMOS w=w l=90n
M1 (DB DA SB SB) NMOS w=w l=90n
.ends LS_NMOS
