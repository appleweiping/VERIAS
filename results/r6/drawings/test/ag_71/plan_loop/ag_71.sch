v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 280 120 300 {}
N 120 300 120 310 {}
N 120 310 440 310 {}
N 440 280 440 310 {}
N 80 300 120 300 {}
N 440 200 440 220 {}
N 500 220 520 220 {}
N 500 200 500 220 {}
N 440 200 500 200 {}
N 440 140 440 200 {}
N 120 150 120 220 {}
N 40 140 90 140 {}
N 90 140 90 150 {}
N 90 150 120 150 {}
N 120 140 120 150 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 400 250 440 250 {}
N 400 250 400 260 {}
N 480 250 520 250 {}
N 40 250 80 250 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 260 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=p6 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 520 250 0 1 {name=p7 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 140 0 0 {name=p8 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 520 220 0 1 {name=p9 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 80 300 0 0 {name=p5 lab=IB1 sim_pinnumber=7}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 400 260 0 0 {name=r4 lab=VSS}
