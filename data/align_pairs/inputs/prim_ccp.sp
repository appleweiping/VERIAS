* n2s round-6 generation input for prim_ccp
* source: data/align_pairs/prim_ccp/basic_template_b143b125.sp (ALIGN-public b143b12, BSD-3-Clause)
* recipe: template CCP_NMOS; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt CCP_NMOS DA DB SA SB
M0 (DA DB SA SA) NMOS w=w l=90n
M1 (DB DA SB SB) NMOS w=w l=90n
.ends CCP_NMOS
