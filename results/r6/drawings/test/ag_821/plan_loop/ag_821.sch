v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 250 350 250 {}
N 350 250 350 340 {}
N 350 340 630 340 {}
N 630 210 630 340 {}
N 600 210 600 220 {}
N 600 140 600 210 {}
N 600 210 630 210 {}
N 790 220 840 220 {}
N 790 210 790 220 {}
N 760 210 790 210 {}
N 760 210 760 220 {}
N 630 210 760 210 {}
N 120 210 280 210 {}
N 280 140 280 180 {}
N 280 180 280 210 {}
N 90 210 120 210 {}
N 90 210 90 220 {}
N 70 220 90 220 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 280 180 360 180 {}
N 360 180 360 250 {}
N 360 250 560 250 {}
N 760 280 760 290 {}
N 600 280 600 290 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 70 220 0 0 {name=p7 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 840 220 0 1 {name=p8 lab=VOUT2 sim_pinnumber=4}
C {n2s_ind_v.sym} 270 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 610 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 770 220 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 280 290 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 600 290 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 760 290 0 0 {name=r6 lab=VSS}
