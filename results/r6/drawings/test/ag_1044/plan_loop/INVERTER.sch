v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 110 60 110 {}
N 60 250 80 250 {}
N 60 110 60 250 {}
N 60 110 80 110 {}
N 120 140 120 210 {}
N 120 210 140 210 {}
N 140 210 140 220 {}
N 140 220 190 220 {}
N 120 210 120 220 {}
N 120 280 120 290 {}
N 120 70 120 80 {}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_opin.sym} 190 220 0 1 {name=n2s_p4 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=4}
C {n2s_pmos3.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
