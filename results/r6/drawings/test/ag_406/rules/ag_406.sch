v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 280 600 610 {}
N 120 610 600 610 {}
N 120 310 120 610 {}
N 120 280 120 310 {}
N 30 310 120 310 {}
N 30 210 30 310 {}
N 30 210 90 210 {}
N 90 210 90 240 {}
N 80 240 90 240 {}
N 440 200 440 220 {}
N 440 140 440 200 {}
N 480 530 520 530 {}
N 520 200 520 530 {}
N 440 200 520 200 {}
N 280 200 280 220 {}
N 280 140 280 200 {}
N 210 200 280 200 {}
N 210 200 210 270 {}
N 190 270 210 270 {}
N 190 270 190 310 {}
N 190 310 200 310 {}
N 200 310 200 530 {}
N 200 530 240 530 {}
N 280 430 280 500 {}
N 180 430 280 430 {}
N 180 250 180 430 {}
N 160 250 180 250 {}
N 280 420 280 430 {}
N 440 430 440 500 {}
N 440 430 540 430 {}
N 540 250 540 430 {}
N 540 250 560 250 {}
N 440 420 440 430 {}
N 600 200 600 220 {}
N 480 250 530 250 {}
N 530 200 530 250 {}
N 530 200 600 200 {}
N 600 140 600 200 {}
N 190 250 240 250 {}
N 190 200 190 250 {}
N 120 200 190 200 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 280 560 280 580 {}
N 240 580 280 580 {}
N 440 560 440 590 {}
N 280 590 440 590 {}
N 280 580 280 590 {}
N 280 280 280 300 {}
N 280 300 440 300 {}
N 440 280 440 300 {}
N 240 300 280 300 {}
N 280 530 340 530 {}
N 340 530 340 540 {}
N 660 250 660 260 {}
N 600 250 660 250 {}
N 280 250 340 250 {}
N 340 250 340 260 {}
N 400 530 440 530 {}
N 400 530 400 540 {}
N 400 250 440 250 {}
N 400 250 400 260 {}
N 80 250 120 250 {}
N 80 250 80 260 {}
N 440 350 440 360 {}
N 280 350 280 360 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 260 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 80 240 0 0 {name=p13 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 240 300 0 0 {name=p14 lab=IB2 sim_pinnumber=4}
C {n2s_iopin.sym} 240 580 0 0 {name=p15 lab=IB3 sim_pinnumber=5}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 610 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 220 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 220 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 360 0 0 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 360 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 500 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 500 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r6 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=r7 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=r8 lab=VDD}
C {n2s_gnd_named.sym} 340 260 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 400 260 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 660 260 0 0 {name=r11 lab=VSS}
C {n2s_vdd.sym} 280 350 0 0 {name=r12 lab=VDD}
C {n2s_vdd.sym} 440 350 0 0 {name=r13 lab=VDD}
C {n2s_gnd_named.sym} 340 540 0 0 {name=r14 lab=VSS}
C {n2s_gnd_named.sym} 400 540 0 0 {name=r15 lab=VSS}
C {n2s_lab.sym} 280 200 0 0 {name=n16 lab=net11}
C {n2s_lab.sym} 440 430 0 0 {name=n17 lab=net15}
C {n2s_lab.sym} 280 430 0 0 {name=n18 lab=net16}
C {n2s_lab.sym} 120 200 0 0 {name=n19 lab=net6}
C {n2s_lab.sym} 600 200 0 0 {name=n20 lab=net8}
C {n2s_lab.sym} 440 200 0 0 {name=n21 lab=net9}
