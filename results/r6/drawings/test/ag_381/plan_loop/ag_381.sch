v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 1070 190 1070 {}
N 190 1070 680 1070 {}
N 190 780 190 1070 {}
N 120 780 190 780 {}
N 120 620 120 780 {}
N 120 780 120 800 {}
N 670 350 680 350 {}
N 160 350 670 350 {}
N 720 630 720 800 {}
N 720 620 720 630 {}
N 670 350 670 630 {}
N 670 630 720 630 {}
N 210 830 680 830 {}
N 210 770 210 830 {}
N 180 770 210 770 {}
N 180 770 180 830 {}
N 160 830 180 830 {}
N 180 550 180 770 {}
N 120 550 180 550 {}
N 120 550 120 560 {}
N 120 380 120 550 {}
N 160 110 670 110 {}
N 670 110 680 110 {}
N 720 380 720 390 {}
N 670 10 670 110 {}
N 670 10 750 10 {}
N 750 10 750 390 {}
N 720 390 750 390 {}
N 720 390 720 560 {}
N 120 1100 120 1520 {}
N 720 860 720 1040 {}
N 120 860 120 1040 {}
N 120 140 120 320 {}
N 720 140 720 320 {}
N 720 1100 720 1280 {}
N 720 1340 720 1520 {}
N 780 1070 780 1080 {}
N 720 1070 780 1070 {}
N 720 830 780 830 {}
N 780 830 780 840 {}
N 140 1580 140 1640 {}
N 80 1070 120 1070 {}
N 80 1070 80 1080 {}
N 80 830 80 840 {}
N 80 830 120 830 {}
N 190 1550 190 1560 {}
N 160 1550 190 1550 {}
N 660 1550 660 1560 {}
N 660 1550 680 1550 {}
N 720 1580 720 1590 {}
N 120 1580 120 1590 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 700 1580 700 1590 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 840 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_pmos3.sym} 160 80 0 1 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 320 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 320 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 560 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 560 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 800 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 800 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 1040 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 1040 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 1280 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 1520 0 1 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 680 1520 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 70 0 0 {name=r3 lab=VDD}
C {n2s_gnd_named.sym} 780 840 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 80 1080 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 780 1080 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 120 1590 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 190 1560 0 0 {name=r8 lab=VSS}
C {n2s_gnd.sym} 140 1640 0 0 {name=r9 lab=0}
C {n2s_gnd_named.sym} 720 1590 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 660 1560 0 0 {name=r11 lab=VSS}
C {n2s_lab_below.sym} 700 1590 0 1 {name=n12 lab=0}
