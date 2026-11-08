v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 540 320 580 {}
N 480 500 480 540 {}
N 320 540 480 540 {}
N 160 540 320 540 {}
N 160 500 160 540 {}
N 520 470 620 470 {}
N 20 470 120 470 {}
N 460 470 460 490 {}
N 460 470 480 470 {}
N 180 470 180 490 {}
N 160 470 180 470 {}
N 480 400 480 440 {}
N 520 360 520 400 {}
N 480 400 520 400 {}
N 440 400 480 400 {}
N 440 360 440 400 {}
N 160 400 160 440 {}
N 200 360 200 400 {}
N 160 400 200 400 {}
N 120 400 160 400 {}
N 120 360 120 400 {}
N 330 330 400 330 {}
N 250 330 250 380 {}
N 240 330 250 330 {}
N 560 330 620 330 {}
N 20 330 80 330 {}
N 500 330 500 350 {}
N 500 330 520 330 {}
N 460 330 460 350 {}
N 440 330 460 330 {}
N 180 330 180 350 {}
N 180 330 200 330 {}
N 140 330 140 350 {}
N 120 330 140 330 {}
N 320 150 620 150 {}
N 440 260 440 300 {}
N 320 260 440 260 {}
N 200 260 320 260 {}
N 200 260 200 300 {}
N 320 150 320 260 {}
N 320 120 320 150 {}
N 520 200 520 300 {}
N 120 200 520 200 {}
N 20 200 120 200 {}
N 120 200 120 300 {}
N 120 120 120 200 {}
C {n2s_vdd_pin.sym} 120 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 140 350 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 470 0 0 {name=n2s_p15 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 620 470 0 1 {name=n2s_p16 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 20 200 0 0 {name=n2s_p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 620 150 0 1 {name=n2s_p12 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 320 580 0 0 {name=n2s_p17 lab=IB1 sim_pinnumber=7}
C {n2s_iopin.sym} 20 330 0 0 {name=n2s_p13 lab=VCONT1 sim_pinnumber=8}
C {n2s_iopin.sym} 620 330 0 1 {name=n2s_p14 lab=VCONT2 sim_pinnumber=9}
C {n2s_res_v.sym} 110 60 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 310 60 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 300 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 300 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 300 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 300 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 120 440 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 520 440 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 320 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 180 350 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 460 350 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 500 350 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 180 490 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 460 490 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 20 20 0 0 {name=n2s_n9 lab=VDD}
C {n2s_lab.sym} 20 620 0 0 {name=n2s_n10 lab=VSS}
C {n2s_lab.sym} 250 380 0 0 {name=n2s_n18 lab=VCONT2}
C {n2s_lab.sym} 330 330 0 0 {name=n2s_n19 lab=VCONT1}
