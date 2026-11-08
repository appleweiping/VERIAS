v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 1060 520 1080 {}
N 520 960 520 1000 {}
N 580 1030 680 1030 {}
N 560 1030 580 1030 {}
N 580 930 580 1030 {}
N 580 930 680 930 {}
N 560 930 580 930 {}
N 520 880 520 900 {}
N 580 880 580 930 {}
N 520 880 580 880 {}
N 10 880 520 880 {}
N 720 1060 720 1080 {}
N 720 960 720 1000 {}
N 720 880 720 900 {}
N 820 860 820 880 {}
N 720 880 820 880 {}
N 620 880 720 880 {}
N 620 860 620 880 {}
N 880 780 960 780 {}
N 860 830 880 830 {}
N 880 780 880 830 {}
N 880 730 880 780 {}
N 860 730 880 730 {}
N 10 780 560 780 {}
N 560 830 580 830 {}
N 560 780 560 830 {}
N 560 730 560 780 {}
N 560 730 580 730 {}
N 820 480 960 480 {}
N 560 20 720 20 {}
N 560 20 560 480 {}
N 560 480 620 480 {}
N 720 630 720 660 {}
N 720 530 720 630 {}
N 720 430 720 460 {}
N 720 330 720 430 {}
N 720 130 720 230 {}
N 720 20 720 130 {}
N 720 630 780 630 {}
N 660 630 720 630 {}
N 720 530 780 530 {}
N 660 530 720 530 {}
N 720 430 780 430 {}
N 660 430 720 430 {}
N 720 330 780 330 {}
N 660 330 720 330 {}
N 720 230 780 230 {}
N 660 230 720 230 {}
N 720 130 780 130 {}
N 660 130 720 130 {}
N 820 760 820 800 {}
N 820 660 820 700 {}
N 820 560 820 600 {}
N 820 480 820 500 {}
N 820 460 820 480 {}
N 820 360 820 400 {}
N 820 260 820 300 {}
N 820 160 820 200 {}
N 620 760 620 800 {}
N 620 660 620 700 {}
N 620 560 620 600 {}
N 620 480 620 500 {}
N 620 460 620 480 {}
N 620 360 620 400 {}
N 620 260 620 300 {}
N 620 160 620 200 {}
N 340 280 400 280 {}
N 400 530 420 530 {}
N 400 430 420 430 {}
N 400 330 420 330 {}
N 400 630 420 630 {}
N 400 530 400 630 {}
N 400 430 400 530 {}
N 400 330 400 430 {}
N 400 280 400 330 {}
N 400 280 460 280 {}
N 340 180 400 180 {}
N 400 230 420 230 {}
N 400 180 400 230 {}
N 400 130 400 180 {}
N 400 130 420 130 {}
N 460 660 460 680 {}
N 460 560 460 600 {}
N 460 460 460 500 {}
N 460 360 460 400 {}
N 460 280 460 300 {}
N 460 260 460 280 {}
N 460 160 460 200 {}
N 190 580 240 580 {}
N 240 630 260 630 {}
N 240 580 240 630 {}
N 240 530 240 580 {}
N 240 530 260 530 {}
N 180 480 240 480 {}
N 240 430 260 430 {}
N 240 330 260 330 {}
N 240 230 260 230 {}
N 240 130 260 130 {}
N 240 130 240 230 {}
N 240 230 240 330 {}
N 240 330 240 430 {}
N 240 430 240 480 {}
N 240 480 300 480 {}
N 300 660 300 680 {}
N 300 560 300 600 {}
N 300 480 300 500 {}
N 300 460 300 480 {}
N 300 360 300 400 {}
N 300 260 300 300 {}
N 300 160 300 200 {}
N 40 380 80 380 {}
N 80 430 100 430 {}
N 80 380 80 430 {}
N 80 330 80 380 {}
N 80 330 100 330 {}
N 30 280 80 280 {}
N 80 230 100 230 {}
N 80 130 100 130 {}
N 80 130 80 230 {}
N 80 230 80 280 {}
N 80 280 140 280 {}
N 140 460 140 480 {}
N 140 360 140 400 {}
N 140 280 140 300 {}
N 140 260 140 280 {}
N 140 160 140 200 {}
N 820 80 820 100 {}
N 620 80 620 100 {}
N 460 80 460 100 {}
N 300 80 300 100 {}
N 140 80 140 100 {}
N 10 1100 40 1100 {}
N 10 20 80 20 {}
C {n2s_iopin.sym} 10 880 0 0 {name=n2s_p15 lab=d1 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 140 80 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=2}
C {n2s_iopin.sym} 960 780 0 1 {name=n2s_p17 lab=vinn sim_pinnumber=3}
C {n2s_iopin.sym} 10 780 0 0 {name=n2s_p14 lab=vinp sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 140 480 0 0 {name=n2s_p7 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 960 480 0 1 {name=n2s_p16 lab=vout sim_pinnumber=6}
C {n2s_pmos3.sym} 100 100 0 0 {name=m16s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 100 200 0 0 {name=m16 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 300 0 0 {name=m15 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 400 0 0 {name=m15s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 100 0 0 {name=m14s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 200 0 0 {name=m14 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 300 0 0 {name=m13s body=vdd model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 400 0 0 {name=m13 body=vdd model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 500 0 0 {name=m12 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 600 0 0 {name=m12s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 420 100 0 0 {name=m17s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 420 200 0 0 {name=m17 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 300 0 0 {name=m10 body=vss model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 400 0 0 {name=m10s body=vss model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 500 0 0 {name=m11 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 600 0 0 {name=m11s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 660 100 0 1 {name=m1s body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 660 200 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 660 300 0 1 {name=m6s body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 660 400 0 1 {name=m6 body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 660 500 0 1 {name=m9 body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 660 600 0 1 {name=m9s body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 580 700 0 0 {name=m0 body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 580 800 0 0 {name=m0s body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 780 100 0 0 {name=m2s body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 780 200 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 780 300 0 0 {name=m7s body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 780 400 0 0 {name=m7 body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 780 500 0 0 {name=m8 body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 780 600 0 0 {name=m8s body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 860 700 0 1 {name=m3 body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 860 800 0 1 {name=m3s body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 900 0 0 {name=m4 body=vss model=nmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1000 0 0 {name=m4s body=vss model=nmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 900 0 1 {name=m5 body=vss model=nmos w=270e-9 l=20e-9 nfin=20 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 1000 0 1 {name=m5s body=vss model=nmos w=270e-9 l=20e-9 nfin=20 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 300 80 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 460 80 0 0 {name=n2s_r3 lab=vdd}
C {n2s_vdd.sym} 620 80 0 0 {name=n2s_r4 lab=vdd}
C {n2s_vdd.sym} 820 80 0 0 {name=n2s_r5 lab=vdd}
C {n2s_vdd.sym} 80 20 0 0 {name=n2s_r6 lab=vdd}
C {n2s_gnd_named.sym} 300 680 0 0 {name=n2s_r8 lab=vss}
C {n2s_gnd_named.sym} 520 1080 0 0 {name=n2s_r9 lab=vss}
C {n2s_gnd_named.sym} 720 1080 0 0 {name=n2s_r10 lab=vss}
C {n2s_gnd_named.sym} 40 1100 0 0 {name=n2s_r11 lab=vss}
C {n2s_lab.sym} 10 20 0 0 {name=n2s_n12 lab=vdd}
C {n2s_lab.sym} 10 1100 0 0 {name=n2s_n13 lab=vss}
C {n2s_lab.sym} 30 280 0 0 {name=n2s_n18 lab=net9}
C {n2s_lab.sym} 40 380 0 0 {name=n2s_n19 lab=d1}
C {n2s_lab.sym} 180 480 0 0 {name=n2s_n20 lab=vbiasp}
C {n2s_lab.sym} 190 580 0 0 {name=n2s_n21 lab=d1}
C {n2s_lab.sym} 340 180 0 0 {name=n2s_n22 lab=net9}
C {n2s_lab.sym} 340 280 0 0 {name=n2s_n23 lab=vbiasn}
C {n2s_lab.sym} 460 680 0 0 {name=n2s_n24 lab=net10}
C {n2s_lab.sym} 680 880 0 0 {name=n2s_n25 lab=net10}
C {n2s_lab.sym} 720 460 0 0 {name=n2s_n26 lab=vbiasp}
C {n2s_lab.sym} 720 660 0 0 {name=n2s_n27 lab=vbiasn}
