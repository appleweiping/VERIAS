v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 330 730 330 {}
N 730 330 730 430 {}
N 730 430 840 430 {}
N 840 430 880 430 {}
N 840 250 980 250 {}
N 840 250 840 270 {}
N 820 330 840 330 {}
N 840 330 880 330 {}
N 940 430 960 430 {}
N 960 330 960 430 {}
N 940 330 960 330 {}
N 960 330 980 330 {}
N 760 380 780 380 {}
N 760 330 760 380 {}
N 760 330 780 330 {}
N 780 360 780 380 {}
N 640 380 660 380 {}
N 640 330 640 380 {}
N 640 330 660 330 {}
N 660 360 660 380 {}
N 780 280 780 300 {}
N 660 280 780 280 {}
N 660 280 660 300 {}
N 660 260 660 280 {}
N 640 230 640 250 {}
N 640 230 660 230 {}
N 700 230 720 230 {}
N 660 150 980 150 {}
N 660 150 660 200 {}
N 660 100 660 150 {}
N 270 330 300 330 {}
N 270 330 270 430 {}
N 160 430 270 430 {}
N 140 430 160 430 {}
N 160 250 160 270 {}
N 40 250 160 250 {}
N 160 330 180 330 {}
N 140 330 160 330 {}
N 60 430 80 430 {}
N 60 330 60 430 {}
N 60 330 80 330 {}
N 40 330 60 330 {}
N 220 380 240 380 {}
N 240 330 240 380 {}
N 220 330 240 330 {}
N 220 360 220 380 {}
N 340 380 360 380 {}
N 360 330 360 380 {}
N 340 330 360 330 {}
N 340 360 340 380 {}
N 220 280 220 300 {}
N 220 280 340 280 {}
N 340 280 340 300 {}
N 340 260 340 280 {}
N 360 230 360 250 {}
N 340 230 360 230 {}
N 40 230 300 230 {}
N 40 150 340 150 {}
N 340 150 340 200 {}
N 340 100 340 150 {}
C {n2s_vdd_pin.sym} 340 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 360 250 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 330 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 980 330 0 1 {name=n2s_p17 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 40 150 0 0 {name=n2s_p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 980 150 0 1 {name=n2s_p15 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p13 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 980 250 0 1 {name=n2s_p16 lab=VB2 sim_pinnumber=8}
C {n2s_iopin.sym} 40 230 0 0 {name=n2s_p12 lab=VB3 sim_pinnumber=9}
C {n2s_ind_v.sym} 330 40 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 650 40 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 660 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_nmos4.sym} 300 200 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 700 200 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 300 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 180 300 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 700 300 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 820 300 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 80 320 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 80 420 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 880 320 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 880 420 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 150 270 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 830 270 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 150 430 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 830 430 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 640 250 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 340 380 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 220 380 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 660 380 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 780 380 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 160 490 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 840 490 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 720 230 0 0 {name=n2s_n18 lab=VB3}
