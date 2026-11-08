v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 750 180 750 {}
N 160 750 170 750 {}
N 170 700 170 750 {}
N 120 700 170 700 {}
N 120 700 120 720 {}
N 180 750 180 910 {}
N 160 910 180 910 {}
N 180 750 540 750 {}
N 540 750 560 750 {}
N 540 750 540 910 {}
N 540 910 560 910 {}
N 120 620 120 700 {}
N 440 300 440 320 {}
N 480 110 500 110 {}
N 500 110 500 270 {}
N 440 320 490 320 {}
N 490 270 490 320 {}
N 490 270 500 270 {}
N 700 110 720 110 {}
N 700 110 700 270 {}
N 500 270 700 270 {}
N 440 320 440 400 {}
N 700 270 720 270 {}
N 480 270 490 270 {}
N 20 430 390 430 {}
N 390 430 400 430 {}
N 390 430 390 590 {}
N 390 590 400 590 {}
N 600 710 760 710 {}
N 760 620 760 710 {}
N 600 710 600 720 {}
N 440 710 600 710 {}
N 440 620 440 710 {}
N 810 430 810 590 {}
N 800 430 810 430 {}
N 800 590 810 590 {}
N 810 590 1000 590 {}
N 760 380 920 380 {}
N 920 380 920 390 {}
N 920 390 920 400 {}
N 950 400 1000 400 {}
N 950 390 950 400 {}
N 920 390 950 390 {}
N 760 300 760 380 {}
N 760 380 760 400 {}
N 120 780 120 880 {}
N 600 780 600 880 {}
N 760 460 760 560 {}
N 760 140 760 240 {}
N 440 140 440 240 {}
N 440 460 440 560 {}
N 120 550 120 560 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 600 940 600 950 {}
N 120 940 120 950 {}
N 920 460 920 470 {}
C {n2s_ipin.sym} 20 430 0 0 {name=p8 lab=net17 sim_pinnumber=1}
C {n2s_ipin.sym} 1000 590 0 1 {name=p7 lab=net15 sim_pinnumber=2}
C {n2s_opin.sym} 1000 400 0 1 {name=p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_pmos3.sym} 480 80 0 1 {name=m1s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=m2s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 240 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 240 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 400 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 910 400 0 0 {name=c1 value=175e-15 format="@name @@p @@n @value" n2s_t1=175f n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 100 560 0 0 {name=i5 dc=10e-6 format="@name @@p @@n dc=@dc" n2s_t1=10u n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 560 0 0 {name=m0s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 560 0 1 {name=m3s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 720 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 720 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=40 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 880 0 1 {name=m5s body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 880 0 0 {name=m4s body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=40 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 760 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd.sym} 920 470 0 0 {name=r3 lab=0}
C {n2s_vdd.sym} 120 550 0 0 {name=r4 lab=vdd}
C {n2s_gnd.sym} 120 950 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 600 950 0 0 {name=r6 lab=0}
C {n2s_note.sym} -38 1002 0 0 {name=t10 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 700 0 0 {name=n11 lab=net2}
C {n2s_lab.sym} 440 320 0 0 {name=n12 lab=net8}
C {n2s_lab.sym} 600 710 0 0 {name=n13 lab=net10}
C {n2s_note_net.sym} 445 506 0 0 {name=t14 txt=net0s}
C {n2s_note_net.sym} 445 186 0 0 {name=t15 txt=net1s}
C {n2s_note_net.sym} 765 186 0 0 {name=t16 txt=net2s}
C {n2s_note_net.sym} 765 506 0 0 {name=t17 txt=net3s}
C {n2s_note_net.sym} 605 826 0 0 {name=t18 txt=net4s}
C {n2s_note_net.sym} 125 826 0 0 {name=t19 txt=net5s}
