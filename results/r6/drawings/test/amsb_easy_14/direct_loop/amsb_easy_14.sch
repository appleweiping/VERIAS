v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 80 360 140 360 {}
N 20 360 80 360 {}
N 140 320 140 360 {}
N 80 290 80 360 {}
N 80 290 100 290 {}
N 170 280 170 290 {}
N 140 290 170 290 {}
N 140 220 140 260 {}
N 220 190 220 200 {}
N 140 190 220 190 {}
N 40 190 100 190 {}
N 140 140 220 140 {}
N 140 140 140 160 {}
N 140 120 140 140 {}
N 140 40 140 60 {}
N 60 40 140 40 {}
C {n2s_vdd_pin.sym} 140 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 200 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 190 0 0 {name=n2s_p4 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 220 140 0 1 {name=n2s_p5 lab=VOUT sim_pinnumber=4}
C {n2s_lab.sym} 60 40 0 0 {name=n2s_n2 lab=VDD}
C {n2s_res_v.sym} 130 60 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 160 0 0 {name=M1 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 100 260 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 170 280 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 140 360 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 20 360 0 0 {name=n2s_n8 lab=VSS}
C {n2s_lab.sym} 140 240 0 0 {name=n2s_n9 lab=net2}
