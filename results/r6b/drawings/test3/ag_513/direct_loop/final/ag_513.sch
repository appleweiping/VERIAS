v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 240 370 240 {}
N 20 20 50 20 {}
N 430 130 440 130 {}
N 440 130 440 140 {}
N 440 120 440 130 {}
N 480 170 540 170 {}
N 600 170 620 170 {}
N 620 170 620 200 {}
N 620 300 700 300 {}
N 620 260 620 300 {}
N 660 230 700 230 {}
N 280 130 290 130 {}
N 280 130 280 140 {}
N 280 120 280 130 {}
N 180 170 240 170 {}
N 100 170 120 170 {}
N 100 170 100 200 {}
N 20 300 100 300 {}
N 100 260 100 300 {}
N 20 230 60 230 {}
C {n2s_vdd_pin.sym} 280 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 200 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 290 130 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 430 130 0 0 {name=n2s_p10 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 20 230 0 0 {name=n2s_p3 lab=VLO1 sim_pinnumber=5}
C {n2s_iopin.sym} 700 230 0 1 {name=n2s_p8 lab=VLO2 sim_pinnumber=6}
C {n2s_iopin.sym} 20 300 0 0 {name=n2s_p4 lab=VBB1 sim_pinnumber=7}
C {n2s_iopin.sym} 700 300 0 1 {name=n2s_p9 lab=VBB2 sim_pinnumber=8}
C {n2s_nmos3__t1.sym} 60 200 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 180 160 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 240 140 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v_fv__t1.sym} 270 60 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 660 200 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 600 160 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 480 140 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v_fv__t1.sym} 430 60 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 440 60 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 440 200 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 20 20 0 0 {name=n2s_n11 lab=VDD}
C {n2s_vdd.sym} 50 20 0 0 {name=n2s_r12 lab=VDD}
C {n2s_lab.sym} 340 240 0 0 {name=n2s_n13 lab=VSS}
C {n2s_gnd_named.sym} 370 240 0 0 {name=n2s_r14 lab=VSS}
C {n2s_lab.sym} 100 160 0 0 {name=n2s_n15 lab=net12}
C {n2s_lab.sym} 190 160 0 0 {name=n2s_n16 lab=net11}
C {n2s_lab.sym} 620 160 0 0 {name=n2s_n17 lab=net9}
C {n2s_lab.sym} 490 160 0 0 {name=n2s_n18 lab=net10}
