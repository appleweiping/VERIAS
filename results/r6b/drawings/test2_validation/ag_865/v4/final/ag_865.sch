v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 250 380 250 {}
N 360 250 370 250 {}
N 370 200 370 250 {}
N 460 250 480 250 {}
N 460 200 460 250 {}
N 420 200 460 200 {}
N 420 200 420 220 {}
N 370 200 420 200 {}
N 460 60 460 200 {}
N 620 210 620 220 {}
N 670 250 680 250 {}
N 620 210 670 210 {}
N 670 210 670 250 {}
N 660 250 670 250 {}
N 620 140 620 210 {}
N 170 250 180 250 {}
N 160 250 170 250 {}
N 220 210 220 220 {}
N 220 140 220 210 {}
N 170 210 170 250 {}
N 170 210 220 210 {}
N 320 150 320 220 {}
N 320 140 320 150 {}
N 270 150 320 150 {}
N 270 110 270 150 {}
N 270 110 280 110 {}
N 260 110 270 110 {}
N 570 110 570 150 {}
N 520 150 570 150 {}
N 560 110 570 110 {}
N 520 150 520 220 {}
N 520 140 520 150 {}
N 570 110 580 110 {}
N 720 210 760 210 {}
N 720 210 720 220 {}
N 80 210 120 210 {}
N 120 210 120 220 {}
N 720 280 720 290 {}
N 620 280 620 290 {}
N 520 280 520 290 {}
N 420 280 420 290 {}
N 320 280 320 290 {}
N 220 280 220 290 {}
N 120 280 120 290 {}
N 620 70 620 80 {}
N 520 70 520 80 {}
N 320 70 320 80 {}
N 220 70 220 80 {}
C {n2s_vdd_pin.sym} 220 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 80 210 0 0 {name=n2s_p13 lab=IOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 760 210 0 1 {name=n2s_p14 lab=IOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 460 60 0 0 {name=n2s_p12 lab=IB1 sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 260 80 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 80 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 80 0 1 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 80 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 220 0 1 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 220 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 220 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 380 220 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 220 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 660 220 0 1 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 680 220 0 0 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 620 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 220 290 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 320 290 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 420 290 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 520 290 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 620 290 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 720 290 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 520 150 0 1 {name=n2s_n15 lab=net015}
C {n2s_lab_below.sym} 320 150 0 0 {name=n2s_n16 lab=net32}
C {n2s_lab.sym} 220 210 0 0 {name=n2s_n17 lab=net35}
C {n2s_lab.sym} 620 210 0 0 {name=n2s_n18 lab=net38}
