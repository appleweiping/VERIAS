v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 250 {}
N 120 250 180 250 {}
N 120 250 120 360 {}
N 220 280 220 350 {}
N 220 350 220 360 {}
N 220 350 270 350 {}
N 270 350 270 390 {}
N 270 390 300 390 {}
N 190 350 220 350 {}
N 190 350 190 390 {}
N 160 390 190 390 {}
N 270 110 280 110 {}
N 220 140 220 150 {}
N 270 110 270 150 {}
N 220 150 270 150 {}
N 260 110 270 110 {}
N 160 110 180 110 {}
N 180 110 180 180 {}
N 180 180 220 180 {}
N 220 180 220 220 {}
N 220 150 220 180 {}
N 320 150 390 150 {}
N 320 140 320 150 {}
N 340 350 340 360 {}
N 340 350 390 350 {}
N 340 420 340 430 {}
N 220 420 220 430 {}
N 120 420 120 430 {}
N 320 70 320 80 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 390 350 0 1 {name=n2s_p7 lab=IB1 sim_pinnumber=3}
C {n2s_opin.sym} 390 150 0 1 {name=n2s_p8 lab=IB2 sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 260 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 210 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 300 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 220 430 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 340 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 220 150 0 1 {name=n2s_n9 lab=net05}
C {n2s_lab.sym} 220 320 0 0 {name=n2s_n10 lab=net07}
C {n2s_lab.sym} 120 250 0 0 {name=n2s_n11 lab=net02}
