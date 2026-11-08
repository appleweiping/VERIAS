v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 210 {}
N 300 220 320 220 {}
N 300 210 300 220 {}
N 280 210 300 210 {}
N 120 210 280 210 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 40 110 80 110 {}
N 40 250 80 250 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 110 0 0 {name=p5 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 320 220 0 1 {name=p6 lab=VOUT sim_pinnumber=4}
C {n2s_iopin.sym} 40 250 0 0 {name=p4 lab=VB sim_pinnumber=5}
C {n2s_nmos3.sym} 80 80 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 220 0 0 {name=RL model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 290 0 0 {name=r3 lab=VSS}
