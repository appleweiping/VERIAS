v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 490 110 520 110 {}
N 440 140 440 150 {}
N 490 110 490 150 {}
N 440 150 490 150 {}
N 440 150 440 220 {}
N 480 110 490 110 {}
N 120 140 120 210 {}
N 170 250 200 250 {}
N 120 210 170 210 {}
N 170 210 170 250 {}
N 120 210 120 220 {}
N 160 250 170 250 {}
N 760 420 760 430 {}
N 760 430 800 430 {}
N 760 430 760 500 {}
N 440 430 440 500 {}
N 440 430 480 430 {}
N 440 420 440 430 {}
N 120 440 120 500 {}
N 120 440 160 440 {}
N 120 420 120 440 {}
N 760 150 800 150 {}
N 760 150 760 220 {}
N 760 140 760 150 {}
N 800 250 830 250 {}
N 830 250 830 260 {}
N 680 530 720 530 {}
N 360 390 400 390 {}
N 40 530 80 530 {}
N 680 110 720 110 {}
N 360 250 400 250 {}
N 40 110 80 110 {}
N 160 390 190 390 {}
N 190 380 190 390 {}
N 680 390 720 390 {}
N 360 530 400 530 {}
N 760 560 760 570 {}
N 440 560 440 570 {}
N 120 560 120 570 {}
N 760 280 760 290 {}
N 440 280 440 290 {}
N 120 280 120 290 {}
N 760 350 760 360 {}
N 440 350 440 360 {}
N 120 350 120 360 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p17 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 360 250 0 0 {name=n2s_p18 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 680 110 0 0 {name=n2s_p19 lab=VIN3 sim_pinnumber=5}
C {n2s_ipin.sym} 40 530 0 0 {name=n2s_p20 lab=VIN4 sim_pinnumber=6}
C {n2s_ipin.sym} 360 390 0 0 {name=n2s_p21 lab=VIN5 sim_pinnumber=7}
C {n2s_ipin.sym} 680 530 0 0 {name=n2s_p22 lab=VIN6 sim_pinnumber=8}
C {n2s_opin.sym} 200 250 0 1 {name=n2s_p23 lab=VOUT1 sim_pinnumber=9}
C {n2s_opin.sym} 520 110 0 1 {name=n2s_p24 lab=VOUT2 sim_pinnumber=10}
C {n2s_opin.sym} 800 150 0 1 {name=n2s_p25 lab=VOUT3 sim_pinnumber=11}
C {n2s_opin.sym} 160 440 0 1 {name=n2s_p26 lab=VOUT4 sim_pinnumber=12}
C {n2s_opin.sym} 480 430 0 1 {name=n2s_p27 lab=VOUT5 sim_pinnumber=13}
C {n2s_opin.sym} 800 430 0 1 {name=n2s_p28 lab=VOUT6 sim_pinnumber=14}
C {n2s_ipin.sym} 360 530 0 0 {name=n2s_p15 lab=VB1 sim_pinnumber=15}
C {n2s_ipin.sym} 680 390 0 0 {name=n2s_p16 lab=VB2 sim_pinnumber=16}
C {n2s_nmos3__t1.sym} 80 80 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 80 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 80 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 220 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 220 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 360 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 400 360 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 720 360 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 500 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 400 500 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 720 500 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 440 290 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 760 290 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 830 260 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 120 350 0 0 {name=n2s_n8 lab=VDD}
C {n2s_vdd.sym} 190 380 0 0 {name=n2s_r9 lab=VDD}
C {n2s_lab.sym} 440 350 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 760 350 0 0 {name=n2s_n11 lab=VDD}
C {n2s_gnd_named.sym} 120 570 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 440 570 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 760 570 0 0 {name=n2s_r14 lab=VSS}
