v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 110 110 120 110 {}
N 80 110 110 110 {}
N 440 110 450 110 {}
N 450 70 450 110 {}
N 440 70 440 80 {}
N 440 70 450 70 {}
N 110 70 110 110 {}
N 110 70 120 70 {}
N 120 70 120 80 {}
N 450 60 450 70 {}
N 120 60 450 60 {}
N 120 60 120 70 {}
N 160 110 170 110 {}
N 170 110 170 150 {}
N 170 150 440 150 {}
N 440 140 440 150 {}
N 440 150 480 150 {}
N 480 140 480 150 {}
N 480 140 510 140 {}
N 190 110 400 110 {}
N 190 110 190 160 {}
N 120 160 190 160 {}
N 120 150 120 160 {}
N 120 140 120 150 {}
N 80 150 120 150 {}
N 80 140 80 150 {}
N 50 140 80 140 {}
C {n2s_iopin.sym} 50 140 0 0 {name=n2s_p1 lab=d1 sim_pinnumber=1}
C {n2s_iopin.sym} 510 140 0 1 {name=n2s_p2 lab=d2 sim_pinnumber=2}
C {n2s_iopin.sym} 80 110 0 0 {name=n2s_p3 lab=s sim_pinnumber=3}
C {n2s_pmos4.sym} 160 80 0 1 {name=MP1 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 80 0 0 {name=MP0 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 192 0 0 {name=n2s_t4 txt="(pmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
