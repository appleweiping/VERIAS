v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 280 600 350 {}
N 580 350 600 350 {}
N 580 350 580 470 {}
N 120 470 580 470 {}
N 120 280 120 470 {}
N 440 350 580 350 {}
N 440 350 440 360 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 280 200 320 200 {}
N 120 200 280 200 {}
N 280 200 280 220 {}
N 600 200 600 220 {}
N 440 200 440 220 {}
N 440 200 600 200 {}
N 600 150 600 200 {}
N 600 140 600 150 {}
N 600 150 630 150 {}
N 630 140 630 150 {}
N 630 140 640 140 {}
N 530 250 560 250 {}
N 530 230 530 250 {}
N 320 250 370 250 {}
N 370 210 370 250 {}
N 370 210 390 210 {}
N 390 180 390 210 {}
N 390 180 530 180 {}
N 530 180 530 230 {}
N 520 230 530 230 {}
N 280 280 280 330 {}
N 440 280 440 330 {}
N 280 330 440 330 {}
N 280 330 280 360 {}
N 240 440 280 440 {}
N 280 420 280 440 {}
N 280 440 280 450 {}
N 280 450 440 450 {}
N 440 420 440 450 {}
N 360 310 390 310 {}
N 390 250 390 310 {}
N 390 250 400 250 {}
N 340 390 340 400 {}
N 280 390 340 390 {}
N 660 250 660 260 {}
N 600 250 660 250 {}
N 500 250 500 260 {}
N 440 250 500 250 {}
N 400 390 440 390 {}
N 400 390 400 400 {}
N 240 250 280 250 {}
N 240 250 240 260 {}
N 80 250 120 250 {}
N 80 250 80 260 {}
N 480 390 520 390 {}
N 200 390 240 390 {}
N 600 70 600 80 {}
N 120 70 120 80 {}
N 160 250 170 250 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 260 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 200 390 0 0 {name=p11 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 390 0 1 {name=p12 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 640 140 0 1 {name=p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 320 200 0 1 {name=p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 240 440 0 0 {name=p9 lab=IB1 sim_pinnumber=7}
C {n2s_iopin.sym} 360 310 0 0 {name=p15 lab=VCONT1 sim_pinnumber=8}
C {n2s_iopin.sym} 520 230 0 0 {name=p10 lab=VCONT2 sim_pinnumber=9}
C {n2s_res_v.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 610 80 0 1 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 220 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 220 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 220 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 360 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 360 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 240 260 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 500 260 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 660 260 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 340 400 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 400 400 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 170 250 0 0 {name=n16 lab=VCONT1}
C {n2s_lab.sym} 280 330 0 0 {name=n17 lab=net28}
C {n2s_lab.sym} 580 350 0 0 {name=n18 lab=net34}
