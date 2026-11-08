v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 10 60 110 {}
N 60 10 1170 10 {}
N 1170 10 1170 110 {}
N 1160 110 1170 110 {}
N 60 110 80 110 {}
N 20 110 60 110 {}
N 20 110 20 330 {}
N 20 330 120 330 {}
N 120 330 120 400 {}
N 120 300 120 330 {}
N 460 270 480 270 {}
N 320 320 320 330 {}
N 210 330 320 330 {}
N 210 270 210 330 {}
N 160 270 210 270 {}
N 320 320 380 320 {}
N 380 270 380 320 {}
N 360 270 380 270 {}
N 390 270 460 270 {}
N 380 270 390 270 {}
N 390 250 400 250 {}
N 390 250 390 270 {}
N 320 300 320 320 {}
N 460 270 460 350 {}
N 460 350 640 350 {}
N 640 270 640 350 {}
N 640 270 860 270 {}
N 950 270 1080 270 {}
N 950 210 950 270 {}
N 860 210 950 210 {}
N 860 210 860 270 {}
N 860 270 880 270 {}
N 520 300 520 330 {}
N 620 110 880 110 {}
N 520 330 620 330 {}
N 620 110 620 330 {}
N 560 110 620 110 {}
N 520 330 520 400 {}
N 520 460 520 520 {}
N 320 520 520 520 {}
N 120 460 120 520 {}
N 120 520 320 520 {}
N 320 520 320 560 {}
N 1020 390 1020 590 {}
N 1020 390 1120 390 {}
N 960 590 1020 590 {}
N 1120 300 1120 390 {}
N 1120 390 1120 400 {}
N 1020 590 1080 590 {}
N 1270 380 1270 430 {}
N 1270 380 1320 380 {}
N 1320 380 1320 400 {}
N 1190 430 1270 430 {}
N 1270 430 1280 430 {}
N 1160 430 1190 430 {}
N 1190 410 1200 410 {}
N 1190 410 1190 430 {}
N 1180 410 1190 410 {}
N 1180 370 1180 410 {}
N 1010 370 1180 370 {}
N 1010 370 1010 430 {}
N 960 430 1010 430 {}
N 320 150 370 150 {}
N 370 110 370 150 {}
N 360 110 370 110 {}
N 320 150 320 230 {}
N 310 270 320 270 {}
N 310 230 310 270 {}
N 310 230 320 230 {}
N 320 140 320 150 {}
N 320 230 320 240 {}
N 520 540 520 560 {}
N 470 540 520 540 {}
N 470 540 470 590 {}
N 470 590 480 590 {}
N 360 590 390 590 {}
N 390 590 470 590 {}
N 390 570 400 570 {}
N 390 570 390 590 {}
N 1320 550 1320 560 {}
N 1320 460 1320 550 {}
N 1320 550 1370 550 {}
N 1370 550 1370 590 {}
N 1360 590 1370 590 {}
N 880 320 920 320 {}
N 920 300 920 320 {}
N 920 320 920 400 {}
N 1120 140 1120 230 {}
N 1120 230 1120 240 {}
N 1120 230 1130 230 {}
N 1130 230 1130 270 {}
N 1120 270 1130 270 {}
N 920 270 930 270 {}
N 930 230 930 270 {}
N 920 230 930 230 {}
N 920 140 920 230 {}
N 920 230 920 240 {}
N 520 230 530 230 {}
N 530 230 530 270 {}
N 520 270 530 270 {}
N 520 140 520 230 {}
N 520 230 520 240 {}
N 120 230 120 240 {}
N 120 140 120 230 {}
N 110 270 120 270 {}
N 110 230 110 270 {}
N 110 230 120 230 {}
N 920 460 920 560 {}
N 1120 460 1120 560 {}
N 560 430 600 430 {}
N 40 430 80 430 {}
N 120 70 120 80 {}
N 320 70 320 80 {}
N 520 70 520 80 {}
N 920 70 920 80 {}
N 1120 70 1120 80 {}
N 320 620 320 630 {}
N 520 620 520 630 {}
N 920 620 920 630 {}
N 1120 620 1120 630 {}
N 1320 620 1320 630 {}
C {n2s_iopin.sym} 40 430 0 0 {name=p14 lab=vinn sim_pinnumber=1}
C {n2s_iopin.sym} 600 430 0 1 {name=p15 lab=vinp sim_pinnumber=2}
C {n2s_iopin.sym} 880 320 0 0 {name=p16 lab=voutp sim_pinnumber=3}
C {n2s_iopin.sym} 400 570 0 1 {name=p11 lab=net17 sim_pinnumber=4}
C {n2s_iopin.sym} 1200 410 0 1 {name=p12 lab=vbiasn sim_pinnumber=5}
C {n2s_iopin.sym} 400 250 0 1 {name=p13 lab=vbiasp sim_pinnumber=6}
C {n2s_pmos3.sym} 1160 80 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=10" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=10" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 80 0 1 {name=m1pup body=vdd! model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 80 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1080 240 0 0 {name=m22 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=120" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 880 240 0 0 {name=m23 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=120" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 480 240 0 0 {name=m27 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=60" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 240 0 1 {name=m1pdown model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 240 0 1 {name=m26 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=60" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 400 0 0 {name=m1nup body=0 model=nmos w=270e-9 l=20e-9 nfin=3 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=3" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1160 400 0 1 {name=m24 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=24" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 400 0 1 {name=m25 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=24" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 560 0 1 {name=m1ndown body=0 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=270n nfin=5" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1080 560 0 0 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 560 0 1 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=30" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 560 0 0 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=15" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 560 0 1 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="w=27n nfin=15" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1120 70 0 0 {name=r1 lab=vdd!}
C {n2s_vdd.sym} 920 70 0 0 {name=r2 lab=vdd!}
C {n2s_vdd.sym} 520 70 0 0 {name=r3 lab=vdd!}
C {n2s_vdd.sym} 320 70 0 0 {name=r4 lab=vdd!}
C {n2s_vdd.sym} 120 70 0 0 {name=r5 lab=vdd!}
C {n2s_gnd.sym} 1320 630 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 1120 630 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 920 630 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 520 630 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 320 630 0 0 {name=r10 lab=0}
C {n2s_note.sym} 1142 682 0 0 {name=t17 txt="(nmos): l=20n
(pmos): l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 60 110 0 0 {name=n18 lab=net16}
C {n2s_lab.sym} 520 330 0 0 {name=n19 lab=net27}
C {n2s_lab.sym} 320 150 0 0 {name=n20 lab=net8b}
C {n2s_lab.sym} 1020 590 0 0 {name=n21 lab=vbiasnd}
C {n2s_lab.sym} 120 230 0 0 {name=n22 lab=net015}
C {n2s_lab.sym} 520 230 0 0 {name=n23 lab=net021}
C {n2s_lab.sym} 920 230 0 0 {name=n24 lab=net024}
C {n2s_lab.sym} 1120 230 0 0 {name=n25 lab=net06}
C {n2s_lab.sym} 320 520 0 0 {name=n26 lab=net24}
C {n2s_lab.sym} 1320 550 0 0 {name=n27 lab=net9b}
C {n2s_note_net.sym} 1125 506 0 0 {name=t28 txt=net033}
C {n2s_note_net.sym} 925 506 0 0 {name=t29 txt=net034}
C {n2s_code.sym} 20 800 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
