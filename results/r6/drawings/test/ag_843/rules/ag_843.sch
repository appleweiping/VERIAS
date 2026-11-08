v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 210 110 {}
N 210 110 230 110 {}
N 210 70 210 110 {}
N 200 70 210 70 {}
N 230 110 240 110 {}
N 230 110 230 160 {}
N 230 160 280 160 {}
N 280 140 280 160 {}
N 120 140 120 160 {}
N 120 160 120 220 {}
N 120 160 160 160 {}
N 40 250 80 250 {}
N 120 280 120 290 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 160 160 0 1 {name=p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 200 70 0 0 {name=p4 lab=IREF1 sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
