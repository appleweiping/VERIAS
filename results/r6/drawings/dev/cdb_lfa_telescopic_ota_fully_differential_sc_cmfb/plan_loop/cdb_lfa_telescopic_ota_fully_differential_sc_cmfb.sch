v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 720 380 720 410 {}
N 650 410 720 410 {}
N 650 380 650 410 {}
N 20 380 650 380 {}
N 720 410 720 560 {}
N 1320 860 1320 1020 {}
N 1020 1020 1320 1020 {}
N 1020 1020 1020 1030 {}
N 720 860 720 1030 {}
N 720 1030 1020 1030 {}
N 1020 1030 1020 1040 {}
N 20 830 680 830 {}
N 1240 90 1250 90 {}
N 1250 90 1250 110 {}
N 1250 110 1280 110 {}
N 760 110 1250 110 {}
N 1240 330 1250 330 {}
N 1250 330 1250 350 {}
N 1250 350 1280 350 {}
N 760 350 1250 350 {}
N 1240 570 1250 570 {}
N 1250 570 1250 590 {}
N 760 590 1250 590 {}
N 1250 590 1280 590 {}
N 1340 560 1420 560 {}
N 1340 550 1340 560 {}
N 1320 550 1340 550 {}
N 1320 380 1320 550 {}
N 1320 550 1320 560 {}
N 720 140 720 310 {}
N 710 350 720 350 {}
N 710 310 710 350 {}
N 710 310 720 310 {}
N 720 310 720 320 {}
N 1320 140 1320 310 {}
N 1320 310 1330 310 {}
N 1330 310 1330 350 {}
N 1320 350 1330 350 {}
N 1320 310 1320 320 {}
N 720 620 720 800 {}
N 1320 620 1320 800 {}
N 120 1030 120 1040 {}
N 160 1070 170 1070 {}
N 170 1030 170 1070 {}
N 120 1030 170 1030 {}
N 110 1030 120 1030 {}
N 110 1030 110 1040 {}
N 20 1040 110 1040 {}
N 1360 830 1420 830 {}
N 940 1070 980 1070 {}
N 1320 70 1320 80 {}
N 720 70 720 80 {}
N 1020 1100 1020 1110 {}
N 120 1100 120 1110 {}
C {n2s_ipin.sym} 940 1070 0 0 {name=n2s_p7 lab=vbiasnd sim_pinnumber=1}
C {n2s_ipin.sym} 1240 570 0 0 {name=n2s_p6 lab=vbiasn sim_pinnumber=2}
C {n2s_ipin.sym} 1240 330 0 0 {name=n2s_p8 lab=vbiasp1 sim_pinnumber=3}
C {n2s_ipin.sym} 1240 90 0 0 {name=n2s_p9 lab=vbiasp2 sim_pinnumber=4}
C {n2s_ipin.sym} 1420 830 0 1 {name=n2s_p10 lab=vinn sim_pinnumber=5}
C {n2s_ipin.sym} 20 830 0 0 {name=n2s_p11 lab=vinp sim_pinnumber=6}
C {n2s_opin.sym} 20 380 0 0 {name=n2s_p12 lab=voutn sim_pinnumber=7}
C {n2s_opin.sym} 1420 560 0 1 {name=n2s_p13 lab=voutp sim_pinnumber=8}
C {n2s_iopin.sym} 20 1040 0 0 {name=n2s_p5 lab=D1 sim_pinnumber=9}
C {n2s_iopin.sym} -160 50 0 0 {name=n2s_p15 lab=vdd sim_pinnumber=10}
C {n2s_iopin.sym} -160 80 0 0 {name=n2s_p16 lab=vss sim_pinnumber=11}
C {n2s_pmos3.sym} 760 80 0 1 {name=m1 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1280 80 0 0 {name=m2 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 760 320 0 1 {name=m6 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1280 320 0 0 {name=m7 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 560 0 1 {name=m9 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 560 0 0 {name=m8 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 800 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 1040 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=50 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=50 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 70 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 1320 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_gnd.sym} 120 1110 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 1020 1110 0 0 {name=n2s_r4 lab=0}
C {n2s_note.sym} -38 1162 0 0 {name=n2s_t14 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_code.sym} -40 1280 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
