v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 710 640 720 {}
N 660 730 680 730 {}
N 660 710 660 730 {}
N 640 710 660 710 {}
N 560 710 640 710 {}
N 560 710 560 720 {}
N 560 700 560 710 {}
N 560 620 560 640 {}
N 580 750 600 750 {}
N 500 590 520 590 {}
N 500 750 520 750 {}
N 500 680 500 750 {}
N 500 670 500 680 {}
N 500 670 520 670 {}
N 460 660 460 680 {}
N 460 680 500 680 {}
N 420 680 460 680 {}
N 420 760 420 800 {}
N 420 680 420 700 {}
N 420 660 420 680 {}
N 420 560 420 600 {}
N 330 830 380 830 {}
N 330 530 380 530 {}
N 660 830 680 830 {}
N 660 830 660 890 {}
N 180 890 660 890 {}
N 180 830 180 890 {}
N 180 780 240 780 {}
N 180 780 180 830 {}
N 180 830 200 830 {}
N 240 780 240 800 {}
N 240 760 240 780 {}
N 360 730 380 730 {}
N 360 680 360 730 {}
N 360 630 360 680 {}
N 360 630 380 630 {}
N 280 660 280 680 {}
N 280 680 360 680 {}
N 240 680 280 680 {}
N 240 680 240 700 {}
N 240 660 240 680 {}
N 180 730 200 730 {}
N 180 680 180 730 {}
N 180 630 180 680 {}
N 180 630 200 630 {}
N 100 560 140 560 {}
N 100 560 100 580 {}
N 100 540 100 560 {}
N 40 610 60 610 {}
N 40 560 40 610 {}
N 40 510 40 560 {}
N 40 510 60 510 {}
N 0 560 40 560 {}
N 0 560 0 680 {}
N 0 680 180 680 {}
N -30 680 0 680 {}
N 720 760 720 800 {}
N 800 220 800 240 {}
N 800 220 840 220 {}
N 720 220 800 220 {}
N 720 220 720 700 {}
N 720 200 720 220 {}
N 720 100 720 140 {}
N 560 320 560 340 {}
N 660 170 680 170 {}
N 660 170 660 250 {}
N 640 250 660 250 {}
N 640 230 640 250 {}
N 560 250 640 250 {}
N 560 250 560 260 {}
N 560 230 560 250 {}
N 500 370 520 370 {}
N 580 200 600 200 {}
N 500 290 520 290 {}
N 500 220 500 290 {}
N 500 200 500 220 {}
N 500 200 520 200 {}
N 460 220 460 240 {}
N 460 220 500 220 {}
N 420 220 460 220 {}
N 420 300 420 340 {}
N 420 220 420 240 {}
N 420 200 420 220 {}
N 420 100 420 140 {}
N 360 370 380 370 {}
N 360 70 380 70 {}
N 360 270 380 270 {}
N 360 220 360 270 {}
N 360 170 360 220 {}
N 360 170 380 170 {}
N 280 220 280 240 {}
N 280 220 360 220 {}
N 240 220 280 220 {}
N 240 220 240 240 {}
N 240 200 240 220 {}
N 180 270 200 270 {}
N 180 220 180 270 {}
N 180 170 180 220 {}
N 180 170 200 170 {}
N 660 70 680 70 {}
N 660 10 660 70 {}
N 180 10 660 10 {}
N 180 10 180 70 {}
N 180 120 240 120 {}
N 180 70 180 120 {}
N 180 70 200 70 {}
N 240 120 240 140 {}
N 240 100 240 120 {}
N 100 220 180 220 {}
N 100 220 100 240 {}
N 100 200 100 220 {}
N 40 270 60 270 {}
N 40 220 40 270 {}
N 40 170 40 220 {}
N 40 170 60 170 {}
N -30 220 40 220 {}
N -30 900 -10 900 {}
N -30 20 -10 20 {}
C {n2s_iopin.sym} -30 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} -30 900 0 0 {name=n2s_p2 lab=GND sim_pinnumber=2}
C {n2s_iopin.sym} -30 220 0 0 {name=n2s_p3 lab=PU sim_pinnumber=3}
C {n2s_iopin.sym} -30 680 0 0 {name=n2s_p4 lab=PD sim_pinnumber=4}
C {n2s_iopin.sym} 840 220 0 1 {name=n2s_p5 lab=VCTL sim_pinnumber=5}
C {n2s_vdd.sym} -10 20 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd.sym} -10 900 0 0 {name=n2s_r7 lab=GND}
C {n2s_vdd.sym} 100 140 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd.sym} 100 300 0 0 {name=n2s_r9 lab=GND}
C {n2s_pmos3.sym} 200 40 0 0 {name=M2 body=VDD model=pmos l=200n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 240 40 0 0 {name=n2s_r10 lab=VDD}
C {n2s_pmos3.sym} 200 140 0 0 {name=M1 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 240 0 0 {name=M0 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 240 300 0 0 {name=n2s_r11 lab=GND}
C {n2s_cap_v_fv.sym} 270 240 0 0 {name=C1 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 280 300 0 0 {name=n2s_r12 lab=GND}
C {n2s_pmos3.sym} 380 40 0 0 {name=M5 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 420 40 0 0 {name=n2s_r13 lab=VDD}
C {n2s_pmos3.sym} 380 140 0 0 {name=M6 body=VDD model=pmos l=60n w=200n m=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 240 0 0 {name=M7 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 340 0 0 {name=M8 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 420 400 0 0 {name=n2s_r14 lab=GND}
C {n2s_cap_v_fv.sym} 450 240 0 0 {name=C4 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 460 300 0 0 {name=n2s_r15 lab=GND}
C {n2s_vdd.sym} 560 170 0 0 {name=n2s_r16 lab=VDD}
C {n2s_vdd.sym} 640 170 0 0 {name=n2s_r17 lab=VDD}
C {n2s_gnd.sym} 560 400 0 0 {name=n2s_r18 lab=GND}
C {n2s_pmos3.sym} 680 40 0 0 {name=M3 body=VDD model=pmos l=200n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 40 0 0 {name=n2s_r19 lab=VDD}
C {n2s_pmos3.sym} 680 140 0 0 {name=M4 body=VDD model=pch_hvt l=60n w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 700 0 0 {name=M9 body=GND model=nch_hvt l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=M12 body=GND model=nmos l=200n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 720 860 0 0 {name=n2s_r20 lab=GND}
C {n2s_cap_v_fv.sym} 790 240 0 0 {name=C0 model=mimcap lt=40u wt=40u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 800 300 0 0 {name=n2s_r21 lab=GND}
C {n2s_vdd.sym} 100 480 0 0 {name=n2s_r22 lab=VDD}
C {n2s_gnd.sym} 100 640 0 0 {name=n2s_r23 lab=GND}
C {n2s_pmos3.sym} 200 600 0 0 {name=M15 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 240 600 0 0 {name=n2s_r24 lab=VDD}
C {n2s_nmos3.sym} 200 700 0 0 {name=M14 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 800 0 0 {name=M13 body=GND model=nmos l=200n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 240 860 0 0 {name=n2s_r25 lab=GND}
C {n2s_cap_v.sym} 270 600 0 0 {name=C3 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 600 0 0 {name=n2s_r26 lab=VDD}
C {n2s_pmos3.sym} 380 500 0 0 {name=M19 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 420 500 0 0 {name=n2s_r27 lab=VDD}
C {n2s_pmos3.sym} 380 600 0 0 {name=M18 body=VDD model=pmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 700 0 0 {name=M17 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 800 0 0 {name=M16 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 420 860 0 0 {name=n2s_r28 lab=GND}
C {n2s_cap_v.sym} 450 600 0 0 {name=C5 model=mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0 format="@name @@p @@n @model lt=@lt wt=@wt mimflag=@mimflag mf=@mf mismatchflag=@mismatchflag" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 460 600 0 0 {name=n2s_r29 lab=VDD}
C {n2s_vdd.sym} 560 560 0 0 {name=n2s_r30 lab=VDD}
C {n2s_gnd.sym} 560 780 0 0 {name=n2s_r31 lab=GND}
C {n2s_gnd.sym} 640 780 0 0 {name=n2s_r32 lab=GND}
C {n2s_lab.sym} 360 70 0 0 {name=n2s_n33 lab=PU}
C {n2s_lab.sym} 360 370 0 0 {name=n2s_n34 lab=PU}
C {n2s_lab.sym} 580 200 0 0 {name=n2s_n35 lab=PU}
C {n2s_lab.sym} 500 370 0 0 {name=n2s_n36 lab=PU}
C {n2s_lab.sym} 140 560 0 0 {name=n2s_n37 lab=PDB}
C {n2s_lab.sym} 330 530 0 0 {name=n2s_n38 lab=PDB}
C {n2s_lab.sym} 330 830 0 0 {name=n2s_n39 lab=PDB}
C {n2s_lab.sym} 500 590 0 0 {name=n2s_n40 lab=PDB}
C {n2s_lab.sym} 580 750 0 0 {name=n2s_n41 lab=PDB}
