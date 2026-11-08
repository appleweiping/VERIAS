v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 80 420 80 440 {}
N 160 480 160 500 {}
N 40 500 80 500 {}
N 80 500 160 500 {}
N 160 500 220 500 {}
N 220 380 220 500 {}
N 280 360 280 380 {}
N 220 380 280 380 {}
N 220 280 220 380 {}
N 220 280 280 280 {}
N 280 280 280 300 {}
N 260 330 280 330 {}
N 340 260 340 330 {}
N 320 330 340 330 {}
N 20 260 340 260 {}
N 340 260 420 260 {}
N 720 360 720 380 {}
N 720 380 780 380 {}
N 780 280 780 380 {}
N 720 280 780 280 {}
N 720 280 720 300 {}
N 720 330 740 330 {}
N 640 260 640 330 {}
N 640 330 680 330 {}
N 640 260 800 260 {}
N 580 260 640 260 {}
N 500 390 500 520 {}
N 580 360 580 390 {}
N 500 390 580 390 {}
N 420 390 500 390 {}
N 420 360 420 390 {}
N 580 330 600 330 {}
N 400 330 420 330 {}
N 460 330 480 330 {}
N 480 290 480 330 {}
N 480 290 580 290 {}
N 520 330 540 330 {}
N 520 270 520 330 {}
N 420 270 520 270 {}
N 580 290 580 300 {}
N 580 260 580 290 {}
N 580 240 580 260 {}
N 420 270 420 300 {}
N 420 260 420 270 {}
N 420 240 420 260 {}
C {n2s_vdd_pin.sym} 420 180 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 400 330 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 260 0 0 {name=n2s_p10 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 800 260 0 1 {name=n2s_p11 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 500 520 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=5}
C {n2s_iopin.sym} 40 500 0 0 {name=n2s_p12 lab=VCONT1 sim_pinnumber=6}
C {n2s_ind_v.sym} 410 180 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 570 180 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 460 300 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 540 300 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 300 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 300 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 150 420 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 70 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 70 440 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 580 180 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 160 420 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 80 360 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 600 330 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 260 330 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 740 330 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 780 380 0 0 {name=n2s_n13 lab=VCONT1}
C {n2s_lab.sym} 80 430 0 0 {name=n2s_n14 lab=net038}
