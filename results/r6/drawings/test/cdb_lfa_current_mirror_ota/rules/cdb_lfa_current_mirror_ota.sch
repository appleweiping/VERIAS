v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 430 170 430 {}
N 120 300 120 380 {}
N 170 380 170 430 {}
N 120 380 170 380 {}
N 120 380 120 400 {}
N 170 430 180 430 {}
N 180 430 180 510 {}
N 180 510 510 510 {}
N 510 430 510 510 {}
N 510 430 720 430 {}
N 280 300 280 340 {}
N 280 340 440 340 {}
N 440 340 440 400 {}
N 440 340 600 340 {}
N 600 300 600 340 {}
N 600 160 650 160 {}
N 600 140 600 160 {}
N 600 160 600 240 {}
N 650 160 660 160 {}
N 660 160 660 240 {}
N 660 240 670 240 {}
N 670 240 670 270 {}
N 670 270 720 270 {}
N 650 110 650 160 {}
N 650 110 720 110 {}
N 640 110 650 110 {}
N 230 110 240 110 {}
N 230 110 230 160 {}
N 160 270 210 270 {}
N 210 240 210 270 {}
N 210 240 220 240 {}
N 220 160 220 240 {}
N 220 160 230 160 {}
N 280 140 280 160 {}
N 230 160 280 160 {}
N 280 160 280 240 {}
N 160 110 230 110 {}
N 320 430 370 430 {}
N 370 390 370 430 {}
N 280 360 280 400 {}
N 280 360 370 360 {}
N 370 360 370 390 {}
N 360 390 370 390 {}
N 370 430 400 430 {}
N 760 320 800 320 {}
N 760 300 760 320 {}
N 760 320 760 400 {}
N 120 140 120 240 {}
N 760 140 760 240 {}
N 650 230 680 230 {}
N 650 230 650 270 {}
N 640 270 650 270 {}
N 230 270 240 270 {}
N 230 230 230 270 {}
N 200 230 230 230 {}
N 760 70 760 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 760 460 760 470 {}
N 440 460 440 470 {}
N 280 460 280 470 {}
N 120 460 120 470 {}
C {n2s_iopin.sym} 200 230 0 0 {name=p10 lab=vinn sim_pinnumber=1}
C {n2s_iopin.sym} 680 230 0 1 {name=p11 lab=vinp sim_pinnumber=2}
C {n2s_iopin.sym} 800 320 0 1 {name=p12 lab=voutp sim_pinnumber=3}
C {n2s_iopin.sym} 360 390 0 0 {name=p9 lab=id sim_pinnumber=4}
C {n2s_pmos3.sym} 160 80 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=60 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 80 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=60 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 240 0 1 {name=m20s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 240 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=28 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 240 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=28 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 240 0 0 {name=m18s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=240 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 400 0 1 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=24 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 1 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 400 0 0 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=24 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 70 0 0 {name=r1 lab=vdd!}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=vdd!}
C {n2s_vdd.sym} 600 70 0 0 {name=r3 lab=vdd!}
C {n2s_vdd.sym} 760 70 0 0 {name=r4 lab=vdd!}
C {n2s_gnd.sym} 120 470 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 280 470 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 440 470 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 760 470 0 0 {name=r8 lab=0}
C {n2s_note.sym} 62 542 0 0 {name=t13 txt="(nmos): w=27n l=20n
(pmos): w=27n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 230 110 0 0 {name=n14 lab=net16}
C {n2s_lab.sym} 600 160 0 0 {name=n15 lab=net27}
C {n2s_lab.sym} 120 380 0 0 {name=n16 lab=vbiasnd}
C {n2s_lab.sym} 440 340 0 0 {name=n17 lab=net24}
C {n2s_note_net.sym} 765 186 0 0 {name=t18 txt=m18stack}
C {n2s_note_net.sym} 125 186 0 0 {name=t19 txt=m20stack}
C {n2s_code.sym} 60 660 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
