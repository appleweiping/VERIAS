v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 920 160 970 160 {}
N 920 140 920 160 {}
N 640 390 760 390 {}
N 760 290 760 390 {}
N 760 280 760 290 {}
N 920 350 920 360 {}
N 760 290 920 290 {}
N 920 290 920 350 {}
N 920 160 920 290 {}
N 970 110 970 160 {}
N 960 110 970 110 {}
N 1240 210 1240 220 {}
N 970 160 970 170 {}
N 970 170 1240 170 {}
N 1240 170 1240 210 {}
N 1250 220 1470 220 {}
N 1250 210 1250 220 {}
N 1240 210 1250 210 {}
N 920 350 1080 350 {}
N 1080 350 1080 360 {}
N 600 200 600 350 {}
N 760 210 760 220 {}
N 600 200 760 200 {}
N 760 200 760 210 {}
N 550 110 550 160 {}
N 550 110 560 110 {}
N 50 220 270 220 {}
N 270 210 270 220 {}
N 270 210 280 210 {}
N 280 210 280 220 {}
N 550 160 550 170 {}
N 280 170 550 170 {}
N 280 170 280 210 {}
N 600 140 600 160 {}
N 550 160 600 160 {}
N 600 160 600 200 {}
N 600 350 600 360 {}
N 440 350 600 350 {}
N 440 350 440 360 {}
N 760 210 800 210 {}
N 800 210 800 390 {}
N 800 390 880 390 {}
N 600 490 600 500 {}
N 440 490 600 490 {}
N 440 420 440 490 {}
N 600 470 600 490 {}
N 600 470 1080 470 {}
N 1080 420 1080 470 {}
N 50 670 720 670 {}
N 1430 390 1440 390 {}
N 1440 360 1440 390 {}
N 1240 360 1440 360 {}
N 1240 280 1240 360 {}
N 1120 390 1240 390 {}
N 1240 360 1240 390 {}
N 600 420 600 440 {}
N 600 440 920 440 {}
N 920 440 920 500 {}
N 920 420 920 440 {}
N 760 630 760 640 {}
N 760 630 920 630 {}
N 920 560 920 630 {}
N 600 630 760 630 {}
N 600 560 600 630 {}
N 280 280 280 390 {}
N 280 390 400 390 {}
N 150 390 280 390 {}
N 1460 390 1470 390 {}
N 1460 390 1460 420 {}
N 1360 420 1460 420 {}
N 1360 390 1360 420 {}
N 1360 390 1370 390 {}
N 50 390 90 390 {}
N 960 530 1000 530 {}
N 520 530 560 530 {}
N 1160 250 1200 250 {}
N 680 250 720 250 {}
N 760 700 760 710 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 320 250 330 250 {}
C {n2s_vdd_pin.sym} 600 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 760 710 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 390 0 0 {name=p7 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1470 390 0 1 {name=p8 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 50 670 0 0 {name=p6 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 680 250 0 0 {name=p9 lab=VCLK1 sim_pinnumber=6}
C {n2s_ipin.sym} 1160 250 0 0 {name=p11 lab=VCLK2 sim_pinnumber=7}
C {n2s_ipin.sym} 520 530 0 0 {name=p12 lab=VCLK3 sim_pinnumber=8}
C {n2s_ipin.sym} 1000 530 0 1 {name=p13 lab=VCLK4 sim_pinnumber=9}
C {n2s_opin.sym} 50 220 0 0 {name=p4 lab=LOGICQ1 sim_pinnumber=10}
C {n2s_opin.sym} 1470 220 0 1 {name=p5 lab=LOGICQ2 sim_pinnumber=11}
C {n2s_pmos3.sym} 560 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 320 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 720 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1200 220 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 380 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 360 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 360 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1430 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 500 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 640 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 920 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 330 250 0 0 {name=n10 lab=VCLK1}
C {n2s_lab.sym} 280 390 0 0 {name=n14 lab=net1}
C {n2s_lab.sym} 760 630 0 0 {name=n15 lab=net11}
C {n2s_lab.sym} 920 440 0 0 {name=n16 lab=net18}
C {n2s_lab.sym} 600 490 0 0 {name=n17 lab=net4}
C {n2s_lab.sym} 1240 360 0 0 {name=n18 lab=net5}
