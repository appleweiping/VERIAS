v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 620 600 710 {}
N 440 710 600 710 {}
N 440 710 440 720 {}
N 280 710 440 710 {}
N 280 620 280 710 {}
N 20 400 90 400 {}
N 90 390 90 400 {}
N 90 390 120 390 {}
N 120 390 120 400 {}
N 280 300 280 390 {}
N 280 390 280 400 {}
N 120 390 280 390 {}
N 480 750 810 750 {}
N 600 390 760 390 {}
N 600 300 600 390 {}
N 600 390 600 400 {}
N 760 390 760 400 {}
N 760 390 790 390 {}
N 790 390 790 400 {}
N 790 400 810 400 {}
N 320 110 560 110 {}
N 320 270 560 270 {}
N 320 430 560 430 {}
N 20 590 240 590 {}
N 640 590 810 590 {}
N 160 750 170 750 {}
N 170 710 170 750 {}
N 120 710 170 710 {}
N 110 710 120 710 {}
N 110 710 110 720 {}
N 20 720 110 720 {}
N 120 710 120 720 {}
N 280 140 280 230 {}
N 270 270 280 270 {}
N 270 230 270 270 {}
N 270 230 280 230 {}
N 280 230 280 240 {}
N 600 140 600 230 {}
N 600 230 600 240 {}
N 600 230 610 230 {}
N 610 230 610 270 {}
N 600 270 610 270 {}
N 280 460 280 560 {}
N 600 460 600 560 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 440 780 440 790 {}
N 120 780 120 790 {}
N 760 460 760 470 {}
N 120 460 120 470 {}
C {n2s_ipin.sym} 810 750 0 1 {name=n2s_p8 lab=vbiasnd sim_pinnumber=1}
C {n2s_ipin.sym} 810 590 0 1 {name=n2s_p9 lab=vinn sim_pinnumber=2}
C {n2s_ipin.sym} 20 590 0 0 {name=n2s_p10 lab=vinp sim_pinnumber=3}
C {n2s_opin.sym} 20 400 0 0 {name=n2s_p11 lab=voutn sim_pinnumber=4}
C {n2s_opin.sym} 810 400 0 1 {name=n2s_p12 lab=voutp sim_pinnumber=5}
C {n2s_iopin.sym} 20 720 0 0 {name=n2s_p7 lab=D1 sim_pinnumber=6}
C {n2s_pmos3.sym} 320 80 0 1 {name=m1 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=m2 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 320 240 0 1 {name=m6 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 560 240 0 0 {name=m7 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 400 0 0 {name=c3 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 1 {name=m9 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 0 {name=m8 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 770 400 0 1 {name=c2 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 560 0 0 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 560 0 1 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 720 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 720 0 1 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=50 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=50 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_gnd.sym} 120 470 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 760 470 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 120 790 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 440 790 0 0 {name=n2s_r6 lab=0}
C {n2s_note.sym} -38 842 0 0 {name=n2s_t13 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 600 230 0 0 {name=n2s_n14 lab=net012}
C {n2s_lab.sym} 280 230 0 0 {name=n2s_n15 lab=net06}
C {n2s_lab.sym} 440 710 0 0 {name=n2s_n16 lab=net10}
C {n2s_note_net.sym} 423 417 0 0 {name=n2s_t17 txt=vbiasn}
C {n2s_note_net.sym} 423 257 0 0 {name=n2s_t18 txt=vbiasp}
C {n2s_note_net.sym} 420 97 0 0 {name=n2s_t19 txt=vbiasp1}
C {n2s_note_net.sym} 605 506 0 0 {name=n2s_t20 txt=net014}
C {n2s_note_net.sym} 285 506 0 0 {name=n2s_t21 txt=net8}
C {n2s_code.sym} -40 960 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
