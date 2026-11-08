v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 190 110 {}
N 760 150 760 200 {}
N 760 200 950 200 {}
N 950 70 950 200 {}
N 920 70 950 70 {}
N 920 70 920 80 {}
N 760 140 760 150 {}
N 190 110 190 200 {}
N 190 200 650 200 {}
N 650 150 650 200 {}
N 650 150 760 150 {}
N 650 70 650 150 {}
N 600 70 650 70 {}
N 600 70 600 80 {}
N 190 110 200 110 {}
N 120 70 120 80 {}
N 120 70 260 70 {}
N 260 70 260 150 {}
N 260 150 280 150 {}
N 850 110 880 110 {}
N 850 90 850 110 {}
N 840 90 850 90 {}
N 280 140 280 150 {}
N 850 10 850 90 {}
N 440 10 850 10 {}
N 440 10 440 70 {}
N 440 70 440 80 {}
N 280 150 410 150 {}
N 410 70 410 150 {}
N 410 70 440 70 {}
N 920 140 920 150 {}
N 600 140 600 150 {}
N 440 140 440 150 {}
N 120 140 120 150 {}
N 760 70 760 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 150 0 0 {name=p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 840 90 0 0 {name=p7 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 200 110 0 1 {name=p8 lab=VOUT2 sim_pinnumber=4}
C {n2s_nmos3.sym} 160 80 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 270 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 610 80 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 770 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 80 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 440 150 0 0 {name=r3 lab=VSS}
C {n2s_gnd_named.sym} 600 150 0 0 {name=r4 lab=VSS}
C {n2s_vdd.sym} 760 70 0 0 {name=r5 lab=VDD}
C {n2s_gnd_named.sym} 920 150 0 0 {name=r6 lab=VSS}
