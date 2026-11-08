v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 490 120 490 {}
N 100 440 100 490 {}
N 40 440 100 440 {}
N 100 440 160 440 {}
N 160 440 160 460 {}
N 200 490 220 490 {}
N 200 430 200 490 {}
N 200 430 260 430 {}
N 260 430 260 460 {}
N 260 400 260 430 {}
N 200 370 220 370 {}
N 200 320 200 370 {}
N 40 320 200 320 {}
N 200 320 260 320 {}
N 260 320 260 340 {}
N 100 250 100 300 {}
N 100 250 120 250 {}
N 40 300 100 300 {}
N 100 300 160 300 {}
N 160 280 160 300 {}
N 160 200 180 200 {}
N 180 200 180 250 {}
N 160 250 180 250 {}
N 100 180 160 180 {}
N 100 130 100 180 {}
N 100 130 120 130 {}
N 160 200 160 220 {}
N 160 180 160 200 {}
N 160 160 160 180 {}
N 880 450 880 490 {}
N 880 490 900 490 {}
N 880 330 880 370 {}
N 880 370 900 370 {}
N 880 210 880 250 {}
N 880 250 900 250 {}
N 940 400 940 460 {}
N 940 310 1020 310 {}
N 940 310 940 340 {}
N 940 280 940 310 {}
N 940 200 960 200 {}
N 960 200 960 250 {}
N 940 250 960 250 {}
N 940 200 940 220 {}
N 940 160 940 200 {}
N 600 450 600 490 {}
N 600 490 620 490 {}
N 660 430 660 460 {}
N 700 400 700 430 {}
N 660 430 700 430 {}
N 620 430 660 430 {}
N 620 400 620 430 {}
N 800 370 800 600 {}
N 740 370 800 370 {}
N 800 130 900 130 {}
N 740 130 800 130 {}
N 800 130 800 310 {}
N 700 310 800 310 {}
N 700 310 700 340 {}
N 700 280 700 310 {}
N 680 200 700 200 {}
N 680 200 680 250 {}
N 680 250 700 250 {}
N 700 200 700 220 {}
N 700 160 700 200 {}
N 560 210 560 250 {}
N 560 250 580 250 {}
N 560 370 560 600 {}
N 560 370 580 370 {}
N 520 130 580 130 {}
N 420 130 520 130 {}
N 520 130 520 310 {}
N 520 310 620 310 {}
N 620 310 620 340 {}
N 620 280 620 310 {}
N 620 200 640 200 {}
N 640 200 640 250 {}
N 620 250 640 250 {}
N 620 200 620 220 {}
N 620 160 620 200 {}
N 420 490 480 490 {}
N 480 490 480 540 {}
N 480 310 480 490 {}
N 380 310 480 310 {}
N 380 400 380 460 {}
N 380 310 380 340 {}
N 380 280 380 310 {}
N 360 200 380 200 {}
N 360 200 360 250 {}
N 360 250 380 250 {}
N 380 200 380 220 {}
N 380 160 380 200 {}
N 940 520 940 540 {}
N 660 520 660 540 {}
N 380 520 380 540 {}
N 260 520 260 540 {}
N 160 520 160 540 {}
N 940 80 940 100 {}
N 700 80 700 100 {}
N 620 80 620 100 {}
N 380 80 380 100 {}
N 160 80 160 100 {}
C {n2s_iopin.sym} 560 600 0 0 {name=n2s_p14 lab=vinn sim_pinnumber=1}
C {n2s_iopin.sym} 800 600 0 1 {name=n2s_p15 lab=vinp sim_pinnumber=2}
C {n2s_iopin.sym} 1020 310 0 1 {name=n2s_p16 lab=voutp sim_pinnumber=3}
C {n2s_iopin.sym} 40 440 0 0 {name=n2s_p13 lab=net17 sim_pinnumber=4}
C {n2s_iopin.sym} 40 320 0 0 {name=n2s_p12 lab=vbiasn sim_pinnumber=5}
C {n2s_iopin.sym} 40 300 0 0 {name=n2s_p11 lab=vbiasp sim_pinnumber=6}
C {n2s_pmos3.sym} 420 100 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 420 220 0 1 {name=m22 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 340 0 1 {name=m24 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 460 0 1 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 580 100 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 580 220 0 0 {name=m26 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 580 340 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 620 460 0 0 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 740 100 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 740 220 0 1 {name=m27 model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 740 340 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 900 100 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 900 220 0 0 {name=m23 model=pmos w=27e-9 l=20e-9 nfin=120 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 900 340 0 0 {name=m25 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 900 460 0 0 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=30 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 120 100 0 0 {name=m1pup body=vdd! model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 120 220 0 0 {name=m1pdown model=pmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @@b @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 120 460 0 0 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=15 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 340 0 0 {name=m1nup body=0 model=nmos w=270e-9 l=20e-9 nfin=3 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 460 0 0 {name=m1ndown body=0 model=nmos w=270e-9 l=20e-9 nfin=5 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 160 80 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 380 80 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 620 80 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 700 80 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 940 80 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_gnd.sym} 160 540 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 260 540 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 380 540 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 660 540 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 940 540 0 0 {name=n2s_r10 lab=0}
C {n2s_lab.sym} 420 250 0 0 {name=n2s_n17 lab=vbiasp}
C {n2s_lab.sym} 560 210 0 0 {name=n2s_n18 lab=vbiasp}
C {n2s_lab.sym} 740 250 0 0 {name=n2s_n19 lab=vbiasp}
C {n2s_lab.sym} 880 210 0 0 {name=n2s_n20 lab=vbiasp}
C {n2s_lab.sym} 420 370 0 0 {name=n2s_n21 lab=vbiasn}
C {n2s_lab.sym} 880 330 0 0 {name=n2s_n22 lab=vbiasn}
C {n2s_lab.sym} 880 450 0 0 {name=n2s_n23 lab=vbiasnd}
C {n2s_lab.sym} 480 540 0 0 {name=n2s_n24 lab=vbiasnd}
C {n2s_lab.sym} 600 450 0 0 {name=n2s_n25 lab=net17}
C {n2s_code.sym} 30 635 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
