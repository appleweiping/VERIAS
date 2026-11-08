v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 90 110 120 110 {}
N 90 110 90 150 {}
N 90 150 120 150 {}
N 120 140 120 150 {}
N 440 110 470 110 {}
N 470 110 470 160 {}
N 440 160 470 160 {}
N 120 150 120 160 {}
N 120 160 440 160 {}
N 440 140 440 160 {}
N 50 110 90 110 {}
N 160 110 170 110 {}
N 170 70 170 110 {}
N 170 70 440 70 {}
N 460 80 510 80 {}
N 460 70 460 80 {}
N 440 70 460 70 {}
N 440 70 440 80 {}
N 50 80 100 80 {}
N 100 70 100 80 {}
N 100 70 120 70 {}
N 120 70 120 80 {}
N 190 110 400 110 {}
N 190 60 190 110 {}
N 120 60 190 60 {}
N 120 60 120 70 {}
C {n2s_iopin.sym} 50 80 0 0 {name=n2s_p1 lab=d1 sim_pinnumber=1}
C {n2s_iopin.sym} 510 80 0 1 {name=n2s_p2 lab=d2 sim_pinnumber=2}
C {n2s_iopin.sym} 50 110 0 0 {name=n2s_p3 lab=s sim_pinnumber=3}
C {n2s_nmos4.sym} 160 80 0 1 {name=MN1 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 80 0 0 {name=MN0 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 192 0 0 {name=n2s_t4 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
