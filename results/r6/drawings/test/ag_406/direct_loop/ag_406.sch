v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 20 440 90 440 {}
N 20 400 90 400 {}
N 240 230 260 230 {}
N 260 230 260 340 {}
N 260 340 760 340 {}
N 760 190 760 340 {}
N 680 190 760 190 {}
N 60 230 100 230 {}
N 60 20 60 230 {}
N 60 20 590 20 {}
N 590 20 590 170 {}
N 590 170 620 170 {}
N 650 280 650 380 {}
N 680 260 680 280 {}
N 650 280 680 280 {}
N 620 280 650 280 {}
N 620 260 620 280 {}
N 650 230 680 230 {}
N 620 230 650 230 {}
N 680 190 680 200 {}
N 680 160 680 190 {}
N 620 170 620 200 {}
N 620 160 620 170 {}
N 720 230 740 230 {}
N 740 230 740 300 {}
N 530 300 740 300 {}
N 530 190 530 300 {}
N 440 190 530 190 {}
N 560 230 580 230 {}
N 560 40 560 230 {}
N 350 40 560 40 {}
N 350 40 350 170 {}
N 350 170 380 170 {}
N 410 280 410 380 {}
N 440 260 440 280 {}
N 410 280 440 280 {}
N 380 280 410 280 {}
N 380 260 380 280 {}
N 410 230 440 230 {}
N 380 230 410 230 {}
N 440 190 440 200 {}
N 440 160 440 190 {}
N 380 170 380 200 {}
N 380 160 380 170 {}
N 480 230 500 230 {}
N 500 230 500 300 {}
N 290 300 500 300 {}
N 290 190 290 300 {}
N 200 190 290 190 {}
N 320 230 340 230 {}
N 320 40 320 230 {}
N 110 40 320 40 {}
N 110 40 110 170 {}
N 110 170 140 170 {}
N 170 280 170 380 {}
N 200 260 200 280 {}
N 170 280 200 280 {}
N 140 280 170 280 {}
N 140 260 140 280 {}
N 170 230 200 230 {}
N 140 230 170 230 {}
N 200 190 200 200 {}
N 200 160 200 190 {}
N 140 170 140 200 {}
N 140 160 140 170 {}
C {n2s_vdd_pin.sym} 140 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 170 230 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 170 380 0 0 {name=n2s_p4 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 410 380 0 0 {name=n2s_p8 lab=IB2 sim_pinnumber=4}
C {n2s_iopin.sym} 650 380 0 0 {name=n2s_p12 lab=IB3 sim_pinnumber=5}
C {n2s_nmos4.sym} 100 200 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 200 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 130 100 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 190 100 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 200 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_nmos4.sym} 340 200 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 200 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 370 100 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 100 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 380 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 440 100 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 410 230 0 0 {name=n2s_r7 lab=VSS}
C {n2s_nmos4.sym} 580 200 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 200 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 610 100 0 0 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 670 100 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 620 100 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 680 100 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd_named.sym} 650 230 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 20 400 0 0 {name=n2s_n13 lab=VDD}
C {n2s_vdd.sym} 90 400 0 0 {name=n2s_r14 lab=VDD}
C {n2s_lab.sym} 20 440 0 0 {name=n2s_n15 lab=VSS}
C {n2s_gnd_named.sym} 90 440 0 0 {name=n2s_r16 lab=VSS}
