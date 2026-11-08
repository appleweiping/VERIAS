v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 700 120 710 {}
N 120 710 560 710 {}
N 560 250 560 710 {}
N 560 250 570 250 {}
N 280 280 280 300 {}
N 280 300 370 300 {}
N 370 220 370 300 {}
N 370 210 370 220 {}
N 280 210 370 210 {}
N 280 210 280 220 {}
N 280 140 280 180 {}
N 120 180 120 210 {}
N 120 180 280 180 {}
N 280 180 280 210 {}
N 120 210 120 220 {}
N 370 220 640 220 {}
N 640 220 640 250 {}
N 630 250 640 250 {}
N 80 220 90 220 {}
N 120 280 120 300 {}
N 50 300 120 300 {}
N 50 230 50 300 {}
N 50 230 90 230 {}
N 90 220 90 230 {}
N 110 210 120 210 {}
N 110 210 110 220 {}
N 90 220 110 220 {}
N 180 210 200 210 {}
N 180 210 180 250 {}
N 170 250 180 250 {}
N 160 250 170 250 {}
N 120 480 120 500 {}
N 170 250 170 480 {}
N 120 480 170 480 {}
N 120 420 120 480 {}
N 170 480 170 520 {}
N 170 520 210 520 {}
N 210 520 210 530 {}
N 210 530 240 530 {}
N 220 250 240 250 {}
N 220 250 220 460 {}
N 190 490 200 490 {}
N 190 460 220 460 {}
N 190 460 190 490 {}
N 160 530 190 530 {}
N 190 490 190 530 {}
N 220 460 280 460 {}
N 280 460 280 500 {}
N 280 420 280 460 {}
N 280 560 280 580 {}
N 120 580 280 580 {}
N 120 560 120 580 {}
N 30 580 120 580 {}
N 30 490 30 580 {}
N 30 490 90 490 {}
N 90 490 90 520 {}
N 80 520 90 520 {}
N 280 530 340 530 {}
N 340 530 340 540 {}
N 280 250 340 250 {}
N 340 250 340 260 {}
N 80 530 120 530 {}
N 80 530 80 540 {}
N 80 250 120 250 {}
N 80 250 80 260 {}
N 120 630 120 640 {}
N 280 350 280 360 {}
N 120 350 120 360 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 260 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 200 210 0 1 {name=p11 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 200 490 0 1 {name=p12 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 80 520 0 0 {name=p9 lab=IB1 sim_pinnumber=5}
C {n2s_iopin.sym} 80 220 0 0 {name=p10 lab=VCONT1 sim_pinnumber=6}
C {n2s_cap_v.sym} 270 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 220 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 220 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 570 240 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 110 360 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 290 360 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 500 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 500 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 640 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 340 260 0 0 {name=r3 lab=VSS}
C {n2s_vdd.sym} 120 350 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 280 350 0 0 {name=r5 lab=VDD}
C {n2s_gnd_named.sym} 80 540 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 340 540 0 0 {name=r7 lab=VSS}
C {n2s_vdd.sym} 120 630 0 0 {name=r8 lab=VDD}
C {n2s_note_net.sym} 323 697 0 0 {name=t13 txt=net038}
