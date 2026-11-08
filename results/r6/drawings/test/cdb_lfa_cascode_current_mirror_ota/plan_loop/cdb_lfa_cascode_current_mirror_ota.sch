v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 590 500 670 {}
N 500 670 1030 670 {}
N 1030 590 1030 670 {}
N 1030 590 1360 590 {}
N 480 590 500 590 {}
N 440 300 440 390 {}
N 440 390 440 400 {}
N 500 470 500 590 {}
N 500 470 540 470 {}
N 540 390 540 470 {}
N 440 390 540 390 {}
N 710 430 720 430 {}
N 710 370 710 430 {}
N 0 370 710 370 {}
N 0 370 0 430 {}
N -20 430 0 430 {}
N 1080 300 1080 330 {}
N 1080 330 1080 400 {}
N 1080 330 1180 330 {}
N 1180 110 1180 330 {}
N 1180 110 1360 110 {}
N 1120 110 1180 110 {}
N 660 110 660 330 {}
N 660 330 760 330 {}
N 660 110 720 110 {}
N 760 300 760 330 {}
N 760 330 760 400 {}
N 480 110 660 110 {}
N 1120 430 1130 430 {}
N 1130 430 1130 490 {}
N 1130 490 1520 490 {}
N 1520 430 1520 490 {}
N 1520 430 1540 430 {}
N 920 540 920 560 {}
N 1080 460 1080 540 {}
N 920 540 1080 540 {}
N 760 540 920 540 {}
N 760 460 760 540 {}
N 660 540 660 590 {}
N 600 540 660 540 {}
N 600 540 600 560 {}
N 640 590 660 590 {}
N 850 590 880 590 {}
N 840 570 850 570 {}
N 850 570 850 590 {}
N 660 590 850 590 {}
N 1510 400 1540 400 {}
N 1510 380 1510 400 {}
N 1400 380 1510 380 {}
N 1400 300 1400 380 {}
N 1400 380 1400 400 {}
N 120 140 120 150 {}
N 160 110 170 110 {}
N 170 110 170 150 {}
N 120 150 170 150 {}
N 120 150 120 230 {}
N 120 230 120 240 {}
N 110 230 120 230 {}
N 110 230 110 270 {}
N 110 270 120 270 {}
N 160 590 170 590 {}
N 170 550 170 590 {}
N 120 550 170 550 {}
N 120 550 120 560 {}
N 120 460 120 550 {}
N 440 270 450 270 {}
N 450 230 450 270 {}
N 440 230 450 230 {}
N 440 140 440 230 {}
N 440 230 440 240 {}
N 1400 230 1400 240 {}
N 1400 140 1400 230 {}
N 1390 230 1400 230 {}
N 1390 230 1390 270 {}
N 1390 270 1400 270 {}
N 1080 140 1080 230 {}
N 1080 230 1080 240 {}
N 1080 230 1090 230 {}
N 1090 230 1090 270 {}
N 1080 270 1090 270 {}
N 760 140 760 230 {}
N 760 230 760 240 {}
N 750 230 760 230 {}
N 750 230 750 270 {}
N 750 270 760 270 {}
N 1400 460 1400 560 {}
N 440 460 440 560 {}
N 80 280 90 280 {}
N 90 250 90 280 {}
N 10 250 90 250 {}
N 10 250 10 330 {}
N 10 330 120 330 {}
N 120 300 120 330 {}
N 80 400 100 400 {}
N 100 390 100 400 {}
N 100 390 120 390 {}
N 120 390 120 400 {}
N 1400 70 1400 80 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 1440 270 1450 270 {}
N 1030 270 1040 270 {}
N 800 270 810 270 {}
N 390 270 400 270 {}
N 160 270 170 270 {}
N 1440 430 1450 430 {}
N 390 430 400 430 {}
N 160 430 170 430 {}
N 1400 620 1400 630 {}
N 920 620 920 630 {}
N 600 620 600 630 {}
N 440 620 440 630 {}
N 120 620 120 630 {}
C {n2s_ipin.sym} -20 430 0 0 {name=p12 lab=vinn sim_pinnumber=1}
C {n2s_ipin.sym} 1540 430 0 1 {name=p13 lab=vinp sim_pinnumber=2}
C {n2s_opin.sym} 1540 400 0 1 {name=p14 lab=voutp sim_pinnumber=3}
C {n2s_ipin.sym} 840 570 0 0 {name=p11 lab=net17 sim_pinnumber=4}
C {n2s_ipin.sym} 80 400 0 0 {name=p15 lab=vbiasn sim_pinnumber=5}
C {n2s_ipin.sym} 80 280 0 0 {name=p19 lab=vbiasp sim_pinnumber=6}
C {n2s_pmos3.sym} 160 80 0 1 {name=m1pup body=vdd! model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 80 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=10" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 80 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1360 80 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=10" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 240 0 1 {name=m1pdown model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 240 0 0 {name=m22 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=120" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 800 240 0 1 {name=m26 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=60" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1040 240 0 0 {name=m27 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=60" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1440 240 0 1 {name=m23 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=120" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 400 0 1 {name=m1nup body=0 model=nmos w=270e-9 l=20e-9 nfin=3 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=3" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=m24 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=24" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 400 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 400 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 400 0 1 {name=m25 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=24" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 560 0 1 {name=m1ndown body=0 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 560 0 1 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 560 0 1 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=15" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 560 0 0 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=15" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 560 0 0 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 70 0 0 {name=r1 lab=vdd!}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd!}
C {n2s_vdd.sym} 760 70 0 0 {name=r3 lab=vdd!}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=vdd!}
C {n2s_vdd.sym} 1400 70 0 0 {name=r5 lab=vdd!}
C {n2s_gnd.sym} 120 630 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 440 630 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 600 630 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 920 630 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 1400 630 0 0 {name=r10 lab=0}
C {n2s_lab.sym} 170 430 0 0 {name=n16 lab=vbiasn}
C {n2s_lab.sym} 390 430 0 0 {name=n17 lab=vbiasn}
C {n2s_lab.sym} 1450 430 0 0 {name=n18 lab=vbiasn}
C {n2s_lab.sym} 170 270 0 0 {name=n20 lab=vbiasp}
C {n2s_lab.sym} 390 270 0 0 {name=n21 lab=vbiasp}
C {n2s_lab.sym} 810 270 0 0 {name=n22 lab=vbiasp}
C {n2s_lab.sym} 1030 270 0 0 {name=n23 lab=vbiasp}
C {n2s_lab.sym} 1450 270 0 0 {name=n24 lab=vbiasp}
C {n2s_note.sym} -68 702 0 0 {name=t25 txt="(nmos): l=20n
(pmos): l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 660 110 0 0 {name=n26 lab=net16}
C {n2s_lab.sym} 1080 330 0 0 {name=n27 lab=net27}
C {n2s_lab.sym} 120 150 0 0 {name=n28 lab=net8b}
C {n2s_lab.sym} 440 390 0 0 {name=n29 lab=vbiasnd}
C {n2s_lab.sym} 760 230 0 0 {name=n30 lab=net015}
C {n2s_lab.sym} 1080 230 0 0 {name=n31 lab=net021}
C {n2s_lab.sym} 1400 230 0 0 {name=n32 lab=net024}
C {n2s_lab.sym} 440 230 0 0 {name=n33 lab=net06}
C {n2s_lab.sym} 920 540 0 0 {name=n34 lab=net24}
C {n2s_lab.sym} 120 550 0 0 {name=n35 lab=net9b}
C {n2s_note_net.sym} 445 506 0 0 {name=t36 txt=net033}
C {n2s_note_net.sym} 1405 506 0 0 {name=t37 txt=net034}
C {n2s_code.sym} -70 820 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
