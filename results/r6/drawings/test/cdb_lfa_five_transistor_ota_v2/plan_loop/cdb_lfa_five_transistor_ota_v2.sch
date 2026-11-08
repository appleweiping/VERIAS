v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 300 440 310 {}
N 440 310 760 310 {}
N 760 300 760 310 {}
N 440 310 440 550 {}
N 440 550 600 550 {}
N 600 550 600 560 {}
N 170 590 560 590 {}
N 170 540 170 590 {}
N 120 540 170 540 {}
N 120 540 120 560 {}
N 160 590 170 590 {}
N 120 460 120 540 {}
N 760 220 920 220 {}
N 920 220 920 390 {}
N 920 390 920 400 {}
N 950 400 1000 400 {}
N 950 390 950 400 {}
N 920 390 950 390 {}
N 760 140 760 220 {}
N 760 220 760 240 {}
N 490 110 720 110 {}
N 490 110 490 160 {}
N 440 160 490 160 {}
N 440 160 440 240 {}
N 440 140 440 160 {}
N 480 110 490 110 {}
N 20 270 400 270 {}
N 800 270 840 270 {}
N 120 390 120 400 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 600 620 600 630 {}
N 120 620 120 630 {}
N 920 460 920 470 {}
C {n2s_ipin.sym} 20 270 0 0 {name=p8 lab=net17 sim_pinnumber=1}
C {n2s_ipin.sym} 840 270 0 1 {name=p7 lab=net15 sim_pinnumber=2}
C {n2s_opin.sym} 1000 400 0 1 {name=p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_pmos3.sym} 480 80 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=100 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 240 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 240 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=160 n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 100 400 0 0 {name=i5 dc=10e-6 format="@name @@p @@n dc=@dc" n2s_t1=10u n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 910 400 0 0 {name=c1 value=175e-15 format="@name @@p @@n @value" n2s_t1=175f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 560 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 560 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=40 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 760 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 120 390 0 0 {name=r3 lab=vdd}
C {n2s_gnd.sym} 920 470 0 0 {name=r4 lab=0}
C {n2s_gnd.sym} 120 630 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 600 630 0 0 {name=r6 lab=0}
C {n2s_note.sym} -38 682 0 0 {name=t10 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 540 0 0 {name=n11 lab=net2}
C {n2s_lab.sym} 440 160 0 0 {name=n12 lab=net8}
C {n2s_lab.sym} 440 310 0 0 {name=n13 lab=net10}
