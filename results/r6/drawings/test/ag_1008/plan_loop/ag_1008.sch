v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 920 280 920 350 {}
N 1460 360 1480 360 {}
N 1460 360 1460 450 {}
N 960 450 1460 450 {}
N 960 350 960 450 {}
N 920 350 960 350 {}
N 920 350 920 360 {}
N 600 280 600 350 {}
N 600 350 600 360 {}
N 560 350 600 350 {}
N 560 350 560 450 {}
N 80 450 560 450 {}
N 80 280 80 450 {}
N 40 280 80 280 {}
N 480 530 490 530 {}
N 490 530 500 530 {}
N 500 530 500 620 {}
N 500 620 860 620 {}
N 860 530 860 620 {}
N 860 530 880 530 {}
N 490 480 490 530 {}
N 440 480 490 480 {}
N 440 480 440 500 {}
N 440 420 440 480 {}
N 1030 530 1040 530 {}
N 1030 480 1030 530 {}
N 640 530 850 530 {}
N 850 470 850 530 {}
N 850 470 1030 470 {}
N 1030 470 1030 480 {}
N 1080 480 1080 500 {}
N 1030 480 1080 480 {}
N 1080 420 1080 480 {}
N 220 670 220 860 {}
N 120 860 220 860 {}
N 120 860 120 920 {}
N 220 670 240 670 {}
N 160 670 220 670 {}
N 120 840 120 860 {}
N 1440 250 1480 250 {}
N 1440 150 1440 250 {}
N 1350 150 1440 150 {}
N 1350 150 1350 250 {}
N 1350 250 1360 250 {}
N 1120 250 1350 250 {}
N 160 250 170 250 {}
N 170 250 400 250 {}
N 170 150 170 250 {}
N 80 150 170 150 {}
N 80 150 80 250 {}
N 40 250 80 250 {}
N 280 910 280 920 {}
N 280 840 280 910 {}
N 230 1090 240 1090 {}
N 230 910 230 1090 {}
N 230 910 280 910 {}
N 1030 110 1040 110 {}
N 1080 160 1080 220 {}
N 1030 110 1030 160 {}
N 1030 160 1080 160 {}
N 1080 140 1080 160 {}
N 960 110 1030 110 {}
N 490 110 560 110 {}
N 490 110 490 160 {}
N 440 160 490 160 {}
N 440 160 440 220 {}
N 440 140 440 160 {}
N 480 110 490 110 {}
N 600 140 600 220 {}
N 120 280 120 360 {}
N 1400 280 1400 360 {}
N 920 140 920 220 {}
N 280 980 280 1060 {}
N 600 420 600 500 {}
N 920 420 920 500 {}
N 120 700 120 780 {}
N 1080 280 1080 360 {}
N 440 280 440 360 {}
N 40 530 80 530 {}
N 320 950 330 950 {}
N 280 770 280 780 {}
N 280 700 280 710 {}
N 870 390 880 390 {}
N 640 390 650 390 {}
N 120 1050 120 1060 {}
N 120 980 120 990 {}
N 160 810 170 810 {}
N 870 250 880 250 {}
N 640 250 650 250 {}
N 1400 490 1400 500 {}
N 1350 390 1360 390 {}
N 1400 420 1400 430 {}
N 390 390 400 390 {}
N 120 490 120 500 {}
N 1120 390 1130 390 {}
N 160 390 170 390 {}
N 120 420 120 430 {}
N 280 1120 280 1130 {}
N 120 1120 120 1130 {}
N 1400 560 1400 570 {}
N 1080 560 1080 570 {}
N 920 560 920 570 {}
N 600 560 600 570 {}
N 440 560 440 570 {}
N 120 560 120 570 {}
N 120 630 120 640 {}
N 280 630 280 640 {}
N 1400 210 1400 220 {}
N 120 210 120 220 {}
N 1080 70 1080 80 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 70 1090 80 1090 {}
N 1440 530 1450 530 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=p17 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1480 250 0 1 {name=p18 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 280 0 0 {name=p19 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 1480 360 0 1 {name=p20 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 530 0 0 {name=p21 lab=VB1 sim_pinnumber=7}
C {n2s_pmos3.sym} 480 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 220 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 220 0 0 {name=M18 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 220 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 220 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 360 0 1 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 360 0 0 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 360 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 360 0 0 {name=M19 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 360 0 1 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1360 360 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 500 0 0 {name=M20 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 500 0 1 {name=M25 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 500 0 1 {name=M27 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 500 0 0 {name=M26 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 500 0 0 {name=M24 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 500 0 1 {name=M21 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 640 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 640 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 780 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 780 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 920 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 920 0 1 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 1060 0 0 {name=M22 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 1060 0 0 {name=M23 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 1400 210 0 0 {name=r6 lab=VDD}
C {n2s_gnd_named.sym} 440 570 0 0 {name=r8 lab=VSS}
C {n2s_gnd_named.sym} 600 570 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 1080 570 0 0 {name=r11 lab=VSS}
C {n2s_gnd_named.sym} 1400 570 0 0 {name=r12 lab=VSS}
C {n2s_lab.sym} 120 630 0 0 {name=n13 lab=VDD}
C {n2s_vdd.sym} 280 630 0 0 {name=r14 lab=VDD}
C {n2s_gnd_named.sym} 120 1130 0 0 {name=r15 lab=VSS}
C {n2s_gnd_named.sym} 280 1130 0 0 {name=r16 lab=VSS}
C {n2s_lab.sym} 1450 530 0 0 {name=n22 lab=VB1}
C {n2s_lab.sym} 70 1090 0 0 {name=n23 lab=VB1}
C {n2s_lab.sym} 120 430 0 0 {name=n24 lab=net19}
C {n2s_lab.sym} 170 390 0 0 {name=n25 lab=net19}
C {n2s_lab.sym} 1130 390 0 0 {name=n26 lab=net19}
C {n2s_lab.sym} 120 490 0 0 {name=n27 lab=net19}
C {n2s_lab.sym} 390 390 0 0 {name=n28 lab=net33}
C {n2s_lab.sym} 1400 430 0 0 {name=n29 lab=net33}
C {n2s_lab.sym} 1350 390 0 0 {name=n30 lab=net33}
C {n2s_lab.sym} 1400 490 0 0 {name=n31 lab=net33}
C {n2s_lab.sym} 650 250 0 0 {name=n32 lab=net38}
C {n2s_lab.sym} 870 250 0 0 {name=n33 lab=net38}
C {n2s_lab.sym} 170 810 0 0 {name=n34 lab=net38}
C {n2s_lab.sym} 120 990 0 0 {name=n35 lab=net38}
C {n2s_lab.sym} 120 1050 0 0 {name=n36 lab=net38}
C {n2s_lab.sym} 650 390 0 0 {name=n37 lab=net46}
C {n2s_lab.sym} 870 390 0 0 {name=n38 lab=net46}
C {n2s_lab.sym} 280 710 0 0 {name=n39 lab=net46}
C {n2s_lab.sym} 280 770 0 0 {name=n40 lab=net46}
C {n2s_lab.sym} 330 950 0 0 {name=n41 lab=net46}
C {n2s_lab.sym} 440 160 0 0 {name=n42 lab=net17}
C {n2s_lab.sym} 1030 480 0 0 {name=n43 lab=net18}
C {n2s_lab.sym} 440 480 0 0 {name=n44 lab=net28}
C {n2s_lab.sym} 1030 110 0 0 {name=n45 lab=net34}
C {n2s_lab.sym} 120 860 0 0 {name=n46 lab=net55}
C {n2s_lab.sym} 280 910 0 0 {name=n47 lab=net45}
C {n2s_note_net.sym} 445 316 0 0 {name=t48 txt=net57}
C {n2s_note_net.sym} 1085 316 0 0 {name=t49 txt=net60}
C {n2s_note_net.sym} 125 736 0 0 {name=t50 txt=net71}
C {n2s_note_net.sym} 887 436 0 0 {name=t51 txt=net77}
C {n2s_note_net.sym} 605 456 0 0 {name=t52 txt=net78}
C {n2s_note_net.sym} 285 1016 0 0 {name=t53 txt=net79}
C {n2s_note_net.sym} 925 176 0 0 {name=t54 txt=net80}
C {n2s_note_net.sym} 1405 316 0 0 {name=t55 txt=net81}
C {n2s_note_net.sym} 125 316 0 0 {name=t56 txt=net82}
C {n2s_note_net.sym} 605 176 0 0 {name=t57 txt=net83}
