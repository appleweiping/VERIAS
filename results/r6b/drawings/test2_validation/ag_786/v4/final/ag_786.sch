v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 580 180 580 210 {}
N 580 210 580 220 {}
N 580 180 680 180 {}
N 680 180 680 350 {}
N 480 210 580 210 {}
N 480 210 480 360 {}
N 680 350 680 360 {}
N 680 350 750 350 {}
N 580 140 580 180 {}
N 50 350 120 350 {}
N 120 350 120 360 {}
N 220 210 220 220 {}
N 120 210 120 350 {}
N 120 210 220 210 {}
N 320 180 320 360 {}
N 220 180 320 180 {}
N 220 180 220 210 {}
N 220 140 220 180 {}
N 480 490 580 490 {}
N 480 490 480 500 {}
N 580 490 580 500 {}
N 580 390 580 490 {}
N 580 280 580 390 {}
N 580 390 640 390 {}
N 520 390 580 390 {}
N 220 490 320 490 {}
N 320 490 320 500 {}
N 220 490 220 500 {}
N 220 390 220 490 {}
N 220 280 220 390 {}
N 220 390 280 390 {}
N 160 390 220 390 {}
N 480 420 480 430 {}
N 320 430 480 430 {}
N 280 430 320 430 {}
N 320 420 320 430 {}
N 580 560 720 560 {}
N 360 530 410 530 {}
N 410 530 440 530 {}
N 410 530 410 610 {}
N 140 560 220 560 {}
N 50 430 120 430 {}
N 120 420 120 430 {}
N 140 530 180 530 {}
N 570 530 580 530 {}
N 480 530 490 530 {}
N 310 530 320 530 {}
N 220 530 230 530 {}
N 320 560 320 570 {}
N 480 560 480 570 {}
N 580 70 580 80 {}
N 220 70 220 80 {}
N 620 530 630 530 {}
N 680 420 680 430 {}
C {n2s_vdd_pin.sym} 220 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 50 650 0 0 {name=n2s_p21 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 140 560 0 0 {name=n2s_p9 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 720 560 0 1 {name=n2s_p10 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 50 350 0 0 {name=n2s_p5 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 750 350 0 1 {name=n2s_p6 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 280 430 0 0 {name=n2s_p3 lab=IB1 sim_pinnumber=7}
C {n2s_iopin.sym} 50 430 0 0 {name=n2s_p7 lab=IB2 sim_pinnumber=8}
C {n2s_ipin.sym} 410 610 0 0 {name=n2s_p4 lab=VCONT1 sim_pinnumber=9}
C {n2s_ipin.sym} 140 530 0 0 {name=n2s_p8 lab=VCONT2 sim_pinnumber=10}
C {n2s_res_v__t1.sym} 210 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 590 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 210 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 590 220 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 160 360 0 1 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 280 360 0 0 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 520 360 0 1 {name=Q2 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 640 360 0 0 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_nmos4__t1.sym} 180 500 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 360 500 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 440 500 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 620 500 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_vdd.sym} 580 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 230 530 0 0 {name=n2s_n11 lab=VSS}
C {n2s_lab.sym} 310 530 0 1 {name=n2s_n12 lab=VSS}
C {n2s_lab.sym} 490 530 0 0 {name=n2s_n13 lab=VSS}
C {n2s_lab.sym} 570 530 0 1 {name=n2s_n14 lab=VSS}
C {n2s_lab_below.sym} 680 430 0 0 {name=n2s_n15 lab=IB2}
C {n2s_lab.sym} 630 530 0 0 {name=n2s_n16 lab=VCONT2}
C {n2s_lab_below.sym} 480 570 0 0 {name=n2s_n17 lab=VIN1}
C {n2s_lab_below.sym} 320 570 0 0 {name=n2s_n18 lab=VIN2}
C {n2s_lab.sym} 220 390 0 1 {name=n2s_n19 lab=net031}
C {n2s_lab.sym} 580 390 0 1 {name=n2s_n20 lab=net039}
