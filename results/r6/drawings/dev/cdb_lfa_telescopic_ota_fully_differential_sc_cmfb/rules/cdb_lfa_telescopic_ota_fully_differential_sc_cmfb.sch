v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 860 120 1030 {}
N 120 1030 420 1030 {}
N 720 860 720 1020 {}
N 420 1020 720 1020 {}
N 420 1020 420 1030 {}
N 420 1030 420 1040 {}
N 640 90 650 90 {}
N 650 90 650 110 {}
N 160 110 650 110 {}
N 650 110 680 110 {}
N 650 350 680 350 {}
N 650 330 650 350 {}
N 640 330 650 330 {}
N 160 350 650 350 {}
N 640 570 650 570 {}
N 650 570 650 590 {}
N 160 590 650 590 {}
N 650 590 680 590 {}
N 720 380 720 410 {}
N 720 410 820 410 {}
N 820 330 820 410 {}
N 750 330 820 330 {}
N 750 330 750 360 {}
N 750 360 760 360 {}
N 720 410 720 560 {}
N 120 400 120 560 {}
N 120 400 160 400 {}
N 120 380 120 400 {}
N 120 140 120 310 {}
N 120 310 120 320 {}
N 110 310 120 310 {}
N 110 310 110 350 {}
N 110 350 120 350 {}
N 720 350 730 350 {}
N 730 310 730 350 {}
N 720 310 730 310 {}
N 720 140 720 310 {}
N 720 310 720 320 {}
N 120 620 120 800 {}
N 720 620 720 800 {}
N 340 1310 360 1310 {}
N 360 1310 380 1310 {}
N 360 1260 360 1310 {}
N 360 1260 420 1260 {}
N 420 1260 420 1280 {}
N 40 830 80 830 {}
N 760 830 800 830 {}
N 340 1070 380 1070 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 420 1340 420 1350 {}
N 420 1100 420 1110 {}
C {n2s_iopin.sym} 340 1070 0 0 {name=n2s_p7 lab=vbiasnd sim_pinnumber=1}
C {n2s_iopin.sym} 640 570 0 0 {name=n2s_p6 lab=vbiasn sim_pinnumber=2}
C {n2s_iopin.sym} 640 330 0 0 {name=n2s_p8 lab=vbiasp1 sim_pinnumber=3}
C {n2s_iopin.sym} 640 90 0 0 {name=n2s_p9 lab=vbiasp2 sim_pinnumber=4}
C {n2s_iopin.sym} 800 830 0 1 {name=n2s_p10 lab=vinn sim_pinnumber=5}
C {n2s_iopin.sym} 40 830 0 0 {name=n2s_p11 lab=vinp sim_pinnumber=6}
C {n2s_iopin.sym} 160 400 0 1 {name=n2s_p12 lab=voutn sim_pinnumber=7}
C {n2s_iopin.sym} 760 360 0 1 {name=n2s_p13 lab=voutp sim_pinnumber=8}
C {n2s_iopin.sym} 340 1310 0 0 {name=n2s_p5 lab=D1 sim_pinnumber=9}
C {n2s_iopin.sym} -130 50 0 0 {name=n2s_p15 lab=vdd sim_pinnumber=10}
C {n2s_iopin.sym} -130 80 0 0 {name=n2s_p16 lab=vss sim_pinnumber=11}
C {n2s_pmos3.sym} 160 80 0 1 {name=m1 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 80 0 0 {name=m2 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 320 0 1 {name=m6 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 680 320 0 0 {name=m7 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 560 0 1 {name=m9 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 560 0 0 {name=m8 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 800 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 800 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1040 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=50 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=50 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1280 0 0 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 70 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 720 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_gnd.sym} 420 1110 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 420 1350 0 0 {name=n2s_r4 lab=0}
C {n2s_note.sym} -8 1402 0 0 {name=n2s_t14 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_code.sym} -10 1520 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
