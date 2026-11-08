v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 420 520 420 560 {}
N 480 500 480 520 {}
N 420 520 480 520 {}
N 360 520 420 520 {}
N 360 500 360 520 {}
N 480 380 480 440 {}
N 560 360 560 380 {}
N 480 380 560 380 {}
N 280 380 480 380 {}
N 280 360 280 380 {}
N 360 400 360 440 {}
N 640 360 640 400 {}
N 360 400 640 400 {}
N 200 400 360 400 {}
N 200 360 200 400 {}
N 800 330 820 330 {}
N 20 330 40 330 {}
N 720 260 720 330 {}
N 720 330 740 330 {}
N 680 330 720 330 {}
N 120 260 120 330 {}
N 120 330 160 330 {}
N 100 330 120 330 {}
N 20 590 380 590 {}
N 520 470 820 470 {}
N 20 470 320 470 {}
N 760 230 820 230 {}
N 20 230 80 230 {}
N 300 150 380 150 {}
N 400 260 560 260 {}
N 400 260 400 330 {}
N 320 330 400 330 {}
N 580 200 580 220 {}
N 420 200 580 200 {}
N 420 180 420 200 {}
N 600 130 600 220 {}
N 560 260 560 300 {}
N 560 220 560 260 {}
N 560 220 580 220 {}
N 580 220 600 220 {}
N 600 220 640 220 {}
N 720 180 720 200 {}
N 720 180 820 180 {}
N 640 180 720 180 {}
N 640 220 640 300 {}
N 640 180 640 220 {}
N 640 160 640 180 {}
N 280 250 440 250 {}
N 440 250 440 330 {}
N 440 330 520 330 {}
N 260 110 260 220 {}
N 260 110 420 110 {}
N 420 110 420 120 {}
N 240 130 240 220 {}
N 280 250 280 300 {}
N 280 220 280 250 {}
N 260 220 280 220 {}
N 240 220 260 220 {}
N 200 220 240 220 {}
N 120 180 120 200 {}
N 120 180 200 180 {}
N 20 180 120 180 {}
N 200 220 200 300 {}
N 200 180 200 220 {}
N 200 160 200 180 {}
N 420 590 440 590 {}
N 460 470 480 470 {}
N 360 470 380 470 {}
N 620 330 640 330 {}
N 560 330 580 330 {}
N 260 330 280 330 {}
N 200 330 220 330 {}
N 420 150 440 150 {}
N 700 230 720 230 {}
N 120 230 140 230 {}
N 640 130 660 130 {}
N 180 130 200 130 {}
N 20 660 50 660 {}
N 20 100 50 100 {}
C {n2s_iopin.sym} 20 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 20 660 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 330 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 820 330 0 1 {name=n2s_p10 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 20 590 0 0 {name=n2s_p7 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 20 230 0 0 {name=n2s_p4 lab=VCLK1 sim_pinnumber=6}
C {n2s_iopin.sym} 820 230 0 1 {name=n2s_p9 lab=VCLK2 sim_pinnumber=7}
C {n2s_iopin.sym} 20 470 0 0 {name=n2s_p6 lab=VCLK3 sim_pinnumber=8}
C {n2s_iopin.sym} 820 470 0 1 {name=n2s_p11 lab=VCLK4 sim_pinnumber=9}
C {n2s_iopin.sym} 20 180 0 0 {name=n2s_p3 lab=LOGICQ1 sim_pinnumber=10}
C {n2s_iopin.sym} 820 180 0 1 {name=n2s_p8 lab=LOGICQ2 sim_pinnumber=11}
C {n2s_pmos4.sym} 240 100 0 1 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 600 100 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 120 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 200 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 760 200 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 300 0 0 {name=M11 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 300 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 520 300 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 300 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 440 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 520 440 0 1 {name=M9 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 560 0 0 {name=M10 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 100 320 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 740 320 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 50 100 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd_named.sym} 50 660 0 0 {name=n2s_r13 lab=VSS}
C {n2s_vdd.sym} 200 100 0 0 {name=n2s_r14 lab=VDD}
C {n2s_vdd.sym} 640 100 0 0 {name=n2s_r15 lab=VDD}
C {n2s_vdd.sym} 180 130 0 0 {name=n2s_r16 lab=VDD}
C {n2s_vdd.sym} 660 130 0 0 {name=n2s_r17 lab=VDD}
C {n2s_gnd_named.sym} 140 230 0 0 {name=n2s_r18 lab=VSS}
C {n2s_gnd_named.sym} 700 230 0 0 {name=n2s_r19 lab=VSS}
C {n2s_gnd_named.sym} 440 150 0 0 {name=n2s_r20 lab=VSS}
C {n2s_gnd_named.sym} 220 330 0 0 {name=n2s_r21 lab=VSS}
C {n2s_gnd_named.sym} 260 330 0 0 {name=n2s_r22 lab=VSS}
C {n2s_gnd_named.sym} 580 330 0 0 {name=n2s_r23 lab=VSS}
C {n2s_gnd_named.sym} 620 330 0 0 {name=n2s_r24 lab=VSS}
C {n2s_gnd_named.sym} 380 470 0 0 {name=n2s_r25 lab=VSS}
C {n2s_gnd_named.sym} 460 470 0 0 {name=n2s_r26 lab=VSS}
C {n2s_gnd_named.sym} 440 590 0 0 {name=n2s_r27 lab=VSS}
C {n2s_gnd_named.sym} 420 620 0 0 {name=n2s_r28 lab=VSS}
C {n2s_lab.sym} 300 150 0 0 {name=n2s_n29 lab=VCLK1}
