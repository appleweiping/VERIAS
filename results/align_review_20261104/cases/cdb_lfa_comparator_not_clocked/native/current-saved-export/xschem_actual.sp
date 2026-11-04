** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_comparator_not_clocked/saved/bundle/cdb_lfa_comparator_not_clocked.sch
.subckt cdb_lfa_comparator_not_clocked Vn Von Vop Vout Vp
*.PININFO Vn:B Von:B Vop:B Vout:B Vp:B
M1 net10 net10 Vdd Vdd pmos lr=240.0n wr=1.8u nr=1
M21 net44 cgnd Vdd Vdd pmos w=120.0n l=1.32u nf=1 m=1
M2 net5 net5 Vdd Vdd pmos lr=240.0n wr=1.8u nr=1
M4 Von net10 Vdd Vdd pmos lr=240.0n wr=1.8u nr=1
M3 Vop net5 Vdd Vdd pmos lr=240.0n wr=1.8u nr=1
M17 Vout net23 Vdd Vdd pmos lr=120.0n wr=900n nr=1
M19 net14 net13 Vdd Vdd pmos lr=120.0n wr=900n nr=1
M5 net10 Vn net7 cgnd nmos lr=120.0n wr=600n nr=1
M0 net5 Vp net7 cgnd nmos lr=120.0n wr=600n nr=1
M15 net23 Vop net14 net14 pmos lr=120.0n wr=900n nr=1
M13 net13 Von net14 net14 pmos lr=120.0n wr=900n nr=1
M11 net7 net44 cgnd cgnd nmos lr=120.0n wr=1.2u nr=1
M7 Von Von net18 cgnd nmos lr=120.0n wr=600n nr=1
M8 Von Vop net18 cgnd nmos lr=120.0n wr=600n nr=1
M14 net23 Vop net17 cgnd nmos lr=120.0n wr=600n nr=1
M12 net13 Von net17 cgnd nmos lr=120.0n wr=600n nr=1
M10 Vop Von net18 cgnd nmos lr=120.0n wr=600n nr=1
M6 Vop Vop net18 cgnd nmos lr=120.0n wr=600n nr=1
M9 net44 net44 cgnd cgnd nmos lr=120.0n wr=600n nr=1
M16 Vout net23 cgnd cgnd nmos lr=120.0n wr=600n nr=1
M18 net17 net13 cgnd cgnd nmos lr=120.0n wr=600n nr=1
M20 net18 net18 cgnd cgnd nmos lr=120.0n wr=6u nr=1
.ends
.end
