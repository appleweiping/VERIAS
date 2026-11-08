v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1920 300 1960 300 {}
N 1920 300 1920 320 {}
N 750 110 790 110 {}
N 650 110 690 110 {}
N 120 790 120 800 {}
N 100 790 120 790 {}
N 100 790 100 800 {}
N 80 800 100 800 {}
N 1960 590 2000 590 {}
N 640 350 680 350 {}
N 1240 1310 1280 1310 {}
N 1240 1070 1280 1070 {}
N 1240 830 1280 830 {}
N 1240 590 1280 590 {}
N 1950 110 1960 110 {}
N 1880 110 1890 110 {}
N 720 310 720 320 {}
N 1960 1070 1970 1070 {}
N 670 1070 680 1070 {}
N 160 1070 170 1070 {}
N 1960 830 1970 830 {}
N 670 830 680 830 {}
N 160 830 170 830 {}
N 1960 350 1970 350 {}
N 670 590 680 590 {}
N 1920 1100 1920 1110 {}
N 720 1100 720 1110 {}
N 120 1100 120 1110 {}
N 120 1030 120 1040 {}
N 120 860 120 870 {}
N 1920 1030 1920 1040 {}
N 1920 860 1920 870 {}
N 720 1030 720 1040 {}
N 720 860 720 870 {}
N 1920 620 1920 630 {}
N 1650 1310 1660 1310 {}
N 1320 1340 1320 1350 {}
N 1650 1070 1660 1070 {}
N 1320 1100 1320 1110 {}
N 1650 830 1660 830 {}
N 1320 860 1320 870 {}
N 1650 590 1660 590 {}
N 1320 620 1320 630 {}
N 1580 1310 1590 1310 {}
N 1580 1070 1590 1070 {}
N 1920 790 1920 800 {}
N 1580 830 1590 830 {}
N 1920 550 1920 560 {}
N 1580 590 1590 590 {}
N 1920 380 1920 390 {}
N 1320 1270 1320 1280 {}
N 1050 1310 1060 1310 {}
N 1320 1030 1320 1040 {}
N 1050 1070 1060 1070 {}
N 1320 790 1320 800 {}
N 1050 830 1060 830 {}
N 1320 550 1320 560 {}
N 1050 590 1060 590 {}
N 980 1310 990 1310 {}
N 980 1070 990 1070 {}
N 980 830 990 830 {}
N 720 790 720 800 {}
N 980 590 990 590 {}
N 720 620 720 630 {}
N 720 550 720 560 {}
N 720 380 720 390 {}
C {n2s_ipin.sym} 80 800 0 0 {name=p50 lab=vmirror sim_pinnumber=1}
C {n2s_ipin.sym} 1240 590 0 0 {name=p42 lab=s0 sim_pinnumber=2}
C {n2s_ipin.sym} 1240 830 0 0 {name=p43 lab=s1 sim_pinnumber=3}
C {n2s_ipin.sym} 1240 1070 0 0 {name=p44 lab=s2 sim_pinnumber=4}
C {n2s_ipin.sym} 1240 1310 0 0 {name=p45 lab=s3 sim_pinnumber=5}
C {n2s_ipin.sym} 640 350 0 0 {name=p46 lab=vin1 sim_pinnumber=6}
C {n2s_ipin.sym} 2000 590 0 1 {name=p48 lab=vin2 sim_pinnumber=7}
C {n2s_opin.sym} 650 110 0 0 {name=p57 lab=vout1 sim_pinnumber=8}
C {n2s_opin.sym} 1960 300 0 1 {name=p59 lab=vout2 sim_pinnumber=9}
C {n2s_iopin.sym} 790 110 0 1 {name=p61 lab=vps sim_pinnumber=10}
C {n2s_gnd_named_pin.sym} 120 1110 0 0 {name=p1 lab=vgnd sim_pinnumber=11}
C {n2s_res_h.sym} 750 100 0 1 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1950 100 0 1 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 320 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1960 320 0 1 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 560 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 990 580 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1280 560 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1650 580 0 1 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1960 560 0 1 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 800 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 990 820 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1280 800 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1650 820 0 1 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1960 800 0 1 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1040 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 990 1060 0 0 {name=Rs3 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1280 1040 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1650 1060 0 1 {name=Rs4 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1960 1040 0 1 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 990 1300 0 0 {name=Cs3 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1280 1280 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1650 1300 0 1 {name=Cs4 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 720 1110 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 1920 1110 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 720 390 0 0 {name=n4 lab=n1}
C {n2s_lab.sym} 720 550 0 0 {name=n5 lab=n1}
C {n2s_lab.sym} 720 630 0 0 {name=n6 lab=n2}
C {n2s_lab.sym} 980 590 0 0 {name=n7 lab=n2}
C {n2s_lab.sym} 720 790 0 0 {name=n8 lab=n2}
C {n2s_lab.sym} 980 830 0 0 {name=n9 lab=n2}
C {n2s_lab.sym} 980 1070 0 0 {name=n10 lab=n2}
C {n2s_lab.sym} 980 1310 0 0 {name=n11 lab=n2}
C {n2s_lab.sym} 1060 590 0 0 {name=n12 lab=n21}
C {n2s_lab.sym} 1320 550 0 0 {name=n13 lab=n21}
C {n2s_lab.sym} 1060 830 0 0 {name=n14 lab=n22}
C {n2s_lab.sym} 1320 790 0 0 {name=n15 lab=n22}
C {n2s_lab.sym} 1060 1070 0 0 {name=n16 lab=n23}
C {n2s_lab.sym} 1320 1030 0 0 {name=n17 lab=n23}
C {n2s_lab.sym} 1060 1310 0 0 {name=n18 lab=n24}
C {n2s_lab.sym} 1320 1270 0 0 {name=n19 lab=n24}
C {n2s_lab.sym} 1920 390 0 0 {name=n20 lab=n3}
C {n2s_lab.sym} 1580 590 0 0 {name=n21 lab=n3}
C {n2s_lab.sym} 1920 550 0 0 {name=n22 lab=n3}
C {n2s_lab.sym} 1580 830 0 0 {name=n23 lab=n3}
C {n2s_lab.sym} 1920 790 0 0 {name=n24 lab=n3}
C {n2s_lab.sym} 1580 1070 0 0 {name=n25 lab=n3}
C {n2s_lab.sym} 1580 1310 0 0 {name=n26 lab=n3}
C {n2s_lab.sym} 1320 630 0 0 {name=n27 lab=n31}
C {n2s_lab.sym} 1660 590 0 0 {name=n28 lab=n31}
C {n2s_lab.sym} 1320 870 0 0 {name=n29 lab=n32}
C {n2s_lab.sym} 1660 830 0 0 {name=n30 lab=n32}
C {n2s_lab.sym} 1320 1110 0 0 {name=n31 lab=n33}
C {n2s_lab.sym} 1660 1070 0 0 {name=n32 lab=n33}
C {n2s_lab.sym} 1320 1350 0 0 {name=n33 lab=n34}
C {n2s_lab.sym} 1660 1310 0 0 {name=n34 lab=n34}
C {n2s_lab.sym} 1920 630 0 0 {name=n35 lab=n4}
C {n2s_lab.sym} 720 870 0 0 {name=n36 lab=n5}
C {n2s_lab.sym} 720 1030 0 0 {name=n37 lab=n5}
C {n2s_lab.sym} 1920 870 0 0 {name=n38 lab=n6}
C {n2s_lab.sym} 1920 1030 0 0 {name=n39 lab=n6}
C {n2s_lab.sym} 120 870 0 0 {name=n40 lab=n7}
C {n2s_lab.sym} 120 1030 0 0 {name=n41 lab=n7}
C {n2s_lab.sym} 670 590 0 0 {name=n47 lab=vin1}
C {n2s_lab.sym} 1970 350 0 0 {name=n49 lab=vin2}
C {n2s_lab.sym} 170 830 0 0 {name=n51 lab=vmirror}
C {n2s_lab.sym} 670 830 0 0 {name=n52 lab=vmirror}
C {n2s_lab.sym} 1970 830 0 0 {name=n53 lab=vmirror}
C {n2s_lab.sym} 170 1070 0 0 {name=n54 lab=vmirror}
C {n2s_lab.sym} 670 1070 0 0 {name=n55 lab=vmirror}
C {n2s_lab.sym} 1970 1070 0 0 {name=n56 lab=vmirror}
C {n2s_lab.sym} 720 310 0 0 {name=n58 lab=vout1}
C {n2s_lab.sym} 1880 110 0 0 {name=n60 lab=vout2}
C {n2s_lab.sym} 1960 110 0 0 {name=n62 lab=vps}
C {n2s_note.sym} 12 1392 0 0 {name=t63 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
