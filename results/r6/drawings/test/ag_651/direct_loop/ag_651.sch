v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 220 230 220 {}
N 230 220 230 240 {}
N 230 180 230 220 {}
N 230 100 230 120 {}
N 230 100 300 100 {}
N 160 100 230 100 {}
N 50 100 100 100 {}
C {n2s_gnd_named_pin.sym} 230 240 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 50 100 0 0 {name=n2s_p1 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 300 100 0 1 {name=n2s_p2 lab=VOUT1 sim_pinnumber=3}
C {n2s_res_h.sym} 100 90 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 220 120 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 50 220 0 0 {name=n2s_n4 lab=VSS}
