v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 900 70 900 {}
N 50 860 80 860 {}
N 50 820 80 820 {}
N 140 540 140 560 {}
N 140 460 140 480 {}
N 50 470 80 470 {}
N 80 430 100 430 {}
N 80 510 100 510 {}
N 580 780 920 780 {}
N 240 780 580 780 {}
N 80 780 240 780 {}
N 80 510 80 780 {}
N 80 470 80 510 {}
N 80 430 80 470 {}
N 80 380 80 430 {}
N 80 380 140 380 {}
N 140 380 140 400 {}
N 920 670 920 780 {}
N 920 590 920 670 {}
N 920 670 940 670 {}
N 920 590 940 590 {}
N 920 510 940 510 {}
N 920 430 940 430 {}
N 1100 290 1180 290 {}
N 1080 330 1100 330 {}
N 1100 290 1100 330 {}
N 1100 250 1100 290 {}
N 1080 250 1100 250 {}
N 820 290 860 290 {}
N 860 330 880 330 {}
N 860 290 860 330 {}
N 860 250 860 290 {}
N 860 250 880 250 {}
N 980 700 980 720 {}
N 980 620 980 640 {}
N 980 540 980 560 {}
N 980 460 980 480 {}
N 980 380 980 400 {}
N 1040 360 1040 380 {}
N 980 380 1040 380 {}
N 920 380 980 380 {}
N 920 360 920 380 {}
N 1040 280 1040 300 {}
N 920 280 920 300 {}
N 580 670 580 780 {}
N 580 590 580 670 {}
N 580 670 600 670 {}
N 580 590 600 590 {}
N 580 510 600 510 {}
N 580 430 600 430 {}
N 740 330 760 330 {}
N 760 250 760 330 {}
N 740 250 760 250 {}
N 480 290 520 290 {}
N 520 330 540 330 {}
N 520 290 520 330 {}
N 520 250 520 290 {}
N 520 250 540 250 {}
N 640 700 640 720 {}
N 640 620 640 640 {}
N 640 540 640 560 {}
N 640 460 640 480 {}
N 640 380 640 400 {}
N 700 360 700 380 {}
N 640 380 700 380 {}
N 580 380 640 380 {}
N 580 360 580 380 {}
N 700 280 700 300 {}
N 580 280 580 300 {}
N 240 510 240 780 {}
N 240 430 240 510 {}
N 240 510 260 510 {}
N 240 430 260 430 {}
N 50 290 180 290 {}
N 400 330 420 330 {}
N 420 250 420 330 {}
N 400 250 420 250 {}
N 180 330 200 330 {}
N 180 290 180 330 {}
N 180 250 180 290 {}
N 180 250 200 250 {}
N 300 540 300 560 {}
N 300 460 300 480 {}
N 300 380 300 400 {}
N 360 360 360 380 {}
N 300 380 360 380 {}
N 240 380 300 380 {}
N 240 360 240 380 {}
N 360 280 360 300 {}
N 240 280 240 300 {}
N 1140 120 1140 190 {}
N 1040 190 1040 220 {}
N 700 190 700 220 {}
N 1140 190 1180 190 {}
N 1040 190 1140 190 {}
N 700 190 1040 190 {}
N 360 190 700 190 {}
N 360 190 360 220 {}
N 580 160 580 220 {}
N 240 160 240 220 {}
N 140 120 140 160 {}
N 920 160 920 220 {}
N 580 160 920 160 {}
N 240 160 580 160 {}
N 140 160 240 160 {}
N 50 160 140 160 {}
N 140 40 140 60 {}
N 1140 40 1140 60 {}
N 140 40 1140 40 {}
N 50 40 140 40 {}
C {n2s_iopin.sym} 50 470 0 0 {name=n2s_p9 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 50 820 0 0 {name=n2s_p10 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 50 860 0 0 {name=n2s_p11 lab=s1 sim_pinnumber=3}
C {n2s_iopin.sym} 50 290 0 0 {name=n2s_p8 lab=vin1 sim_pinnumber=4}
C {n2s_iopin.sym} 1180 290 0 1 {name=n2s_p14 lab=vin2 sim_pinnumber=5}
C {n2s_iopin.sym} 50 160 0 0 {name=n2s_p7 lab=vout1 sim_pinnumber=6}
C {n2s_iopin.sym} 1180 190 0 1 {name=n2s_p13 lab=vout2 sim_pinnumber=7}
C {n2s_iopin.sym} 50 40 0 0 {name=n2s_p6 lab=vps sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 300 560 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=9}
C {n2s_res_v.sym} 130 60 0 0 {name=R1 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1130 60 0 0 {name=R0 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 220 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 300 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 300 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 400 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 480 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 220 0 0 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 300 0 0 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 740 220 0 1 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 740 300 0 1 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 400 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 480 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 560 0 0 {name=MN14 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 640 0 0 {name=MN15 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 220 0 0 {name=MN16 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 300 0 0 {name=MN17 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1080 220 0 1 {name=MN18 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1080 300 0 1 {name=MN19 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 940 400 0 0 {name=MN20 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 940 480 0 0 {name=MN21 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 940 560 0 0 {name=MN22 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 940 640 0 0 {name=MN23 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 400 0 0 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 480 0 0 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 640 720 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 980 720 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 140 560 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_gnd_named.sym} 70 900 0 0 {name=n2s_r5 lab=vgnd}
C {n2s_lab.sym} 50 900 0 0 {name=n2s_n12 lab=vgnd}
C {n2s_lab.sym} 420 290 0 0 {name=n2s_n15 lab=vin2}
C {n2s_lab.sym} 480 290 0 0 {name=n2s_n16 lab=vin1}
C {n2s_lab.sym} 760 290 0 0 {name=n2s_n17 lab=vin2}
C {n2s_lab.sym} 820 290 0 0 {name=n2s_n18 lab=vin1}
C {n2s_lab.sym} 580 430 0 0 {name=n2s_n19 lab=s0}
C {n2s_lab.sym} 580 510 0 0 {name=n2s_n20 lab=s0}
C {n2s_lab.sym} 920 430 0 0 {name=n2s_n21 lab=s1}
C {n2s_lab.sym} 920 510 0 0 {name=n2s_n22 lab=s1}
C {n2s_lab.sym} 80 820 0 0 {name=n2s_n23 lab=s0}
C {n2s_lab.sym} 80 860 0 0 {name=n2s_n24 lab=s1}
