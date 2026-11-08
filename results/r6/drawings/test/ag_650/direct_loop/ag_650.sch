v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 280 220 300 {}
N 300 260 300 280 {}
N 220 280 300 280 {}
N 140 280 220 280 {}
N 140 260 140 280 {}
N 300 230 340 230 {}
N 140 230 180 230 {}
N 50 230 100 230 {}
N 300 180 380 180 {}
N 300 180 300 200 {}
N 300 160 300 180 {}
N 220 230 260 230 {}
N 220 180 220 230 {}
N 140 180 220 180 {}
N 140 180 140 200 {}
N 140 160 140 180 {}
C {n2s_vdd_pin.sym} 140 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 230 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 230 0 0 {name=n2s_p6 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 380 180 0 1 {name=n2s_p7 lab=VOUT1 sim_pinnumber=4}
C {n2s_res_v.sym} 130 100 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 290 100 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 200 0 0 {name=M13 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 260 200 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 210 300 0 0 {name=R6 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 300 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 340 230 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 220 360 0 0 {name=n2s_r5 lab=VSS}
C {n2s_lab.sym} 220 180 0 0 {name=n2s_n8 lab=net5}
C {n2s_lab.sym} 220 280 0 0 {name=n2s_n9 lab=net7}
