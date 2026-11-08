v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 420 600 430 {}
N 600 430 760 430 {}
N 760 280 760 430 {}
N 760 430 760 490 {}
N 760 490 760 500 {}
N 760 490 790 490 {}
N 790 490 790 500 {}
N 790 500 840 500 {}
N 120 430 120 500 {}
N 120 280 120 290 {}
N 120 290 120 430 {}
N 50 280 100 280 {}
N 100 280 100 290 {}
N 100 290 120 290 {}
N 120 430 280 430 {}
N 280 420 280 430 {}
N 440 250 570 250 {}
N 440 140 440 250 {}
N 310 250 440 250 {}
N 160 250 240 250 {}
N 240 250 250 250 {}
N 240 250 240 280 {}
N 240 280 280 280 {}
N 280 280 280 360 {}
N 640 250 720 250 {}
N 640 250 640 280 {}
N 600 280 640 280 {}
N 600 280 600 360 {}
N 630 250 640 250 {}
N 760 560 760 570 {}
N 120 560 120 570 {}
N 760 210 760 220 {}
N 120 210 120 220 {}
N 440 70 440 80 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 280 0 0 {name=p6 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 840 500 0 1 {name=p7 lab=IB2 sim_pinnumber=4}
C {n2s_res_v.sym} 430 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 310 240 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 630 240 0 1 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 360 0 0 {name=C4 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 610 360 0 1 {name=C5 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 500 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 770 500 0 1 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 210 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 760 210 0 0 {name=r3 lab=VDD}
C {n2s_gnd_named.sym} 760 570 0 0 {name=r5 lab=VSS}
C {n2s_lab.sym} 640 250 0 0 {name=n8 lab=net013}
C {n2s_lab.sym} 440 250 0 0 {name=n9 lab=net02}
C {n2s_lab.sym} 240 250 0 0 {name=n10 lab=net08}
