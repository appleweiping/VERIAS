v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 470 110 1040 110 {}
N 470 110 470 300 {}
N 280 300 470 300 {}
N 280 290 280 300 {}
N 120 140 120 290 {}
N 120 290 280 290 {}
N 280 280 280 290 {}
N 800 210 800 340 {}
N 800 210 920 210 {}
N 920 210 920 220 {}
N 760 210 800 210 {}
N 760 210 760 220 {}
N 820 390 840 390 {}
N 800 340 820 340 {}
N 820 340 820 390 {}
N 800 390 820 390 {}
N 760 340 800 340 {}
N 760 340 760 360 {}
N 340 150 440 150 {}
N 440 140 440 150 {}
N 340 150 340 160 {}
N 280 160 340 160 {}
N 280 160 280 220 {}
N 280 140 280 160 {}
N 320 110 340 110 {}
N 340 110 360 110 {}
N 340 110 340 150 {}
N 920 280 920 350 {}
N 890 350 920 350 {}
N 890 350 890 480 {}
N 890 480 990 480 {}
N 990 390 990 480 {}
N 990 390 1040 390 {}
N 920 350 920 360 {}
N 1080 140 1080 360 {}
N 960 390 970 390 {}
N 970 350 970 390 {}
N 970 350 1000 350 {}
N 170 90 200 90 {}
N 170 90 170 110 {}
N 160 110 170 110 {}
N 960 250 1000 250 {}
N 320 250 360 250 {}
N 760 420 760 430 {}
N 920 420 920 430 {}
N 1080 420 1080 430 {}
N 760 280 760 290 {}
N 120 70 120 80 {}
N 280 70 280 80 {}
N 440 70 440 80 {}
N 1080 70 1080 80 {}
C {n2s_vdd_pin.sym} 1080 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 760 290 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 840 390 0 1 {name=p9 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 360 110 0 1 {name=p10 lab=IB2 sim_pinnumber=4}
C {n2s_iopin.sym} 360 250 0 1 {name=p11 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 200 90 0 1 {name=p12 lab=VCONT2 sim_pinnumber=6}
C {n2s_iopin.sym} 1000 250 0 1 {name=p13 lab=VCONT3 sim_pinnumber=7}
C {n2s_iopin.sym} 1000 350 0 1 {name=p14 lab=VCONT4 sim_pinnumber=8}
C {n2s_pmos3.sym} 1040 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 450 80 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 80 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 220 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 770 220 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 220 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 360 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 360 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 280 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 120 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 1080 430 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 920 430 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 760 430 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 280 290 0 0 {name=n15 lab=net10}
C {n2s_lab.sym} 920 350 0 0 {name=n16 lab=net12}
C {n2s_note_net.sym} 1085 246 0 0 {name=t17 txt=net20}
