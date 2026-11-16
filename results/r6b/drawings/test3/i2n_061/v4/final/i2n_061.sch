v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 610 140 610 150 {}
N 610 150 610 180 {}
N 610 180 610 190 {}
N 610 150 680 150 {}
N 680 150 680 320 {}
N 680 320 760 320 {}
N 580 180 610 180 {}
N 580 180 580 260 {}
N 490 260 580 260 {}
N 490 250 490 260 {}
N 680 320 680 330 {}
N 450 110 570 110 {}
N 250 110 450 110 {}
N 450 110 450 240 {}
N 390 240 450 240 {}
N 70 320 120 320 {}
N 120 320 210 320 {}
N 210 320 210 330 {}
N 210 260 270 260 {}
N 210 260 210 320 {}
N 210 140 210 260 {}
N 120 320 120 330 {}
N 260 220 270 220 {}
N 260 170 260 220 {}
N 260 170 490 170 {}
N 490 170 490 190 {}
N 610 250 610 330 {}
N 610 70 610 80 {}
N 210 70 210 80 {}
N 680 390 680 400 {}
N 610 390 610 400 {}
N 210 390 210 400 {}
N 120 390 120 400 {}
C {n2s_opin.sym} 70 320 0 0 {name=n2s_p7 lab=Va sim_pinnumber=1}
C {n2s_vdd_pin.sym} 210 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_opin.sym} 760 320 0 1 {name=n2s_p8 lab=Vb sim_pinnumber=3}
C {n2s_pmos3__t1.sym} 250 80 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 570 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_SE.sym} 270 190 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_vsrc__t2.sym} 470 190 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0}
C {n2s_res_v__t1.sym} 600 190 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 330 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_diode_v__t1.sym} 200 330 0 0 {name=D2 model=diode format="@name @@a @@k @model"}
C {n2s_diode_v__t1.sym} 600 330 0 0 {name=D1 model=diode format="@name @@a @@k @model"}
C {n2s_res_v__t1.sym} 670 330 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_vdd.sym} 610 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 120 400 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 210 400 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 610 400 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 680 400 0 0 {name=n2s_r6 lab=0}
C {n2s_note.sym} 32 452 0 0 {name=n2s_t9 txt="values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 450 110 0 0 {name=n2s_n10 lab=net1}
C {n2s_note_net.sym} 364 157 0 0 {name=n2s_t11 txt=net4}
C {n2s_note_net.sym} 615 286 0 0 {name=n2s_t12 txt=net2}
