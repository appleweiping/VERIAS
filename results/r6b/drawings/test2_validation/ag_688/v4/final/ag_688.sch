v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 150 170 170 170 {}
N 240 110 240 200 {}
N 170 170 170 200 {}
N 170 110 170 170 {}
N 240 110 300 110 {}
N 170 110 240 110 {}
N 150 110 170 110 {}
N 70 170 90 170 {}
N 70 110 70 170 {}
N 70 110 90 110 {}
N 50 110 70 110 {}
C {n2s_gnd_named_pin.sym} 170 260 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 110 0 0 {name=n2s_p3 lab=VIN1 sim_pinnumber=2}
C {n2s_opin.sym} 300 110 0 1 {name=n2s_p4 lab=VOUT1 sim_pinnumber=3}
C {n2s_res_h__t1.sym} 150 100 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 150 160 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 160 200 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 230 200 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 240 260 0 0 {name=n2s_r2 lab=VSS}
