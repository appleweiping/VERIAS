v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1320 380 1320 400 {}
N 1280 400 1320 400 {}
N 420 1270 420 1280 {}
N 1270 1070 1280 1070 {}
N 670 1070 680 1070 {}
N 460 1070 470 1070 {}
N 160 1070 170 1070 {}
N 460 830 470 830 {}
N 420 860 420 870 {}
N 1270 350 1280 350 {}
N 1320 350 1330 350 {}
N 1320 310 1320 320 {}
N 1320 140 1320 150 {}
N 720 1070 730 1070 {}
N 720 1030 720 1040 {}
N 720 140 720 150 {}
N 410 1070 420 1070 {}
N 420 1030 420 1040 {}
N 420 140 420 150 {}
N 110 1070 120 1070 {}
N 120 1030 120 1040 {}
N 120 140 120 150 {}
N 1320 1510 1320 1520 {}
N 1320 1100 1320 1110 {}
N 1270 830 1280 830 {}
N 1270 110 1280 110 {}
N 760 110 770 110 {}
N 460 110 470 110 {}
N 160 110 170 110 {}
N 1320 1070 1330 1070 {}
N 1320 1030 1320 1040 {}
N 1320 860 1320 870 {}
N 670 1310 680 1310 {}
N 720 1100 720 1110 {}
N 120 550 120 560 {}
N 120 380 120 390 {}
N 670 1550 680 1550 {}
N 160 1550 170 1550 {}
N 120 1510 120 1520 {}
N 120 1340 120 1350 {}
N 1270 1550 1280 1550 {}
N 720 1510 720 1520 {}
N 460 1550 470 1550 {}
N 720 1340 720 1350 {}
N 460 1310 470 1310 {}
N 420 310 420 320 {}
N 120 310 120 320 {}
N 720 1310 730 1310 {}
N 720 1270 720 1280 {}
N 110 1310 120 1310 {}
N 120 1270 120 1280 {}
N 420 1100 420 1110 {}
N 160 1310 170 1310 {}
N 120 1100 120 1110 {}
N 720 550 720 560 {}
N 420 550 420 560 {}
N 1320 830 1330 830 {}
N 1320 790 1320 800 {}
N 410 830 420 830 {}
N 420 790 420 800 {}
N 1320 110 1330 110 {}
N 1320 70 1320 80 {}
N 710 110 720 110 {}
N 720 70 720 80 {}
N 410 110 420 110 {}
N 420 70 420 80 {}
N 110 110 120 110 {}
N 120 70 120 80 {}
N 1320 550 1320 560 {}
N 1320 1550 1330 1550 {}
N 1320 1580 1320 1590 {}
N 720 1550 730 1550 {}
N 720 1580 720 1590 {}
N 410 1550 420 1550 {}
N 420 1580 420 1590 {}
N 420 1510 420 1520 {}
N 110 1550 120 1550 {}
N 120 1580 120 1590 {}
N 410 1310 420 1310 {}
N 420 1340 420 1350 {}
N 1320 620 1320 630 {}
N 720 620 720 630 {}
N 370 590 380 590 {}
N 420 620 420 630 {}
N 120 620 120 630 {}
N 370 350 380 350 {}
N 420 380 420 390 {}
C {n2s_iopin.sym} -50 60 0 0 {name=n2s_p87 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 1280 400 0 0 {name=n2s_p31 lab=PLUS sim_pinnumber=2}
C {n2s_pmos4.sym} 160 80 0 1 {name=M12 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 460 80 0 1 {name=M11 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 760 80 0 1 {name=M10 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1280 80 0 0 {name=M9 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 320 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 380 320 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1280 320 0 0 {name=M5 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 560 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 380 560 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 730 560 0 1 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 560 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 460 800 0 1 {name=M3 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1280 800 0 0 {name=M13 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 1040 0 1 {name=M8 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 460 1040 0 1 {name=M7 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 680 1040 0 0 {name=M6 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1280 1040 0 0 {name=M4 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 1280 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 460 1280 0 1 {name=M18 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 680 1280 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 1520 0 1 {name=M15 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 460 1520 0 1 {name=M16 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 1520 0 0 {name=M14 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1280 1520 0 0 {name=M17 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 120 70 0 0 {name=n2s_n1 lab=VDD}
C {n2s_lab.sym} 110 110 0 0 {name=n2s_n2 lab=VDD}
C {n2s_lab.sym} 420 70 0 0 {name=n2s_n3 lab=VDD}
C {n2s_lab.sym} 410 110 0 0 {name=n2s_n4 lab=VDD}
C {n2s_lab.sym} 720 70 0 0 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 710 110 0 0 {name=n2s_n6 lab=VDD}
C {n2s_lab.sym} 1320 70 0 0 {name=n2s_n7 lab=VDD}
C {n2s_lab.sym} 1330 110 0 0 {name=n2s_n8 lab=VDD}
C {n2s_lab.sym} 420 390 0 0 {name=n2s_n9 lab=0}
C {n2s_lab.sym} 370 350 0 0 {name=n2s_n10 lab=0}
C {n2s_lab.sym} 120 630 0 0 {name=n2s_n11 lab=0}
C {n2s_lab.sym} 420 630 0 0 {name=n2s_n12 lab=0}
C {n2s_lab.sym} 370 590 0 0 {name=n2s_n13 lab=0}
C {n2s_lab.sym} 720 630 0 0 {name=n2s_n14 lab=0}
C {n2s_lab.sym} 1320 630 0 0 {name=n2s_n15 lab=0}
C {n2s_lab.sym} 420 790 0 0 {name=n2s_n16 lab=VDD}
C {n2s_lab.sym} 410 830 0 0 {name=n2s_n17 lab=VDD}
C {n2s_lab.sym} 1320 790 0 0 {name=n2s_n18 lab=VDD}
C {n2s_lab.sym} 1330 830 0 0 {name=n2s_n19 lab=VDD}
C {n2s_lab.sym} 420 1350 0 0 {name=n2s_n20 lab=0}
C {n2s_lab.sym} 410 1310 0 0 {name=n2s_n21 lab=0}
C {n2s_lab.sym} 120 1590 0 0 {name=n2s_n22 lab=0}
C {n2s_lab.sym} 110 1550 0 0 {name=n2s_n23 lab=0}
C {n2s_lab.sym} 420 1510 0 0 {name=n2s_n24 lab=0}
C {n2s_lab.sym} 420 1590 0 0 {name=n2s_n25 lab=0}
C {n2s_lab.sym} 410 1550 0 0 {name=n2s_n26 lab=0}
C {n2s_lab.sym} 720 1590 0 0 {name=n2s_n27 lab=0}
C {n2s_lab.sym} 730 1550 0 0 {name=n2s_n28 lab=0}
C {n2s_lab.sym} 1320 1590 0 0 {name=n2s_n29 lab=0}
C {n2s_lab.sym} 1330 1550 0 0 {name=n2s_n30 lab=0}
C {n2s_lab.sym} 1320 550 0 0 {name=n2s_n32 lab=PLUS}
C {n2s_lab.sym} 420 550 0 0 {name=n2s_n33 lab=net1}
C {n2s_lab.sym} 720 550 0 0 {name=n2s_n34 lab=net1}
C {n2s_lab.sym} 120 1110 0 0 {name=n2s_n35 lab=net1}
C {n2s_lab.sym} 170 1310 0 0 {name=n2s_n36 lab=net1}
C {n2s_lab.sym} 420 1110 0 0 {name=n2s_n37 lab=net10}
C {n2s_lab.sym} 120 1270 0 0 {name=n2s_n38 lab=net10}
C {n2s_lab.sym} 110 1310 0 0 {name=n2s_n39 lab=net10}
C {n2s_lab.sym} 720 1270 0 0 {name=n2s_n40 lab=net10}
C {n2s_lab.sym} 730 1310 0 0 {name=n2s_n41 lab=net10}
C {n2s_lab.sym} 120 310 0 0 {name=n2s_n42 lab=net11}
C {n2s_lab.sym} 420 310 0 0 {name=n2s_n43 lab=net11}
C {n2s_lab.sym} 470 1310 0 0 {name=n2s_n44 lab=net15}
C {n2s_lab.sym} 720 1350 0 0 {name=n2s_n45 lab=net15}
C {n2s_lab.sym} 470 1550 0 0 {name=n2s_n46 lab=net15}
C {n2s_lab.sym} 720 1510 0 0 {name=n2s_n47 lab=net15}
C {n2s_lab.sym} 1270 1550 0 0 {name=n2s_n48 lab=net15}
C {n2s_lab.sym} 120 1350 0 0 {name=n2s_n49 lab=net16}
C {n2s_lab.sym} 120 1510 0 0 {name=n2s_n50 lab=net16}
C {n2s_lab.sym} 170 1550 0 0 {name=n2s_n51 lab=net16}
C {n2s_lab.sym} 670 1550 0 0 {name=n2s_n52 lab=net16}
C {n2s_lab.sym} 120 390 0 0 {name=n2s_n53 lab=net17}
C {n2s_lab.sym} 120 550 0 0 {name=n2s_n54 lab=net17}
C {n2s_lab.sym} 720 1110 0 0 {name=n2s_n55 lab=net17}
C {n2s_lab.sym} 670 1310 0 0 {name=n2s_n56 lab=net17}
C {n2s_lab.sym} 1320 870 0 0 {name=n2s_n57 lab=net2}
C {n2s_lab.sym} 1320 1030 0 0 {name=n2s_n58 lab=net2}
C {n2s_lab.sym} 1330 1070 0 0 {name=n2s_n59 lab=net2}
C {n2s_lab.sym} 170 110 0 0 {name=n2s_n60 lab=net4}
C {n2s_lab.sym} 470 110 0 0 {name=n2s_n61 lab=net4}
C {n2s_lab.sym} 770 110 0 0 {name=n2s_n62 lab=net4}
C {n2s_lab.sym} 1270 110 0 0 {name=n2s_n63 lab=net4}
C {n2s_lab.sym} 1270 830 0 0 {name=n2s_n64 lab=net4}
C {n2s_lab.sym} 1320 1110 0 0 {name=n2s_n65 lab=net4}
C {n2s_lab.sym} 1320 1510 0 0 {name=n2s_n66 lab=net4}
C {n2s_lab.sym} 120 150 0 0 {name=n2s_n67 lab=net5}
C {n2s_lab.sym} 120 1030 0 0 {name=n2s_n68 lab=net5}
C {n2s_lab.sym} 110 1070 0 0 {name=n2s_n69 lab=net5}
C {n2s_lab.sym} 420 150 0 0 {name=n2s_n70 lab=net6}
C {n2s_lab.sym} 420 1030 0 0 {name=n2s_n71 lab=net6}
C {n2s_lab.sym} 410 1070 0 0 {name=n2s_n72 lab=net6}
C {n2s_lab.sym} 720 150 0 0 {name=n2s_n73 lab=net7}
C {n2s_lab.sym} 720 1030 0 0 {name=n2s_n74 lab=net7}
C {n2s_lab.sym} 730 1070 0 0 {name=n2s_n75 lab=net7}
C {n2s_lab.sym} 1320 150 0 0 {name=n2s_n76 lab=net8}
C {n2s_lab.sym} 1320 310 0 0 {name=n2s_n77 lab=net8}
C {n2s_lab.sym} 1330 350 0 0 {name=n2s_n78 lab=net8}
C {n2s_lab.sym} 1270 350 0 0 {name=n2s_n79 lab=net9}
C {n2s_lab.sym} 420 870 0 0 {name=n2s_n80 lab=net9}
C {n2s_lab.sym} 470 830 0 0 {name=n2s_n81 lab=net9}
C {n2s_lab.sym} 170 1070 0 0 {name=n2s_n82 lab=net9}
C {n2s_lab.sym} 470 1070 0 0 {name=n2s_n83 lab=net9}
C {n2s_lab.sym} 670 1070 0 0 {name=n2s_n84 lab=net9}
C {n2s_lab.sym} 1270 1070 0 0 {name=n2s_n85 lab=net9}
C {n2s_lab.sym} 420 1270 0 0 {name=n2s_n86 lab=net9}
