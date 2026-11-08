v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 340 600 340 {}
N 600 340 600 350 {}
N 550 950 560 950 {}
N 550 950 550 1010 {}
N 550 1010 660 1010 {}
N 660 350 660 1010 {}
N 600 350 660 350 {}
N 280 490 280 500 {}
N 250 490 280 490 {}
N 250 310 250 490 {}
N 250 310 280 310 {}
N 340 310 340 340 {}
N 280 310 340 310 {}
N 280 280 280 310 {}
N 600 350 600 360 {}
N 340 340 340 390 {}
N 320 390 340 390 {}
N 280 1040 280 1060 {}
N 680 1070 690 1070 {}
N 690 1070 690 1090 {}
N 690 1090 720 1090 {}
N 690 1020 690 1070 {}
N 530 1020 690 1020 {}
N 530 810 560 810 {}
N 530 810 530 1020 {}
N 280 1020 530 1020 {}
N 280 980 280 1020 {}
N 280 1020 280 1040 {}
N 120 1040 280 1040 {}
N 120 1040 120 1060 {}
N 440 140 440 150 {}
N 600 150 600 220 {}
N 440 150 600 150 {}
N 280 150 440 150 {}
N 280 150 280 220 {}
N 600 420 600 450 {}
N 440 450 600 450 {}
N 440 450 440 500 {}
N 280 450 440 450 {}
N 280 420 280 450 {}
N 440 700 440 710 {}
N 600 710 600 780 {}
N 440 710 600 710 {}
N 280 710 440 710 {}
N 280 710 280 780 {}
N 600 840 600 920 {}
N 280 840 280 920 {}
N 550 530 560 530 {}
N 550 510 550 530 {}
N 520 510 550 510 {}
N 320 810 360 810 {}
N 640 250 680 250 {}
N 200 250 240 250 {}
N 360 670 400 670 {}
N 360 110 400 110 {}
N 380 530 400 530 {}
N 380 520 380 530 {}
N 320 950 330 950 {}
N 600 490 600 500 {}
N 550 390 560 390 {}
N 280 350 280 360 {}
N 600 280 600 290 {}
N 760 1120 760 1130 {}
N 600 1120 600 1130 {}
N 280 1120 280 1130 {}
N 120 1120 120 1130 {}
N 600 560 600 570 {}
N 440 560 440 570 {}
N 280 560 280 570 {}
N 760 1050 760 1060 {}
N 600 1050 600 1060 {}
N 160 1090 170 1090 {}
N 600 980 600 990 {}
N 440 630 440 640 {}
N 440 70 440 80 {}
N 550 1090 560 1090 {}
N 320 1090 330 1090 {}
N 320 530 330 530 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 570 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 200 250 0 0 {name=p13 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 680 250 0 1 {name=p14 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 680 1070 0 0 {name=p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 360 810 0 1 {name=p20 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 360 110 0 0 {name=p11 lab=VCLK1 sim_pinnumber=7}
C {n2s_iopin.sym} 520 510 0 0 {name=p16 lab=VCLK2 sim_pinnumber=8}
C {n2s_iopin.sym} 360 670 0 0 {name=p12 lab=VCLK3 sim_pinnumber=9}
C {n2s_pmos3.sym} 400 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 220 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 220 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 360 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 640 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 780 0 1 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 780 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 920 0 1 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 920 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1060 0 1 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 1060 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 1060 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 1060 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 380 520 0 0 {name=r3 lab=VDD}
C {n2s_gnd_named.sym} 440 570 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 600 570 0 0 {name=r5 lab=VSS}
C {n2s_lab.sym} 440 630 0 0 {name=n6 lab=VDD}
C {n2s_gnd_named.sym} 120 1130 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 280 1130 0 0 {name=r8 lab=VSS}
C {n2s_gnd_named.sym} 600 1130 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 760 1130 0 0 {name=r10 lab=VSS}
C {n2s_lab.sym} 330 530 0 0 {name=n17 lab=VCLK2}
C {n2s_lab.sym} 330 1090 0 0 {name=n18 lab=VCLK2}
C {n2s_lab.sym} 550 1090 0 0 {name=n19 lab=VCLK2}
C {n2s_lab.sym} 600 990 0 0 {name=n21 lab=VOUT2}
C {n2s_lab.sym} 170 1090 0 0 {name=n22 lab=VOUT2}
C {n2s_lab.sym} 600 1050 0 0 {name=n23 lab=VOUT2}
C {n2s_lab.sym} 760 1050 0 0 {name=n24 lab=VOUT2}
C {n2s_lab.sym} 600 290 0 0 {name=n25 lab=net41}
C {n2s_lab.sym} 280 350 0 0 {name=n26 lab=net41}
C {n2s_lab.sym} 550 390 0 0 {name=n27 lab=net41}
C {n2s_lab.sym} 600 490 0 0 {name=n28 lab=net41}
C {n2s_lab.sym} 330 950 0 0 {name=n29 lab=net41}
C {n2s_lab.sym} 280 310 0 0 {name=n30 lab=net38}
C {n2s_lab.sym} 440 710 0 0 {name=n31 lab=net18}
C {n2s_lab.sym} 440 450 0 0 {name=n32 lab=net23}
C {n2s_lab.sym} 440 150 0 0 {name=n33 lab=net24}
C {n2s_note_net.sym} 285 876 0 0 {name=t34 txt=net48}
C {n2s_note_net.sym} 605 876 0 0 {name=t35 txt=net49}
