* n2s round-6 generation input for prim_decap
* source: data/align_pairs/prim_decap/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template DCAP_NMOS; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt DCAP_NMOS G S
* @: Generator(name='MOS')
M1 S G S S NMOS w=w l=90n
.ends DCAP_NMOS
