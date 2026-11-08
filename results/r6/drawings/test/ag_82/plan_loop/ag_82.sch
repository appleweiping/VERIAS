v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 120 220 {}
N 120 140 120 150 {}
N 90 150 120 150 {}
N 90 140 90 150 {}
N 80 140 90 140 {}
N 1080 10 1080 220 {}
N 80 10 1080 10 {}
N 80 10 80 140 {}
N 40 140 80 140 {}
N 760 190 760 220 {}
N 760 160 760 190 {}
N 600 160 760 160 {}
N 440 160 600 160 {}
N 440 160 440 220 {}
N 760 190 1140 190 {}
N 1140 190 1140 220 {}
N 1140 220 1160 220 {}
N 600 140 600 160 {}
N 240 440 280 440 {}
N 280 420 280 440 {}
N 280 440 280 450 {}
N 280 450 920 450 {}
N 920 420 920 450 {}
N 1080 280 1080 350 {}
N 920 350 1080 350 {}
N 760 280 760 350 {}
N 760 350 920 350 {}
N 920 350 920 360 {}
N 120 280 120 350 {}
N 120 350 280 350 {}
N 440 280 440 350 {}
N 280 350 440 350 {}
N 280 350 280 360 {}
N 960 390 1160 390 {}
N 40 390 240 390 {}
N 340 390 340 400 {}
N 280 390 340 390 {}
N 820 250 820 260 {}
N 760 250 820 250 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 880 390 920 390 {}
N 880 390 880 400 {}
N 1040 250 1040 260 {}
N 1040 250 1080 250 {}
N 400 250 440 250 {}
N 400 250 400 260 {}
N 480 250 520 250 {}
N 40 250 80 250 {}
N 600 70 600 80 {}
N 120 70 120 80 {}
N 1120 250 1130 250 {}
N 710 250 720 250 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 260 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=p10 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1160 390 0 1 {name=p11 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 140 0 0 {name=p12 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 1160 220 0 1 {name=p13 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 240 440 0 0 {name=p9 lab=IB1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 250 0 0 {name=p14 lab=VCONT1 sim_pinnumber=8}
C {n2s_ipin.sym} 520 250 0 1 {name=p16 lab=VCONT2 sim_pinnumber=9}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1120 220 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 360 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 960 360 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 400 260 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 820 260 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 1040 260 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 340 400 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 880 400 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 710 250 0 0 {name=n15 lab=VCONT1}
C {n2s_lab.sym} 1130 250 0 0 {name=n17 lab=VCONT2}
C {n2s_lab.sym} 280 350 0 0 {name=n18 lab=net28}
C {n2s_lab.sym} 920 350 0 0 {name=n19 lab=net34}
