v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 160 600 380 {}
N 440 410 440 440 {}
N 400 220 400 300 {}
N 400 220 480 220 {}
N 480 220 480 380 {}
N 480 160 480 220 {}
N 380 180 520 180 {}
N 520 130 520 180 {}
N 520 130 560 130 {}
N 380 130 380 180 {}
N 380 180 380 290 {}
N 320 290 380 290 {}
N 380 130 440 130 {}
N 100 130 380 130 {}
N 400 370 400 380 {}
N 400 360 400 370 {}
N 180 370 400 370 {}
N 180 270 180 370 {}
N 180 270 200 270 {}
N 140 310 200 310 {}
N 140 310 140 380 {}
N 140 260 140 310 {}
N 20 410 20 440 {}
N 60 260 60 380 {}
N 140 180 140 200 {}
N 60 180 140 180 {}
N 60 180 60 200 {}
N 60 160 60 180 {}
N 20 90 60 90 {}
N 60 90 60 100 {}
N 60 80 60 90 {}
C {n2s_vdd_pin.sym} 60 80 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 100 100 0 1 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 100 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 100 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 50 200 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 20 380 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_res_v__t1.sym} 130 200 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 130 380 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_bb_OPAMP_SE.sym} 200 240 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v__t1.sym} 390 300 0 0 {name=R6 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 390 380 0 0 {name=R5 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 440 380 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_res_v__t1.sym} 590 380 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_vdd.sym} 480 100 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 600 100 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_lab.sym} 20 90 0 0 {name=n2s_n4 lab=vdd!}
C {n2s_gnd.sym} 20 440 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 60 440 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 140 440 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 400 440 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 440 440 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 480 440 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 600 440 0 0 {name=n2s_r11 lab=0}
