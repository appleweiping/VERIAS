v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 490 280 500 {}
N 310 500 360 500 {}
N 310 490 310 500 {}
N 280 490 310 490 {}
N 280 480 280 490 {}
N 120 480 280 480 {}
N 120 420 120 480 {}
N 310 220 360 220 {}
N 310 210 310 220 {}
N 280 210 310 210 {}
N 120 140 120 200 {}
N 120 200 280 200 {}
N 280 200 280 210 {}
N 280 210 280 220 {}
N 50 360 100 360 {}
N 100 350 100 360 {}
N 100 350 120 350 {}
N 120 350 120 360 {}
N 50 80 100 80 {}
N 100 70 100 80 {}
N 100 70 120 70 {}
N 120 70 120 80 {}
N 160 110 200 110 {}
N 280 560 280 570 {}
N 280 280 280 290 {}
N 160 390 170 390 {}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 80 0 0 {name=n2s_p3 lab=VIN1 sim_pinnumber=2}
C {n2s_ipin.sym} 50 360 0 0 {name=n2s_p4 lab=VIN2 sim_pinnumber=3}
C {n2s_opin.sym} 360 220 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_opin.sym} 360 500 0 1 {name=n2s_p6 lab=VOUT2 sim_pinnumber=5}
C {n2s_ipin.sym} 200 110 0 1 {name=n2s_p7 lab=VCLK1 sim_pinnumber=6}
C {n2s_nmos_sw3.sym} 160 80 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 290 220 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 160 360 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 500 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 570 0 0 {name=n2s_r2 lab=VSS}
C {n2s_lab.sym} 170 390 0 0 {name=n2s_n8 lab=VCLK1}
