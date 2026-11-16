v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 170 120 180 {}
N 70 310 80 310 {}
N 70 170 70 310 {}
N 70 170 120 170 {}
N 120 140 120 170 {}
N 220 270 220 280 {}
N 220 270 280 270 {}
N 280 270 280 410 {}
N 260 410 280 410 {}
N 280 410 300 410 {}
N 120 270 120 280 {}
N 160 310 180 310 {}
N 160 270 160 310 {}
N 120 270 160 270 {}
N 120 240 120 270 {}
N 120 360 120 380 {}
N 120 340 120 360 {}
N 70 410 80 410 {}
N 70 360 70 410 {}
N 70 360 120 360 {}
N 220 340 220 380 {}
N 220 440 220 450 {}
N 120 440 120 450 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 450 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 300 410 0 1 {name=n2s_p4 lab=IOUT1 sim_pinnumber=3}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 180 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 280 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 280 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 380 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 260 380 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 220 450 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 120 360 0 0 {name=n2s_n5 lab=net010}
C {n2s_lab.sym} 120 270 0 0 {name=n2s_n6 lab=net07}
C {n2s_lab.sym} 120 170 0 0 {name=n2s_n7 lab=net09}
C {n2s_note_net.sym} 225 356 0 0 {name=n2s_t8 txt=net016}
