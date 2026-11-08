v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 210 {}
N 120 210 120 220 {}
N 120 210 130 210 {}
N 130 210 130 220 {}
N 130 220 200 220 {}
N 120 280 120 360 {}
N 190 390 190 400 {}
N 160 390 190 390 {}
N 40 250 80 250 {}
N 120 420 120 430 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p4 lab=VIN sim_pinnumber=3}
C {n2s_opin.sym} 200 220 0 1 {name=n2s_p5 lab=VOUT sim_pinnumber=4}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 360 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 190 400 0 0 {name=n2s_r3 lab=VSS}
C {n2s_note_net.sym} 125 316 0 0 {name=n2s_t6 txt=net2}
