v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 410 70 410 150 {}
N 410 70 440 70 {}
N 440 70 440 80 {}
N 410 150 440 150 {}
N 440 140 440 150 {}
N 410 150 410 160 {}
N 280 160 410 160 {}
N 120 140 120 150 {}
N 120 150 280 150 {}
N 280 150 280 160 {}
N 280 160 280 220 {}
N 440 150 440 160 {}
N 440 160 500 160 {}
N 500 140 500 160 {}
N 500 140 520 140 {}
N 40 80 60 80 {}
N 60 70 60 80 {}
N 60 70 120 70 {}
N 120 70 120 80 {}
N 480 110 520 110 {}
N 40 110 80 110 {}
N 280 280 280 290 {}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 40 80 0 0 {name=p2 lab=VIN1 sim_pinnumber=2}
C {n2s_opin.sym} 520 140 0 1 {name=p3 lab=VOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 110 0 0 {name=p4 lab=VCLK1 sim_pinnumber=4}
C {n2s_ipin.sym} 520 110 0 1 {name=p5 lab=VCLK2 sim_pinnumber=5}
C {n2s_nmos_sw3.sym} 80 80 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 480 80 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
