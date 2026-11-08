v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 920 140 920 200 {}
N 920 200 920 240 {}
N 920 200 1380 200 {}
N 1380 200 1380 280 {}
N 1360 280 1380 280 {}
N 570 240 920 240 {}
N 570 240 570 280 {}
N 560 280 570 280 {}
N 1380 280 1800 280 {}
N 920 240 920 250 {}
N 520 220 520 250 {}
N 70 280 80 280 {}
N 520 220 590 220 {}
N 590 220 590 280 {}
N 590 280 880 280 {}
N 40 280 70 280 {}
N 520 200 520 220 {}
N 70 200 70 280 {}
N 70 200 520 200 {}
N 520 140 520 200 {}
N 40 310 50 310 {}
N 50 310 50 350 {}
N 50 350 520 350 {}
N 520 320 520 350 {}
N 920 310 920 320 {}
N 520 320 920 320 {}
N 520 310 520 320 {}
N 1720 480 1720 490 {}
N 1680 490 1720 490 {}
N 1680 490 1680 620 {}
N 1680 620 1690 620 {}
N 920 280 980 280 {}
N 980 280 980 290 {}
N 180 280 180 290 {}
N 120 280 180 280 {}
N 1280 280 1320 280 {}
N 1280 280 1280 290 {}
N 480 280 520 280 {}
N 480 280 480 290 {}
N 1750 620 1790 620 {}
N 1470 620 1490 620 {}
N 1470 610 1470 620 {}
N 1720 410 1720 420 {}
N 920 70 920 80 {}
N 520 70 520 80 {}
N 1550 620 1560 620 {}
N 1320 310 1320 320 {}
N 1320 240 1320 250 {}
N 120 310 120 320 {}
N 120 240 120 250 {}
C {n2s_vdd_pin.sym} 520 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 40 280 0 0 {name=p10 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 1800 280 0 1 {name=p11 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 40 310 0 0 {name=p9 lab=IB1 sim_pinnumber=5}
C {n2s_ipin.sym} 1790 620 0 1 {name=p12 lab=VCONT1 sim_pinnumber=6}
C {n2s_ind_v.sym} 510 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 930 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 250 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 250 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 880 250 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1360 250 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1710 420 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1490 610 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1690 610 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 920 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 480 290 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 980 290 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 1280 290 0 0 {name=r6 lab=VSS}
C {n2s_vdd.sym} 1720 410 0 0 {name=r7 lab=VDD}
C {n2s_vdd.sym} 1470 610 0 0 {name=r8 lab=VDD}
C {n2s_lab.sym} 120 240 0 0 {name=n13 lab=VCONT1}
C {n2s_lab.sym} 120 320 0 0 {name=n14 lab=VCONT1}
C {n2s_lab.sym} 1320 240 0 0 {name=n15 lab=VCONT1}
C {n2s_lab.sym} 1320 320 0 0 {name=n16 lab=VCONT1}
C {n2s_lab.sym} 1560 620 0 0 {name=n17 lab=VCONT1}
C {n2s_note_net.sym} 1693 495 0 0 {name=t18 txt=net038}
