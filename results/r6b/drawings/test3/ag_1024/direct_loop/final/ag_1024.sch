v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 20 400 60 400 {}
N 500 280 500 400 {}
N 300 320 300 400 {}
N 180 320 180 340 {}
N 240 330 380 330 {}
N 240 290 240 330 {}
N 240 290 260 290 {}
N 220 290 240 290 {}
N 620 240 660 240 {}
N 620 240 620 340 {}
N 620 140 620 240 {}
N 500 200 560 200 {}
N 560 110 560 200 {}
N 560 110 580 110 {}
N 500 200 500 220 {}
N 500 170 500 200 {}
N 500 140 500 170 {}
N 440 170 500 170 {}
N 440 110 440 170 {}
N 440 110 460 110 {}
N 420 110 440 110 {}
N 380 330 380 340 {}
N 380 140 380 330 {}
N 300 250 460 250 {}
N 300 250 300 260 {}
N 300 140 300 250 {}
N 20 240 60 240 {}
N 60 240 60 340 {}
N 60 140 60 240 {}
N 180 200 180 260 {}
N 180 170 180 200 {}
N 180 140 180 170 {}
N 180 170 240 170 {}
N 240 110 240 170 {}
N 240 110 260 110 {}
N 220 110 240 110 {}
N 120 200 180 200 {}
N 120 110 120 200 {}
N 100 110 120 110 {}
N 20 80 60 80 {}
C {n2s_vdd_pin.sym} 60 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 60 400 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 240 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 660 240 0 1 {name=n2s_p16 lab=VOUT2 sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 100 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 260 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 460 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 460 220 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_npn__t1.sym} 220 260 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 260 260 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 50 340 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 170 340 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 370 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 610 340 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 180 80 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 300 80 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 380 80 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 500 80 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 620 80 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 180 400 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 300 400 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 380 400 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 500 400 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 620 400 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 20 80 0 0 {name=n2s_n13 lab=VDD}
C {n2s_lab.sym} 20 400 0 0 {name=n2s_n14 lab=VSS}
