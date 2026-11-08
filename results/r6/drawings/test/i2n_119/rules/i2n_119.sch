v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 630 530 960 530 {}
N 960 530 960 810 {}
N 950 810 960 810 {}
N 120 630 130 630 {}
N 130 630 420 630 {}
N 130 630 130 670 {}
N 120 670 130 670 {}
N 420 630 420 670 {}
N 420 670 440 670 {}
N 120 630 120 640 {}
N 420 630 440 630 {}
N 440 630 440 640 {}
N 120 430 120 630 {}
N 120 430 280 430 {}
N 280 420 280 430 {}
N 440 770 440 780 {}
N 550 770 550 810 {}
N 440 770 550 770 {}
N 440 700 440 770 {}
N 540 810 550 810 {}
N 540 810 540 880 {}
N 540 880 640 880 {}
N 640 810 640 880 {}
N 640 810 890 810 {}
N 550 810 560 810 {}
N 280 210 280 220 {}
N 280 140 280 160 {}
N 280 160 280 210 {}
N 250 210 280 210 {}
N 250 210 250 320 {}
N 250 320 330 320 {}
N 330 320 330 390 {}
N 320 390 330 390 {}
N 280 160 330 160 {}
N 330 110 330 160 {}
N 320 110 330 110 {}
N 330 390 560 390 {}
N 560 530 560 560 {}
N 560 560 600 560 {}
N 600 560 600 780 {}
N 610 420 640 420 {}
N 610 420 610 430 {}
N 600 430 610 430 {}
N 600 420 600 430 {}
N 560 490 560 530 {}
N 560 490 600 490 {}
N 600 430 600 490 {}
N 560 530 570 530 {}
N 120 700 120 760 {}
N 170 810 400 810 {}
N 120 760 170 760 {}
N 170 760 170 810 {}
N 160 810 170 810 {}
N 120 760 120 780 {}
N 440 200 440 220 {}
N 440 140 440 200 {}
N 320 250 390 250 {}
N 390 200 440 200 {}
N 390 200 390 250 {}
N 390 250 400 250 {}
N 480 670 520 670 {}
N 40 670 80 670 {}
N 280 350 280 360 {}
N 600 350 600 360 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 600 840 600 850 {}
N 440 840 440 850 {}
N 120 840 120 850 {}
N 440 280 440 290 {}
N 280 280 280 290 {}
C {n2s_iopin.sym} 640 420 0 1 {name=p12 lab=VOUT sim_pinnumber=1}
C {n2s_iopin.sym} 520 670 0 1 {name=p11 lab=VINP sim_pinnumber=2}
C {n2s_iopin.sym} 40 670 0 0 {name=p10 lab=VINN sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=4}
C {n2s_pmos3.sym} 320 80 0 1 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 420 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 360 0 1 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 360 0 0 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 630 520 0 1 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 80 640 0 0 {name=M7 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 480 640 0 1 {name=M6 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 780 0 1 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 780 0 0 {name=M2 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 780 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 890 800 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd.sym} 280 290 0 0 {name=r3 lab=0}
C {n2s_gnd.sym} 440 290 0 0 {name=r4 lab=0}
C {n2s_lab.sym} 280 350 0 0 {name=n5 lab=VDD}
C {n2s_vdd.sym} 600 350 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 120 850 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 440 850 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 600 850 0 0 {name=r9 lab=0}
C {n2s_lab.sym} 280 160 0 0 {name=n13 lab=net2}
C {n2s_lab.sym} 120 630 0 0 {name=n14 lab=net5}
C {n2s_lab.sym} 390 250 0 0 {name=n15 lab=net1}
C {n2s_lab.sym} 120 760 0 0 {name=n16 lab=net3}
C {n2s_lab.sym} 440 770 0 0 {name=n17 lab=net4}
C {n2s_note_net.sym} 784 517 0 0 {name=t18 txt=net6}
