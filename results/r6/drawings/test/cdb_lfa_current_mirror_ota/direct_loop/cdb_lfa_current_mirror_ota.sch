v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 330 640 560 {}
N 520 330 640 330 {}
N 160 330 160 560 {}
N 160 330 280 330 {}
N 300 450 300 560 {}
N 260 400 260 450 {}
N 200 400 260 400 {}
N 200 400 200 420 {}
N 300 450 360 450 {}
N 260 450 300 450 {}
N 240 450 260 450 {}
N 400 380 400 420 {}
N 480 360 480 380 {}
N 400 380 480 380 {}
N 320 380 400 380 {}
N 320 360 320 380 {}
N 660 450 660 540 {}
N 660 450 680 450 {}
N 720 330 780 330 {}
N 720 330 720 420 {}
N 720 260 720 330 {}
N 720 160 720 200 {}
N 120 450 140 450 {}
N 140 400 140 450 {}
N 80 400 140 400 {}
N 80 400 80 420 {}
N 80 260 80 400 {}
N 80 160 80 200 {}
N 480 190 480 300 {}
N 480 160 480 190 {}
N 480 190 560 190 {}
N 560 230 680 230 {}
N 560 190 560 230 {}
N 560 130 560 190 {}
N 560 130 680 130 {}
N 520 130 560 130 {}
N 320 190 320 300 {}
N 320 160 320 190 {}
N 240 190 320 190 {}
N 120 230 240 230 {}
N 240 190 240 230 {}
N 240 130 240 190 {}
N 240 130 280 130 {}
N 120 130 240 130 {}
C {n2s_iopin.sym} 160 560 0 0 {name=n2s_p9 lab=vinn sim_pinnumber=1}
C {n2s_iopin.sym} 640 560 0 0 {name=n2s_p11 lab=vinp sim_pinnumber=2}
C {n2s_iopin.sym} 780 330 0 1 {name=n2s_p12 lab=voutp sim_pinnumber=3}
C {n2s_iopin.sym} 300 560 0 0 {name=n2s_p10 lab=id sim_pinnumber=4}
C {n2s_pmos3.sym} 120 100 0 1 {name=m20 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 120 200 0 1 {name=m20s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 120 420 0 1 {name=m11 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 280 100 0 0 {name=m21 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 300 0 0 {name=m17 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 520 100 0 1 {name=m19 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=60 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 300 0 1 {name=m15 body=0 model=nmos w=27e-9 l=20e-9 nfin=28 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 420 0 0 {name=m16 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 420 0 1 {name=m14 body=0 model=nmos w=27e-9 l=20e-9 nfin=10 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 100 0 0 {name=m18 body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 200 0 0 {name=m18s body=vdd! model=pmos w=27e-9 l=20e-9 nfin=240 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 420 0 0 {name=m10 body=0 model=nmos w=27e-9 l=20e-9 nfin=24 format="@name @@d @@g @@s @body @model w=@w l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 80 100 0 0 {name=n2s_r1 lab=vdd!}
C {n2s_vdd.sym} 320 100 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 480 100 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 720 100 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_gnd.sym} 80 480 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 400 480 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 200 480 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 720 480 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 80 380 0 0 {name=n2s_n13 lab=vbiasnd}
C {n2s_lab.sym} 660 540 0 0 {name=n2s_n14 lab=vbiasnd}
C {n2s_lab.sym} 320 250 0 0 {name=n2s_n15 lab=net16}
C {n2s_lab.sym} 480 250 0 0 {name=n2s_n16 lab=net27}
C {n2s_lab.sym} 400 400 0 0 {name=n2s_n17 lab=net24}
C {n2s_lab.sym} 80 180 0 0 {name=n2s_n18 lab=m20stack}
C {n2s_lab.sym} 720 180 0 0 {name=n2s_n19 lab=m18stack}
C {n2s_code.sym} 70 595 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!"}
