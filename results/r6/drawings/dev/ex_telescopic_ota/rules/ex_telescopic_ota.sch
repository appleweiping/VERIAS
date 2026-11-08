v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 720 310 760 {}
N 120 720 310 720 {}
N 120 650 120 720 {}
N 310 720 500 720 {}
N 500 650 500 720 {}
N 420 90 430 90 {}
N 430 90 430 110 {}
N 430 110 460 110 {}
N 160 110 430 110 {}
N 430 280 460 280 {}
N 160 280 430 280 {}
N 430 260 430 280 {}
N 420 260 430 260 {}
N 420 430 430 430 {}
N 430 430 430 450 {}
N 430 450 460 450 {}
N 160 450 430 450 {}
N 170 790 240 790 {}
N 170 740 170 790 {}
N 120 740 170 740 {}
N 120 740 120 760 {}
N 160 790 170 790 {}
N 240 770 240 790 {}
N 230 770 240 770 {}
N 240 790 270 790 {}
N 500 330 500 420 {}
N 500 310 500 330 {}
N 500 330 540 330 {}
N 120 330 160 330 {}
N 120 330 120 420 {}
N 120 310 120 330 {}
N 120 480 120 590 {}
N 120 140 120 250 {}
N 500 480 500 590 {}
N 500 140 500 250 {}
N 40 620 80 620 {}
N 540 620 580 620 {}
N 310 820 310 840 {}
N 120 820 120 840 {}
N 500 70 500 80 {}
N 120 70 120 80 {}
C {n2s_iopin.sym} 420 430 0 0 {name=n2s_p6 lab=vbiasn sim_pinnumber=1}
C {n2s_iopin.sym} 420 260 0 0 {name=n2s_p7 lab=vbiasp1 sim_pinnumber=2}
C {n2s_iopin.sym} 420 90 0 0 {name=n2s_p8 lab=vbiasp2 sim_pinnumber=3}
C {n2s_iopin.sym} 580 620 0 1 {name=n2s_p9 lab=vinn sim_pinnumber=4}
C {n2s_iopin.sym} 40 620 0 0 {name=n2s_p10 lab=vinp sim_pinnumber=5}
C {n2s_iopin.sym} 160 330 0 1 {name=n2s_p11 lab=voutn sim_pinnumber=6}
C {n2s_iopin.sym} 540 330 0 1 {name=n2s_p12 lab=voutp sim_pinnumber=7}
C {n2s_iopin.sym} 230 770 0 0 {name=n2s_p5 lab=id sim_pinnumber=8}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=9}
C {n2s_gnd_pin.sym} 120 840 0 0 {name=n2s_p3 lab=0 sim_pinnumber=10}
C {n2s_pmos3.sym} 160 80 0 1 {name=m9 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_pmos3.sym} 460 80 0 0 {name=m10 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_pmos3.sym} 160 250 0 1 {name=m7 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=2 n2s_t3=""}
C {n2s_pmos3.sym} 460 250 0 0 {name=m8 body=vdd model=pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="pmos_rvt nfin=8" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos3.sym} 160 420 0 1 {name=m5 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=5" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos3.sym} 460 420 0 0 {name=m6 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=5" n2s_t2=nf=2 n2s_t3=""}
C {n2s_nmos3.sym} 80 590 0 0 {name=m3 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos3.sym} 540 590 0 1 {name=m4 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=12" n2s_t2=nf=6 n2s_t3=""}
C {n2s_nmos3.sym} 160 760 0 1 {name=m1 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_nmos3.sym} 270 760 0 0 {name=m2 body=0 model=nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin nf=@nf" n2s_t1="nmos_rvt nfin=8" n2s_t2=nf=4 n2s_t3=""}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r2 lab=vdd}
C {n2s_gnd.sym} 310 840 0 0 {name=n2s_r4 lab=0}
C {n2s_note.sym} -8 892 0 0 {name=n2s_t13 txt="nmos_rvt (nmos): w=270n l=20n
pmos_rvt (pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 310 720 0 0 {name=n2s_n14 lab=net10}
C {n2s_note_net.sym} 505 191 0 0 {name=n2s_t15 txt=net012}
C {n2s_note_net.sym} 505 531 0 0 {name=n2s_t16 txt=net014}
C {n2s_note_net.sym} 125 191 0 0 {name=n2s_t17 txt=net06}
C {n2s_note_net.sym} 125 531 0 0 {name=n2s_t18 txt=net8}
C {n2s_code.sym} -10 1010 0 0 {name=n2s_cards only_toplevel=false value=".param no_of_fin=10"}
