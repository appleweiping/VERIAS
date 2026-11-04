* n2s round-5 generation input for cdb_lfa_current_mirror_ota
* source: data/align_pairs/cdb_lfa_current_mirror_ota/current_mirror_ota.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: strip; testbench sources and load removed (drawing shows none of them); their nets become ports
.global vdd!
.subckt current_mirror_ota vinn vinp voutp id
m17 net16 vinn net24 0 nmos w=27e-9 l=20e-9 nfin=28
m16 net24 id 0 0 nmos w=27e-9 l=20e-9 nfin=10
m15 net27 vinp net24 0 nmos w=27e-9 l=20e-9 nfin=28
m14 id id 0 0 nmos w=27e-9 l=20e-9 nfin=10
m11 vbiasnd vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=24
m10 voutp vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=24
m21 net16 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=60
m20 m20stack net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=240
m20s vbiasnd net16 m20stack vdd! pmos w=27e-9 l=20e-9 nfin=240
m19 net27 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=60
m18 m18stack net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=240
m18s voutp net27 m18stack vdd! pmos w=27e-9 l=20e-9 nfin=240
.ends current_mirror_ota
