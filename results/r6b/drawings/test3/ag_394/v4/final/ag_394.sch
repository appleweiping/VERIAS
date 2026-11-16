v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 110 270 110 {}
N 180 110 180 170 {}
N 150 110 180 110 {}
N 360 110 360 170 {}
N 360 110 430 110 {}
N 330 110 360 110 {}
N 300 130 300 140 {}
N 260 140 300 140 {}
N 120 130 120 140 {}
N 80 140 120 140 {}
N 50 110 90 110 {}
N 360 230 360 240 {}
N 180 230 180 240 {}
C {n2s_gnd_named_pin.sym} 180 240 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 110 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=2}
C {n2s_opin.sym} 430 110 0 1 {name=n2s_p6 lab=VOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 80 140 0 0 {name=n2s_p3 lab=VCLK1 sim_pinnumber=4}
C {n2s_ipin.sym} 260 140 0 0 {name=n2s_p4 lab=VCLK2 sim_pinnumber=5}
C {n2s_sw_n3_h__t1.sym} 90 90 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 270 90 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 170 170 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 350 170 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 360 240 0 0 {name=n2s_r2 lab=VSS}
C {n2s_lab.sym} 180 110 0 0 {name=n2s_n7 lab=net2}
