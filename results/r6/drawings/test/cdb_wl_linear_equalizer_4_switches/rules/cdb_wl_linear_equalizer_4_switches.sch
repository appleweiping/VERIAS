v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1250 590 1290 590 {}
N 1350 830 1390 830 {}
N 1350 590 1390 590 {}
N 340 1310 380 1310 {}
N 1240 1070 1280 1070 {}
N 640 590 680 590 {}
N 940 110 980 110 {}
N 340 1070 380 1070 {}
N 340 110 380 110 {}
N 940 1070 980 1070 {}
N 1280 830 1290 830 {}
N 1320 1030 1320 1040 {}
N 720 550 720 560 {}
N 670 1550 680 1550 {}
N 370 1550 380 1550 {}
N 160 1550 170 1550 {}
N 670 1310 680 1310 {}
N 160 1310 170 1310 {}
N 120 1270 120 1280 {}
N 1270 1310 1280 1310 {}
N 670 830 680 830 {}
N 720 1580 720 1590 {}
N 420 1580 420 1590 {}
N 120 1580 120 1590 {}
N 120 1510 120 1520 {}
N 120 1340 120 1350 {}
N 720 1510 720 1520 {}
N 720 1340 720 1350 {}
N 420 1510 420 1520 {}
N 420 1340 420 1350 {}
N 1320 1340 1320 1350 {}
N 1280 1550 1290 1550 {}
N 1020 140 1020 150 {}
N 680 1070 690 1070 {}
N 420 1100 420 1110 {}
N 680 1790 690 1790 {}
N 420 140 420 150 {}
N 980 1310 990 1310 {}
N 1020 1100 1020 1110 {}
N 750 1790 760 1790 {}
N 1350 1550 1360 1550 {}
N 1320 1270 1320 1280 {}
N 1050 1310 1060 1310 {}
N 720 1270 720 1280 {}
N 1320 1100 1320 1110 {}
N 750 1070 760 1070 {}
N 1320 310 1320 320 {}
N 1020 70 1020 80 {}
N 420 1030 420 1040 {}
N 420 790 420 800 {}
N 720 310 720 320 {}
N 420 70 420 80 {}
N 1020 1030 1020 1040 {}
N 1020 790 1020 800 {}
N 420 1270 420 1280 {}
N 1020 860 1020 870 {}
N 720 860 720 870 {}
N 420 860 420 870 {}
N 1320 380 1320 390 {}
N 720 380 720 390 {}
N 720 790 720 800 {}
N 720 620 720 630 {}
C {n2s_iopin.sym} 340 1310 0 0 {name=p50 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 940 1070 0 0 {name=p42 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 340 110 0 0 {name=p43 lab=s1 sim_pinnumber=3}
C {n2s_iopin.sym} 340 1070 0 0 {name=p44 lab=s2 sim_pinnumber=4}
C {n2s_iopin.sym} 940 110 0 0 {name=p45 lab=s3 sim_pinnumber=5}
C {n2s_iopin.sym} 640 590 0 0 {name=p46 lab=vin1 sim_pinnumber=6}
C {n2s_iopin.sym} 1240 1070 0 0 {name=p48 lab=vin2 sim_pinnumber=7}
C {n2s_iopin.sym} 1390 590 0 1 {name=p57 lab=vout1 sim_pinnumber=8}
C {n2s_iopin.sym} 1390 830 0 1 {name=p59 lab=vout2 sim_pinnumber=9}
C {n2s_iopin.sym} 1250 590 0 0 {name=p61 lab=vps sim_pinnumber=10}
C {n2s_gnd_named_pin.sym} 120 1590 0 0 {name=p1 lab=vgnd sim_pinnumber=11}
C {n2s_nmos3.sym} 380 80 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 80 0 0 {name=MN13 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 710 320 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1310 320 0 0 {name=Cs3 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 560 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1290 580 0 0 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 410 800 0 0 {name=Rs3 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1010 800 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1290 820 0 0 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1040 0 0 {name=MN12 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 690 1060 0 0 {name=Rs4 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 1040 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 1040 0 0 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1280 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1280 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1280 0 0 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 990 1300 0 0 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 1280 0 0 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1520 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1520 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1520 0 0 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1290 1540 0 0 {name=Cs4 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 690 1780 0 0 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 420 1590 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 720 1590 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 720 630 0 0 {name=n4 lab=n1}
C {n2s_lab.sym} 720 790 0 0 {name=n5 lab=n1}
C {n2s_lab.sym} 720 390 0 0 {name=n6 lab=n2}
C {n2s_lab.sym} 1320 390 0 0 {name=n7 lab=n2}
C {n2s_lab.sym} 420 870 0 0 {name=n8 lab=n2}
C {n2s_lab.sym} 720 870 0 0 {name=n9 lab=n2}
C {n2s_lab.sym} 1020 870 0 0 {name=n10 lab=n2}
C {n2s_lab.sym} 420 1270 0 0 {name=n11 lab=n2}
C {n2s_lab.sym} 1020 790 0 0 {name=n12 lab=n21}
C {n2s_lab.sym} 1020 1030 0 0 {name=n13 lab=n21}
C {n2s_lab.sym} 420 70 0 0 {name=n14 lab=n22}
C {n2s_lab.sym} 720 310 0 0 {name=n15 lab=n22}
C {n2s_lab.sym} 420 790 0 0 {name=n16 lab=n23}
C {n2s_lab.sym} 420 1030 0 0 {name=n17 lab=n23}
C {n2s_lab.sym} 1020 70 0 0 {name=n18 lab=n24}
C {n2s_lab.sym} 1320 310 0 0 {name=n19 lab=n24}
C {n2s_lab.sym} 760 1070 0 0 {name=n20 lab=n3}
C {n2s_lab.sym} 1320 1110 0 0 {name=n21 lab=n3}
C {n2s_lab.sym} 720 1270 0 0 {name=n22 lab=n3}
C {n2s_lab.sym} 1060 1310 0 0 {name=n23 lab=n3}
C {n2s_lab.sym} 1320 1270 0 0 {name=n24 lab=n3}
C {n2s_lab.sym} 1360 1550 0 0 {name=n25 lab=n3}
C {n2s_lab.sym} 760 1790 0 0 {name=n26 lab=n3}
C {n2s_lab.sym} 1020 1110 0 0 {name=n27 lab=n31}
C {n2s_lab.sym} 980 1310 0 0 {name=n28 lab=n31}
C {n2s_lab.sym} 420 150 0 0 {name=n29 lab=n32}
C {n2s_lab.sym} 680 1790 0 0 {name=n30 lab=n32}
C {n2s_lab.sym} 420 1110 0 0 {name=n31 lab=n33}
C {n2s_lab.sym} 680 1070 0 0 {name=n32 lab=n33}
C {n2s_lab.sym} 1020 150 0 0 {name=n33 lab=n34}
C {n2s_lab.sym} 1280 1550 0 0 {name=n34 lab=n34}
C {n2s_lab.sym} 1320 1350 0 0 {name=n35 lab=n4}
C {n2s_lab.sym} 420 1350 0 0 {name=n36 lab=n5}
C {n2s_lab.sym} 420 1510 0 0 {name=n37 lab=n5}
C {n2s_lab.sym} 720 1350 0 0 {name=n38 lab=n6}
C {n2s_lab.sym} 720 1510 0 0 {name=n39 lab=n6}
C {n2s_lab.sym} 120 1350 0 0 {name=n40 lab=n7}
C {n2s_lab.sym} 120 1510 0 0 {name=n41 lab=n7}
C {n2s_lab.sym} 670 830 0 0 {name=n47 lab=vin1}
C {n2s_lab.sym} 1270 1310 0 0 {name=n49 lab=vin2}
C {n2s_lab.sym} 120 1270 0 0 {name=n51 lab=vmirror}
C {n2s_lab.sym} 170 1310 0 0 {name=n52 lab=vmirror}
C {n2s_lab.sym} 670 1310 0 0 {name=n53 lab=vmirror}
C {n2s_lab.sym} 170 1550 0 0 {name=n54 lab=vmirror}
C {n2s_lab.sym} 370 1550 0 0 {name=n55 lab=vmirror}
C {n2s_lab.sym} 670 1550 0 0 {name=n56 lab=vmirror}
C {n2s_lab.sym} 720 550 0 0 {name=n58 lab=vout1}
C {n2s_lab.sym} 1320 1030 0 0 {name=n60 lab=vout2}
C {n2s_lab.sym} 1280 830 0 0 {name=n62 lab=vps}
C {n2s_note.sym} 82 1832 0 0 {name=t63 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
