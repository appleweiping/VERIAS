* n2s round-6 generation input for prim_cmc_s
* source: data/align_pairs/prim_cmc_s/basic_template.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: template CMC_NMOS; one cell of the ALIGN primitives table (docs/sphinx_docs/source/images/primitives.png, referenced by docs/sphinx_docs/source/notes/adding_pdk.rst); netlist = the primitive's official template
.subckt CMC_NMOS  DA DB G S
* @: Generator(name='MOS')
* @: SymmetricBlocks(pairs=[['M1','M2']], direction='V')
* @: SymmetricNets(net1='DA',net2='DB',  direction='V')
* @: SymmetricNets(net1='S',net2='S',  direction='V')
M1 DA G S S NMOS w=w l=90n
M2 DB G S S NMOS w=w l=90n
.ends CMC_NMOS
