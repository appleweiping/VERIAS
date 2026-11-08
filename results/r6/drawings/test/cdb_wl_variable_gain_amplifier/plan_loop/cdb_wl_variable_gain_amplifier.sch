v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 460 440 870 {}
N 440 870 1080 870 {}
N 1080 870 1080 880 {}
N 1720 460 1720 870 {}
N 1080 870 1720 870 {}
N 1560 70 1560 80 {}
N 600 70 1560 70 {}
N 40 80 570 80 {}
N 570 70 570 80 {}
N 570 70 600 70 {}
N 600 70 600 80 {}
N 490 270 700 270 {}
N 490 270 490 330 {}
N 390 330 490 330 {}
N 700 270 700 430 {}
N 700 430 720 430 {}
N 700 270 720 270 {}
N 40 270 390 270 {}
N 390 270 390 330 {}
N 390 270 400 270 {}
N 390 330 390 430 {}
N 390 430 400 430 {}
N 600 140 600 220 {}
N 600 220 760 220 {}
N 760 220 760 240 {}
N 600 220 600 230 {}
N 440 230 600 230 {}
N 40 240 380 240 {}
N 380 220 380 240 {}
N 380 220 440 220 {}
N 440 220 440 230 {}
N 440 230 440 240 {}
N 1400 460 1400 550 {}
N 1080 550 1400 550 {}
N 760 460 760 550 {}
N 760 550 1080 550 {}
N 1080 550 1080 560 {}
N 1670 370 1780 370 {}
N 1670 370 1670 430 {}
N 1460 430 1670 430 {}
N 1440 270 1460 270 {}
N 1460 270 1460 430 {}
N 1440 430 1460 430 {}
N 1780 270 1780 370 {}
N 1760 270 1780 270 {}
N 1760 430 1780 430 {}
N 1780 430 1800 430 {}
N 1780 370 1780 430 {}
N 1400 220 1400 240 {}
N 1400 220 1560 220 {}
N 1720 230 1720 240 {}
N 1780 240 1800 240 {}
N 1780 230 1780 240 {}
N 1720 230 1780 230 {}
N 1560 220 1560 230 {}
N 1560 230 1720 230 {}
N 1560 140 1560 220 {}
N 1080 1100 1080 1200 {}
N 1080 940 1080 1040 {}
N 1720 300 1720 400 {}
N 440 300 440 400 {}
N 120 1260 120 1360 {}
N 1080 620 1080 720 {}
N 1400 300 1400 400 {}
N 1080 1260 1080 1360 {}
N 760 300 760 400 {}
N 120 1190 120 1200 {}
N 100 1190 120 1190 {}
N 100 1190 100 1200 {}
N 80 1200 100 1200 {}
N 1120 910 1160 910 {}
N 1120 1390 1130 1390 {}
N 160 1390 170 1390 {}
N 1120 1230 1130 1230 {}
N 160 1230 170 1230 {}
N 1120 750 1130 750 {}
N 1120 590 1130 590 {}
N 1080 1420 1080 1430 {}
N 120 1420 120 1430 {}
N 1080 780 1080 790 {}
N 1120 1070 1130 1070 {}
C {n2s_ipin.sym} 80 1200 0 0 {name=p11 lab=vmirror sim_pinnumber=1}
C {n2s_ipin.sym} 1160 910 0 1 {name=p9 lab=s0 sim_pinnumber=2}
C {n2s_ipin.sym} 40 270 0 0 {name=p4 lab=vin1 sim_pinnumber=3}
C {n2s_ipin.sym} 1800 430 0 1 {name=p5 lab=vin2 sim_pinnumber=4}
C {n2s_opin.sym} 40 240 0 0 {name=p6 lab=vout1 sim_pinnumber=5}
C {n2s_opin.sym} 1800 240 0 1 {name=p7 lab=vout2 sim_pinnumber=6}
C {n2s_iopin.sym} 40 80 0 0 {name=p8 lab=vps sim_pinnumber=7}
C {n2s_gnd_named_pin.sym} 1080 790 0 0 {name=p1 lab=vgnd sim_pinnumber=8}
C {n2s_res_v.sym} 590 80 0 0 {name=R1 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1570 80 0 1 {name=R0 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 240 0 0 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 240 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 240 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1760 240 0 1 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 400 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 400 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1760 400 0 1 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 560 0 1 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 720 0 1 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 880 0 1 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 1040 0 1 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1200 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 1200 0 1 {name=MN14 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1360 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 1360 0 1 {name=MN15 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 120 1430 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 1080 1430 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 1130 1070 0 0 {name=n10 lab=s0}
C {n2s_lab.sym} 1130 590 0 0 {name=n12 lab=vmirror}
C {n2s_lab.sym} 1130 750 0 0 {name=n13 lab=vmirror}
C {n2s_lab.sym} 170 1230 0 0 {name=n14 lab=vmirror}
C {n2s_lab.sym} 1130 1230 0 0 {name=n15 lab=vmirror}
C {n2s_lab.sym} 170 1390 0 0 {name=n16 lab=vmirror}
C {n2s_lab.sym} 1130 1390 0 0 {name=n17 lab=vmirror}
C {n2s_note.sym} -18 1502 0 0 {name=t18 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 1080 870 0 0 {name=n19 lab=n7}
C {n2s_lab.sym} 1080 550 0 0 {name=n20 lab=vcm}
C {n2s_note_net.sym} 765 346 0 0 {name=t21 txt=n1}
C {n2s_note_net.sym} 1085 1306 0 0 {name=t22 txt=n10}
C {n2s_note_net.sym} 1405 346 0 0 {name=t23 txt=n2}
C {n2s_note_net.sym} 1085 666 0 0 {name=t24 txt=n3}
C {n2s_note_net.sym} 125 1306 0 0 {name=t25 txt=n4}
C {n2s_note_net.sym} 445 346 0 0 {name=t26 txt=n5}
C {n2s_note_net.sym} 1725 346 0 0 {name=t27 txt=n6}
C {n2s_note_net.sym} 1085 986 0 0 {name=t28 txt=n8}
C {n2s_note_net.sym} 1085 1146 0 0 {name=t29 txt=n9}
