v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 540 130 560 130 {}
N 200 130 220 130 {}
N 380 410 400 410 {}
N 380 290 400 290 {}
N 400 190 420 190 {}
N 340 190 360 190 {}
N 140 410 340 410 {}
N 140 290 160 290 {}
N 290 290 340 290 {}
N 380 360 380 380 {}
N 540 160 540 360 {}
N 380 360 540 360 {}
N 220 360 380 360 {}
N 220 160 220 360 {}
N 380 240 380 260 {}
N 420 220 420 240 {}
N 380 240 420 240 {}
N 340 240 380 240 {}
N 340 220 340 240 {}
N 460 190 620 190 {}
N 140 190 300 190 {}
N 540 100 620 100 {}
N 140 100 220 100 {}
N 420 130 500 130 {}
N 420 130 420 160 {}
N 420 100 420 130 {}
N 260 130 340 130 {}
N 340 130 340 160 {}
N 340 100 340 130 {}
N 140 470 160 470 {}
N 140 40 220 40 {}
C {n2s_vdd_pin.sym} 220 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 380 320 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 140 190 0 0 {name=n2s_p17 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 620 190 0 1 {name=n2s_p21 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 620 100 0 1 {name=n2s_p20 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 140 100 0 0 {name=n2s_p16 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 140 290 0 0 {name=n2s_p18 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 140 410 0 0 {name=n2s_p19 lab=VB2 sim_pinnumber=8}
C {n2s_res_v.sym} 210 40 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 330 40 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 40 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 530 40 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 260 100 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 500 100 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 160 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 460 160 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 260 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 380 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 340 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 40 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 540 40 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 380 440 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 360 190 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 400 190 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 400 290 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 400 410 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 200 130 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 560 130 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 160 470 0 0 {name=n2s_r13 lab=VSS}
C {n2s_lab.sym} 140 40 0 0 {name=n2s_n14 lab=VDD}
C {n2s_lab.sym} 140 470 0 0 {name=n2s_n15 lab=VSS}
C {n2s_lab.sym} 290 290 0 0 {name=n2s_n22 lab=VB1}
C {n2s_lab.sym} 160 290 0 0 {name=n2s_n23 lab=VB1}
