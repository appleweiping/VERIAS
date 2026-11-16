v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 210 440 220 {}
N 120 60 120 220 {}
N 120 60 410 60 {}
N 410 60 410 130 {}
N 440 130 440 210 {}
N 410 130 440 130 {}
N 340 130 410 130 {}
N 500 330 500 340 {}
N 440 210 500 210 {}
N 500 210 500 330 {}
N 500 330 580 330 {}
N 120 280 120 290 {}
N 120 290 120 340 {}
N 120 290 170 290 {}
N 170 110 170 290 {}
N 170 110 220 110 {}
N 440 280 440 420 {}
N 280 400 280 420 {}
N 280 420 440 420 {}
N 440 420 440 440 {}
N 210 150 220 150 {}
N 210 150 210 200 {}
N 210 200 280 200 {}
N 280 200 280 340 {}
N 120 400 120 440 {}
N 380 470 400 470 {}
N 380 470 380 480 {}
N 180 470 180 480 {}
N 160 470 180 470 {}
N 440 500 440 510 {}
N 120 500 120 510 {}
N 500 400 500 410 {}
C {n2s_opin.sym} 580 330 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=1}
C {n2s_bb_OPAMP_SE.sym} 220 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v__t1.sym} 110 220 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 450 220 0 1 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 340 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_vsrc_fv__t2.sym} 260 340 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0}
C {n2s_res_v__t1.sym} 490 340 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 160 440 0 1 {name=Q1 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_pnp__t1.sym} 400 440 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_gnd.sym} 500 410 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 120 510 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 180 480 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 440 510 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 380 480 0 0 {name=n2s_r5 lab=0}
C {n2s_note.sym} 92 562 0 0 {name=n2s_t7 txt="values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab_below.sym} 120 290 0 0 {name=n2s_n8 lab=net1}
C {n2s_lab.sym} 440 420 0 0 {name=n2s_n9 lab=net2}
C {n2s_note_net.sym} 234 187 0 0 {name=n2s_t10 txt=net4}
C {n2s_note_net.sym} 125 416 0 0 {name=n2s_t11 txt=net3}
