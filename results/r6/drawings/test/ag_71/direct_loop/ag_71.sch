v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 300 220 330 {}
N 300 260 300 300 {}
N 220 300 300 300 {}
N 140 300 220 300 {}
N 140 260 140 300 {}
N 280 230 280 250 {}
N 280 230 300 230 {}
N 160 230 160 250 {}
N 140 230 160 230 {}
N 340 230 380 230 {}
N 60 230 100 230 {}
N 300 170 380 170 {}
N 60 170 140 170 {}
N 300 170 300 200 {}
N 300 140 300 170 {}
N 140 170 140 200 {}
N 140 140 140 170 {}
C {n2s_vdd_pin.sym} 140 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 250 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 230 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 380 230 0 1 {name=n2s_p7 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 60 170 0 0 {name=n2s_p6 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 380 170 0 1 {name=n2s_p8 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 220 330 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=7}
C {n2s_res_v.sym} 130 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 290 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 200 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 200 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 300 80 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 280 250 0 0 {name=n2s_r4 lab=VSS}
