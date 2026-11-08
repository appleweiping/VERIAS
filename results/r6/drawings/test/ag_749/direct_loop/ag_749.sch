v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 -30 70 -30 {}
N 50 380 70 380 {}
N 480 230 510 230 {}
N 480 50 510 50 {}
N 580 140 620 140 {}
N 560 140 580 140 {}
N 480 140 560 140 {}
N 480 140 480 200 {}
N 480 80 480 140 {}
N 420 230 440 230 {}
N 420 200 420 230 {}
N 420 50 420 200 {}
N 420 50 440 50 {}
N 580 -20 580 140 {}
N 370 -20 580 -20 {}
N 370 -20 370 80 {}
N 370 110 400 110 {}
N 50 110 330 110 {}
N 370 140 370 200 {}
N 370 200 420 200 {}
N 340 200 370 200 {}
N 240 270 270 270 {}
N 180 270 180 360 {}
N 180 270 200 270 {}
N 240 200 240 240 {}
N 240 200 280 200 {}
N 140 200 240 200 {}
N 140 230 160 230 {}
N 50 230 100 230 {}
N 140 260 140 300 {}
N 50 300 140 300 {}
C {n2s_iopin.sym} 50 -30 0 0 {name=n2s_p6 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 50 380 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 300 0 0 {name=n2s_p1 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 620 140 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 180 360 0 0 {name=n2s_p4 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 50 230 0 0 {name=n2s_p2 lab=VCONT2 sim_pinnumber=6}
C {n2s_iopin.sym} 50 110 0 0 {name=n2s_p3 lab=VCONT3 sim_pinnumber=7}
C {n2s_nmos4.sym} 100 200 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 240 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 340 190 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 330 80 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 440 20 0 0 {name=M5 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 440 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 550 140 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 160 230 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 240 300 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 270 270 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 400 110 0 0 {name=n2s_r11 lab=VSS}
C {n2s_vdd.sym} 480 20 0 0 {name=n2s_r12 lab=VDD}
C {n2s_vdd.sym} 510 50 0 0 {name=n2s_r13 lab=VDD}
C {n2s_gnd_named.sym} 480 260 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 510 230 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 560 200 0 0 {name=n2s_r16 lab=VSS}
C {n2s_gnd_named.sym} 70 380 0 0 {name=n2s_r17 lab=VSS}
C {n2s_vdd.sym} 70 -30 0 0 {name=n2s_r18 lab=VDD}
C {n2s_lab.sym} 240 220 0 0 {name=n2s_n19 lab=net3}
C {n2s_lab.sym} 370 170 0 0 {name=n2s_n20 lab=net4}
