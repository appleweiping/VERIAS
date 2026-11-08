v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 1110 200 1110 {}
N 200 1080 200 1110 {}
N 200 1080 230 1080 {}
N 230 1000 230 1080 {}
N 230 1000 720 1000 {}
N 720 910 720 1000 {}
N 720 910 760 910 {}
N 1120 1130 1270 1130 {}
N 1120 1130 1120 1370 {}
N 720 1370 1120 1370 {}
N 720 1510 760 1510 {}
N 720 1370 720 1510 {}
N 720 1000 720 1370 {}
N 290 160 290 280 {}
N 330 110 340 110 {}
N 340 110 340 160 {}
N 290 160 340 160 {}
N 900 110 1440 110 {}
N 900 110 900 170 {}
N 340 170 900 170 {}
N 340 160 340 170 {}
N 290 140 290 160 {}
N 290 1340 290 1460 {}
N 290 1460 290 1480 {}
N 290 1460 340 1460 {}
N 340 1460 340 1510 {}
N 900 1510 1440 1510 {}
N 900 1510 900 1580 {}
N 350 1580 900 1580 {}
N 350 1510 350 1580 {}
N 340 1510 350 1510 {}
N 330 1510 340 1510 {}
N 1480 870 1480 1280 {}
N 1480 870 1650 870 {}
N 1650 870 1650 880 {}
N 1650 850 1650 870 {}
N 1650 850 1780 850 {}
N 1780 850 1780 880 {}
N 1780 880 1810 880 {}
N 1480 340 1480 870 {}
N 290 340 290 470 {}
N 290 470 460 470 {}
N 460 470 460 480 {}
N 740 510 760 510 {}
N 460 450 460 470 {}
N 460 450 590 450 {}
N 590 450 590 510 {}
N 590 510 740 510 {}
N 290 470 290 480 {}
N 740 310 740 510 {}
N 740 310 760 310 {}
N 740 1110 740 1310 {}
N 740 1310 760 1310 {}
N 590 1110 740 1110 {}
N 590 1110 590 1170 {}
N 460 1170 590 1170 {}
N 460 1150 460 1170 {}
N 290 1150 460 1150 {}
N 290 1150 290 1280 {}
N 290 1140 290 1150 {}
N 740 1110 760 1110 {}
N 460 1140 460 1150 {}
N 800 470 970 470 {}
N 800 340 800 470 {}
N 970 310 970 470 {}
N 970 310 1270 310 {}
N 970 470 970 480 {}
N 800 470 800 480 {}
N 1100 1110 1270 1110 {}
N 1100 1110 1100 1170 {}
N 970 1170 1100 1170 {}
N 970 1150 970 1170 {}
N 800 1150 970 1150 {}
N 800 1150 800 1280 {}
N 970 1140 970 1150 {}
N 800 1140 800 1150 {}
N 1350 1110 1360 1110 {}
N 1360 1110 1360 1310 {}
N 1360 1310 1440 1310 {}
N 180 310 230 310 {}
N 230 310 250 310 {}
N 230 310 230 510 {}
N 230 510 250 510 {}
N 1480 140 1480 280 {}
N 800 540 800 680 {}
N 800 140 800 280 {}
N 800 1340 800 1480 {}
N 800 940 800 1080 {}
N 1480 1340 1480 1480 {}
N 1350 310 1440 310 {}
N 20 310 60 310 {}
N 20 1110 60 1110 {}
N 970 1060 970 1080 {}
N 460 1060 460 1080 {}
N 1650 940 1650 960 {}
N 970 540 970 560 {}
N 460 540 460 560 {}
N 1310 1070 1310 1080 {}
N 290 1070 290 1080 {}
N 100 1070 100 1080 {}
N 800 870 800 880 {}
N 1310 270 1310 280 {}
N 100 270 100 280 {}
N 1480 70 1480 80 {}
N 800 70 800 80 {}
N 290 70 290 80 {}
N 750 710 760 710 {}
N 1260 330 1270 330 {}
N 750 110 760 110 {}
N 240 1310 250 1310 {}
N 240 1110 250 1110 {}
N 1480 1540 1480 1550 {}
N 800 1540 800 1550 {}
N 290 1540 290 1550 {}
N 1310 1160 1310 1170 {}
N 100 1140 100 1150 {}
N 800 740 800 750 {}
N 290 540 290 550 {}
N 1310 360 1310 370 {}
N 100 340 100 350 {}
C {n2s_vdd_pin.sym} 290 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_pin.sym} 100 350 0 0 {name=n2s_p4 lab=GND sim_pinnumber=2}
C {n2s_ipin.sym} 20 310 0 0 {name=n2s_p28 lab=PU sim_pinnumber=3}
C {n2s_ipin.sym} 20 1110 0 0 {name=n2s_p25 lab=PD sim_pinnumber=4}
C {n2s_opin.sym} 1810 880 0 1 {name=n2s_p24 lab=VCTL sim_pinnumber=5}
C {n2s_pmos3.sym} 330 80 0 1 {name=M2 body=VDD model=pmos l=200n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=400n l=200n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 80 0 0 {name=M5 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1440 80 0 0 {name=M3 body=VDD model=pmos l=200n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=400n l=200n" n2s_t2="" n2s_t3=""}
C {INV1x.sym} 60 280 0 0 {name=XI1}
C {n2s_pmos3.sym} 250 280 0 0 {name=M1 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 280 0 0 {name=M6 body=VDD model=pmos l=60n w=200n m=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {NAND.sym} 1270 280 0 0 {name=XI0}
C {n2s_pmos3.sym} 1440 280 0 0 {name=M4 body=VDD model=pch_hvt l=60n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_hvt w=400n" n2s_t2=l=60n n2s_t3=""}
C {n2s_nmos3.sym} 250 480 0 0 {name=M0 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 450 480 0 0 {name=C1 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1=model=mimcap n2s_t2="lt=5u mf=1" n2s_t3="mimflag=3 mismatchflag=0 wt=5u"}
C {n2s_nmos3.sym} 760 480 0 0 {name=M7 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 960 480 0 0 {name=C4 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1=model=mimcap n2s_t2="lt=5u mf=1" n2s_t3="mimflag=3 mismatchflag=0 wt=5u"}
C {n2s_nmos3.sym} 760 680 0 0 {name=M8 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 880 0 0 {name=M19 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1640 880 0 0 {name=C0 model=mimcap lt=40u wt=40u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1=model=mimcap n2s_t2="lt=40u mf=1" n2s_t3="mimflag=3 mismatchflag=0 wt=40u"}
C {INV1x.sym} 60 1080 0 0 {name=XI11}
C {n2s_pmos3.sym} 250 1080 0 0 {name=M15 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 450 1080 0 0 {name=C3 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1=model=mimcap n2s_t2="lt=5u mf=1" n2s_t3="mimflag=3 mismatchflag=0 wt=5u"}
C {n2s_pmos3.sym} 760 1080 0 0 {name=M18 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 960 1080 0 0 {name=C5 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1=model=mimcap n2s_t2="lt=5u mf=1" n2s_t3="mimflag=3 mismatchflag=0 wt=5u"}
C {NOR.sym} 1270 1080 0 0 {name=XI10}
C {n2s_nmos3.sym} 250 1280 0 0 {name=M14 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 1280 0 0 {name=M17 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 1280 0 0 {name=M9 body=GND model=nch_hvt l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="nch_hvt w=200n" n2s_t2=l=60n n2s_t3=""}
C {n2s_nmos3.sym} 330 1480 0 1 {name=M13 body=GND model=nmos l=200n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=200n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 1480 0 0 {name=M16 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 1480 0 0 {name=M12 body=GND model=nmos l=200n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=200n" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 800 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 1480 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 100 270 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd.sym} 1310 370 0 0 {name=n2s_r6 lab=GND}
C {n2s_vdd.sym} 1310 270 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd.sym} 290 550 0 0 {name=n2s_r8 lab=GND}
C {n2s_gnd.sym} 460 560 0 0 {name=n2s_r9 lab=GND}
C {n2s_gnd.sym} 970 560 0 0 {name=n2s_r10 lab=GND}
C {n2s_gnd.sym} 800 750 0 0 {name=n2s_r11 lab=GND}
C {n2s_vdd.sym} 800 870 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd.sym} 1650 960 0 0 {name=n2s_r13 lab=GND}
C {n2s_gnd.sym} 100 1150 0 0 {name=n2s_r14 lab=GND}
C {n2s_vdd.sym} 100 1070 0 0 {name=n2s_r15 lab=VDD}
C {n2s_vdd.sym} 290 1070 0 0 {name=n2s_r16 lab=VDD}
C {n2s_vdd.sym} 460 1060 0 0 {name=n2s_r17 lab=VDD}
C {n2s_vdd.sym} 970 1060 0 0 {name=n2s_r18 lab=VDD}
C {n2s_gnd.sym} 1310 1170 0 0 {name=n2s_r19 lab=GND}
C {n2s_vdd.sym} 1310 1070 0 0 {name=n2s_r20 lab=VDD}
C {n2s_gnd.sym} 290 1550 0 0 {name=n2s_r21 lab=GND}
C {n2s_gnd.sym} 800 1550 0 0 {name=n2s_r22 lab=GND}
C {n2s_gnd.sym} 1480 1550 0 0 {name=n2s_r23 lab=GND}
C {n2s_lab.sym} 240 1110 0 0 {name=n2s_n26 lab=PD}
C {n2s_lab.sym} 240 1310 0 0 {name=n2s_n27 lab=PD}
C {n2s_lab.sym} 750 110 0 0 {name=n2s_n29 lab=PU}
C {n2s_lab.sym} 1260 330 0 0 {name=n2s_n30 lab=PU}
C {n2s_lab.sym} 750 710 0 0 {name=n2s_n31 lab=PU}
C {n2s_lab.sym} 290 1150 0 0 {name=n2s_n32 lab=VSTEPD}
C {n2s_lab.sym} 290 470 0 0 {name=n2s_n33 lab=VSTEPU}
C {n2s_lab.sym} 720 1000 0 0 {name=n2s_n34 lab=PDB}
C {n2s_lab.sym} 800 1150 0 0 {name=n2s_n35 lab=net027}
C {n2s_lab.sym} 290 1460 0 0 {name=n2s_n36 lab=net036}
C {n2s_lab.sym} 800 470 0 0 {name=n2s_n37 lab=net058}
C {n2s_lab.sym} 290 160 0 0 {name=n2s_n38 lab=net8}
C {n2s_lab.sym} 230 310 0 0 {name=n2s_n39 lab=PUB}
C {n2s_note_net.sym} 1380 1297 0 0 {name=n2s_t40 txt=VPULSED}
C {n2s_note_net.sym} 1485 1406 0 0 {name=n2s_t41 txt=net026}
C {n2s_note_net.sym} 805 1006 0 0 {name=n2s_t42 txt=net043}
C {n2s_note_net.sym} 805 1406 0 0 {name=n2s_t43 txt=net044}
C {n2s_note_net.sym} 805 206 0 0 {name=n2s_t44 txt=net21}
C {n2s_note_net.sym} 805 606 0 0 {name=n2s_t45 txt=net22}
C {n2s_note_net.sym} 1485 206 0 0 {name=n2s_t46 txt=net27}
C {n2s_note_net.sym} 1375 297 0 0 {name=n2s_t47 txt=VPULSEU}
