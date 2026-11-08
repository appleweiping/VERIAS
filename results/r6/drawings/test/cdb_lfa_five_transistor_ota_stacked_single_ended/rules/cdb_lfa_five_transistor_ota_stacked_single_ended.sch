v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 750 180 750 {}
N 380 750 400 750 {}
N 180 750 380 750 {}
N 160 750 170 750 {}
N 170 700 170 750 {}
N 120 700 170 700 {}
N 380 750 380 910 {}
N 380 910 400 910 {}
N 120 700 120 720 {}
N 180 750 180 910 {}
N 160 910 180 910 {}
N 120 140 120 700 {}
N 600 320 600 380 {}
N 600 320 640 320 {}
N 600 380 740 380 {}
N 740 380 740 720 {}
N 600 720 740 720 {}
N 600 720 600 880 {}
N 600 300 600 320 {}
N 600 380 600 400 {}
N 320 270 330 270 {}
N 540 110 540 270 {}
N 540 110 560 110 {}
N 280 320 280 400 {}
N 280 300 280 320 {}
N 330 270 330 320 {}
N 280 320 330 320 {}
N 330 270 340 270 {}
N 320 110 340 110 {}
N 340 110 340 270 {}
N 340 270 540 270 {}
N 540 270 560 270 {}
N 600 620 600 710 {}
N 440 710 600 710 {}
N 440 710 440 720 {}
N 280 710 440 710 {}
N 280 620 280 710 {}
N 200 430 220 430 {}
N 220 430 240 430 {}
N 220 430 220 590 {}
N 220 590 240 590 {}
N 640 430 660 430 {}
N 660 430 660 590 {}
N 640 590 660 590 {}
N 660 430 680 430 {}
N 120 780 120 880 {}
N 440 780 440 880 {}
N 600 460 600 560 {}
N 600 140 600 240 {}
N 280 140 280 240 {}
N 280 460 280 560 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 600 940 600 950 {}
N 440 940 440 950 {}
N 120 940 120 950 {}
C {n2s_iopin.sym} 200 430 0 0 {name=p8 lab=net17 sim_pinnumber=1}
C {n2s_iopin.sym} 680 430 0 1 {name=p7 lab=net15 sim_pinnumber=2}
C {n2s_iopin.sym} 640 320 0 1 {name=p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_isrc.sym} 100 80 0 0 {name=i5 dc=10e-6 format="@name @@p @@n dc=@dc" n2s_t1=10u n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=m1s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=m2s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 240 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 240 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 400 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 400 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 560 0 0 {name=m0s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 560 0 1 {name=m3s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 720 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 720 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=40 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 880 0 1 {name=m5s body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 880 0 0 {name=m4s body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=40 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 880 0 0 {name=c1 value=175e-15 format="@name @@p @@n @value" n2s_t1=175f n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 600 70 0 0 {name=r3 lab=vdd}
C {n2s_gnd.sym} 120 950 0 0 {name=r4 lab=0}
C {n2s_gnd.sym} 440 950 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 600 950 0 0 {name=r6 lab=0}
C {n2s_note.sym} 62 1002 0 0 {name=t10 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 700 0 0 {name=n11 lab=net2}
C {n2s_lab.sym} 280 320 0 0 {name=n12 lab=net8}
C {n2s_lab.sym} 440 710 0 0 {name=n13 lab=net10}
C {n2s_note_net.sym} 285 506 0 0 {name=t14 txt=net0s}
C {n2s_note_net.sym} 285 186 0 0 {name=t15 txt=net1s}
C {n2s_note_net.sym} 605 186 0 0 {name=t16 txt=net2s}
C {n2s_note_net.sym} 605 506 0 0 {name=t17 txt=net3s}
C {n2s_note_net.sym} 445 826 0 0 {name=t18 txt=net4s}
C {n2s_note_net.sym} 125 826 0 0 {name=t19 txt=net5s}
