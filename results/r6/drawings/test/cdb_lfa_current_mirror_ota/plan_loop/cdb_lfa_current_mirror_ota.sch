v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 590 170 590 {}
N 170 590 180 590 {}
N 180 590 180 670 {}
N 180 670 670 670 {}
N 670 590 670 670 {}
N 670 590 1040 590 {}
N 170 540 170 590 {}
N 120 540 170 540 {}
N 120 540 120 560 {}
N 120 300 120 540 {}
N 760 140 760 160 {}
N 760 160 760 400 {}
N 760 160 810 160 {}
N 810 110 810 160 {}
N 1020 270 1040 270 {}
N 1020 110 1020 270 {}
N 810 110 1020 110 {}
N 1020 110 1040 110 {}
N 800 110 810 110 {}
N 160 270 180 270 {}
N 180 110 180 270 {}
N 160 110 180 110 {}
N 180 110 390 110 {}
N 390 110 400 110 {}
N 390 110 390 160 {}
N 390 160 440 160 {}
N 440 140 440 160 {}
N 440 160 440 400 {}
N 600 540 760 540 {}
N 760 460 760 540 {}
N 600 540 600 560 {}
N 440 540 600 540 {}
N 440 460 440 540 {}
N 800 430 1180 430 {}
N 20 430 400 430 {}
N 1080 550 1080 560 {}
N 1080 300 1080 550 {}
N 1080 550 1100 550 {}
N 1100 550 1100 560 {}
N 1100 560 1180 560 {}
N 340 540 340 590 {}
N 280 540 340 540 {}
N 280 540 280 560 {}
N 320 590 340 590 {}
N 530 590 560 590 {}
N 520 570 530 570 {}
N 530 570 530 590 {}
N 340 590 530 590 {}
N 120 140 120 240 {}
N 1080 140 1080 240 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 1080 620 1080 630 {}
N 600 620 600 630 {}
N 280 620 280 630 {}
N 120 620 120 630 {}
C {n2s_ipin.sym} 20 430 0 0 {name=p10 lab=vinn sim_pinnumber=1}
C {n2s_ipin.sym} 1180 430 0 1 {name=p11 lab=vinp sim_pinnumber=2}
C {n2s_opin.sym} 1180 560 0 1 {name=p12 lab=voutp sim_pinnumber=3}
C {n2s_ipin.sym} 520 570 0 0 {name=p9 lab=id sim_pinnumber=4}
C {n2s_pmos3.sym} 160 80 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=60 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 800 80 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=60 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 240 0 1 {name=m20s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 240 0 0 {name=m18s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=28 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 400 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=28 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 560 0 1 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=24 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 560 0 1 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 560 0 0 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 560 0 0 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=24 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 70 0 0 {name=r1 lab=vdd!}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd!}
C {n2s_vdd.sym} 760 70 0 0 {name=r3 lab=vdd!}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=vdd!}
C {n2s_gnd.sym} 120 630 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 280 630 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 600 630 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 1080 630 0 0 {name=r8 lab=0}
C {n2s_note.sym} -28 702 0 0 {name=t13 txt="(nmos): w=27n l=20n
(pmos): w=27n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 180 110 0 0 {name=n14 lab=net16}
C {n2s_lab.sym} 760 160 0 0 {name=n15 lab=net27}
C {n2s_lab.sym} 120 540 0 0 {name=n16 lab=vbiasnd}
C {n2s_lab.sym} 600 540 0 0 {name=n17 lab=net24}
C {n2s_note_net.sym} 1085 186 0 0 {name=t18 txt=m18stack}
C {n2s_note_net.sym} 69 186 0 0 {name=t19 txt=m20stack}
C {n2s_code.sym} -30 820 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
