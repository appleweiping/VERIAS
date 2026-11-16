v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 190 180 190 {}
N 180 220 220 220 {}
N 180 190 180 220 {}
N 180 160 180 190 {}
N 180 110 180 160 {}
N 180 110 220 110 {}
N 260 160 300 160 {}
N 240 160 260 160 {}
N 260 160 260 190 {}
N 260 140 260 160 {}
N 60 70 120 70 {}
N 120 70 120 80 {}
N 260 60 260 80 {}
N 120 60 260 60 {}
N 120 60 120 70 {}
N 280 100 280 110 {}
N 260 110 280 110 {}
N 260 250 260 260 {}
N 120 140 120 150 {}
C {n2s_vdd_pin.sym} 280 100 0 0 {name=n2s_p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 150 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 60 190 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 300 160 0 1 {name=n2s_p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 60 70 0 0 {name=n2s_p4 lab=IB1 sim_pinnumber=5}
C {n2s_cap_v__t1.sym} 110 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_pmos4__t1.sym} 220 80 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 220 190 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 180 150 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 260 260 0 0 {name=n2s_r3 lab=VSS}
