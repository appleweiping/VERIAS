v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1080 140 1080 200 {}
N 1080 200 1080 220 {}
N 1080 200 1310 200 {}
N 1310 200 1310 220 {}
N 1310 220 1790 220 {}
N 760 150 760 220 {}
N 760 140 760 150 {}
N 730 150 760 150 {}
N 730 140 730 150 {}
N 50 140 730 140 {}
N 1780 390 1790 390 {}
N 1200 530 1210 530 {}
N 1200 530 1200 620 {}
N 1200 620 1780 620 {}
N 1780 390 1780 620 {}
N 1680 390 1690 390 {}
N 1680 360 1680 390 {}
N 1680 360 1780 360 {}
N 1780 360 1780 390 {}
N 160 360 160 370 {}
N 60 360 160 360 {}
N 60 360 60 390 {}
N 50 390 60 390 {}
N 160 370 160 390 {}
N 150 390 160 390 {}
N 160 370 370 370 {}
N 370 370 370 530 {}
N 370 530 570 530 {}
N 1200 250 1210 250 {}
N 1200 220 1200 250 {}
N 1200 220 1300 220 {}
N 1300 220 1300 250 {}
N 1300 250 1790 250 {}
N 50 250 570 250 {}
N 1270 250 1280 250 {}
N 1280 250 1280 390 {}
N 1120 390 1280 390 {}
N 1270 530 1280 530 {}
N 1280 390 1280 530 {}
N 280 390 400 390 {}
N 280 390 280 420 {}
N 280 420 280 500 {}
N 80 420 280 420 {}
N 80 390 80 420 {}
N 80 390 90 390 {}
N 1560 420 1560 500 {}
N 1560 390 1560 420 {}
N 1440 390 1560 390 {}
N 1560 420 1760 420 {}
N 1760 390 1760 420 {}
N 1750 390 1760 390 {}
N 1080 280 1080 340 {}
N 1080 340 1400 340 {}
N 1400 340 1400 360 {}
N 1080 340 1080 360 {}
N 760 280 760 350 {}
N 760 350 760 360 {}
N 440 350 760 350 {}
N 440 350 440 360 {}
N 630 530 700 530 {}
N 700 390 700 530 {}
N 700 390 710 390 {}
N 710 390 720 390 {}
N 630 250 710 250 {}
N 710 250 710 390 {}
N 800 250 1010 250 {}
N 1010 250 1040 250 {}
N 1010 230 1010 250 {}
N 1000 230 1010 230 {}
N 1560 560 1560 570 {}
N 280 560 280 570 {}
N 1400 420 1400 430 {}
N 1080 420 1080 430 {}
N 760 420 760 430 {}
N 440 420 440 430 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
C {n2s_vdd_pin.sym} 760 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 390 0 0 {name=p12 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1790 390 0 1 {name=p13 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 50 140 0 0 {name=p14 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 1790 220 0 1 {name=p15 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 50 250 0 0 {name=p9 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 1790 250 0 1 {name=p10 lab=VB2 sim_pinnumber=8}
C {n2s_ipin.sym} 1000 230 0 0 {name=p11 lab=VB3 sim_pinnumber=9}
C {n2s_ind_v.sym} 750 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 1090 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 630 240 0 1 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1270 240 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 380 0 1 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 360 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1750 380 0 1 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 500 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 570 520 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1270 520 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1570 500 0 1 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 760 430 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 1080 430 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 1400 430 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 280 570 0 0 {name=r8 lab=VSS}
C {n2s_gnd_named.sym} 1560 570 0 0 {name=r9 lab=VSS}
C {n2s_lab.sym} 760 350 0 0 {name=n16 lab=net10}
C {n2s_lab.sym} 1560 420 0 0 {name=n17 lab=net13}
C {n2s_lab.sym} 1280 390 0 0 {name=n18 lab=net14}
C {n2s_lab.sym} 1080 340 0 0 {name=n19 lab=net21}
C {n2s_lab.sym} 710 390 0 0 {name=n20 lab=net8}
C {n2s_lab.sym} 280 420 0 0 {name=n21 lab=net9}
