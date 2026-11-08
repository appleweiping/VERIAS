v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 70 120 80 {}
N 120 70 250 70 {}
N 250 70 250 150 {}
N 250 150 280 150 {}
N 280 150 310 150 {}
N 310 140 310 150 {}
N 310 140 320 140 {}
N 280 140 280 150 {}
N 120 140 120 220 {}
N 40 110 80 110 {}
N 60 250 60 260 {}
N 60 250 80 250 {}
N 120 280 120 290 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p4 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 320 140 0 1 {name=n2s_p5 lab=VOUT sim_pinnumber=4}
C {n2s_nmos3.sym} 80 80 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 220 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 60 260 0 0 {name=n2s_r3 lab=VSS}
C {n2s_note_net.sym} 125 176 0 0 {name=n2s_t6 txt=net2}
