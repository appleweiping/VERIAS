v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 60 160 60 {}
N 160 630 360 630 {}
N 140 630 160 630 {}
N 160 530 360 530 {}
N 140 530 160 530 {}
N 160 530 160 630 {}
N 160 480 160 530 {}
N 100 480 160 480 {}
N 100 560 100 600 {}
N 100 480 100 500 {}
N 100 460 100 480 {}
N 620 280 620 300 {}
N 620 280 680 280 {}
N 500 280 620 280 {}
N 560 430 680 430 {}
N 540 430 560 430 {}
N 560 330 560 430 {}
N 540 330 560 330 {}
N 240 330 260 330 {}
N 40 330 240 330 {}
N 240 330 240 430 {}
N 240 430 260 430 {}
N 400 560 400 600 {}
N 400 480 400 500 {}
N 500 460 500 480 {}
N 400 480 500 480 {}
N 300 480 400 480 {}
N 300 460 300 480 {}
N 300 280 360 280 {}
N 360 230 360 280 {}
N 360 130 360 230 {}
N 360 230 460 230 {}
N 340 230 360 230 {}
N 360 130 460 130 {}
N 340 130 360 130 {}
N 500 360 500 400 {}
N 500 280 500 300 {}
N 500 260 500 280 {}
N 500 160 500 200 {}
N 300 360 300 400 {}
N 300 280 300 300 {}
N 300 260 300 280 {}
N 300 160 300 200 {}
C {n2s_iopin.sym} 40 330 0 0 {name=n2s_p8 lab=net17 sim_pinnumber=1}
C {n2s_iopin.sym} 680 430 0 1 {name=n2s_p9 lab=net15 sim_pinnumber=2}
C {n2s_iopin.sym} 680 280 0 1 {name=n2s_p10 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 300 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_pmos3.sym} 340 100 0 1 {name=m1s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 340 200 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 460 100 0 0 {name=m2s body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 460 200 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 300 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 400 0 0 {name=m0s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 300 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 400 0 1 {name=m3s body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 500 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 600 0 0 {name=m4s body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 80 400 0 0 {name=i5 dc=10e-6 format="@name @@p @@n dc=@dc" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 500 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 600 0 1 {name=m5s body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 610 300 0 0 {name=c1 value=175e-15 format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 500 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 100 400 0 0 {name=n2s_r3 lab=vdd}
C {n2s_vdd.sym} 160 60 0 0 {name=n2s_r4 lab=vdd}
C {n2s_gnd.sym} 400 660 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 100 660 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 620 360 0 0 {name=n2s_r7 lab=0}
C {n2s_lab.sym} 40 60 0 0 {name=n2s_n11 lab=vdd}
