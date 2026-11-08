v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 880 530 900 530 {}
N 620 730 640 730 {}
N 620 630 620 730 {}
N 620 630 640 630 {}
N 620 530 640 530 {}
N 620 430 620 530 {}
N 620 430 640 430 {}
N 300 530 320 530 {}
N 300 430 300 530 {}
N 300 430 320 430 {}
N 30 640 60 640 {}
N 300 530 300 590 {}
N 60 590 300 590 {}
N 60 530 60 590 {}
N 30 480 60 480 {}
N 60 430 80 430 {}
N 60 530 80 530 {}
N 60 480 60 530 {}
N 60 430 60 480 {}
N 60 380 60 430 {}
N 60 380 120 380 {}
N 120 380 120 400 {}
N 680 660 680 700 {}
N 680 560 680 600 {}
N 680 460 680 500 {}
N 120 460 120 500 {}
N 360 460 360 500 {}
N 680 380 680 400 {}
N 780 360 780 380 {}
N 680 380 780 380 {}
N 580 380 680 380 {}
N 580 360 580 380 {}
N 360 380 360 400 {}
N 460 360 460 380 {}
N 360 380 460 380 {}
N 260 380 360 380 {}
N 260 360 260 380 {}
N 780 260 780 300 {}
N 580 260 580 300 {}
N 460 260 460 300 {}
N 260 260 260 300 {}
N 520 330 520 800 {}
N 520 230 520 330 {}
N 520 330 540 330 {}
N 500 330 520 330 {}
N 520 230 540 230 {}
N 500 230 520 230 {}
N 820 330 840 330 {}
N 840 230 840 330 {}
N 820 230 840 230 {}
N 200 330 220 330 {}
N 200 230 200 330 {}
N 200 230 220 230 {}
N 30 230 200 230 {}
N 920 140 920 180 {}
N 580 180 580 200 {}
N 920 180 980 180 {}
N 580 180 920 180 {}
N 460 180 580 180 {}
N 460 180 460 200 {}
N 780 160 780 200 {}
N 260 160 780 160 {}
N 30 160 260 160 {}
N 260 160 260 200 {}
N 260 140 260 160 {}
N 260 60 260 80 {}
N 920 60 920 80 {}
N 260 60 920 60 {}
N 30 60 260 60 {}
C {n2s_iopin.sym} 30 480 0 0 {name=n2s_p8 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 900 530 0 1 {name=n2s_p11 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 30 230 0 0 {name=n2s_p7 lab=vin1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 800 0 0 {name=n2s_p10 lab=vin2 sim_pinnumber=4}
C {n2s_iopin.sym} 30 160 0 0 {name=n2s_p6 lab=vout1 sim_pinnumber=5}
C {n2s_iopin.sym} 980 180 0 1 {name=n2s_p12 lab=vout2 sim_pinnumber=6}
C {n2s_iopin.sym} 30 60 0 0 {name=n2s_p5 lab=vps sim_pinnumber=7}
C {n2s_gnd_named_pin.sym} 120 560 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=8}
C {n2s_res_v.sym} 250 80 0 0 {name=R1 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 80 0 0 {name=R0 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 200 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 300 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 500 200 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 500 300 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 500 0 0 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 200 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 300 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 820 200 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 820 300 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 400 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 500 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 600 0 0 {name=MN14 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 700 0 0 {name=MN15 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 360 560 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 680 760 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 60 640 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_lab.sym} 30 640 0 0 {name=n2s_n9 lab=vgnd}
C {n2s_lab.sym} 840 230 0 0 {name=n2s_n13 lab=vin1}
C {n2s_lab.sym} 620 680 0 0 {name=n2s_n14 lab=vmirror}
C {n2s_lab.sym} 620 430 0 0 {name=n2s_n15 lab=s0}
C {n2s_lab.sym} 880 530 0 0 {name=n2s_n16 lab=s0}
C {n2s_lab.sym} 260 280 0 0 {name=n2s_n17 lab=n1}
C {n2s_lab.sym} 460 280 0 0 {name=n2s_n18 lab=n2}
C {n2s_lab.sym} 360 480 0 0 {name=n2s_n19 lab=n3}
C {n2s_lab.sym} 120 480 0 0 {name=n2s_n20 lab=n4}
C {n2s_lab.sym} 780 280 0 0 {name=n2s_n21 lab=n5}
C {n2s_lab.sym} 580 280 0 0 {name=n2s_n22 lab=n6}
C {n2s_lab.sym} 630 380 0 0 {name=n2s_n23 lab=n7}
C {n2s_lab.sym} 680 480 0 0 {name=n2s_n24 lab=n8}
C {n2s_lab.sym} 680 580 0 0 {name=n2s_n25 lab=n9}
C {n2s_lab.sym} 680 680 0 0 {name=n2s_n26 lab=n10}
C {n2s_lab.sym} 410 380 0 0 {name=n2s_n27 lab=vcm}
