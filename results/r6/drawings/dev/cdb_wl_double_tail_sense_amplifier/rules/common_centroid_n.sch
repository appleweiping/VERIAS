v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 90 110 120 110 {}
N 80 110 90 110 {}
N 90 110 90 150 {}
N 90 150 120 150 {}
N 120 140 120 150 {}
N 120 150 280 150 {}
N 280 140 280 150 {}
N 280 150 310 150 {}
N 310 110 310 150 {}
N 280 110 310 110 {}
N 230 110 240 110 {}
N 230 110 230 170 {}
N 230 170 320 170 {}
N 320 40 320 170 {}
N 220 40 320 40 {}
N 220 40 220 70 {}
N 200 70 220 70 {}
N 170 90 200 90 {}
N 170 90 170 110 {}
N 160 110 170 110 {}
N 120 70 120 80 {}
N 280 70 280 80 {}
C {n2s_iopin.sym} 200 90 0 1 {name=n2s_p2 lab=d1 sim_pinnumber=1}
C {n2s_iopin.sym} 200 70 0 0 {name=n2s_p4 lab=d2 sim_pinnumber=2}
C {n2s_iopin.sym} 80 110 0 0 {name=n2s_p1 lab=s sim_pinnumber=3}
C {n2s_nmos4.sym} 160 80 0 1 {name=MN0 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 80 0 0 {name=MN1 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 280 70 0 0 {name=n2s_n3 lab=d1}
C {n2s_lab.sym} 120 70 0 0 {name=n2s_n5 lab=d2}
C {n2s_note.sym} 52 202 0 0 {name=n2s_t6 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
