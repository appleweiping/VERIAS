v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 510 150 510 {}
N 280 420 320 420 {}
N 60 420 100 420 {}
N 280 130 300 130 {}
N 300 130 300 380 {}
N 240 380 300 380 {}
N 80 130 100 130 {}
N 80 130 80 380 {}
N 80 380 140 380 {}
N 190 470 190 480 {}
N 240 450 240 470 {}
N 190 470 240 470 {}
N 140 470 190 470 {}
N 140 450 140 470 {}
N 240 380 240 390 {}
N 240 370 240 380 {}
N 140 380 140 390 {}
N 140 370 140 380 {}
N 120 220 150 220 {}
N 190 180 190 190 {}
N 240 160 240 180 {}
N 190 180 240 180 {}
N 140 180 190 180 {}
N 140 160 140 180 {}
N 240 80 240 100 {}
N 140 80 140 100 {}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 190 250 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 420 0 0 {name=n2s_p7 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 320 420 0 1 {name=n2s_p8 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 60 510 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=5}
C {n2s_vdd.sym} 240 20 0 0 {name=n2s_r2 lab=VDD}
C {n2s_res_v__t1.sym} 130 20 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 230 20 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 100 100 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 100 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 150 190 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 140 310 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 240 310 0 0 {name=n2s_r5 lab=VDD}
C {n2s_res_v__t1.sym} 130 310 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 230 310 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 100 390 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 390 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 150 480 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 190 540 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 120 220 0 0 {name=n2s_n10 lab=VB1}
