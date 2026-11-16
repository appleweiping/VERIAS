v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 160 320 220 {}
N 780 250 790 250 {}
N 790 160 790 250 {}
N 320 160 790 160 {}
N 320 140 320 160 {}
N 460 250 500 250 {}
N 460 200 460 250 {}
N 120 200 460 200 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 560 370 570 370 {}
N 570 370 570 390 {}
N 260 390 570 390 {}
N 570 390 600 390 {}
N 640 340 740 340 {}
N 740 280 740 340 {}
N 540 340 640 340 {}
N 540 280 540 340 {}
N 640 340 640 360 {}
N 320 280 320 350 {}
N 220 350 320 350 {}
N 120 350 220 350 {}
N 120 280 120 350 {}
N 220 350 220 360 {}
N 540 140 540 220 {}
N 740 140 740 220 {}
N 360 250 400 250 {}
N 40 250 80 250 {}
N 640 420 640 430 {}
N 220 420 220 430 {}
N 740 70 740 80 {}
N 540 70 540 80 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 400 250 0 1 {name=n2s_p9 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 560 370 0 0 {name=n2s_p7 lab=VB1 sim_pinnumber=5}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 330 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 530 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 750 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 780 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 260 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 360 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 540 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 740 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 640 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 120 200 0 0 {name=n2s_n10 lab=net22}
C {n2s_lab.sym} 220 350 0 0 {name=n2s_n11 lab=net23}
C {n2s_lab.sym} 320 160 0 0 {name=n2s_n12 lab=net24}
C {n2s_lab.sym} 640 340 0 0 {name=n2s_n13 lab=net25}
C {n2s_note_net.sym} 745 176 0 0 {name=n2s_t14 txt=net28}
C {n2s_note_net.sym} 545 176 0 0 {name=n2s_t15 txt=net29}
