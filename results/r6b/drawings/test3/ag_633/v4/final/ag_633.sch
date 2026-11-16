v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 270 180 420 180 {}
N 270 110 270 180 {}
N 260 110 270 110 {}
N 640 110 700 110 {}
N 640 110 640 170 {}
N 550 170 640 170 {}
N 550 150 550 170 {}
N 550 110 550 150 {}
N 550 110 570 110 {}
N 520 140 520 150 {}
N 470 110 470 150 {}
N 470 110 480 110 {}
N 520 150 550 150 {}
N 470 150 520 150 {}
N 420 150 470 150 {}
N 420 180 420 220 {}
N 420 150 420 180 {}
N 420 140 420 150 {}
N 220 210 290 210 {}
N 290 110 290 210 {}
N 290 110 380 110 {}
N 180 110 180 150 {}
N 160 110 180 110 {}
N 180 150 220 150 {}
N 120 150 180 150 {}
N 120 140 120 150 {}
N 220 210 220 220 {}
N 220 150 220 210 {}
N 220 140 220 150 {}
N 740 250 770 250 {}
N 770 390 800 390 {}
N 770 250 770 390 {}
N 770 110 770 250 {}
N 770 110 800 110 {}
N 740 250 740 360 {}
N 740 140 740 250 {}
N 840 150 910 150 {}
N 840 150 840 360 {}
N 840 140 840 150 {}
N 220 280 220 330 {}
N 220 330 320 330 {}
N 320 330 320 360 {}
N 320 330 420 330 {}
N 420 280 420 330 {}
N 570 250 580 250 {}
N 610 140 610 200 {}
N 570 200 610 200 {}
N 570 200 570 250 {}
N 460 250 570 250 {}
N 220 350 220 360 {}
N 220 350 270 350 {}
N 270 350 270 390 {}
N 140 350 220 350 {}
N 260 390 270 390 {}
N 270 390 280 390 {}
N 50 250 180 250 {}
N 640 250 650 250 {}
N 840 420 840 430 {}
N 740 420 740 430 {}
N 320 420 320 430 {}
N 220 420 220 430 {}
N 840 70 840 80 {}
N 740 70 740 80 {}
N 610 70 610 80 {}
N 520 70 520 80 {}
N 420 70 420 80 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
N 690 390 700 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 430 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 250 0 0 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 910 150 0 1 {name=n2s_p14 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 650 250 0 1 {name=n2s_p12 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 140 350 0 0 {name=n2s_p15 lab=IB1 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 260 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 380 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 570 80 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 700 80 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 220 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 460 220 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 580 240 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 260 360 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 360 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 700 360 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 800 360 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 610 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 740 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 840 70 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 320 430 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 740 430 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 840 430 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 690 390 0 1 {name=n2s_n16 lab=IB1}
C {n2s_lab.sym} 420 150 0 0 {name=n2s_n17 lab=net18}
C {n2s_lab.sym} 180 150 0 0 {name=n2s_n18 lab=net10}
C {n2s_lab.sym} 740 300 0 1 {name=n2s_n19 lab=net21}
C {n2s_lab.sym} 320 330 0 0 {name=n2s_n20 lab=net13}
C {n2s_lab.sym} 570 250 0 1 {name=n2s_n21 lab=net19}
