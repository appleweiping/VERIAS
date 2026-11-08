v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 180 700 240 {}
N 700 240 740 240 {}
N 720 220 760 220 {}
N 720 180 720 220 {}
N 720 40 720 80 {}
N 720 40 760 40 {}
N 980 1100 980 1120 {}
N 980 1120 1020 1120 {}
N 680 1100 680 1120 {}
N 680 1120 720 1120 {}
N 540 140 580 140 {}
N 310 110 350 110 {}
N 1320 110 1360 110 {}
N 1020 1070 1060 1070 {}
N 780 100 820 100 {}
N 670 1310 680 1310 {}
N 970 1310 980 1310 {}
N 670 1070 680 1070 {}
N 970 1070 980 1070 {}
N 380 620 380 630 {}
N 670 590 680 590 {}
N 980 590 990 590 {}
N 1270 590 1280 590 {}
N 1580 590 1590 590 {}
N 380 380 380 390 {}
N 980 350 990 350 {}
N 1270 350 1280 350 {}
N 740 180 740 190 {}
N 980 110 990 110 {}
N 1270 110 1280 110 {}
N 380 550 380 560 {}
N 680 550 680 560 {}
N 710 350 720 350 {}
N 380 310 380 320 {}
N 980 310 980 320 {}
N 570 120 580 120 {}
N 80 140 80 150 {}
N 80 620 80 630 {}
N 740 70 740 80 {}
N 720 1310 730 1310 {}
N 1020 1310 1030 1310 {}
N 1320 590 1330 590 {}
N 1530 590 1540 590 {}
N 1320 350 1330 350 {}
N 720 1070 730 1070 {}
N 720 590 730 590 {}
N 930 590 940 590 {}
N 930 350 940 350 {}
N 930 110 940 110 {}
N 680 1270 680 1280 {}
N 680 1030 680 1040 {}
N 80 310 80 320 {}
N 680 620 680 630 {}
N 1580 550 1580 560 {}
N 1610 350 1620 350 {}
N 980 380 980 390 {}
N 1280 310 1280 320 {}
N 1610 110 1620 110 {}
N 80 70 80 80 {}
N 410 110 420 110 {}
N 780 160 790 160 {}
N 980 70 980 80 {}
N 80 550 80 560 {}
N 980 550 980 560 {}
N 640 350 650 350 {}
N 780 130 790 130 {}
N 80 380 80 390 {}
N 980 140 980 150 {}
N 1280 70 1280 80 {}
N 1540 110 1550 110 {}
N 80 860 80 870 {}
N 980 620 980 630 {}
N 1280 550 1280 560 {}
N 1540 350 1550 350 {}
N 980 1270 980 1280 {}
N 980 1030 980 1040 {}
N 80 790 80 800 {}
N 700 70 700 80 {}
N 680 1340 680 1350 {}
N 980 1340 980 1350 {}
N 1280 620 1280 630 {}
N 1580 620 1580 630 {}
N 1280 380 1280 390 {}
N 1280 140 1280 150 {}
C {n2s_iopin.sym} 1020 1120 0 1 {name=n2s_p70 lab=vinp sim_pinnumber=1}
C {n2s_iopin.sym} 720 1120 0 1 {name=n2s_p68 lab=vinn sim_pinnumber=2}
C {n2s_iopin.sym} 540 140 0 0 {name=n2s_p76 lab=voutp sim_pinnumber=3}
C {n2s_iopin.sym} 310 110 0 0 {name=n2s_p72 lab=voutn sim_pinnumber=4}
C {n2s_iopin.sym} 1060 1070 0 1 {name=n2s_p53 lab=phi1 sim_pinnumber=5}
C {n2s_iopin.sym} 1360 110 0 1 {name=n2s_p59 lab=phi2 sim_pinnumber=6}
C {n2s_iopin.sym} -80 35 0 0 {name=n2s_p81 lab=agnd sim_pinnumber=7}
C {n2s_iopin.sym} 820 100 0 1 {name=n2s_p23 lab=id sim_pinnumber=8}
C {n2s_iopin.sym} 760 40 0 1 {name=n2s_p65 lab=vbiasn sim_pinnumber=9}
C {n2s_iopin.sym} 760 220 0 1 {name=n2s_p66 lab=vbiasp1 sim_pinnumber=10}
C {n2s_iopin.sym} 740 240 0 1 {name=n2s_p67 lab=vbiasp2 sim_pinnumber=11}
C {n2s_iopin.sym} -80 65 0 0 {name=n2s_p82 lab=vdd sim_pinnumber=12}
C {n2s_iopin.sym} -80 95 0 0 {name=n2s_p83 lab=vss sim_pinnumber=13}
C {n2s_cap_h.sym} 1550 100 0 0 {name=c1 value=30e-15 format="@name @@p @@n @value" n2s_t1=30f n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1320 80 0 1 {name=m5 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 940 80 0 0 {name=m7 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {telescopic_ota.sym} 780 80 0 1 {name=xi0}
C {n2s_cap_h.sym} 410 100 0 1 {name=c3 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 90 80 0 1 {name=c2 value=30e-15 format="@name @@p @@n @value" n2s_t1=30f n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1550 340 0 0 {name=c7 value=30e-15 format="@name @@p @@n @value" n2s_t1=30f n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1320 320 0 1 {name=m3 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 940 320 0 0 {name=m0 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 650 340 0 0 {name=c6 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 390 320 0 1 {name=c8 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 90 320 0 1 {name=c0 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1540 560 0 0 {name=m11 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1320 560 0 1 {name=m9 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 940 560 0 0 {name=m10 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 560 0 1 {name=m14 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 390 560 0 1 {name=c9 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 90 560 0 1 {name=c5 value=30e-15 format="@name @@p @@n @value" n2s_t1=30f n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 90 800 0 1 {name=c4 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1020 1040 0 1 {name=m12 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 1040 0 1 {name=m6 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1020 1280 0 1 {name=m8 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 1280 0 1 {name=m4 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 1280 150 0 0 {name=n2s_n1 lab=agnd}
C {n2s_lab.sym} 1270 110 0 0 {name=n2s_n2 lab=vss}
C {n2s_lab.sym} 990 110 0 0 {name=n2s_n3 lab=vss}
C {n2s_lab.sym} 740 70 0 0 {name=n2s_n4 lab=vdd}
C {n2s_lab.sym} 740 190 0 0 {name=n2s_n5 lab=vss}
C {n2s_lab.sym} 1280 390 0 0 {name=n2s_n6 lab=agnd}
C {n2s_lab.sym} 1270 350 0 0 {name=n2s_n7 lab=vss}
C {n2s_lab.sym} 990 350 0 0 {name=n2s_n8 lab=vss}
C {n2s_lab.sym} 380 390 0 0 {name=n2s_n9 lab=vss}
C {n2s_lab.sym} 1580 630 0 0 {name=n2s_n10 lab=agnd}
C {n2s_lab.sym} 1590 590 0 0 {name=n2s_n11 lab=vss}
C {n2s_lab.sym} 1280 630 0 0 {name=n2s_n12 lab=agnd}
C {n2s_lab.sym} 1270 590 0 0 {name=n2s_n13 lab=vss}
C {n2s_lab.sym} 990 590 0 0 {name=n2s_n14 lab=vss}
C {n2s_lab.sym} 670 590 0 0 {name=n2s_n15 lab=vss}
C {n2s_lab.sym} 380 630 0 0 {name=n2s_n16 lab=vss}
C {n2s_lab.sym} 970 1070 0 0 {name=n2s_n17 lab=vss}
C {n2s_lab.sym} 670 1070 0 0 {name=n2s_n18 lab=vss}
C {n2s_lab.sym} 980 1350 0 0 {name=n2s_n19 lab=agnd}
C {n2s_lab.sym} 970 1310 0 0 {name=n2s_n20 lab=vss}
C {n2s_lab.sym} 680 1350 0 0 {name=n2s_n21 lab=agnd}
C {n2s_lab.sym} 670 1310 0 0 {name=n2s_n22 lab=vss}
C {n2s_lab.sym} 700 70 0 0 {name=n2s_n24 lab=id}
C {n2s_lab.sym} 80 790 0 0 {name=n2s_n25 lab=net60}
C {n2s_lab.sym} 980 1030 0 0 {name=n2s_n26 lab=net60}
C {n2s_lab.sym} 980 1270 0 0 {name=n2s_n27 lab=net60}
C {n2s_lab.sym} 1540 350 0 0 {name=n2s_n28 lab=net62}
C {n2s_lab.sym} 1280 550 0 0 {name=n2s_n29 lab=net62}
C {n2s_lab.sym} 980 630 0 0 {name=n2s_n30 lab=net62}
C {n2s_lab.sym} 80 870 0 0 {name=n2s_n31 lab=net62}
C {n2s_lab.sym} 1540 110 0 0 {name=n2s_n32 lab=net63}
C {n2s_lab.sym} 1280 70 0 0 {name=n2s_n33 lab=net63}
C {n2s_lab.sym} 980 150 0 0 {name=n2s_n34 lab=net63}
C {n2s_lab.sym} 80 390 0 0 {name=n2s_n35 lab=net63}
C {n2s_lab.sym} 790 130 0 0 {name=n2s_n36 lab=net64}
C {n2s_lab.sym} 640 350 0 0 {name=n2s_n37 lab=net64}
C {n2s_lab.sym} 980 550 0 0 {name=n2s_n38 lab=net64}
C {n2s_lab.sym} 80 550 0 0 {name=n2s_n39 lab=net64}
C {n2s_lab.sym} 980 70 0 0 {name=n2s_n40 lab=net66}
C {n2s_lab.sym} 790 160 0 0 {name=n2s_n41 lab=net66}
C {n2s_lab.sym} 420 110 0 0 {name=n2s_n42 lab=net66}
C {n2s_lab.sym} 80 70 0 0 {name=n2s_n43 lab=net66}
C {n2s_lab.sym} 1620 110 0 0 {name=n2s_n44 lab=net67}
C {n2s_lab.sym} 1280 310 0 0 {name=n2s_n45 lab=net67}
C {n2s_lab.sym} 980 390 0 0 {name=n2s_n46 lab=net67}
C {n2s_lab.sym} 1620 350 0 0 {name=n2s_n47 lab=net68}
C {n2s_lab.sym} 1580 550 0 0 {name=n2s_n48 lab=net68}
C {n2s_lab.sym} 680 630 0 0 {name=n2s_n49 lab=net68}
C {n2s_lab.sym} 80 310 0 0 {name=n2s_n50 lab=net72}
C {n2s_lab.sym} 680 1030 0 0 {name=n2s_n51 lab=net72}
C {n2s_lab.sym} 680 1270 0 0 {name=n2s_n52 lab=net72}
C {n2s_lab.sym} 930 110 0 0 {name=n2s_n54 lab=phi1}
C {n2s_lab.sym} 930 350 0 0 {name=n2s_n55 lab=phi1}
C {n2s_lab.sym} 930 590 0 0 {name=n2s_n56 lab=phi1}
C {n2s_lab.sym} 730 590 0 0 {name=n2s_n57 lab=phi1}
C {n2s_lab.sym} 730 1070 0 0 {name=n2s_n58 lab=phi1}
C {n2s_lab.sym} 1330 350 0 0 {name=n2s_n60 lab=phi2}
C {n2s_lab.sym} 1530 590 0 0 {name=n2s_n61 lab=phi2}
C {n2s_lab.sym} 1330 590 0 0 {name=n2s_n62 lab=phi2}
C {n2s_lab.sym} 1030 1310 0 0 {name=n2s_n63 lab=phi2}
C {n2s_lab.sym} 730 1310 0 0 {name=n2s_n64 lab=phi2}
C {n2s_lab.sym} 80 630 0 0 {name=n2s_n69 lab=vinn}
C {n2s_lab.sym} 80 150 0 0 {name=n2s_n71 lab=vinp}
C {n2s_lab.sym} 570 120 0 0 {name=n2s_n73 lab=voutn}
C {n2s_lab.sym} 980 310 0 0 {name=n2s_n74 lab=voutn}
C {n2s_lab.sym} 380 310 0 0 {name=n2s_n75 lab=voutn}
C {n2s_lab.sym} 720 350 0 0 {name=n2s_n77 lab=voutp}
C {n2s_lab.sym} 680 550 0 0 {name=n2s_n78 lab=voutp}
C {n2s_lab.sym} 380 550 0 0 {name=n2s_n79 lab=voutp}
C {n2s_note.sym} 1382 1392 0 0 {name=n2s_t80 txt="(nmos): w=270n l=20n nfin=5
telescopic_ota (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
