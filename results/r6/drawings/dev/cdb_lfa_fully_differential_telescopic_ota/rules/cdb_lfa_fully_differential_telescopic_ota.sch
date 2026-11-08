v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 300 390 320 {}
N 350 320 390 320 {}
N 390 390 390 400 {}
N 390 320 390 390 {}
N 390 390 530 390 {}
N 530 390 530 690 {}
N 390 690 530 690 {}
N 390 690 390 720 {}
N 230 680 230 720 {}
N 390 620 390 680 {}
N 230 680 390 680 {}
N 70 680 230 680 {}
N 70 620 70 680 {}
N 110 430 350 430 {}
N 390 140 390 230 {}
N 390 230 390 240 {}
N 390 230 400 230 {}
N 400 230 400 270 {}
N 390 270 400 270 {}
N 230 140 230 230 {}
N 220 270 230 270 {}
N 220 230 220 270 {}
N 220 230 230 230 {}
N 230 230 230 240 {}
N 120 730 150 730 {}
N 110 750 120 750 {}
N 120 730 120 750 {}
N 70 700 70 720 {}
N 70 700 120 700 {}
N 120 700 120 730 {}
N 390 460 390 560 {}
N 70 460 70 560 {}
N 270 110 350 110 {}
N 270 270 350 270 {}
N 280 710 310 710 {}
N 280 710 280 750 {}
N 270 750 280 750 {}
N 30 400 50 400 {}
N 50 390 50 400 {}
N 50 390 70 390 {}
N 70 390 70 400 {}
N 430 590 470 590 {}
N -10 590 30 590 {}
N 230 550 230 560 {}
N 230 300 230 310 {}
N 230 70 230 80 {}
N 390 70 390 80 {}
N 70 780 70 790 {}
N 230 780 230 790 {}
N 390 780 390 790 {}
N 230 620 230 630 {}
C {n2s_iopin.sym} 310 710 0 1 {name=n2s_p8 lab=vbiasnd sim_pinnumber=1}
C {n2s_iopin.sym} -10 590 0 0 {name=n2s_p9 lab=vinn sim_pinnumber=2}
C {n2s_iopin.sym} 470 590 0 1 {name=n2s_p10 lab=vinp sim_pinnumber=3}
C {n2s_iopin.sym} 350 320 0 0 {name=n2s_p11 lab=voutn sim_pinnumber=4}
C {n2s_iopin.sym} 30 400 0 0 {name=n2s_p12 lab=voutp sim_pinnumber=5}
C {n2s_iopin.sym} 150 730 0 1 {name=n2s_p7 lab=D1 sim_pinnumber=6}
C {n2s_pmos3.sym} 350 80 0 0 {name=m1 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 270 80 0 1 {name=m2 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 350 240 0 0 {name=m6 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 270 240 0 1 {name=m7 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 350 400 0 0 {name=m9 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 110 400 0 1 {name=m8 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 430 560 0 1 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 240 560 0 1 {name=c2 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 30 560 0 0 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 400 720 0 1 {name=c3 value=60e-15 format="@name @@p @@n @value" n2s_t1=60f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 270 720 0 1 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=50 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=50 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 110 720 0 1 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 390 70 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 230 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_gnd.sym} 230 630 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 390 790 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 230 790 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 70 790 0 0 {name=n2s_r6 lab=0}
C {n2s_lab.sym} 230 310 0 0 {name=n2s_n13 lab=voutp}
C {n2s_lab.sym} 230 550 0 0 {name=n2s_n14 lab=voutp}
C {n2s_note.sym} 252 842 0 0 {name=n2s_t15 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 230 230 0 0 {name=n2s_n16 lab=net012}
C {n2s_lab.sym} 390 230 0 0 {name=n2s_n17 lab=net06}
C {n2s_lab.sym} 230 680 0 0 {name=n2s_n18 lab=net10}
C {n2s_note_net.sym} 213 417 0 0 {name=n2s_t19 txt=vbiasn}
C {n2s_note_net.sym} 75 506 0 0 {name=n2s_t20 txt=net014}
C {n2s_note_net.sym} 395 506 0 0 {name=n2s_t21 txt=net8}
C {n2s_note_net.sym} 293 257 0 0 {name=n2s_t22 txt=vbiasp}
C {n2s_note_net.sym} 290 97 0 0 {name=n2s_t23 txt=vbiasp1}
C {n2s_code.sym} -20 960 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
