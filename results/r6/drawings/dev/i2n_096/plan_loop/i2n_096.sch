v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 210 110 250 110 {}
N 210 110 210 250 {}
N 210 250 220 250 {}
N 20 250 210 250 {}
N 20 250 20 310 {}
N 20 310 120 310 {}
N 120 310 120 360 {}
N 370 270 410 270 {}
N 370 110 370 270 {}
N 310 110 370 110 {}
N 340 270 370 270 {}
N 70 290 220 290 {}
N 120 420 120 430 {}
C {n2s_ipin.sym} 70 290 0 0 {name=n2s_p2 lab=IN sim_pinnumber=1}
C {n2s_opin.sym} 410 270 0 1 {name=n2s_p3 lab=OUT sim_pinnumber=2}
C {n2s_res_h.sym} 250 100 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 220 220 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v_fv.sym} 110 360 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 120 430 0 0 {name=n2s_r1 lab=0}
C {n2s_note.sym} 22 482 0 0 {name=n2s_t4 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 210 250 0 0 {name=n2s_n5 lab=net5}
