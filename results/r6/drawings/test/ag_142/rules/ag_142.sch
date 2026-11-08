v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 150 210 280 210 {}
N 150 210 150 290 {}
N 120 290 150 290 {}
N 120 280 120 290 {}
N 280 210 320 210 {}
N 320 210 320 290 {}
N 320 290 440 290 {}
N 440 280 440 290 {}
N 280 210 280 220 {}
N 440 560 440 620 {}
N 240 620 440 620 {}
N 240 570 240 620 {}
N 280 490 280 500 {}
N 240 490 280 490 {}
N 240 490 240 570 {}
N 120 570 240 570 {}
N 120 560 120 570 {}
N 440 430 490 430 {}
N 490 250 490 430 {}
N 480 250 490 250 {}
N 440 430 440 500 {}
N 440 420 440 430 {}
N 70 430 120 430 {}
N 70 250 70 430 {}
N 70 250 80 250 {}
N 120 430 120 500 {}
N 120 420 120 430 {}
N 150 140 160 140 {}
N 150 140 150 150 {}
N 120 150 150 150 {}
N 120 140 120 150 {}
N 120 150 120 220 {}
N 440 140 440 150 {}
N 440 150 440 220 {}
N 440 150 470 150 {}
N 470 140 470 150 {}
N 470 140 480 140 {}
N 480 530 520 530 {}
N 40 530 80 530 {}
N 200 250 240 250 {}
N 320 530 360 530 {}
N 280 560 280 570 {}
N 280 280 280 290 {}
N 440 350 440 360 {}
N 120 350 120 360 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 530 0 0 {name=p9 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 530 0 1 {name=p10 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 480 140 0 1 {name=p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 160 140 0 1 {name=p12 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 360 530 0 1 {name=p7 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 200 250 0 0 {name=p8 lab=VB2 sim_pinnumber=8}
C {n2s_res_v.sym} 110 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 220 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 360 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 500 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 500 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 120 350 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 440 350 0 0 {name=r6 lab=VDD}
C {n2s_gnd_named.sym} 280 570 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 120 430 0 0 {name=n13 lab=net37}
C {n2s_lab.sym} 240 570 0 0 {name=n14 lab=net38}
C {n2s_lab.sym} 440 430 0 0 {name=n15 lab=net39}
C {n2s_lab.sym} 280 210 0 0 {name=n16 lab=net41}
