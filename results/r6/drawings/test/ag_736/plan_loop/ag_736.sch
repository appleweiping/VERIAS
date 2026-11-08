v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 110 80 110 {}
N 70 110 70 150 {}
N 70 150 120 150 {}
N 120 140 120 150 {}
N 120 150 120 220 {}
N 120 280 120 350 {}
N 70 390 80 390 {}
N 70 350 70 390 {}
N 70 350 120 350 {}
N 120 350 120 360 {}
N 120 420 120 430 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_pmos3.sym} 80 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 120 350 0 0 {name=n3 lab=net5}
C {n2s_lab.sym} 120 150 0 0 {name=n4 lab=net6}
