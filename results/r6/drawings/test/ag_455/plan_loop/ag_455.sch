v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 290 220 360 220 {}
N 290 210 290 220 {}
N 280 210 290 210 {}
N 280 150 280 210 {}
N 280 140 280 150 {}
N 280 210 280 220 {}
N 250 150 280 150 {}
N 250 70 250 150 {}
N 120 70 250 70 {}
N 120 70 120 80 {}
N 120 250 240 250 {}
N 120 150 120 250 {}
N 40 140 60 140 {}
N 60 140 60 150 {}
N 60 150 120 150 {}
N 120 140 120 150 {}
N 40 110 80 110 {}
N 280 280 280 290 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 140 0 0 {name=p4 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 360 220 0 1 {name=p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 40 110 0 0 {name=p3 lab=VB1 sim_pinnumber=5}
C {n2s_pmos3.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
