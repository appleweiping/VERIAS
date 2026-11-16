v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 270 220 280 {}
N 360 270 360 280 {}
N 220 270 360 270 {}
N 120 270 120 380 {}
N 120 240 120 270 {}
N 120 270 220 270 {}
N 360 340 360 350 {}
N 360 350 460 350 {}
N 220 350 360 350 {}
N 220 340 220 350 {}
N 460 350 460 380 {}
N 460 240 460 350 {}
N 160 110 170 110 {}
N 170 110 420 110 {}
N 120 140 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 180 {}
N 160 410 390 410 {}
N 390 410 420 410 {}
N 390 390 390 410 {}
N 380 390 390 390 {}
N 460 150 460 180 {}
N 460 150 540 150 {}
N 460 140 460 150 {}
N 500 210 540 210 {}
N 40 210 80 210 {}
N 460 440 460 450 {}
N 120 440 120 450 {}
N 400 310 410 310 {}
N 170 310 180 310 {}
N 460 70 460 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 450 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p7 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 540 210 0 1 {name=n2s_p8 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 540 150 0 1 {name=n2s_p5 lab=IOUT1 sim_pinnumber=5}
C {n2s_ipin.sym} 380 390 0 0 {name=n2s_p6 lab=VB1 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 180 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 180 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 280 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 400 280 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 380 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 380 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 460 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 460 450 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 170 310 0 1 {name=n2s_n9 lab=VIN1}
C {n2s_lab.sym} 410 310 0 0 {name=n2s_n10 lab=VIN2}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n11 lab=net14}
C {n2s_lab.sym} 360 350 0 1 {name=n2s_n12 lab=net15}
C {n2s_lab.sym} 120 270 0 0 {name=n2s_n13 lab=net9}
