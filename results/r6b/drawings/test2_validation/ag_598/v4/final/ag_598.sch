v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 900 60 900 80 {}
N 120 60 900 60 {}
N 120 60 120 70 {}
N 80 70 120 70 {}
N 120 70 120 80 {}
N 160 110 220 110 {}
N 220 110 220 200 {}
N 220 200 220 360 {}
N 720 200 720 220 {}
N 550 200 550 220 {}
N 380 200 380 220 {}
N 550 200 720 200 {}
N 380 200 550 200 {}
N 220 200 380 200 {}
N 800 110 860 110 {}
N 800 110 800 300 {}
N 800 300 800 360 {}
N 720 280 720 300 {}
N 550 280 550 300 {}
N 720 300 800 300 {}
N 550 300 720 300 {}
N 380 300 550 300 {}
N 380 280 380 300 {}
N 800 420 800 430 {}
N 220 430 800 430 {}
N 220 420 220 430 {}
N 180 440 220 440 {}
N 220 430 220 440 {}
N 120 140 120 150 {}
N 120 150 120 220 {}
N 50 150 120 150 {}
N 900 150 970 150 {}
N 900 150 900 220 {}
N 900 140 900 150 {}
N 840 390 970 390 {}
N 60 390 180 390 {}
N 660 250 680 250 {}
N 490 250 510 250 {}
N 300 250 340 250 {}
N 900 280 900 290 {}
N 120 280 120 290 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 180 440 0 0 {name=n2s_p7 lab=VIN1 sim_pinnumber=2}
C {n2s_opin.sym} 970 150 0 1 {name=n2s_p10 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 50 150 0 0 {name=n2s_p11 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 80 70 0 0 {name=n2s_p3 lab=IB1 sim_pinnumber=5}
C {n2s_ipin.sym} 300 250 0 0 {name=n2s_p4 lab=VCONT1 sim_pinnumber=6}
C {n2s_ipin.sym} 490 250 0 0 {name=n2s_p5 lab=VCONT2 sim_pinnumber=7}
C {n2s_ipin.sym} 660 250 0 0 {name=n2s_p6 lab=VCONT3 sim_pinnumber=8}
C {n2s_ipin.sym} 60 390 0 0 {name=n2s_p8 lab=VLO1 sim_pinnumber=9}
C {n2s_ipin.sym} 970 390 0 1 {name=n2s_p9 lab=VLO2 sim_pinnumber=10}
C {n2s_pmos_bs3__t1.sym} 160 80 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 860 80 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_res_v__t1.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 340 220 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 510 220 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 680 220 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 910 220 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 840 360 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 900 290 0 0 {name=n2s_r2 lab=VSS}
C {n2s_lab.sym} 300 200 0 0 {name=n2s_n12 lab=net12}
C {n2s_lab.sym} 600 300 0 0 {name=n2s_n13 lab=net18}
