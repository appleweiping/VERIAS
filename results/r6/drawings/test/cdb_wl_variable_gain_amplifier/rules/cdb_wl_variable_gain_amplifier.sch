v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 390 600 400 {}
N 600 390 680 390 {}
N 680 390 680 690 {}
N 600 690 680 690 {}
N 600 690 600 720 {}
N 440 70 440 80 {}
N 400 80 420 80 {}
N 420 70 420 80 {}
N 420 70 440 70 {}
N 600 70 600 390 {}
N 440 70 600 70 {}
N 440 230 440 240 {}
N 440 230 480 230 {}
N 480 230 480 380 {}
N 340 380 480 380 {}
N 280 700 280 720 {}
N 280 700 340 700 {}
N 340 380 340 700 {}
N 280 380 340 380 {}
N 240 380 280 380 {}
N 280 380 280 400 {}
N 550 750 560 750 {}
N 550 670 550 750 {}
N 550 670 650 670 {}
N 650 590 650 670 {}
N 550 430 550 490 {}
N 550 490 650 490 {}
N 650 490 650 590 {}
N 640 590 650 590 {}
N 520 430 550 430 {}
N 650 670 650 910 {}
N 640 910 650 910 {}
N 550 430 560 430 {}
N 230 430 230 590 {}
N 220 590 230 590 {}
N 220 590 220 750 {}
N 200 430 230 430 {}
N 220 750 220 910 {}
N 220 910 240 910 {}
N 230 430 240 430 {}
N 230 590 240 590 {}
N 220 750 240 750 {}
N 380 1070 380 1230 {}
N 380 1230 400 1230 {}
N 160 1070 210 1070 {}
N 160 1230 220 1230 {}
N 210 1070 220 1070 {}
N 220 1070 240 1070 {}
N 220 1070 220 1230 {}
N 200 1030 210 1030 {}
N 210 1030 210 1070 {}
N 380 1070 400 1070 {}
N 220 1230 240 1230 {}
N 210 1000 210 1030 {}
N 120 1000 120 1040 {}
N 120 1000 210 1000 {}
N 320 1070 380 1070 {}
N 320 1000 320 1070 {}
N 210 1000 320 1000 {}
N 280 940 280 990 {}
N 280 990 440 990 {}
N 440 990 440 1040 {}
N 440 990 600 990 {}
N 600 940 600 990 {}
N 440 670 440 720 {}
N 440 660 440 670 {}
N 440 660 600 660 {}
N 600 620 600 660 {}
N 280 670 440 670 {}
N 280 620 280 670 {}
N 410 150 410 310 {}
N 410 310 440 310 {}
N 440 300 440 310 {}
N 410 150 440 150 {}
N 440 140 440 150 {}
N 410 140 410 150 {}
N 400 140 410 140 {}
N 380 750 400 750 {}
N 380 750 380 910 {}
N 380 910 400 910 {}
N 360 750 380 750 {}
N 440 780 440 880 {}
N 600 460 600 560 {}
N 280 460 280 560 {}
N 120 1100 120 1200 {}
N 440 1100 440 1200 {}
N 600 780 600 880 {}
N 280 1100 280 1200 {}
N 280 780 280 880 {}
N 440 1260 440 1270 {}
N 280 1260 280 1270 {}
N 120 1260 120 1270 {}
N 280 1030 280 1040 {}
N 440 940 440 950 {}
C {n2s_iopin.sym} 200 1030 0 0 {name=p7 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 360 750 0 0 {name=p4 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 200 430 0 0 {name=p5 lab=vin1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 430 0 0 {name=p6 lab=vin2 sim_pinnumber=4}
C {n2s_iopin.sym} 240 380 0 0 {name=p8 lab=vout1 sim_pinnumber=5}
C {n2s_iopin.sym} 400 80 0 0 {name=p9 lab=vout2 sim_pinnumber=6}
C {n2s_iopin.sym} 400 140 0 0 {name=p10 lab=vps sim_pinnumber=7}
C {n2s_gnd_named_pin.sym} 120 1270 0 0 {name=p1 lab=vgnd sim_pinnumber=8}
C {n2s_res_v_fv.sym} 430 80 0 0 {name=R0 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 430 240 0 0 {name=R1 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 400 0 0 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 560 0 0 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 560 0 1 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 720 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 720 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 720 0 0 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 880 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 880 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 880 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 1040 0 0 {name=MN14 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 1040 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1200 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 1200 0 0 {name=MN15 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 1200 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 1270 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 440 1270 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 440 950 0 0 {name=n11 lab=n9}
C {n2s_lab.sym} 280 1030 0 0 {name=n12 lab=n9}
C {n2s_note.sym} 82 1342 0 0 {name=t13 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 440 670 0 0 {name=n14 lab=n7}
C {n2s_lab.sym} 440 990 0 0 {name=n15 lab=vcm}
C {n2s_note_net.sym} 285 826 0 0 {name=t16 txt=n1}
C {n2s_note_net.sym} 285 1146 0 0 {name=t17 txt=n10}
C {n2s_note_net.sym} 605 826 0 0 {name=t18 txt=n2}
C {n2s_note_net.sym} 445 1146 0 0 {name=t19 txt=n3}
C {n2s_note_net.sym} 125 1146 0 0 {name=t20 txt=n4}
C {n2s_note_net.sym} 285 506 0 0 {name=t21 txt=n5}
C {n2s_note_net.sym} 605 506 0 0 {name=t22 txt=n6}
C {n2s_note_net.sym} 445 826 0 0 {name=t23 txt=n8}
