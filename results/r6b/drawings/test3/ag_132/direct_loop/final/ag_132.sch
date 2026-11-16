v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 110 260 130 {}
N 240 130 260 130 {}
N 320 70 400 70 {}
N 240 70 320 70 {}
N 240 70 240 100 {}
N 300 180 300 320 {}
N 230 320 300 320 {}
N 120 320 170 320 {}
N 120 180 120 320 {}
N 120 180 160 180 {}
N 60 180 120 180 {}
N 160 230 200 230 {}
N 160 180 160 230 {}
N 160 130 160 180 {}
N 160 130 200 130 {}
N 300 180 400 180 {}
N 240 180 300 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
C {n2s_vdd_pin.sym} 260 110 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 240 260 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 180 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 400 180 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 400 70 0 1 {name=n2s_p6 lab=IB1 sim_pinnumber=5}
C {n2s_pmos4__t1.sym} 200 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 200 200 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 170 310 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 310 70 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 320 130 0 0 {name=n2s_r3 lab=VSS}
