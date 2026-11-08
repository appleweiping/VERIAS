v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 950 350 990 350 {}
N 1050 350 1090 350 {}
N 650 350 690 350 {}
N 340 1070 380 1070 {}
N 940 590 980 590 {}
N 340 350 380 350 {}
N 640 110 680 110 {}
N 640 830 680 830 {}
N 750 350 760 350 {}
N 1020 550 1020 560 {}
N 420 310 420 320 {}
N 670 1310 680 1310 {}
N 370 1310 380 1310 {}
N 160 1310 170 1310 {}
N 670 1070 680 1070 {}
N 160 1070 170 1070 {}
N 120 1030 120 1040 {}
N 970 830 980 830 {}
N 370 590 380 590 {}
N 720 1340 720 1350 {}
N 420 1340 420 1350 {}
N 120 1340 120 1350 {}
N 120 1270 120 1280 {}
N 120 1100 120 1110 {}
N 720 1270 720 1280 {}
N 720 1100 720 1110 {}
N 420 1270 420 1280 {}
N 420 1100 420 1110 {}
N 1020 860 1020 870 {}
N 980 1070 990 1070 {}
N 720 140 720 150 {}
N 720 860 720 870 {}
N 680 590 690 590 {}
N 1050 1070 1060 1070 {}
N 720 1030 720 1040 {}
N 1020 790 1020 800 {}
N 1020 620 1020 630 {}
N 750 590 760 590 {}
N 1020 1270 1020 1280 {}
N 720 70 720 80 {}
N 720 790 720 800 {}
N 420 790 420 800 {}
N 1020 1340 1020 1350 {}
N 420 1030 420 1040 {}
N 420 860 420 870 {}
N 420 620 420 630 {}
N 420 550 420 560 {}
N 420 380 420 390 {}
C {n2s_iopin.sym} 340 1070 0 0 {name=p36 lab=vmirror sim_pinnumber=1}
C {n2s_iopin.sym} 640 830 0 0 {name=p30 lab=s0 sim_pinnumber=2}
C {n2s_iopin.sym} 640 110 0 0 {name=p31 lab=s1 sim_pinnumber=3}
C {n2s_iopin.sym} 340 350 0 0 {name=p32 lab=vin1 sim_pinnumber=4}
C {n2s_iopin.sym} 940 590 0 0 {name=p34 lab=vin2 sim_pinnumber=5}
C {n2s_iopin.sym} 650 350 0 0 {name=p43 lab=vout1 sim_pinnumber=6}
C {n2s_iopin.sym} 1090 350 0 1 {name=p45 lab=vout2 sim_pinnumber=7}
C {n2s_iopin.sym} 950 350 0 0 {name=p47 lab=vps sim_pinnumber=8}
C {n2s_gnd_named_pin.sym} 120 1350 0 0 {name=p1 lab=vgnd sim_pinnumber=9}
C {n2s_nmos3.sym} 680 80 0 0 {name=MN11 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 320 0 0 {name=MN00 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 750 340 0 1 {name=R1 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 990 340 0 0 {name=R0 model=resistor r=1200 format="@name @@p @@n @model r=@r" n2s_t1=1.2k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 560 0 0 {name=MN01 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 690 580 0 0 {name=Rs2 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 560 0 0 {name=MN02 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 410 800 0 0 {name=Rs1 model=resistor r=600 format="@name @@p @@n @model r=@r" n2s_t1=600 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 800 0 0 {name=MN10 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 800 0 0 {name=MN03 body=vgnd model=nmos l=0.014u nfin=12 nf=2 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=2 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1040 0 1 {name=MN08 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1040 0 0 {name=MN04 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1040 0 0 {name=MN06 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 990 1060 0 0 {name=Cs2 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 1280 0 1 {name=MN09 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 1280 0 0 {name=MN05 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 1280 0 0 {name=MN07 body=vgnd model=nmos l=0.014u nfin=12 nf=8 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1=nf=8 n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1010 1280 0 0 {name=Cs1 model=capacitor c=1p format="@name @@p @@n @model c=@c" n2s_t1=1p n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 420 1350 0 0 {name=r2 lab=vgnd}
C {n2s_gnd_named.sym} 720 1350 0 0 {name=r3 lab=vgnd}
C {n2s_lab.sym} 420 390 0 0 {name=n4 lab=n1}
C {n2s_lab.sym} 420 550 0 0 {name=n5 lab=n1}
C {n2s_lab.sym} 420 630 0 0 {name=n6 lab=n2}
C {n2s_lab.sym} 420 870 0 0 {name=n7 lab=n2}
C {n2s_lab.sym} 420 1030 0 0 {name=n8 lab=n2}
C {n2s_lab.sym} 1020 1350 0 0 {name=n9 lab=n2}
C {n2s_lab.sym} 420 790 0 0 {name=n10 lab=n21}
C {n2s_lab.sym} 720 790 0 0 {name=n11 lab=n21}
C {n2s_lab.sym} 720 70 0 0 {name=n12 lab=n22}
C {n2s_lab.sym} 1020 1270 0 0 {name=n13 lab=n22}
C {n2s_lab.sym} 760 590 0 0 {name=n14 lab=n3}
C {n2s_lab.sym} 1020 630 0 0 {name=n15 lab=n3}
C {n2s_lab.sym} 1020 790 0 0 {name=n16 lab=n3}
C {n2s_lab.sym} 720 1030 0 0 {name=n17 lab=n3}
C {n2s_lab.sym} 1060 1070 0 0 {name=n18 lab=n3}
C {n2s_lab.sym} 680 590 0 0 {name=n19 lab=n31}
C {n2s_lab.sym} 720 870 0 0 {name=n20 lab=n31}
C {n2s_lab.sym} 720 150 0 0 {name=n21 lab=n32}
C {n2s_lab.sym} 980 1070 0 0 {name=n22 lab=n32}
C {n2s_lab.sym} 1020 870 0 0 {name=n23 lab=n4}
C {n2s_lab.sym} 420 1110 0 0 {name=n24 lab=n5}
C {n2s_lab.sym} 420 1270 0 0 {name=n25 lab=n5}
C {n2s_lab.sym} 720 1110 0 0 {name=n26 lab=n6}
C {n2s_lab.sym} 720 1270 0 0 {name=n27 lab=n6}
C {n2s_lab.sym} 120 1110 0 0 {name=n28 lab=n7}
C {n2s_lab.sym} 120 1270 0 0 {name=n29 lab=n7}
C {n2s_lab.sym} 370 590 0 0 {name=n33 lab=vin1}
C {n2s_lab.sym} 970 830 0 0 {name=n35 lab=vin2}
C {n2s_lab.sym} 120 1030 0 0 {name=n37 lab=vmirror}
C {n2s_lab.sym} 170 1070 0 0 {name=n38 lab=vmirror}
C {n2s_lab.sym} 670 1070 0 0 {name=n39 lab=vmirror}
C {n2s_lab.sym} 170 1310 0 0 {name=n40 lab=vmirror}
C {n2s_lab.sym} 370 1310 0 0 {name=n41 lab=vmirror}
C {n2s_lab.sym} 670 1310 0 0 {name=n42 lab=vmirror}
C {n2s_lab.sym} 420 310 0 0 {name=n44 lab=vout1}
C {n2s_lab.sym} 1020 550 0 0 {name=n46 lab=vout2}
C {n2s_lab.sym} 760 350 0 0 {name=n48 lab=vps}
C {n2s_note.sym} 82 1422 0 0 {name=t49 txt="(nmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
