v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 280 760 350 {}
N 760 350 790 350 {}
N 760 350 760 360 {}
N 1110 360 1160 360 {}
N 1110 350 1110 360 {}
N 1080 350 1110 350 {}
N 790 350 1080 350 {}
N 790 70 790 350 {}
N 600 70 790 70 {}
N 600 70 600 80 {}
N 1080 350 1080 360 {}
N 710 250 720 250 {}
N 600 250 710 250 {}
N 600 140 600 250 {}
N 470 390 710 390 {}
N 710 390 720 390 {}
N 710 250 710 390 {}
N 280 390 280 500 {}
N 280 390 410 390 {}
N 280 350 280 390 {}
N 120 350 280 350 {}
N 120 350 120 360 {}
N 40 420 60 420 {}
N 60 420 60 430 {}
N 60 430 120 430 {}
N 120 420 120 430 {}
N 520 110 560 110 {}
N 40 390 80 390 {}
N 200 530 240 530 {}
N 280 560 280 570 {}
N 1080 420 1080 430 {}
N 760 420 760 430 {}
N 760 210 760 220 {}
C {n2s_vdd_pin.sym} 760 210 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 760 430 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 420 0 0 {name=p8 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 1160 360 0 1 {name=p9 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 200 530 0 0 {name=p5 lab=VCONT1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 390 0 0 {name=p6 lab=VCONT2 sim_pinnumber=6}
C {n2s_ipin.sym} 520 110 0 0 {name=p7 lab=VCONT3 sim_pinnumber=7}
C {n2s_nmos_sw3.sym} 560 80 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 220 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 80 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 470 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1070 360 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 240 500 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 1080 430 0 0 {name=r3 lab=VSS}
C {n2s_gnd_named.sym} 280 570 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 710 250 0 0 {name=n10 lab=net4}
C {n2s_lab.sym} 280 390 0 0 {name=n11 lab=net3}
