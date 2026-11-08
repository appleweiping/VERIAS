v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1220 570 1250 570 {}
N 1020 470 1040 470 {}
N 740 450 980 450 {}
N 980 570 1040 570 {}
N 980 450 980 570 {}
N 980 390 980 450 {}
N 980 390 1040 390 {}
N 1180 520 1180 540 {}
N 1180 520 1270 520 {}
N 1080 520 1180 520 {}
N 1080 520 1080 540 {}
N 1080 500 1080 520 {}
N 1080 420 1080 440 {}
N 30 570 60 570 {}
N 240 470 260 470 {}
N 300 450 540 450 {}
N 240 570 300 570 {}
N 300 450 300 570 {}
N 300 390 300 450 {}
N 240 390 300 390 {}
N 100 520 100 540 {}
N 100 520 200 520 {}
N 10 520 100 520 {}
N 200 520 200 540 {}
N 200 500 200 520 {}
N 200 420 200 440 {}
N 880 530 920 530 {}
N 350 530 400 530 {}
N 740 500 840 500 {}
N 440 500 540 500 {}
N 600 480 740 480 {}
N 540 460 680 460 {}
N 680 550 700 550 {}
N 680 460 680 550 {}
N 680 410 680 460 {}
N 680 410 700 410 {}
N 580 550 600 550 {}
N 600 480 600 550 {}
N 600 410 600 480 {}
N 580 410 600 410 {}
N 740 500 740 520 {}
N 740 480 740 500 {}
N 740 450 740 480 {}
N 740 440 740 450 {}
N 540 500 540 520 {}
N 540 460 540 500 {}
N 540 450 540 460 {}
N 540 440 540 450 {}
N 880 310 920 310 {}
N 350 310 400 310 {}
N 560 230 600 230 {}
N 740 280 840 280 {}
N 440 280 540 280 {}
N 640 280 740 280 {}
N 640 260 640 280 {}
N 540 200 640 200 {}
N 740 280 740 380 {}
N 740 180 740 280 {}
N 540 280 540 380 {}
N 540 200 540 280 {}
N 540 180 540 200 {}
N 740 90 740 120 {}
N 640 90 740 90 {}
N 540 90 640 90 {}
N 540 90 540 120 {}
N 640 60 640 90 {}
N 780 150 1270 150 {}
N 10 150 500 150 {}
N 10 30 600 30 {}
N 10 660 90 660 {}
N 10 -30 90 -30 {}
C {n2s_vdd_pin.sym} 640 0 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_pin.sym} 440 340 0 0 {name=n2s_p5 lab=GND sim_pinnumber=2}
C {n2s_iopin.sym} 10 30 0 0 {name=n2s_p18 lab=CLK sim_pinnumber=3}
C {n2s_iopin.sym} 10 150 0 0 {name=n2s_p19 lab=VINP sim_pinnumber=4}
C {n2s_iopin.sym} 1270 150 0 1 {name=n2s_p20 lab=VINN sim_pinnumber=5}
C {n2s_iopin.sym} 10 520 0 0 {name=n2s_p21 lab=Q sim_pinnumber=6}
C {n2s_iopin.sym} 1270 520 0 1 {name=n2s_p22 lab=QB sim_pinnumber=7}
C {n2s_pmos3.sym} 600 0 0 0 {name=M3 body=VDD model=pmos l=60n w=300n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 500 120 0 0 {name=M0 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 780 120 0 1 {name=M1 body=VDD model=pch_25 l=20u w=400n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 200 0 0 {name=M10 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 280 0 0 {name=M11 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 280 0 1 {name=M12 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 580 380 0 1 {name=M4 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 700 380 0 0 {name=M2 body=VDD model=pmos l=60n w=3u m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 580 520 0 1 {name=M7 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 700 520 0 0 {name=M6 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M8 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 500 0 1 {name=M9 body=GND model=nmos l=60n w=200n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 200 360 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 1080 360 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 90 -30 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd.sym} 840 340 0 0 {name=n2s_r6 lab=GND}
C {n2s_gnd.sym} 540 580 0 0 {name=n2s_r7 lab=GND}
C {n2s_gnd.sym} 740 580 0 0 {name=n2s_r8 lab=GND}
C {n2s_gnd.sym} 440 560 0 0 {name=n2s_r9 lab=GND}
C {n2s_gnd.sym} 840 560 0 0 {name=n2s_r10 lab=GND}
C {n2s_gnd.sym} 200 600 0 0 {name=n2s_r11 lab=GND}
C {n2s_gnd.sym} 100 600 0 0 {name=n2s_r12 lab=GND}
C {n2s_gnd.sym} 1080 600 0 0 {name=n2s_r13 lab=GND}
C {n2s_gnd.sym} 1180 600 0 0 {name=n2s_r14 lab=GND}
C {n2s_gnd.sym} 90 660 0 0 {name=n2s_r15 lab=GND}
C {n2s_lab.sym} 10 -30 0 0 {name=n2s_n16 lab=VDD}
C {n2s_lab.sym} 10 660 0 0 {name=n2s_n17 lab=GND}
C {n2s_lab.sym} 560 230 0 0 {name=n2s_n23 lab=CLK}
C {n2s_lab.sym} 350 310 0 0 {name=n2s_n24 lab=CLK}
C {n2s_lab.sym} 920 310 0 0 {name=n2s_n25 lab=CLK}
C {n2s_lab.sym} 350 530 0 0 {name=n2s_n26 lab=CLK}
C {n2s_lab.sym} 920 530 0 0 {name=n2s_n27 lab=CLK}
C {n2s_lab.sym} 260 470 0 0 {name=n2s_n28 lab=QB}
C {n2s_lab.sym} 30 570 0 0 {name=n2s_n29 lab=QB}
C {n2s_lab.sym} 1020 470 0 0 {name=n2s_n30 lab=Q}
C {n2s_lab.sym} 1250 570 0 0 {name=n2s_n31 lab=Q}
