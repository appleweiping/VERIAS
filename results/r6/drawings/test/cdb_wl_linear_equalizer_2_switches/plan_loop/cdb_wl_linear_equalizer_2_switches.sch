v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2520 300 2560 300 {}
N 2520 300 2520 320 {}
N 750 110 790 110 {}
N 650 110 690 110 {}
N 120 790 120 800 {}
N 100 790 120 790 {}
N 100 790 100 800 {}
N 80 800 100 800 {}
N 2560 590 2600 590 {}
N 640 350 680 350 {}
N 1540 830 1580 830 {}
N 1540 590 1580 590 {}
N 2550 110 2560 110 {}
N 2480 110 2490 110 {}
N 720 310 720 320 {}
N 2560 1070 2570 1070 {}
N 670 1070 680 1070 {}
N 160 1070 170 1070 {}
N 2560 830 2570 830 {}
N 670 830 680 830 {}
N 160 830 170 830 {}
N 2560 350 2570 350 {}
N 670 590 680 590 {}
N 2520 1100 2520 1110 {}
N 720 1100 720 1110 {}
N 120 1100 120 1110 {}
N 120 1030 120 1040 {}
N 120 860 120 870 {}
N 2520 1030 2520 1040 {}
N 2520 860 2520 870 {}
N 720 1030 720 1040 {}
N 720 860 720 870 {}
N 2520 620 2520 630 {}
N 1950 830 1960 830 {}
N 1620 860 1620 870 {}
N 1950 590 1960 590 {}
N 1620 620 1620 630 {}
N 2520 790 2520 800 {}
N 1880 830 1890 830 {}
N 2520 550 2520 560 {}
N 1880 590 1890 590 {}
N 2520 380 2520 390 {}
N 1620 790 1620 800 {}
N 1350 830 1360 830 {}
N 1620 550 1620 560 {}
N 1350 590 1360 590 {}
N 1280 830 1290 830 {}
N 720 790 720 800 {}
N 1280 590 1290 590 {}
N 720 620 720 630 {}
N 720 550 720 560 {}
N 720 380 720 390 {}
C {n2s_ipin.sym} 80 800 0 0 {name=p36 lab=vmirror sim_pinnumber=1}
C {n2s_ipin.sym} 1540 590 0 0 {name=p30 lab=s0 sim_pinnumber=2}
C {n2s_ipin.sym} 1540 830 0 0 {name=p31 lab=s1 sim_pinnumber=3}
C {n2s_ipin.sym} 640 350 0 0 {name=p32 lab=vin1 sim_pinnumber=4}
C {n2s_ipin.sym} 2600 590 0 1 {name=p34 lab=vin2 sim_pinnumber=5}
C {n2s_opin.sym} 650 110 0 0 {name=p43 lab=vout1 sim_pinnumber=6}
C {n2s_opin.sym} 2560 300 0 1 {name=p45 lab=vout2 sim_pinnumber=7}
C {n2s_iopin.sym} 790 110 0 1 {name=p47 lab=vps sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 120 1110 0 0 {name=p1 lab=vgnd sim_pinnumber=9}
C {n2s_res_h.sym} 750 100 0 1 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 2550 100 0 1 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 320 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2560 320 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 560 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1290 580 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1580 560 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1950 580 0 1 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2560 560 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 800 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1290 820 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1580 800 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1950 820 0 1 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2560 800 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1040 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2560 1040 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 720 1110 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 2520 1110 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 720 390 0 0 {name=n4 lab=n1}
C {n2s_lab.sym} 720 550 0 0 {name=n5 lab=n1}
C {n2s_lab.sym} 720 630 0 0 {name=n6 lab=n2}
C {n2s_lab.sym} 1280 590 0 0 {name=n7 lab=n2}
C {n2s_lab.sym} 720 790 0 0 {name=n8 lab=n2}
C {n2s_lab.sym} 1280 830 0 0 {name=n9 lab=n2}
C {n2s_lab.sym} 1360 590 0 0 {name=n10 lab=n21}
C {n2s_lab.sym} 1620 550 0 0 {name=n11 lab=n21}
C {n2s_lab.sym} 1360 830 0 0 {name=n12 lab=n22}
C {n2s_lab.sym} 1620 790 0 0 {name=n13 lab=n22}
C {n2s_lab.sym} 2520 390 0 0 {name=n14 lab=n3}
C {n2s_lab.sym} 1880 590 0 0 {name=n15 lab=n3}
C {n2s_lab.sym} 2520 550 0 0 {name=n16 lab=n3}
C {n2s_lab.sym} 1880 830 0 0 {name=n17 lab=n3}
C {n2s_lab.sym} 2520 790 0 0 {name=n18 lab=n3}
C {n2s_lab.sym} 1620 630 0 0 {name=n19 lab=n31}
C {n2s_lab.sym} 1960 590 0 0 {name=n20 lab=n31}
C {n2s_lab.sym} 1620 870 0 0 {name=n21 lab=n32}
C {n2s_lab.sym} 1960 830 0 0 {name=n22 lab=n32}
C {n2s_lab.sym} 2520 630 0 0 {name=n23 lab=n4}
C {n2s_lab.sym} 720 870 0 0 {name=n24 lab=n5}
C {n2s_lab.sym} 720 1030 0 0 {name=n25 lab=n5}
C {n2s_lab.sym} 2520 870 0 0 {name=n26 lab=n6}
C {n2s_lab.sym} 2520 1030 0 0 {name=n27 lab=n6}
C {n2s_lab.sym} 120 870 0 0 {name=n28 lab=n7}
C {n2s_lab.sym} 120 1030 0 0 {name=n29 lab=n7}
C {n2s_lab.sym} 670 590 0 0 {name=n33 lab=vin1}
C {n2s_lab.sym} 2570 350 0 0 {name=n35 lab=vin2}
C {n2s_lab.sym} 170 830 0 0 {name=n37 lab=vmirror}
C {n2s_lab.sym} 670 830 0 0 {name=n38 lab=vmirror}
C {n2s_lab.sym} 2570 830 0 0 {name=n39 lab=vmirror}
C {n2s_lab.sym} 170 1070 0 0 {name=n40 lab=vmirror}
C {n2s_lab.sym} 670 1070 0 0 {name=n41 lab=vmirror}
C {n2s_lab.sym} 2570 1070 0 0 {name=n42 lab=vmirror}
C {n2s_lab.sym} 720 310 0 0 {name=n44 lab=vout1}
C {n2s_lab.sym} 2480 110 0 0 {name=n46 lab=vout2}
C {n2s_lab.sym} 2560 110 0 0 {name=n48 lab=vps}
C {n2s_note.sym} 12 1182 0 0 {name=t49 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
