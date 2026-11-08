v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 540 110 560 110 {}
N 640 110 1200 110 {}
N 640 10 640 110 {}
N 540 10 640 10 {}
N 540 10 540 110 {}
N 340 110 540 110 {}
N 280 140 280 160 {}
N 340 110 340 160 {}
N 280 160 340 160 {}
N 280 160 280 360 {}
N 320 110 340 110 {}
N 760 280 760 350 {}
N 760 350 760 360 {}
N 880 530 890 530 {}
N 880 390 880 530 {}
N 760 350 880 350 {}
N 880 350 880 390 {}
N 880 390 1200 390 {}
N 1240 140 1240 220 {}
N 1240 220 1360 220 {}
N 1360 220 1360 330 {}
N 1300 330 1360 330 {}
N 1300 330 1300 360 {}
N 1300 360 1310 360 {}
N 1270 360 1300 360 {}
N 1240 350 1240 360 {}
N 1240 350 1260 350 {}
N 1260 350 1260 360 {}
N 1260 360 1270 360 {}
N 1110 530 1270 530 {}
N 1270 360 1270 530 {}
N 800 250 1310 250 {}
N 440 150 600 150 {}
N 440 150 440 210 {}
N 440 210 440 220 {}
N 440 210 450 210 {}
N 450 210 450 250 {}
N 440 250 450 250 {}
N 600 140 600 150 {}
N 760 210 760 220 {}
N 750 250 760 250 {}
N 750 210 750 250 {}
N 750 210 760 210 {}
N 600 150 600 160 {}
N 600 160 760 160 {}
N 760 160 760 210 {}
N 440 280 440 340 {}
N 490 390 720 390 {}
N 480 390 490 390 {}
N 440 340 490 340 {}
N 490 340 490 390 {}
N 440 340 440 360 {}
N 120 140 120 340 {}
N 120 340 170 340 {}
N 170 340 170 390 {}
N 170 390 240 390 {}
N 160 390 170 390 {}
N 120 340 120 360 {}
N 50 250 80 250 {}
N 80 250 80 470 {}
N 80 470 390 470 {}
N 390 250 390 470 {}
N 390 250 400 250 {}
N 950 530 1050 530 {}
N 1240 70 1240 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 1240 420 1240 430 {}
N 760 420 760 430 {}
N 440 420 440 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
C {n2s_opin.sym} 1310 360 0 1 {name=p12 lab=VOUT sim_pinnumber=1}
C {n2s_ipin.sym} 1310 250 0 1 {name=p11 lab=VINP sim_pinnumber=2}
C {n2s_ipin.sym} 50 250 0 0 {name=p10 lab=VINN sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=4}
C {n2s_isrc.sym} 100 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1200 80 0 0 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 220 0 0 {name=M7 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 800 220 0 1 {name=M6 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 360 0 1 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M2 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1200 360 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 890 520 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1050 520 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd.sym} 120 430 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 280 430 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 440 430 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 760 430 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 1240 430 0 0 {name=r9 lab=0}
C {n2s_lab.sym} 280 160 0 0 {name=n13 lab=net2}
C {n2s_lab.sym} 440 210 0 0 {name=n14 lab=net5}
C {n2s_lab.sym} 120 340 0 0 {name=n15 lab=net1}
C {n2s_lab.sym} 440 340 0 0 {name=n16 lab=net3}
C {n2s_lab.sym} 760 350 0 0 {name=n17 lab=net4}
C {n2s_note_net.sym} 989 517 0 0 {name=t18 txt=net6}
