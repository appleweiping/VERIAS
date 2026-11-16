v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 300 340 330 {}
N 420 280 420 300 {}
N 260 280 260 300 {}
N 470 280 470 300 {}
N 420 300 470 300 {}
N 340 300 420 300 {}
N 260 300 340 300 {}
N 210 300 260 300 {}
N 210 280 210 300 {}
N 300 250 330 250 {}
N 330 160 330 250 {}
N 330 160 560 160 {}
N 560 160 560 220 {}
N 560 140 560 160 {}
N 350 250 380 250 {}
N 350 140 350 250 {}
N 120 140 350 140 {}
N 120 140 120 220 {}
N 510 250 530 250 {}
N 530 190 530 250 {}
N 530 190 620 190 {}
N 620 110 620 190 {}
N 600 110 620 110 {}
N 620 110 640 110 {}
N 150 250 170 250 {}
N 150 190 150 250 {}
N 60 190 150 190 {}
N 60 110 60 190 {}
N 60 110 80 110 {}
N 40 110 60 110 {}
N 440 180 450 180 {}
N 440 180 440 200 {}
N 470 200 470 220 {}
N 440 200 470 200 {}
N 420 200 440 200 {}
N 420 200 420 220 {}
N 230 180 240 180 {}
N 230 180 230 200 {}
N 260 200 260 220 {}
N 230 200 260 200 {}
N 210 200 230 200 {}
N 210 200 210 220 {}
N 40 250 80 250 {}
N 560 280 560 290 {}
N 120 280 120 290 {}
N 560 70 560 80 {}
N 120 70 120 80 {}
N 600 250 620 250 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 640 110 0 1 {name=n2s_p9 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 240 180 0 1 {name=n2s_p6 lab=IOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 450 180 0 1 {name=n2s_p7 lab=IOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 340 330 0 0 {name=n2s_p5 lab=IB1 sim_pinnumber=8}
C {n2s_nmos3__t1.sym} 80 80 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 80 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 170 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 300 220 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 380 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 510 220 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 220 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 560 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 560 290 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 620 250 0 0 {name=n2s_n11 lab=VB1}
C {n2s_lab.sym} 240 140 0 0 {name=n2s_n12 lab=net3}
C {n2s_lab.sym} 450 160 0 0 {name=n2s_n13 lab=net9}
