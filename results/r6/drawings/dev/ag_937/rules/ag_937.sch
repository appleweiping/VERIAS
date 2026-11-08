v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 210 120 210 {}
N 70 210 70 250 {}
N 70 250 80 250 {}
N 120 210 120 220 {}
N 40 250 70 250 {}
N 120 140 120 160 {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 210 {}
N 120 280 120 290 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p3 lab=VREF1 sim_pinnumber=3}
C {n2s_pmos3.sym} 160 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
