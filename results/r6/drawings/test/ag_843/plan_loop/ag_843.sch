v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 150 120 160 {}
N 120 140 120 150 {}
N 170 110 240 110 {}
N 110 150 120 150 {}
N 110 140 110 150 {}
N 50 140 110 140 {}
N 50 250 240 250 {}
N 280 140 280 210 {}
N 280 210 300 210 {}
N 300 210 300 220 {}
N 300 220 350 220 {}
N 280 210 280 220 {}
N 280 280 280 290 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 250 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 350 220 0 1 {name=p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 50 140 0 0 {name=p4 lab=IREF1 sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
