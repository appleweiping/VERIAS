v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 570 350 610 350 {}
N 610 350 610 390 {}
N 610 390 630 390 {}
N 250 390 270 390 {}
N 270 320 270 390 {}
N 270 320 570 320 {}
N 570 350 570 360 {}
N 570 320 570 350 {}
N 570 280 570 320 {}
N 370 350 410 350 {}
N 370 350 370 390 {}
N 350 390 370 390 {}
N 710 390 730 390 {}
N 710 290 710 390 {}
N 410 290 710 290 {}
N 410 350 410 360 {}
N 410 290 410 350 {}
N 410 280 410 290 {}
N 260 150 310 150 {}
N 260 110 260 150 {}
N 260 110 270 110 {}
N 250 110 260 110 {}
N 310 150 310 360 {}
N 310 140 310 150 {}
N 120 350 210 350 {}
N 120 350 120 360 {}
N 210 350 210 360 {}
N 210 140 210 350 {}
N 770 350 860 350 {}
N 860 350 860 360 {}
N 770 350 770 360 {}
N 770 140 770 350 {}
N 670 150 720 150 {}
N 720 110 720 150 {}
N 720 110 730 110 {}
N 710 110 720 110 {}
N 670 150 670 360 {}
N 670 140 670 150 {}
N 410 210 410 220 {}
N 410 210 570 210 {}
N 570 210 570 220 {}
N 370 210 410 210 {}
N 450 390 530 390 {}
N 610 250 650 250 {}
N 330 250 370 250 {}
N 860 420 860 430 {}
N 770 420 770 430 {}
N 670 420 670 430 {}
N 570 420 570 430 {}
N 410 420 410 430 {}
N 310 420 310 430 {}
N 210 420 210 430 {}
N 120 420 120 430 {}
N 770 70 770 80 {}
N 670 70 670 80 {}
N 310 70 310 80 {}
N 210 70 210 80 {}
C {n2s_vdd_pin.sym} 210 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 330 250 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 650 250 0 1 {name=n2s_p15 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 370 210 0 0 {name=n2s_p13 lab=IB1 sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 250 80 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 270 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 710 80 0 1 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 730 80 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 370 220 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 610 220 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 110 360 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 250 360 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 350 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 450 360 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 530 360 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 630 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 730 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 870 360 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 310 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 670 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 770 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 210 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 310 430 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 410 430 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 570 430 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 670 430 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 770 430 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 860 430 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 450 290 0 0 {name=n2s_n16 lab=net01}
C {n2s_lab_below.sym} 500 320 0 0 {name=n2s_n17 lab=net028}
C {n2s_lab.sym} 670 200 0 0 {name=n2s_n18 lab=net037}
C {n2s_lab.sym} 310 200 0 0 {name=n2s_n19 lab=net040}
C {n2s_lab.sym} 770 350 0 0 {name=n2s_n20 lab=net038}
C {n2s_lab.sym} 210 350 0 0 {name=n2s_n21 lab=net039}
C {n2s_note_net.sym} 482 377 0 0 {name=n2s_t22 txt=VB1}
