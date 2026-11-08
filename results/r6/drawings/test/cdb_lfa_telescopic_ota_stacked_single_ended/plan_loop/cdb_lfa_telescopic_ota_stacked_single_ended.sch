v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 810 810 810 {}
N 380 380 380 430 {}
N 380 380 440 380 {}
N 440 300 440 380 {}
N 390 750 400 750 {}
N 390 750 390 810 {}
N 810 750 810 810 {}
N 390 810 390 910 {}
N 390 910 400 910 {}
N 1020 750 1040 750 {}
N 810 750 1020 750 {}
N 800 750 810 750 {}
N 380 750 390 750 {}
N 380 590 380 750 {}
N 380 590 400 590 {}
N 380 430 380 590 {}
N 1020 750 1020 910 {}
N 1020 910 1040 910 {}
N 440 380 440 400 {}
N 810 810 810 910 {}
N 800 910 810 910 {}
N 380 430 400 430 {}
N 920 1270 920 1360 {}
N 760 1260 760 1270 {}
N 440 940 440 1280 {}
N 440 1280 760 1280 {}
N 760 1270 760 1280 {}
N 760 1270 920 1270 {}
N 920 1270 1080 1270 {}
N 1080 1260 1080 1270 {}
N 760 620 760 630 {}
N 760 630 830 630 {}
N 830 270 830 630 {}
N 760 630 760 720 {}
N 810 270 830 270 {}
N 800 110 810 110 {}
N 810 110 810 270 {}
N 830 270 1020 270 {}
N 1020 110 1040 110 {}
N 1020 110 1020 270 {}
N 1020 270 1040 270 {}
N 800 270 810 270 {}
N 710 1230 720 1230 {}
N 710 1070 710 1230 {}
N 20 1070 710 1070 {}
N 710 1070 720 1070 {}
N 320 270 330 270 {}
N 340 110 400 110 {}
N 280 320 280 400 {}
N 280 300 280 320 {}
N 330 270 330 320 {}
N 280 320 330 320 {}
N 320 110 340 110 {}
N 330 270 340 270 {}
N 340 270 400 270 {}
N 340 110 340 270 {}
N 1140 1070 1140 1230 {}
N 1120 1070 1140 1070 {}
N 1140 1230 1180 1230 {}
N 1120 1230 1140 1230 {}
N 1080 710 1080 720 {}
N 1080 620 1080 710 {}
N 1080 710 1090 710 {}
N 1090 710 1090 720 {}
N 1090 720 1180 720 {}
N 120 1420 120 1520 {}
N 920 1420 920 1520 {}
N 1080 1100 1080 1200 {}
N 1080 140 1080 240 {}
N 760 140 760 240 {}
N 440 140 440 240 {}
N 280 140 280 240 {}
N 280 460 280 560 {}
N 120 140 120 240 {}
N 120 460 120 560 {}
N 120 780 120 880 {}
N 440 780 440 880 {}
N 760 1100 760 1200 {}
N 760 780 760 880 {}
N 760 940 760 1040 {}
N 120 300 120 400 {}
N 440 460 440 560 {}
N 440 620 440 720 {}
N 760 460 760 560 {}
N 760 300 760 400 {}
N 1080 780 1080 880 {}
N 1080 940 1080 1040 {}
N 1080 460 1080 560 {}
N 1080 300 1080 400 {}
N 40 750 80 750 {}
N 920 1580 920 1590 {}
N 120 1580 120 1590 {}
N 120 940 120 950 {}
N 280 620 280 630 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 120 710 120 720 {}
N 1120 590 1130 590 {}
N 710 590 720 590 {}
N 160 590 170 590 {}
N 120 620 120 630 {}
N 1120 430 1130 430 {}
N 710 430 720 430 {}
N 160 430 170 430 {}
N 160 270 170 270 {}
N 160 110 170 110 {}
N 960 1550 970 1550 {}
N 160 1550 170 1550 {}
N 960 1390 970 1390 {}
N 160 1390 170 1390 {}
N 120 1350 120 1360 {}
N 160 910 170 910 {}
N 320 590 330 590 {}
N 320 430 330 430 {}
C {n2s_ipin.sym} 40 750 0 0 {name=p13 lab=d1 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=2}
C {n2s_ipin.sym} 1180 1230 0 1 {name=p10 lab=vinn sim_pinnumber=3}
C {n2s_ipin.sym} 20 1070 0 0 {name=p11 lab=vinp sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 280 630 0 0 {name=p6 lab=vss sim_pinnumber=5}
C {n2s_opin.sym} 1180 720 0 1 {name=p12 lab=vout sim_pinnumber=6}
C {n2s_pmos3.sym} 160 80 0 1 {name=m14s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=m16s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=m17s body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 800 80 0 1 {name=m1s body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=45 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=m2s body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=45 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 240 0 1 {name=m14 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 240 0 1 {name=m16 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 240 0 0 {name=m17 body=vdd model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 800 240 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=45 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 240 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=45 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=45 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 400 0 1 {name=m13s body=vdd model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=5 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 1 {name=m15 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=m10 body=vss model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=5 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 400 0 0 {name=m6s body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=110 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 400 0 1 {name=m7s body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=110 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 560 0 1 {name=m13 body=vdd model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=5 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 560 0 1 {name=m15s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 560 0 0 {name=m10s body=vss model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=5 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 560 0 0 {name=m6 body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=110 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 560 0 1 {name=m7 body=vdd model=pmos w=270e-9 l=20e-9 nfin=110 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=110 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 720 0 0 {name=m12 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 720 0 0 {name=m11 body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 720 0 1 {name=m9 body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 720 0 0 {name=m8 body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 880 0 1 {name=m12s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 880 0 0 {name=m11s body=vss model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 880 0 1 {name=m9s body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 880 0 0 {name=m8s body=vss model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 1040 0 0 {name=m0 body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=140 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 1040 0 1 {name=m3 body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=140 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 1200 0 0 {name=m0s body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=140 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 1200 0 1 {name=m3s body=vss model=nmos w=270e-9 l=20e-9 nfin=140 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=140 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1360 0 1 {name=m5 body=vss model=nmos w=270e-9 l=20e-9 nfin=20 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=20 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 1360 0 1 {name=m4 body=vss model=nmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1520 0 1 {name=m5s body=vss model=nmos w=270e-9 l=20e-9 nfin=20 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=20 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 1520 0 1 {name=m4s body=vss model=nmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 440 70 0 0 {name=r3 lab=vdd}
C {n2s_vdd.sym} 760 70 0 0 {name=r4 lab=vdd}
C {n2s_vdd.sym} 1080 70 0 0 {name=r5 lab=vdd}
C {n2s_gnd_named.sym} 120 950 0 0 {name=r7 lab=vss}
C {n2s_gnd_named.sym} 120 1590 0 0 {name=r8 lab=vss}
C {n2s_gnd_named.sym} 920 1590 0 0 {name=r9 lab=vss}
C {n2s_lab.sym} 330 430 0 0 {name=n14 lab=d1}
C {n2s_lab.sym} 330 590 0 0 {name=n15 lab=d1}
C {n2s_lab.sym} 170 910 0 0 {name=n16 lab=d1}
C {n2s_lab.sym} 120 1350 0 0 {name=n17 lab=d1}
C {n2s_lab.sym} 170 1390 0 0 {name=n18 lab=d1}
C {n2s_lab.sym} 970 1390 0 0 {name=n19 lab=d1}
C {n2s_lab.sym} 170 1550 0 0 {name=n20 lab=d1}
C {n2s_lab.sym} 970 1550 0 0 {name=n21 lab=d1}
C {n2s_lab.sym} 170 110 0 0 {name=n22 lab=vbiasp}
C {n2s_lab.sym} 170 270 0 0 {name=n23 lab=vbiasp}
C {n2s_lab.sym} 170 430 0 0 {name=n24 lab=vbiasp}
C {n2s_lab.sym} 710 430 0 0 {name=n25 lab=vbiasp}
C {n2s_lab.sym} 1130 430 0 0 {name=n26 lab=vbiasp}
C {n2s_lab.sym} 120 630 0 0 {name=n27 lab=vbiasp}
C {n2s_lab.sym} 170 590 0 0 {name=n28 lab=vbiasp}
C {n2s_lab.sym} 710 590 0 0 {name=n29 lab=vbiasp}
C {n2s_lab.sym} 1130 590 0 0 {name=n30 lab=vbiasp}
C {n2s_lab.sym} 120 710 0 0 {name=n31 lab=vbiasp}
C {n2s_note.sym} -28 1662 0 0 {name=t32 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 390 750 0 0 {name=n33 lab=vbiasn}
C {n2s_lab.sym} 280 320 0 0 {name=n34 lab=net9}
C {n2s_lab.sym} 760 630 0 0 {name=n35 lab=vpgate}
C {n2s_lab.sym} 760 1270 0 0 {name=n36 lab=net10}
C {n2s_note_net.sym} 1085 346 0 0 {name=t37 txt=net012}
C {n2s_note_net.sym} 1085 506 0 0 {name=t38 txt=net012s}
C {n2s_note_net.sym} 1085 986 0 0 {name=t39 txt=net014}
C {n2s_note_net.sym} 1085 826 0 0 {name=t40 txt=net014s}
C {n2s_note_net.sym} 765 346 0 0 {name=t41 txt=net06}
C {n2s_note_net.sym} 765 506 0 0 {name=t42 txt=net06s}
C {n2s_note_net.sym} 445 666 0 0 {name=t43 txt=net5}
C {n2s_note_net.sym} 445 506 0 0 {name=t44 txt=net5s}
C {n2s_note_net.sym} 125 346 0 0 {name=t45 txt=net7}
C {n2s_note_net.sym} 765 986 0 0 {name=t46 txt=net8}
C {n2s_note_net.sym} 765 826 0 0 {name=t47 txt=net8s}
C {n2s_note_net.sym} 765 1146 0 0 {name=t48 txt=netm0s}
C {n2s_note_net.sym} 445 826 0 0 {name=t49 txt=netm11s}
C {n2s_note_net.sym} 125 826 0 0 {name=t50 txt=netm12s}
C {n2s_note_net.sym} 125 506 0 0 {name=t51 txt=netm13s}
C {n2s_note_net.sym} 125 186 0 0 {name=t52 txt=netm14s}
C {n2s_note_net.sym} 285 506 0 0 {name=t53 txt=netm15s}
C {n2s_note_net.sym} 285 186 0 0 {name=t54 txt=netm16s}
C {n2s_note_net.sym} 445 186 0 0 {name=t55 txt=netm17s}
C {n2s_note_net.sym} 765 186 0 0 {name=t56 txt=netm1s}
C {n2s_note_net.sym} 1085 186 0 0 {name=t57 txt=netm2s}
C {n2s_note_net.sym} 1085 1146 0 0 {name=t58 txt=netm3s}
C {n2s_note_net.sym} 925 1466 0 0 {name=t59 txt=netm4s}
C {n2s_note_net.sym} 125 1466 0 0 {name=t60 txt=netm5s}
