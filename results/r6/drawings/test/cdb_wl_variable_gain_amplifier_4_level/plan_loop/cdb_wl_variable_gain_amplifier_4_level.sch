v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 140 440 150 {}
N 40 140 390 140 {}
N 390 140 390 150 {}
N 390 150 440 150 {}
N 440 150 2040 150 {}
N 2040 140 2040 150 {}
N 1080 170 1720 170 {}
N 1720 170 1720 240 {}
N 1080 170 1080 240 {}
N 40 80 420 80 {}
N 420 70 420 80 {}
N 420 70 440 70 {}
N 440 70 440 80 {}
N 420 80 420 170 {}
N 440 230 440 240 {}
N 420 230 440 230 {}
N 420 170 420 230 {}
N 420 170 1080 170 {}
N 1650 270 1650 430 {}
N 1650 430 1680 430 {}
N 40 270 380 270 {}
N 1480 270 1650 270 {}
N 1480 190 1480 270 {}
N 1030 190 1480 190 {}
N 390 270 400 270 {}
N 390 190 1030 190 {}
N 390 190 390 270 {}
N 380 270 390 270 {}
N 1030 190 1030 270 {}
N 1030 270 1040 270 {}
N 1030 430 1040 430 {}
N 1030 270 1030 430 {}
N 1650 270 1680 270 {}
N 380 270 380 430 {}
N 380 430 400 430 {}
N 2040 70 2040 80 {}
N 2040 70 2070 70 {}
N 2070 70 2070 220 {}
N 2040 220 2070 220 {}
N 2040 220 2040 240 {}
N 2070 220 2100 220 {}
N 2100 220 2100 240 {}
N 2100 240 2120 240 {}
N 2040 210 2040 220 {}
N 1400 210 2040 210 {}
N 1400 210 1400 240 {}
N 760 210 760 240 {}
N 760 210 1400 210 {}
N 800 430 820 430 {}
N 820 430 1010 430 {}
N 1010 370 1010 430 {}
N 1010 370 1450 370 {}
N 2090 430 2120 430 {}
N 1450 370 1450 430 {}
N 1440 430 1450 430 {}
N 2080 430 2090 430 {}
N 1440 270 1450 270 {}
N 1450 270 1450 360 {}
N 1450 360 1450 370 {}
N 2090 360 2090 430 {}
N 2080 270 2090 270 {}
N 2090 270 2090 360 {}
N 1450 360 2090 360 {}
N 820 270 820 430 {}
N 800 270 820 270 {}
N 440 470 440 870 {}
N 440 870 600 870 {}
N 600 870 600 880 {}
N 440 470 760 470 {}
N 760 460 760 470 {}
N 440 460 440 470 {}
N 1080 460 1080 550 {}
N 1080 550 1240 550 {}
N 1240 550 1400 550 {}
N 1400 460 1400 550 {}
N 1240 550 1240 560 {}
N 1720 550 1880 550 {}
N 1720 460 1720 550 {}
N 1880 550 2040 550 {}
N 2040 460 2040 550 {}
N 1880 550 1880 560 {}
N 1240 780 1240 880 {}
N 1240 620 1240 720 {}
N 1400 300 1400 400 {}
N 1080 300 1080 400 {}
N 120 940 120 1040 {}
N 600 940 600 1040 {}
N 760 300 760 400 {}
N 1880 940 1880 1040 {}
N 1880 780 1880 880 {}
N 1880 620 1880 720 {}
N 2040 300 2040 400 {}
N 1720 300 1720 400 {}
N 1240 940 1240 1040 {}
N 440 300 440 400 {}
N 120 870 120 880 {}
N 100 870 120 870 {}
N 100 870 100 880 {}
N 80 880 100 880 {}
N 1920 590 1960 590 {}
N 1280 590 1320 590 {}
N 1920 1070 1930 1070 {}
N 1280 1070 1290 1070 {}
N 640 1070 650 1070 {}
N 160 1070 170 1070 {}
N 1920 910 1930 910 {}
N 1280 910 1290 910 {}
N 640 910 650 910 {}
N 160 910 170 910 {}
N 1880 1100 1880 1110 {}
N 1240 1100 1240 1110 {}
N 600 1100 600 1110 {}
N 120 1100 120 1110 {}
N 1920 750 1930 750 {}
N 1280 750 1290 750 {}
C {n2s_ipin.sym} 80 880 0 0 {name=p14 lab=vmirror sim_pinnumber=1}
C {n2s_ipin.sym} 1320 590 0 1 {name=p10 lab=s0 sim_pinnumber=2}
C {n2s_ipin.sym} 1960 590 0 1 {name=p12 lab=s1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 270 0 0 {name=p5 lab=vin1 sim_pinnumber=4}
C {n2s_ipin.sym} 2120 430 0 1 {name=p6 lab=vin2 sim_pinnumber=5}
C {n2s_opin.sym} 40 80 0 0 {name=p7 lab=vout1 sim_pinnumber=6}
C {n2s_opin.sym} 2120 240 0 1 {name=p8 lab=vout2 sim_pinnumber=7}
C {n2s_iopin.sym} 40 140 0 0 {name=p9 lab=vps sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 120 1110 0 0 {name=p1 lab=vgnd sim_pinnumber=9}
C {n2s_res_v_fv.sym} 430 80 0 0 {name=R1 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 2050 80 0 1 {name=R0 model=resistor r=318 format="@name @@p @@n @model r=@r" n2s_t1=318 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 240 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 240 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 240 0 0 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 240 0 1 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1680 240 0 0 {name=MN16 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2080 240 0 1 {name=MN18 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 400 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 400 0 0 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 400 0 1 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1680 400 0 0 {name=MN17 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2080 400 0 1 {name=MN19 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 560 0 1 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1920 560 0 1 {name=MN20 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 720 0 1 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1920 720 0 1 {name=MN21 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=3 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 880 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 880 0 1 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 880 0 1 {name=MN14 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1920 880 0 1 {name=MN22 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 1040 0 1 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 1040 0 1 {name=MN15 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1920 1040 0 1 {name=MN23 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 600 1110 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 1240 1110 0 0 {name=r3 lab=vgnd}
C {n2s_gnd_named.sym} 1880 1110 0 0 {name=r4 lab=vgnd}
C {n2s_lab.sym} 1290 750 0 0 {name=n11 lab=s0}
C {n2s_lab.sym} 1930 750 0 0 {name=n13 lab=s1}
C {n2s_lab.sym} 170 910 0 0 {name=n15 lab=vmirror}
C {n2s_lab.sym} 650 910 0 0 {name=n16 lab=vmirror}
C {n2s_lab.sym} 1290 910 0 0 {name=n17 lab=vmirror}
C {n2s_lab.sym} 1930 910 0 0 {name=n18 lab=vmirror}
C {n2s_lab.sym} 170 1070 0 0 {name=n19 lab=vmirror}
C {n2s_lab.sym} 650 1070 0 0 {name=n20 lab=vmirror}
C {n2s_lab.sym} 1290 1070 0 0 {name=n21 lab=vmirror}
C {n2s_lab.sym} 1930 1070 0 0 {name=n22 lab=vmirror}
C {n2s_note.sym} -18 1182 0 0 {name=t23 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 1880 550 0 0 {name=n24 lab=n12}
C {n2s_lab.sym} 1240 550 0 0 {name=n25 lab=n7}
C {n2s_lab.sym} 440 470 0 0 {name=n26 lab=vcm}
C {n2s_note_net.sym} 445 346 0 0 {name=t27 txt=n1}
C {n2s_note_net.sym} 1245 986 0 0 {name=t28 txt=n10}
C {n2s_note_net.sym} 1725 371 0 0 {name=t29 txt=n11}
C {n2s_note_net.sym} 2045 371 0 0 {name=t30 txt=n13}
C {n2s_note_net.sym} 1885 666 0 0 {name=t31 txt=n14}
C {n2s_note_net.sym} 1885 826 0 0 {name=t32 txt=n15}
C {n2s_note_net.sym} 1885 986 0 0 {name=t33 txt=n16}
C {n2s_note_net.sym} 765 346 0 0 {name=t34 txt=n2}
C {n2s_note_net.sym} 605 986 0 0 {name=t35 txt=n3}
C {n2s_note_net.sym} 125 986 0 0 {name=t36 txt=n4}
C {n2s_note_net.sym} 1085 346 0 0 {name=t37 txt=n5}
C {n2s_note_net.sym} 1405 346 0 0 {name=t38 txt=n6}
C {n2s_note_net.sym} 1245 666 0 0 {name=t39 txt=n8}
C {n2s_note_net.sym} 1245 826 0 0 {name=t40 txt=n9}
