v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 10 280 140 280 {}
N 10 20 140 20 {}
N 170 230 170 280 {}
N 140 230 170 230 {}
N 140 260 140 280 {}
N 140 190 180 190 {}
N 80 190 140 190 {}
N 80 190 80 230 {}
N 80 230 100 230 {}
N 140 190 140 200 {}
N 140 180 140 190 {}
N 140 110 180 110 {}
N 80 110 140 110 {}
N 80 70 80 110 {}
N 80 70 100 70 {}
N 140 110 140 120 {}
N 140 100 140 110 {}
N 170 50 170 70 {}
N 140 70 170 70 {}
N 140 20 140 40 {}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 140 280 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_pmos4.sym} 100 40 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 130 120 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 200 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 170 50 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 170 280 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 10 20 0 0 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 10 280 0 0 {name=n2s_n6 lab=VSS}
C {n2s_lab.sym} 180 110 0 0 {name=n2s_n7 lab=net6}
C {n2s_lab.sym} 180 190 0 0 {name=n2s_n8 lab=net5}
