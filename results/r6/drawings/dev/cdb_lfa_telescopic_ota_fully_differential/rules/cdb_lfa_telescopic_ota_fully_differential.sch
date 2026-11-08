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
N 530 110 560 110 {}
N 320 110 530 110 {}
N 520 90 530 90 {}
N 530 90 530 110 {}
N 320 430 530 430 {}
N 520 410 530 410 {}
N 530 410 530 430 {}
N 530 430 560 430 {}
N 280 320 320 320 {}
N 280 320 280 400 {}
N 280 300 280 320 {}
N 600 320 640 320 {}
N 600 300 600 320 {}
N 600 320 600 400 {}
N 600 140 600 230 {}
N 600 230 600 240 {}
N 590 230 600 230 {}
N 590 230 590 270 {}
N 590 270 600 270 {}
N 280 140 280 230 {}
N 270 270 280 270 {}
N 270 230 270 270 {}
N 270 230 280 230 {}
N 280 230 280 240 {}
N 40 750 60 750 {}
N 60 750 80 750 {}
N 60 700 60 750 {}
N 60 700 120 700 {}
N 120 700 120 720 {}
N 600 460 600 560 {}
N 280 460 280 560 {}
N 640 590 680 590 {}
N 200 590 240 590 {}
N 320 270 360 270 {}
N 360 750 400 750 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 640 270 650 270 {}
N 440 780 440 790 {}
N 120 780 120 790 {}
C {n2s_iopin.sym} 360 750 0 0 {name=n2s_p7 lab=vbiasnd sim_pinnumber=1}
C {n2s_iopin.sym} 520 410 0 0 {name=n2s_p6 lab=vbiasn sim_pinnumber=2}
C {n2s_iopin.sym} 360 270 0 1 {name=n2s_p13 lab=vbiasp2 sim_pinnumber=3}
C {n2s_iopin.sym} 520 90 0 0 {name=n2s_p8 lab=vbiasp1 sim_pinnumber=4}
C {n2s_iopin.sym} 200 590 0 0 {name=n2s_p9 lab=vinn sim_pinnumber=5}
C {n2s_iopin.sym} 680 590 0 1 {name=n2s_p10 lab=vinp sim_pinnumber=6}
C {n2s_iopin.sym} 640 320 0 1 {name=n2s_p11 lab=voutn sim_pinnumber=7}
C {n2s_iopin.sym} 320 320 0 1 {name=n2s_p12 lab=voutp sim_pinnumber=8}
C {n2s_iopin.sym} 40 750 0 0 {name=n2s_p5 lab=D1 sim_pinnumber=9}
C {n2s_pmos3.sym} 320 80 0 1 {name=m2 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=m1 body=vdd! model=pmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 320 240 0 1 {name=m7 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 640 240 0 1 {name=m6 model=pmos w=270e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=15 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 1 {name=m8 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 0 {name=m9 body=0 model=nmos w=270e-9 l=20e-9 nfin=25 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=25 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 560 0 0 {name=m3 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 560 0 1 {name=m0 body=0 model=nmos w=270e-9 l=20e-9 nfin=70 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=70 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 720 0 0 {name=m5 body=0 model=nmos w=270e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=10 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 720 0 0 {name=m4 body=0 model=nmos w=270e-9 l=20e-9 nfin=50 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1=nfin=50 n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_gnd.sym} 120 790 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 440 790 0 0 {name=n2s_r4 lab=0}
C {n2s_lab.sym} 650 270 0 0 {name=n2s_n14 lab=vbiasp2}
C {n2s_note.sym} 2 842 0 0 {name=n2s_t15 txt="(nmos): w=270n l=20n
(pmos): w=270n l=20n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 230 0 0 {name=n2s_n16 lab=net012}
C {n2s_lab.sym} 600 230 0 0 {name=n2s_n17 lab=net06}
C {n2s_lab.sym} 440 710 0 0 {name=n2s_n18 lab=net10}
C {n2s_note_net.sym} 285 506 0 0 {name=n2s_t19 txt=net014}
C {n2s_note_net.sym} 605 506 0 0 {name=n2s_t20 txt=net8}
C {n2s_code.sym} 0 960 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
