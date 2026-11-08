v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 750 500 760 {}
N 500 750 690 750 {}
N 690 650 690 750 {}
N 310 750 500 750 {}
N 310 650 310 750 {}
N -30 310 180 310 {}
N 180 310 180 330 {}
N 180 330 310 330 {}
N 310 330 310 420 {}
N 310 310 310 330 {}
N 170 790 460 790 {}
N 160 790 170 790 {}
N 170 740 170 790 {}
N 120 740 170 740 {}
N 120 740 120 760 {}
N 610 90 620 90 {}
N 620 90 620 110 {}
N 350 110 620 110 {}
N 620 110 650 110 {}
N 620 280 650 280 {}
N 350 280 620 280 {}
N 620 260 620 280 {}
N 610 260 620 260 {}
N 620 450 650 450 {}
N 350 450 620 450 {}
N 610 430 620 430 {}
N 620 430 620 450 {}
N -30 620 270 620 {}
N 690 310 690 410 {}
N 690 410 690 420 {}
N 690 410 700 410 {}
N 700 410 700 420 {}
N 700 420 840 420 {}
N 730 620 840 620 {}
N 310 480 310 590 {}
N 310 140 310 250 {}
N 690 480 690 590 {}
N 690 140 690 250 {}
N 500 820 500 860 {}
N 120 820 120 860 {}
N 500 790 510 790 {}
N 110 790 120 790 {}
N 690 70 690 80 {}
N 310 70 310 80 {}
N 680 620 690 620 {}
N 310 620 320 620 {}
N 690 450 700 450 {}
N 300 450 310 450 {}
C {n2s_ipin.sym} 610 430 0 0 {name=n2s_p11 lab=vbiasn sim_pinnumber=1}
C {n2s_ipin.sym} 610 260 0 0 {name=n2s_p12 lab=vbiasp1 sim_pinnumber=2}
C {n2s_ipin.sym} 610 90 0 0 {name=n2s_p13 lab=vbiasp2 sim_pinnumber=3}
C {n2s_ipin.sym} 840 620 0 1 {name=n2s_p14 lab=vinn sim_pinnumber=4}
C {n2s_ipin.sym} -30 620 0 0 {name=n2s_p15 lab=vinp sim_pinnumber=5}
C {n2s_opin.sym} -30 310 0 0 {name=n2s_p16 lab=voutn sim_pinnumber=6}
C {n2s_opin.sym} 840 420 0 1 {name=n2s_p17 lab=voutp sim_pinnumber=7}
C {n2s_vdd_pin.sym} 310 70 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 120 860 0 0 {name=n2s_p7 lab=vss sim_pinnumber=9}
C {n2s_pmos3.sym} 350 80 0 1 {name=m9 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_pmos3.sym} 650 80 0 0 {name=m10 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_pmos3.sym} 350 250 0 1 {name=m7 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=2 n2s_t3=""}
C {n2s_pmos3.sym} 650 250 0 0 {name=m8 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos4.sym} 350 420 0 1 {name=m5 model=nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=5" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos4.sym} 650 420 0 0 {name=m6 model=nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=5" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos4.sym} 270 590 0 0 {name=m3 model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos4.sym} 730 590 0 1 {name=m4 model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos4.sym} 160 760 0 1 {name=m1 model=nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_nmos4.sym} 460 760 0 0 {name=m2 model=nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_vdd.sym} 690 70 0 0 {name=n2s_r2 lab=vdd}
C {n2s_lab.sym} 300 450 0 0 {name=n2s_n3 lab=0}
C {n2s_lab.sym} 700 450 0 0 {name=n2s_n4 lab=0}
C {n2s_lab.sym} 320 620 0 0 {name=n2s_n5 lab=0}
C {n2s_lab.sym} 680 620 0 0 {name=n2s_n6 lab=0}
C {n2s_lab.sym} 110 790 0 0 {name=n2s_n8 lab=vss}
C {n2s_gnd_named.sym} 500 860 0 0 {name=n2s_r9 lab=vss}
C {n2s_lab.sym} 510 790 0 0 {name=n2s_n10 lab=vss}
C {n2s_note.sym} -88 932 0 0 {name=n2s_t18 txt="nmos_rvt (nmos): w=270n l=20n
pmos_rvt (pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 170 790 0 0 {name=n2s_n19 lab=id}
C {n2s_lab.sym} 500 750 0 0 {name=n2s_n20 lab=net10}
C {n2s_note_net.sym} 695 191 0 0 {name=n2s_t21 txt=net012}
C {n2s_note_net.sym} 695 531 0 0 {name=n2s_t22 txt=net014}
C {n2s_note_net.sym} 315 191 0 0 {name=n2s_t23 txt=net06}
C {n2s_note_net.sym} 315 531 0 0 {name=n2s_t24 txt=net8}
C {n2s_code.sym} -90 1050 0 0 {name=n2s_cards only_toplevel=false value=".param no_of_fin=5"}
