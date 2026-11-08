v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 250 330 250 {}
N 330 210 330 250 {}
N 280 210 330 210 {}
N 120 210 280 210 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 70 110 80 110 {}
N 70 110 70 150 {}
N 70 150 90 150 {}
N 120 280 120 290 {}
N 90 290 120 290 {}
N 90 150 90 290 {}
N 120 140 120 150 {}
N 90 150 120 150 {}
N 280 280 280 290 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_pmos3.sym} 80 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 280 210 0 0 {name=n3 lab=net5}
C {n2s_lab.sym} 90 150 0 0 {name=n4 lab=net6}
