v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 700 60 710 {}
N 20 700 60 700 {}
N 20 660 40 660 {}
N 20 620 40 620 {}
N 20 580 40 580 {}
N 20 540 40 540 {}
N 380 820 400 820 {}
N 380 810 380 820 {}
N 320 780 320 820 {}
N 320 780 340 780 {}
N 380 720 380 750 {}
N 360 720 380 720 {}
N 380 690 400 690 {}
N 380 680 380 690 {}
N 320 650 320 690 {}
N 320 650 340 650 {}
N 380 590 380 620 {}
N 360 590 380 590 {}
N 380 560 400 560 {}
N 380 550 380 560 {}
N 320 520 320 560 {}
N 320 520 340 520 {}
N 380 460 380 490 {}
N 360 460 380 460 {}
N 380 430 400 430 {}
N 380 420 380 430 {}
N 320 390 320 430 {}
N 320 390 340 390 {}
N 380 330 380 360 {}
N 360 330 380 330 {}
N 120 430 200 430 {}
N 100 430 120 430 {}
N 120 370 200 370 {}
N 100 370 120 370 {}
N 60 320 60 340 {}
N 120 370 120 430 {}
N 120 320 120 370 {}
N 60 320 120 320 {}
N 20 320 60 320 {}
N 560 430 600 430 {}
N 120 430 120 860 {}
N 120 860 600 860 {}
N 600 430 600 860 {}
N 600 370 600 430 {}
N 560 370 600 370 {}
N 460 690 480 690 {}
N 460 560 480 560 {}
N 460 430 480 430 {}
N 460 820 480 820 {}
N 480 690 480 820 {}
N 480 560 480 690 {}
N 480 430 480 560 {}
N 480 330 480 430 {}
N 480 330 520 330 {}
N 640 300 640 320 {}
N 520 300 640 300 {}
N 520 330 520 340 {}
N 520 300 520 330 {}
N 520 260 520 300 {}
N 680 350 700 350 {}
N 700 230 700 350 {}
N 700 230 720 230 {}
N 560 230 700 230 {}
N 520 180 720 180 {}
N 520 180 520 200 {}
N 520 160 520 180 {}
N 280 590 300 590 {}
N 280 460 300 460 {}
N 280 720 300 720 {}
N 280 590 280 720 {}
N 280 460 280 590 {}
N 280 330 280 460 {}
N 280 330 300 330 {}
N 240 330 280 330 {}
N 240 330 240 340 {}
N 240 320 240 330 {}
N 180 290 200 290 {}
N 180 230 180 290 {}
N 180 230 200 230 {}
N 20 230 180 230 {}
N 20 180 240 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 520 80 520 100 {}
N 240 80 520 80 {}
N 240 80 240 100 {}
N 20 80 240 80 {}
C {n2s_iopin.sym} 20 320 0 0 {name=n2s_p8 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 20 540 0 0 {name=n2s_p9 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 20 580 0 0 {name=n2s_p10 lab=s1 sim_pinnumber=3}
C {n2s_iopin.sym} 20 620 0 0 {name=n2s_p11 lab=s2 sim_pinnumber=4}
C {n2s_iopin.sym} 20 660 0 0 {name=n2s_p12 lab=s3 sim_pinnumber=5}
C {n2s_iopin.sym} 20 230 0 0 {name=n2s_p7 lab=vin1 sim_pinnumber=6}
C {n2s_iopin.sym} 720 230 0 1 {name=n2s_p15 lab=vin2 sim_pinnumber=7}
C {n2s_iopin.sym} 20 180 0 0 {name=n2s_p6 lab=vout1 sim_pinnumber=8}
C {n2s_iopin.sym} 720 180 0 1 {name=n2s_p14 lab=vout2 sim_pinnumber=9}
C {n2s_iopin.sym} 20 80 0 0 {name=n2s_p5 lab=vps sim_pinnumber=10}
C {n2s_gnd_named_pin.sym} 240 460 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=11}
C {n2s_res_v.sym} 230 100 0 0 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 200 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 260 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 340 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 400 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 510 100 0 0 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 200 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 340 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 320 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 340 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 400 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 300 320 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 340 360 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 400 420 0 0 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 300 450 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 340 490 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 400 550 0 0 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 300 580 0 0 {name=Rs3 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 340 620 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 400 680 0 0 {name=Rs4 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 300 710 0 0 {name=Cs3 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 340 750 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 400 810 0 0 {name=Cs4 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 520 460 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 60 460 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 60 710 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_lab.sym} 20 700 0 0 {name=n2s_n13 lab=vgnd}
C {n2s_lab.sym} 320 430 0 0 {name=n2s_n16 lab=s0}
C {n2s_lab.sym} 320 560 0 0 {name=n2s_n17 lab=s1}
C {n2s_lab.sym} 320 690 0 0 {name=n2s_n18 lab=s2}
C {n2s_lab.sym} 320 820 0 0 {name=n2s_n19 lab=s3}
C {n2s_lab.sym} 40 540 0 0 {name=n2s_n20 lab=s0}
C {n2s_lab.sym} 40 580 0 0 {name=n2s_n21 lab=s1}
C {n2s_lab.sym} 40 620 0 0 {name=n2s_n22 lab=s2}
C {n2s_lab.sym} 40 660 0 0 {name=n2s_n23 lab=s3}
