v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 570 700 590 700 {}
N 470 700 490 700 {}
N 10 700 30 700 {}
N 60 540 60 560 {}
N 400 590 520 590 {}
N 280 590 400 590 {}
N 400 510 520 510 {}
N 280 510 400 510 {}
N 400 510 400 590 {}
N 400 590 400 670 {}
N 120 670 400 670 {}
N 120 590 120 670 {}
N 100 590 120 590 {}
N 120 510 120 590 {}
N 100 510 120 510 {}
N 120 460 120 510 {}
N 60 460 120 460 {}
N 60 460 60 480 {}
N 10 460 60 460 {}
N 490 450 560 450 {}
N 350 450 430 450 {}
N 350 440 350 450 {}
N 390 410 410 410 {}
N 350 370 350 380 {}
N 330 370 350 370 {}
N 240 370 270 370 {}
N 490 340 560 340 {}
N 350 340 430 340 {}
N 350 330 350 340 {}
N 390 300 410 300 {}
N 350 260 350 270 {}
N 330 260 350 260 {}
N 240 260 270 260 {}
N 560 540 560 560 {}
N 620 240 620 260 {}
N 560 170 620 170 {}
N 620 170 620 180 {}
N 560 450 560 480 {}
N 560 340 560 450 {}
N 560 170 560 340 {}
N 560 160 560 170 {}
N 680 170 700 170 {}
N 660 210 680 210 {}
N 680 170 680 210 {}
N 680 130 680 170 {}
N 600 130 680 130 {}
N 240 540 240 560 {}
N 240 370 240 480 {}
N 240 260 240 370 {}
N 240 240 240 260 {}
N 10 170 180 170 {}
N 180 210 200 210 {}
N 180 170 180 210 {}
N 180 130 180 170 {}
N 180 130 200 130 {}
N 240 160 240 180 {}
N 560 90 700 90 {}
N 560 90 560 100 {}
N 560 80 560 90 {}
N 10 90 240 90 {}
N 240 90 240 100 {}
N 240 80 240 90 {}
N 240 20 560 20 {}
N 10 20 240 20 {}
C {n2s_iopin.sym} 10 460 0 0 {name=n2s_p8 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 470 700 0 0 {name=n2s_p12 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 570 700 0 0 {name=n2s_p13 lab=s1 sim_pinnumber=3}
C {n2s_iopin.sym} 10 170 0 0 {name=n2s_p7 lab=vin1 sim_pinnumber=4}
C {n2s_iopin.sym} 700 170 0 1 {name=n2s_p11 lab=vin2 sim_pinnumber=5}
C {n2s_iopin.sym} 10 90 0 0 {name=n2s_p6 lab=vout1 sim_pinnumber=6}
C {n2s_iopin.sym} 700 90 0 1 {name=n2s_p10 lab=vout2 sim_pinnumber=7}
C {n2s_iopin.sym} 10 20 0 0 {name=n2s_p5 lab=vps sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 60 620 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=9}
C {n2s_res_v.sym} 230 20 0 0 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 550 20 0 0 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 100 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 180 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 480 0 1 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 560 0 1 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 100 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 660 180 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 480 0 0 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 560 0 0 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 480 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 560 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 270 250 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 390 270 0 1 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 430 330 0 0 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 270 360 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 390 380 0 1 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 430 440 0 0 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 240 620 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 560 620 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 30 700 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_lab.sym} 10 700 0 0 {name=n2s_n9 lab=vgnd}
C {n2s_lab.sym} 410 300 0 0 {name=n2s_n14 lab=s0}
C {n2s_lab.sym} 410 410 0 0 {name=n2s_n15 lab=s1}
C {n2s_lab.sym} 490 700 0 0 {name=n2s_n16 lab=s0}
C {n2s_lab.sym} 590 700 0 0 {name=n2s_n17 lab=s1}
C {n2s_lab.sym} 620 260 0 0 {name=n2s_n18 lab=n4}
