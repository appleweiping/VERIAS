v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 190 560 190 {}
N 560 190 560 230 {}
N 260 230 560 230 {}
N 520 150 620 150 {}
N 320 90 580 90 {}
N 300 90 320 90 {}
N 320 90 320 170 {}
N 320 170 400 170 {}
N 160 170 320 170 {}
N 160 90 160 170 {}
N 140 90 160 90 {}
N 570 270 570 300 {}
N 570 270 580 270 {}
N 620 220 620 240 {}
N 620 150 620 160 {}
N 620 120 620 150 {}
N 210 270 210 300 {}
N 210 270 220 270 {}
N 260 230 260 240 {}
N 260 120 260 230 {}
N 50 270 50 300 {}
N 50 270 60 270 {}
N 100 220 100 240 {}
N 10 140 10 240 {}
N 10 140 100 140 {}
N 100 140 100 160 {}
N 100 120 100 140 {}
N 40 60 100 60 {}
C {n2s_vdd_pin.sym} 100 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 140 60 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 300 60 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 60 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 0 240 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 90 160 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 610 160 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 60 240 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 220 240 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 580 240 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @model"}
C {n2s_bb_OPAMP_SE.sym} 520 120 0 1 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_vdd.sym} 260 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 620 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_lab.sym} 40 60 0 0 {name=n2s_n4 lab=VDD}
C {n2s_gnd.sym} 10 300 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 50 300 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 100 300 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 210 300 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 260 300 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 570 300 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 620 300 0 0 {name=n2s_r11 lab=0}
