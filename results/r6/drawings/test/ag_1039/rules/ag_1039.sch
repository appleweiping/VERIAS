v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 80 300 120 300 {}
N 640 530 660 530 {}
N 660 470 660 530 {}
N 280 470 660 470 {}
N 280 470 280 500 {}
N 660 530 790 530 {}
N 790 350 790 530 {}
N 760 350 790 350 {}
N 600 320 760 320 {}
N 760 320 760 350 {}
N 760 350 760 360 {}
N 600 140 600 160 {}
N 120 280 120 300 {}
N 600 320 600 360 {}
N 120 300 600 300 {}
N 600 160 600 300 {}
N 600 300 600 320 {}
N 600 160 650 160 {}
N 650 110 650 160 {}
N 640 110 650 110 {}
N 210 110 240 110 {}
N 150 350 280 350 {}
N 280 350 280 360 {}
N 280 350 310 350 {}
N 310 350 310 460 {}
N 120 350 150 350 {}
N 120 350 120 360 {}
N 310 460 310 490 {}
N 310 490 600 490 {}
N 600 490 600 500 {}
N 210 110 210 160 {}
N 280 140 280 160 {}
N 210 160 280 160 {}
N 210 160 210 210 {}
N 150 210 210 210 {}
N 120 210 120 220 {}
N 120 210 150 210 {}
N 150 210 150 350 {}
N 200 110 210 110 {}
N 230 460 310 460 {}
N 230 460 230 530 {}
N 230 530 240 530 {}
N 280 430 600 430 {}
N 600 420 600 430 {}
N 280 430 280 440 {}
N 210 440 280 440 {}
N 210 440 210 630 {}
N 210 630 440 630 {}
N 440 630 440 640 {}
N 280 420 280 430 {}
N 280 570 600 570 {}
N 280 560 280 570 {}
N 600 570 600 640 {}
N 600 560 600 570 {}
N 650 440 760 440 {}
N 760 420 760 440 {}
N 650 390 650 440 {}
N 640 390 650 390 {}
N 650 440 650 450 {}
N 560 450 650 450 {}
N 560 390 560 450 {}
N 470 390 560 390 {}
N 160 430 220 430 {}
N 220 390 220 430 {}
N 220 390 240 390 {}
N 120 430 160 430 {}
N 120 420 120 430 {}
N 160 430 160 530 {}
N 150 530 160 530 {}
N 600 700 600 710 {}
N 440 710 600 710 {}
N 440 700 440 710 {}
N 440 710 440 780 {}
N 710 390 720 390 {}
N 710 350 710 390 {}
N 680 350 710 350 {}
N 370 390 410 390 {}
N 50 530 90 530 {}
N 640 670 680 670 {}
N 360 670 400 670 {}
N 40 250 80 250 {}
N 360 810 400 810 {}
N 440 840 440 850 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 160 390 170 390 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 850 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 530 0 0 {name=p10 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 370 390 0 0 {name=p11 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 360 810 0 0 {name=p6 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 40 250 0 0 {name=p12 lab=VCLK1 sim_pinnumber=6}
C {n2s_iopin.sym} 680 350 0 0 {name=p7 lab=VCLK2 sim_pinnumber=7}
C {n2s_iopin.sym} 360 670 0 0 {name=p8 lab=VCLK3 sim_pinnumber=8}
C {n2s_iopin.sym} 680 670 0 1 {name=p9 lab=VCLK4 sim_pinnumber=9}
C {n2s_iopin.sym} 200 110 0 0 {name=p4 lab=LOGICQ1 sim_pinnumber=10}
C {n2s_iopin.sym} 80 300 0 0 {name=p5 lab=LOGICQ2 sim_pinnumber=11}
C {n2s_pmos3.sym} 240 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 470 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 520 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 500 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 500 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 640 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 640 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 780 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 170 390 0 0 {name=n13 lab=VCLK1}
C {n2s_lab.sym} 160 430 0 0 {name=n14 lab=net1}
C {n2s_lab.sym} 440 710 0 0 {name=n15 lab=net11}
C {n2s_lab.sym} 600 570 0 0 {name=n16 lab=net18}
C {n2s_lab.sym} 280 430 0 0 {name=n17 lab=net4}
C {n2s_lab.sym} 650 440 0 0 {name=n18 lab=net5}
