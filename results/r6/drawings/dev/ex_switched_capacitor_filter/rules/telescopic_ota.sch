v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 290 720 290 760 {}
N 290 720 480 720 {}
N 480 650 480 720 {}
N 100 720 290 720 {}
N 100 650 100 720 {}
N 170 90 180 90 {}
N 170 90 170 110 {}
N 140 110 170 110 {}
N 170 110 440 110 {}
N 170 430 180 430 {}
N 170 430 170 450 {}
N 140 450 170 450 {}
N 170 450 440 450 {}
N 360 790 430 790 {}
N 430 740 430 790 {}
N 430 740 480 740 {}
N 480 740 480 760 {}
N 430 790 440 790 {}
N 360 770 360 790 {}
N 360 770 370 770 {}
N 330 790 360 790 {}
N 100 310 100 350 {}
N -30 350 100 350 {}
N -30 260 -30 350 {}
N -30 260 70 260 {}
N 70 260 70 290 {}
N 60 290 70 290 {}
N 100 350 100 420 {}
N 480 310 480 350 {}
N 350 350 480 350 {}
N 350 260 350 350 {}
N 350 260 450 260 {}
N 450 260 450 290 {}
N 440 290 450 290 {}
N 480 350 480 420 {}
N 480 140 480 240 {}
N 480 240 480 250 {}
N 470 240 480 240 {}
N 470 240 470 280 {}
N 470 280 480 280 {}
N 100 140 100 240 {}
N 90 240 100 240 {}
N 90 240 90 280 {}
N 90 280 100 280 {}
N 100 240 100 250 {}
N 480 480 480 590 {}
N 100 480 100 590 {}
N 520 620 560 620 {}
N 20 620 60 620 {}
N 520 280 560 280 {}
N 290 820 290 840 {}
N 480 820 480 840 {}
N 100 70 100 80 {}
N 480 70 480 80 {}
N 140 280 150 280 {}
C {n2s_iopin.sym} 370 770 0 1 {name=n2s_p5 lab=d1 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 480 70 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=2}
C {n2s_iopin.sym} 20 620 0 0 {name=n2s_p8 lab=vinn sim_pinnumber=3}
C {n2s_iopin.sym} 560 620 0 1 {name=n2s_p9 lab=vinp sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 480 840 0 0 {name=n2s_p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 180 430 0 1 {name=n2s_p6 lab=vbiasn sim_pinnumber=6}
C {n2s_iopin.sym} 180 90 0 1 {name=n2s_p7 lab=vbiasp1 sim_pinnumber=7}
C {n2s_iopin.sym} 560 280 0 1 {name=n2s_p12 lab=vbiasp2 sim_pinnumber=8}
C {n2s_iopin.sym} 440 290 0 0 {name=n2s_p10 lab=voutn sim_pinnumber=9}
C {n2s_iopin.sym} 60 290 0 0 {name=n2s_p11 lab=voutp sim_pinnumber=10}
C {n2s_pmos3.sym} 440 80 0 0 {name=m1 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=6" n2s_t2=nf=2 n2s_t3=""}
C {n2s_pmos3.sym} 140 80 0 1 {name=m2 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=6" n2s_t2=nf=2 n2s_t3=""}
C {n2s_pmos4.sym} 520 250 0 1 {name=m6 model=pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=12" n2s_t2=nf=2 n2s_t3=""}
C {n2s_pmos4.sym} 140 250 0 1 {name=m7 model=pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=12" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos3.sym} 440 420 0 0 {name=m9 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=9" n2s_t2=nf=4 n2s_t3=""}
C {n2s_nmos3.sym} 140 420 0 1 {name=m8 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=9" n2s_t2=nf=4 n2s_t3=""}
C {n2s_nmos3.sym} 520 590 0 1 {name=m0 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos3.sym} 60 590 0 0 {name=m3 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos3.sym} 440 760 0 0 {name=m5 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=6" n2s_t2=nf=4 n2s_t3=""}
C {n2s_nmos3.sym} 330 760 0 1 {name=m4 body=vss model=nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=6 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=6" n2s_t2=nf=6 n2s_t3=""}
C {n2s_vdd.sym} 100 70 0 0 {name=n2s_r2 lab=vdd}
C {n2s_gnd_named.sym} 290 840 0 0 {name=n2s_r4 lab=vss}
C {n2s_lab.sym} 150 280 0 0 {name=n2s_n13 lab=vbiasp2}
C {n2s_note.sym} 352 912 0 0 {name=n2s_t14 txt="nmos_rvt (nmos): w=270n l=20n
pmos_rvt (pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 100 240 0 0 {name=n2s_n15 lab=net012}
C {n2s_lab.sym} 480 240 0 0 {name=n2s_n16 lab=net06}
C {n2s_lab.sym} 290 720 0 0 {name=n2s_n17 lab=net10}
C {n2s_note_net.sym} 105 531 0 0 {name=n2s_t18 txt=net014}
C {n2s_note_net.sym} 485 531 0 0 {name=n2s_t19 txt=net8}
