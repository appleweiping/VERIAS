v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 280 120 300 {}
N 120 300 120 310 {}
N 120 310 280 310 {}
N 280 280 280 310 {}
N 80 300 120 300 {}
N 280 140 280 150 {}
N 280 150 280 220 {}
N 280 150 310 150 {}
N 310 140 310 150 {}
N 310 140 320 140 {}
N 150 140 160 140 {}
N 150 140 150 150 {}
N 120 150 150 150 {}
N 120 140 120 150 {}
N 120 150 120 220 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 240 250 280 250 {}
N 240 250 240 260 {}
N 320 250 360 250 {}
N 40 250 80 250 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 260 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=p6 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 360 250 0 1 {name=p7 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 160 140 0 1 {name=p8 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 320 140 0 1 {name=p9 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 80 300 0 0 {name=p5 lab=IB1 sim_pinnumber=7}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 290 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 220 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 240 260 0 0 {name=r4 lab=VSS}
