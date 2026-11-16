v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 400 260 460 260 {}
N 400 260 400 300 {}
N 400 200 460 200 {}
N 400 160 400 200 {}
N 320 330 360 330 {}
N 320 280 320 330 {}
N 260 280 320 280 {}
N 140 330 180 330 {}
N 180 280 180 330 {}
N 180 280 260 280 {}
N 260 280 260 300 {}
N 260 260 260 280 {}
N 340 130 360 130 {}
N 340 130 340 180 {}
N 260 180 340 180 {}
N 260 180 260 200 {}
N 260 160 260 180 {}
N 180 180 260 180 {}
N 180 130 180 180 {}
N 180 130 220 130 {}
N 140 130 180 130 {}
N 100 230 220 230 {}
N 100 230 100 300 {}
N 100 160 100 230 {}
N 60 360 100 360 {}
N 60 100 100 100 {}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 360 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 460 260 0 1 {name=n2s_p10 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 460 200 0 1 {name=n2s_p9 lab=IB2 sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 140 100 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 100 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 360 100 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 200 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 140 300 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 250 300 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 360 300 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 260 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 260 360 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 400 360 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 60 100 0 0 {name=n2s_n7 lab=VDD}
C {n2s_lab.sym} 60 360 0 0 {name=n2s_n8 lab=VSS}
