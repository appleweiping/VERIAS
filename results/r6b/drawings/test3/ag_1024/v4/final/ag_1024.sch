v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 140 320 210 {}
N 440 390 460 390 {}
N 440 210 440 390 {}
N 320 210 440 210 {}
N 320 210 320 220 {}
N 440 110 450 110 {}
N 500 140 500 150 {}
N 500 150 530 150 {}
N 450 110 450 150 {}
N 450 150 500 150 {}
N 530 110 530 150 {}
N 530 110 550 110 {}
N 450 110 460 110 {}
N 500 150 500 360 {}
N 260 250 270 250 {}
N 270 250 280 250 {}
N 270 250 270 340 {}
N 270 340 400 340 {}
N 400 340 400 360 {}
N 400 140 400 340 {}
N 590 150 660 150 {}
N 590 140 590 150 {}
N 590 150 590 360 {}
N 120 140 120 150 {}
N 120 150 120 360 {}
N 50 150 120 150 {}
N 270 110 280 110 {}
N 260 110 270 110 {}
N 270 110 270 180 {}
N 220 180 270 180 {}
N 160 110 170 110 {}
N 170 110 170 150 {}
N 170 150 220 150 {}
N 220 180 220 220 {}
N 220 150 220 180 {}
N 220 140 220 150 {}
N 220 280 220 360 {}
N 590 420 590 430 {}
N 500 420 500 430 {}
N 400 420 400 430 {}
N 220 420 220 430 {}
N 120 420 120 430 {}
N 320 280 320 290 {}
N 590 70 590 80 {}
N 500 70 500 80 {}
N 400 70 400 80 {}
N 320 70 320 80 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 320 290 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 50 150 0 0 {name=n2s_p13 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 660 150 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 260 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 460 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 550 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_npn__t1.sym} 260 220 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 280 220 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 110 360 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 210 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 390 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 460 360 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 580 360 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 400 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 590 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 120 430 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 220 430 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 400 430 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 500 430 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 590 430 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 220 200 0 0 {name=n2s_n15 lab=net15}
C {n2s_lab_below.sym} 500 150 0 1 {name=n2s_n16 lab=net8}
C {n2s_lab.sym} 400 340 0 0 {name=n2s_n17 lab=net21}
C {n2s_lab.sym} 320 210 0 0 {name=n2s_n18 lab=net12}
C {n2s_note_net.sym} 225 316 0 0 {name=n2s_t19 txt=net25}
