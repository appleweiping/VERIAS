v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 250 80 250 {}
N 70 10 70 250 {}
N 70 10 1680 10 {}
N 1680 10 1680 150 {}
N 1680 150 1720 150 {}
N 1720 150 1720 220 {}
N 1720 140 1720 150 {}
N 1960 210 2040 210 {}
N 1960 210 1960 330 {}
N 500 330 1960 330 {}
N 500 250 500 330 {}
N 480 250 500 250 {}
N 2040 210 2040 220 {}
N 2040 140 2040 210 {}
N 1230 150 1240 150 {}
N 1230 150 1230 210 {}
N 1230 210 1240 210 {}
N 1240 210 1240 220 {}
N 1240 150 1290 150 {}
N 1290 -10 1290 150 {}
N 1290 -10 2090 -10 {}
N 2090 -10 2090 250 {}
N 2080 250 2090 250 {}
N 1240 140 1240 150 {}
N 440 170 440 220 {}
N 440 140 440 170 {}
N 1280 250 1290 250 {}
N 1290 170 1290 250 {}
N 440 170 1290 170 {}
N 510 250 880 250 {}
N 510 190 510 250 {}
N 120 190 510 190 {}
N 120 140 120 190 {}
N 120 190 120 220 {}
N 920 140 920 190 {}
N 920 190 920 220 {}
N 1310 250 1680 250 {}
N 1310 190 1310 250 {}
N 920 190 1310 190 {}
N 2040 280 2040 310 {}
N 1720 310 2040 310 {}
N 1720 300 1720 310 {}
N 1680 300 1720 300 {}
N 1720 280 1720 300 {}
N 1240 280 1240 310 {}
N 920 310 1240 310 {}
N 920 300 920 310 {}
N 880 300 920 300 {}
N 920 280 920 300 {}
N 120 280 120 300 {}
N 120 300 120 310 {}
N 120 310 440 310 {}
N 440 280 440 310 {}
N 80 300 120 300 {}
N 1720 250 1780 250 {}
N 1780 250 1780 260 {}
N 980 250 980 260 {}
N 920 250 980 250 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 2000 250 2040 250 {}
N 2000 250 2000 260 {}
N 1200 250 1240 250 {}
N 1200 250 1200 260 {}
N 400 250 440 250 {}
N 400 250 400 260 {}
N 2040 70 2040 80 {}
N 1720 70 1720 80 {}
N 1240 70 1240 80 {}
N 920 70 920 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 260 0 0 {name=p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 80 300 0 0 {name=p13 lab=IB1 sim_pinnumber=3}
C {n2s_ipin.sym} 880 300 0 0 {name=p14 lab=IB2 sim_pinnumber=4}
C {n2s_ipin.sym} 1680 300 0 0 {name=p15 lab=IB3 sim_pinnumber=5}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1250 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1710 80 0 0 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2050 80 0 1 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 880 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1280 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1680 220 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 2080 220 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r6 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=r7 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=r8 lab=VDD}
C {n2s_vdd.sym} 1720 70 0 0 {name=r9 lab=VDD}
C {n2s_vdd.sym} 2040 70 0 0 {name=r10 lab=VDD}
C {n2s_gnd_named.sym} 400 260 0 0 {name=r11 lab=VSS}
C {n2s_gnd_named.sym} 980 260 0 0 {name=r12 lab=VSS}
C {n2s_gnd_named.sym} 1200 260 0 0 {name=r13 lab=VSS}
C {n2s_gnd_named.sym} 1780 260 0 0 {name=r14 lab=VSS}
C {n2s_gnd_named.sym} 2000 260 0 0 {name=r15 lab=VSS}
C {n2s_lab.sym} 920 190 0 0 {name=n16 lab=net11}
C {n2s_lab.sym} 2040 210 0 0 {name=n17 lab=net15}
C {n2s_lab.sym} 1720 150 0 0 {name=n18 lab=net16}
C {n2s_lab.sym} 120 190 0 0 {name=n19 lab=net6}
C {n2s_lab.sym} 440 170 0 0 {name=n20 lab=net8}
C {n2s_lab.sym} 1240 150 0 0 {name=n21 lab=net9}
