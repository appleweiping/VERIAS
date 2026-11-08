v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 450 370 540 {}
N 360 450 370 450 {}
N 360 110 360 450 {}
N 330 110 360 110 {}
N 210 540 370 540 {}
N 210 540 210 620 {}
N 160 620 210 620 {}
N 510 770 540 770 {}
N 370 450 420 450 {}
N 370 540 370 620 {}
N 370 620 400 620 {}
N 510 700 510 770 {}
N 400 700 510 700 {}
N 400 620 400 700 {}
N 400 620 420 620 {}
N 510 790 590 790 {}
N 500 790 510 790 {}
N 510 770 510 790 {}
N 290 750 290 760 {}
N 290 650 290 750 {}
N 290 750 370 750 {}
N 460 750 460 760 {}
N 370 750 460 750 {}
N 730 790 760 790 {}
N 730 790 730 870 {}
N 370 750 370 870 {}
N 370 870 730 870 {}
N 750 620 760 620 {}
N 750 550 750 620 {}
N 750 550 760 550 {}
N 670 450 760 450 {}
N 760 450 760 550 {}
N 730 870 890 870 {}
N 890 550 890 870 {}
N 760 550 890 550 {}
N 630 720 630 750 {}
N 350 720 630 720 {}
N 350 620 350 720 {}
N 330 620 350 620 {}
N 800 750 800 760 {}
N 630 750 630 760 {}
N 350 720 350 790 {}
N 330 790 350 790 {}
N 700 750 800 750 {}
N 630 750 700 750 {}
N 670 620 700 620 {}
N 700 620 700 750 {}
N 800 650 800 750 {}
N 120 310 120 570 {}
N 460 480 460 490 {}
N 440 490 460 490 {}
N 440 490 440 570 {}
N 290 570 440 570 {}
N 290 570 290 590 {}
N 120 570 290 570 {}
N 120 570 120 590 {}
N 800 350 800 590 {}
N 460 350 800 350 {}
N 460 350 460 400 {}
N 460 310 460 350 {}
N 460 400 460 420 {}
N 390 400 460 400 {}
N 390 400 390 510 {}
N 390 510 460 510 {}
N 460 510 460 590 {}
N 460 150 460 250 {}
N 290 150 460 150 {}
N 120 160 120 250 {}
N 120 160 290 160 {}
N 290 150 290 160 {}
N 290 140 290 150 {}
N 500 280 540 280 {}
N 40 280 80 280 {}
N 670 640 710 640 {}
N 670 470 710 470 {}
N 630 580 630 590 {}
N 630 410 630 420 {}
N 290 70 290 80 {}
N 580 450 590 450 {}
N 580 620 590 620 {}
N 290 820 290 830 {}
N 460 820 460 830 {}
N 630 820 630 830 {}
N 800 820 800 830 {}
N 120 650 120 660 {}
N 460 650 460 660 {}
N 630 670 630 680 {}
N 630 500 630 510 {}
C {n2s_vdd_pin.sym} 290 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_pin.sym} 630 510 0 0 {name=n2s_p2 lab=GND sim_pinnumber=2}
C {n2s_iopin.sym} 540 770 0 1 {name=n2s_p12 lab=CLK sim_pinnumber=3}
C {n2s_iopin.sym} 540 280 0 1 {name=n2s_p14 lab=VINP sim_pinnumber=4}
C {n2s_iopin.sym} 40 280 0 0 {name=n2s_p13 lab=VINN sim_pinnumber=5}
C {n2s_iopin.sym} 710 470 0 1 {name=n2s_p15 lab=Q sim_pinnumber=6}
C {n2s_iopin.sym} 710 640 0 1 {name=n2s_p17 lab=QB sim_pinnumber=7}
C {n2s_pmos3.sym} 330 80 0 1 {name=M3 body=VDD model=pmos l=60n w=300n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=300n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 500 250 0 1 {name=M0 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_25 w=400n" n2s_t2=l=20u n2s_t3=""}
C {n2s_pmos3.sym} 80 250 0 0 {name=M1 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_25 w=400n" n2s_t2=l=20u n2s_t3=""}
C {NOR.sym} 670 420 0 1 {name=XI1}
C {n2s_nmos3.sym} 420 420 0 0 {name=M10 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 590 0 0 {name=M4 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=3u l=60n" n2s_t2="" n2s_t3=""}
C {NOR.sym} 670 590 0 1 {name=XI0}
C {n2s_nmos3.sym} 420 590 0 0 {name=M11 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 330 590 0 1 {name=M2 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=3u l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 590 0 1 {name=M12 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 760 0 0 {name=M7 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 590 760 0 0 {name=M8 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 500 760 0 1 {name=M9 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 330 760 0 1 {name=M6 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=200n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 630 410 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 630 680 0 0 {name=n2s_r4 lab=GND}
C {n2s_vdd.sym} 630 580 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd.sym} 460 660 0 0 {name=n2s_r6 lab=GND}
C {n2s_gnd.sym} 120 660 0 0 {name=n2s_r7 lab=GND}
C {n2s_gnd.sym} 800 830 0 0 {name=n2s_r8 lab=GND}
C {n2s_gnd.sym} 630 830 0 0 {name=n2s_r9 lab=GND}
C {n2s_gnd.sym} 460 830 0 0 {name=n2s_r10 lab=GND}
C {n2s_gnd.sym} 290 830 0 0 {name=n2s_r11 lab=GND}
C {n2s_lab.sym} 580 620 0 0 {name=n2s_n16 lab=Q}
C {n2s_lab.sym} 580 450 0 0 {name=n2s_n18 lab=QB}
C {n2s_note.sym} 612 902 0 0 {name=n2s_t19 txt="NOR (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 290 750 0 0 {name=n2s_n20 lab=OUT}
C {n2s_lab.sym} 350 720 0 0 {name=n2s_n21 lab=OUTP}
C {n2s_lab.sym} 460 350 0 0 {name=n2s_n22 lab=net020}
C {n2s_lab.sym} 120 570 0 0 {name=n2s_n23 lab=net021}
C {n2s_lab.sym} 290 150 0 0 {name=n2s_n24 lab=net023}
