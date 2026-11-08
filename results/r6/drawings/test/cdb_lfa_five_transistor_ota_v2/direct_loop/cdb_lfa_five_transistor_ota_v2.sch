v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 380 230 420 230 {}
N 140 230 180 230 {}
N 530 170 530 200 {}
N 530 170 590 170 {}
N 340 170 530 170 {}
N 340 170 340 200 {}
N 340 140 340 170 {}
N 300 280 300 300 {}
N 340 260 340 280 {}
N 300 280 340 280 {}
N 220 280 300 280 {}
N 220 260 220 280 {}
N 280 110 300 110 {}
N 260 110 280 110 {}
N 220 170 280 170 {}
N 280 110 280 170 {}
N 220 170 220 200 {}
N 220 140 220 170 {}
N 100 330 260 330 {}
N 60 280 100 280 {}
N 100 280 100 330 {}
N 60 280 60 300 {}
N 60 160 60 280 {}
N 10 80 60 80 {}
N 60 80 60 100 {}
C {n2s_iopin.sym} 140 230 0 0 {name=n2s_p7 lab=net17 sim_pinnumber=1}
C {n2s_iopin.sym} 420 230 0 1 {name=n2s_p8 lab=net15 sim_pinnumber=2}
C {n2s_iopin.sym} 590 170 0 1 {name=n2s_p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 60 80 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_isrc.sym} 40 100 0 0 {name=i5 dc=10e-6 format="@name @@p @@n dc=@dc" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 300 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 300 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=40 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 180 200 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 200 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 80 0 1 {name=m1 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 300 80 0 0 {name=m2 body=vdd model=pmos w=270e-9 l=20e-9 nfin=100 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 520 200 0 0 {name=c1 value=175e-15 format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 220 80 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 340 80 0 0 {name=n2s_r3 lab=vdd}
C {n2s_gnd.sym} 60 360 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 300 360 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 530 260 0 0 {name=n2s_r6 lab=0}
C {n2s_lab.sym} 10 80 0 0 {name=n2s_n10 lab=vdd}
