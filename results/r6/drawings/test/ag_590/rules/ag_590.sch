v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 280 760 290 {}
N 720 290 760 290 {}
N 720 190 720 290 {}
N 230 190 720 190 {}
N 230 190 230 350 {}
N 120 350 230 350 {}
N 120 350 120 360 {}
N 230 350 280 350 {}
N 280 350 280 360 {}
N 760 350 760 360 {}
N 760 350 810 350 {}
N 810 350 810 390 {}
N 800 390 810 390 {}
N 800 390 800 480 {}
N 530 480 800 480 {}
N 530 390 530 480 {}
N 470 390 530 390 {}
N 810 390 880 390 {}
N 600 330 920 330 {}
N 600 330 600 360 {}
N 920 280 920 330 {}
N 920 330 920 360 {}
N 240 110 250 110 {}
N 240 80 240 110 {}
N 240 80 340 80 {}
N 340 80 340 210 {}
N 280 210 340 210 {}
N 280 210 280 220 {}
N 250 210 280 210 {}
N 250 210 250 330 {}
N 250 330 340 330 {}
N 340 330 340 390 {}
N 320 390 340 390 {}
N 80 250 90 250 {}
N 70 250 80 250 {}
N 70 250 70 390 {}
N 70 390 80 390 {}
N 80 110 80 250 {}
N 80 110 90 110 {}
N 470 250 540 250 {}
N 540 250 570 250 {}
N 540 250 540 390 {}
N 540 390 560 390 {}
N 180 90 180 110 {}
N 180 90 190 90 {}
N 150 110 180 110 {}
N 180 110 190 110 {}
N 190 110 190 140 {}
N 190 140 320 140 {}
N 320 110 320 140 {}
N 310 110 320 110 {}
N 760 150 760 220 {}
N 760 140 760 150 {}
N 760 150 790 150 {}
N 790 140 790 150 {}
N 790 140 800 140 {}
N 920 140 920 150 {}
N 920 150 920 220 {}
N 920 150 950 150 {}
N 950 140 950 150 {}
N 950 140 960 140 {}
N 840 210 850 210 {}
N 850 210 850 250 {}
N 800 250 850 250 {}
N 850 250 880 250 {}
N 370 250 410 250 {}
N 150 250 190 250 {}
N 630 250 670 250 {}
N 920 420 920 430 {}
N 760 420 760 430 {}
N 600 420 600 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 280 280 280 290 {}
N 400 390 410 390 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
C {n2s_vdd_pin.sym} 760 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 370 250 0 0 {name=p15 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 190 90 0 1 {name=p12 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 960 140 0 1 {name=p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 800 140 0 1 {name=p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 670 250 0 1 {name=p9 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 190 250 0 1 {name=p10 lab=VB2 sim_pinnumber=8}
C {n2s_iopin.sym} 840 210 0 0 {name=p11 lab=VB3 sim_pinnumber=9}
C {n2s_cap_h.sym} 90 100 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 250 100 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 750 80 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 910 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 240 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 410 240 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 570 240 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 220 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 410 380 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 750 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 920 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 120 430 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 280 430 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 600 430 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 760 430 0 0 {name=r8 lab=VSS}
C {n2s_gnd_named.sym} 920 430 0 0 {name=r9 lab=VSS}
C {n2s_lab.sym} 400 390 0 0 {name=n16 lab=VIN1}
C {n2s_lab.sym} 920 330 0 0 {name=n17 lab=net10}
C {n2s_lab.sym} 280 210 0 0 {name=n18 lab=net13}
C {n2s_lab.sym} 80 250 0 0 {name=n19 lab=net14}
C {n2s_lab.sym} 230 350 0 0 {name=n20 lab=net21}
C {n2s_lab.sym} 540 250 0 0 {name=n21 lab=net8}
C {n2s_lab.sym} 810 390 0 0 {name=n22 lab=net9}
