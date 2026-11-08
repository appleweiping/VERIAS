v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 210 120 220 {}
N 120 210 170 210 {}
N 170 210 170 250 {}
N 170 250 250 250 {}
N 120 110 120 210 {}
N 120 110 220 110 {}
N 310 250 360 250 {}
N 360 130 360 250 {}
N 340 130 360 130 {}
N 360 130 380 130 {}
N 180 150 220 150 {}
N 120 280 120 290 {}
C {n2s_iopin.sym} 180 150 0 0 {name=n2s_p2 lab=IN sim_pinnumber=1}
C {n2s_iopin.sym} 380 130 0 1 {name=n2s_p3 lab=OUT sim_pinnumber=2}
C {n2s_bb_OPAMP_SE.sym} 220 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v_fv.sym} 110 220 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 250 240 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 120 290 0 0 {name=n2s_r1 lab=0}
C {n2s_note.sym} 112 342 0 0 {name=n2s_t4 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 210 0 0 {name=n2s_n5 lab=net5}
