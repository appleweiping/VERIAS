v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 540 980 540 {}
N 980 450 980 540 {}
N 980 450 1220 450 {}
N 640 540 640 620 {}
N 640 620 650 620 {}
N 310 580 310 590 {}
N 120 580 120 590 {}
N 120 580 310 580 {}
N 640 450 650 450 {}
N 640 450 640 520 {}
N 640 520 640 540 {}
N 310 520 640 520 {}
N 310 480 310 520 {}
N 310 520 310 580 {}
N 1210 620 1220 620 {}
N 1210 580 1210 620 {}
N 880 580 1210 580 {}
N 690 580 880 580 {}
N 880 580 880 590 {}
N 690 570 690 580 {}
N 370 620 620 620 {}
N 620 570 620 620 {}
N 620 570 690 570 {}
N 690 480 690 570 {}
N 370 450 370 620 {}
N 350 450 370 450 {}
N 350 620 370 620 {}
N 690 580 690 590 {}
N 730 280 1370 280 {}
N 690 410 690 420 {}
N 690 410 880 410 {}
N 880 410 880 420 {}
N 690 310 690 400 {}
N 690 400 690 410 {}
N 500 480 500 500 {}
N 500 500 620 500 {}
N 620 400 620 500 {}
N 620 400 690 400 {}
N 500 140 500 150 {}
N 500 150 690 150 {}
N 690 150 690 250 {}
N 310 150 500 150 {}
N 310 150 310 250 {}
N 310 410 310 420 {}
N 120 410 310 410 {}
N 120 410 120 420 {}
N 310 310 310 400 {}
N 500 400 500 420 {}
N 310 400 500 400 {}
N 310 400 310 410 {}
N 1170 640 1220 640 {}
N 1170 350 1170 640 {}
N 1170 350 1330 350 {}
N 1330 350 1330 450 {}
N 1330 450 1370 450 {}
N 1300 450 1330 450 {}
N 1190 470 1220 470 {}
N 1190 470 1190 710 {}
N 1190 710 1320 710 {}
N 1320 620 1320 710 {}
N 1300 620 1320 620 {}
N 1320 620 1370 620 {}
N 40 280 270 280 {}
N 40 450 80 450 {}
N 1260 580 1260 590 {}
N 1260 410 1260 420 {}
N 500 70 500 80 {}
N 920 620 930 620 {}
N 70 620 80 620 {}
N 920 450 930 450 {}
N 540 450 550 450 {}
N 540 110 550 110 {}
N 1260 670 1260 680 {}
N 880 650 880 660 {}
N 690 650 690 660 {}
N 310 650 310 660 {}
N 120 650 120 660 {}
N 1260 500 1260 510 {}
N 880 480 880 490 {}
N 120 480 120 490 {}
C {n2s_vdd_pin.sym} 500 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_pin.sym} 120 490 0 0 {name=n2s_p2 lab=GND sim_pinnumber=2}
C {n2s_ipin.sym} 40 450 0 0 {name=n2s_p16 lab=CLK sim_pinnumber=3}
C {n2s_ipin.sym} 40 280 0 0 {name=n2s_p15 lab=VINP sim_pinnumber=4}
C {n2s_ipin.sym} 1370 280 0 1 {name=n2s_p14 lab=VINN sim_pinnumber=5}
C {n2s_opin.sym} 1370 450 0 1 {name=n2s_p12 lab=Q sim_pinnumber=6}
C {n2s_opin.sym} 1370 620 0 1 {name=n2s_p13 lab=QB sim_pinnumber=7}
C {n2s_pmos3.sym} 540 80 0 1 {name=M3 body=VDD model=pmos l=60n w=300n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=300n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 270 250 0 0 {name=M0 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_25 w=400n" n2s_t2=l=20u n2s_t3=""}
C {n2s_pmos3.sym} 730 250 0 1 {name=M1 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_25 w=400n" n2s_t2=l=20u n2s_t3=""}
C {n2s_nmos3.sym} 80 420 0 0 {name=M11 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 350 420 0 1 {name=M4 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=3u l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 420 0 1 {name=M10 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 650 420 0 0 {name=M2 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=3u l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 920 420 0 1 {name=M12 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {NOR.sym} 1220 420 0 0 {name=XI0}
C {n2s_nmos3.sym} 80 590 0 0 {name=M8 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 350 590 0 1 {name=M7 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 650 590 0 0 {name=M6 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 920 590 0 1 {name=M9 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {NOR.sym} 1220 590 0 0 {name=XI1}
C {n2s_gnd.sym} 880 490 0 0 {name=n2s_r3 lab=GND}
C {n2s_gnd.sym} 1260 510 0 0 {name=n2s_r4 lab=GND}
C {n2s_vdd.sym} 1260 410 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd.sym} 120 660 0 0 {name=n2s_r6 lab=GND}
C {n2s_gnd.sym} 310 660 0 0 {name=n2s_r7 lab=GND}
C {n2s_gnd.sym} 690 660 0 0 {name=n2s_r8 lab=GND}
C {n2s_gnd.sym} 880 660 0 0 {name=n2s_r9 lab=GND}
C {n2s_gnd.sym} 1260 680 0 0 {name=n2s_r10 lab=GND}
C {n2s_vdd.sym} 1260 580 0 0 {name=n2s_r11 lab=VDD}
C {n2s_lab.sym} 550 110 0 0 {name=n2s_n17 lab=CLK}
C {n2s_lab.sym} 550 450 0 0 {name=n2s_n18 lab=CLK}
C {n2s_lab.sym} 930 450 0 0 {name=n2s_n19 lab=CLK}
C {n2s_lab.sym} 70 620 0 0 {name=n2s_n20 lab=CLK}
C {n2s_lab.sym} 930 620 0 0 {name=n2s_n21 lab=CLK}
C {n2s_note.sym} -8 742 0 0 {name=n2s_t22 txt="NOR (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 370 620 0 0 {name=n2s_n23 lab=OUT}
C {n2s_lab.sym} 310 520 0 0 {name=n2s_n24 lab=OUTP}
C {n2s_lab.sym} 310 400 0 0 {name=n2s_n25 lab=net020}
C {n2s_lab.sym} 690 400 0 0 {name=n2s_n26 lab=net021}
C {n2s_lab.sym} 500 150 0 0 {name=n2s_n27 lab=net023}
