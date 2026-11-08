v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 250 100 250 {}
N 50 110 100 110 {}
N 220 180 300 180 {}
N 220 180 220 220 {}
N 140 180 220 180 {}
N 140 180 140 220 {}
N 140 140 140 180 {}
N 170 110 170 130 {}
N 140 110 170 110 {}
N 140 60 140 80 {}
C {n2s_vdd_pin.sym} 140 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 170 130 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 110 0 0 {name=n2s_p5 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 300 180 0 1 {name=n2s_p7 lab=VOUT sim_pinnumber=4}
C {n2s_iopin.sym} 50 250 0 0 {name=n2s_p6 lab=VB sim_pinnumber=5}
C {n2s_nmos4.sym} 100 80 0 0 {name=M1 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 220 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 140 280 0 0 {name=n2s_r3 lab=VSS}
C {n2s_res_v.sym} 210 220 0 0 {name=RL model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 220 280 0 0 {name=n2s_r4 lab=VSS}
