v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 210 40 210 80 {}
N 80 40 80 80 {}
N 30 190 140 190 {}
N 270 100 270 130 {}
N 140 100 140 130 {}
N 270 100 300 100 {}
N 240 100 270 100 {}
N 140 100 180 100 {}
N 110 100 140 100 {}
N 30 100 50 100 {}
C {n2s_gnd_named_pin.sym} 140 190 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 30 100 0 0 {name=n2s_p1 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 300 100 0 1 {name=n2s_p4 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 80 40 0 0 {name=n2s_p5 lab=VCLK1 sim_pinnumber=4}
C {n2s_iopin.sym} 210 40 0 0 {name=n2s_p6 lab=VCLK2 sim_pinnumber=5}
C {n2s_sw_n3_h_fv__t1.sym} 50 80 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 130 130 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h_fv__t1.sym} 180 80 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 260 130 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 270 190 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 30 190 0 0 {name=n2s_n7 lab=VSS}
C {n2s_lab.sym} 120 100 0 0 {name=n2s_n8 lab=net2}
