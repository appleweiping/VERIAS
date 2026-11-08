v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 250 300 250 {}
N 40 250 200 250 {}
N 240 190 300 190 {}
N 240 190 240 220 {}
N 240 160 240 190 {}
N 240 130 300 130 {}
N 80 130 100 130 {}
N 40 180 100 180 {}
N 160 130 160 180 {}
N 100 180 160 180 {}
N 100 160 100 180 {}
N 160 130 200 130 {}
N 140 130 160 130 {}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 240 280 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p6 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 300 190 0 1 {name=n2s_p7 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 40 180 0 0 {name=n2s_p5 lab=IREF1 sim_pinnumber=5}
C {n2s_pmos4.sym} 140 100 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 200 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 220 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 80 130 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 240 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_lab.sym} 300 130 0 1 {name=n2s_n8 lab=VDD}
C {n2s_lab.sym} 300 250 0 1 {name=n2s_n9 lab=VSS}
