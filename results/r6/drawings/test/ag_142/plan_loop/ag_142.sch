v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 700 120 770 {}
N 120 770 440 770 {}
N 440 770 440 780 {}
N 760 700 760 770 {}
N 440 770 760 770 {}
N 670 670 720 670 {}
N 670 200 670 670 {}
N 600 200 670 200 {}
N 600 200 600 220 {}
N 600 140 600 200 {}
N 280 200 280 220 {}
N 280 140 280 200 {}
N 160 670 170 670 {}
N 170 410 170 670 {}
N -10 410 170 410 {}
N -10 200 -10 410 {}
N -10 200 280 200 {}
N 280 280 280 350 {}
N 280 350 440 350 {}
N 600 280 600 350 {}
N 440 350 600 350 {}
N 440 350 440 360 {}
N 50 810 400 810 {}
N 50 390 400 390 {}
N 640 250 840 250 {}
N 50 250 240 250 {}
N 760 630 760 640 {}
N 760 630 770 630 {}
N 770 630 770 640 {}
N 770 640 840 640 {}
N 760 560 760 630 {}
N 120 560 120 570 {}
N 120 570 120 640 {}
N 90 570 120 570 {}
N 90 560 90 570 {}
N 50 560 90 560 {}
N 440 840 440 850 {}
N 440 420 440 430 {}
N 760 490 760 500 {}
N 120 490 120 500 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 250 0 0 {name=p9 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 250 0 1 {name=p10 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 840 640 0 1 {name=p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 50 560 0 0 {name=p12 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 50 390 0 0 {name=p7 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 50 810 0 0 {name=p8 lab=VB2 sim_pinnumber=8}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 610 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 500 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 770 500 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 640 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 640 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 780 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 120 490 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 760 490 0 0 {name=r6 lab=VDD}
C {n2s_gnd_named.sym} 440 850 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 280 200 0 0 {name=n13 lab=net37}
C {n2s_lab.sym} 440 350 0 0 {name=n14 lab=net38}
C {n2s_lab.sym} 600 200 0 0 {name=n15 lab=net39}
C {n2s_lab.sym} 440 770 0 0 {name=n16 lab=net41}
