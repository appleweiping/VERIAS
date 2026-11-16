v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 510 350 510 360 {}
N 450 350 510 350 {}
N 400 350 450 350 {}
N 400 350 400 390 {}
N 320 390 400 390 {}
N 510 350 590 350 {}
N 400 390 410 390 {}
N 450 350 450 360 {}
N 280 530 280 540 {}
N 280 420 280 530 {}
N 150 530 280 530 {}
N 280 140 280 150 {}
N 280 150 280 180 {}
N 180 140 180 180 {}
N 180 180 280 180 {}
N 280 180 280 220 {}
N 280 150 350 150 {}
N 350 140 350 150 {}
N 280 280 280 360 {}
N 50 530 90 530 {}
N 220 250 240 250 {}
N 220 240 220 250 {}
N 280 600 280 610 {}
N 510 420 510 430 {}
N 450 420 450 430 {}
N 350 70 350 80 {}
N 280 70 280 80 {}
N 180 70 180 80 {}
C {n2s_vdd_pin.sym} 180 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 450 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 530 0 0 {name=n2s_p9 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 590 350 0 1 {name=n2s_p8 lab=IB1 sim_pinnumber=4}
C {n2s_ind_v__t1.sym} 170 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 270 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 340 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 240 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 360 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 410 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 500 360 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 90 520 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 270 540 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 350 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 220 240 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 510 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 280 610 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab_below.sym} 280 150 0 0 {name=n2s_n10 lab=net02}
C {n2s_lab.sym} 280 530 0 0 {name=n2s_n11 lab=net2}
C {n2s_note_net.sym} 285 316 0 0 {name=n2s_t12 txt=net07}
