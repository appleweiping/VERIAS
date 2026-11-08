v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1240 425 1240 445 {}
N 1120 425 1120 445 {}
N 1000 425 1000 445 {}
N 230 425 230 445 {}
N 130 425 130 445 {}
N 30 425 30 445 {}
N 1350 330 1380 330 {}
N 1350 290 1380 290 {}
N 1350 130 1380 130 {}
N 1240 90 1280 90 {}
N 1280 90 1280 110 {}
N 1280 110 1280 310 {}
N 1280 310 1380 310 {}
N 1280 110 1380 110 {}
N 1340 30 1520 30 {}
N 1340 30 1340 90 {}
N 1340 90 1380 90 {}
N 160 330 190 330 {}
N 160 290 190 290 {}
N 160 130 190 130 {}
N 260 90 300 90 {}
N 260 90 260 110 {}
N 260 110 260 310 {}
N 160 310 260 310 {}
N 160 110 260 110 {}
N 20 30 200 30 {}
N 200 30 200 90 {}
N 160 90 200 90 {}
N 1200 120 1200 140 {}
N 340 120 340 445 {}
N 770 120 770 445 {}
N 770 120 800 120 {}
N 740 120 770 120 {}
N 910 250 910 300 {}
N 910 250 940 250 {}
N 870 230 940 230 {}
N 870 230 870 280 {}
N 870 90 870 230 {}
N 840 90 870 90 {}
N 920 210 940 210 {}
N 920 140 920 210 {}
N 920 140 1060 140 {}
N 610 250 610 300 {}
N 600 250 610 250 {}
N 600 230 670 230 {}
N 670 230 670 280 {}
N 670 90 670 230 {}
N 670 90 700 90 {}
N 600 210 620 210 {}
N 620 140 620 210 {}
N 480 140 620 140 {}
N 1100 290 1120 290 {}
N 1100 190 1120 190 {}
N 1100 90 1120 90 {}
N 380 290 440 290 {}
N 380 190 440 190 {}
N 380 90 440 90 {}
N 1060 220 1060 260 {}
N 1060 140 1060 160 {}
N 1060 120 1060 140 {}
N 480 220 480 260 {}
N 480 140 480 160 {}
N 480 120 480 140 {}
N 1060 40 1060 60 {}
N 800 40 800 60 {}
N 800 40 1060 40 {}
N 1060 40 1200 40 {}
N 1200 40 1200 60 {}
N 1200 5 1200 40 {}
N 480 40 480 60 {}
N 740 40 740 60 {}
N 480 40 740 40 {}
N 340 40 480 40 {}
N 340 40 340 60 {}
N 340 5 340 40 {}
C {n2s_vdd_pin.sym} 120 60 0 0 {name=n2s_p11 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 480 320 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 1520 30 0 1 {name=n2s_p18 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 20 30 0 0 {name=n2s_p17 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 1000 445 0 0 {name=n2s_p26 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 1120 445 0 0 {name=n2s_p27 lab=VB2 sim_pinnumber=6}
C {n2s_iopin.sym} 1240 445 0 0 {name=n2s_p28 lab=VB3 sim_pinnumber=7}
C {n2s_iopin.sym} 340 5 0 0 {name=n2s_p19 lab=IB1 sim_pinnumber=8}
C {n2s_iopin.sym} 1200 5 0 0 {name=n2s_p20 lab=IB2 sim_pinnumber=9}
C {n2s_iopin.sym} 770 445 0 0 {name=n2s_p21 lab=IB3 sim_pinnumber=10}
C {n2s_iopin.sym} 340 445 0 0 {name=n2s_p22 lab=IB4 sim_pinnumber=11}
C {n2s_iopin.sym} 30 445 0 0 {name=n2s_p23 lab=VCLK1 sim_pinnumber=12}
C {n2s_iopin.sym} 130 445 0 0 {name=n2s_p24 lab=VCLK2 sim_pinnumber=13}
C {n2s_iopin.sym} 230 445 0 0 {name=n2s_p25 lab=VCM1 sim_pinnumber=14}
C {n2s_nmos3.sym} 300 60 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 440 60 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 440 160 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 440 260 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 700 60 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 60 0 1 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1100 60 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1100 160 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1100 260 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1240 60 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 660 280 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 860 280 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 1060 320 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 670 340 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 870 340 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 120 160 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 120 360 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 560 280 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 980 280 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1420 160 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 1420 360 0 0 {name=n2s_r10 lab=VSS}
C {n2s_vdd.sym} 120 260 0 0 {name=n2s_r12 lab=VDD}
C {n2s_vdd.sym} 560 180 0 0 {name=n2s_r13 lab=VDD}
C {n2s_vdd.sym} 980 180 0 0 {name=n2s_r14 lab=VDD}
C {n2s_vdd.sym} 1420 60 0 0 {name=n2s_r15 lab=VDD}
C {n2s_vdd.sym} 1420 260 0 0 {name=n2s_r16 lab=VDD}
C {n2s_lab.sym} 1520 440 0 1 {name=n2s_n29 lab=VDD}
C {n2s_lab.sym} 1520 470 0 1 {name=n2s_n30 lab=VSS}
C {n2s_lab.sym} 380 90 0 0 {name=n2s_n31 lab=VB1}
C {n2s_lab.sym} 380 190 0 0 {name=n2s_n32 lab=VB2}
C {n2s_lab.sym} 380 290 0 0 {name=n2s_n33 lab=VB3}
C {n2s_lab.sym} 1120 90 0 0 {name=n2s_n34 lab=VB1}
C {n2s_lab.sym} 1120 190 0 0 {name=n2s_n35 lab=VB2}
C {n2s_lab.sym} 1120 290 0 0 {name=n2s_n36 lab=VB3}
C {n2s_lab.sym} 190 130 0 0 {name=n2s_n37 lab=VCLK1}
C {n2s_lab.sym} 190 290 0 0 {name=n2s_n38 lab=VCM1}
C {n2s_lab.sym} 190 330 0 0 {name=n2s_n39 lab=VCLK2}
C {n2s_lab.sym} 1350 130 0 0 {name=n2s_n40 lab=VCLK1}
C {n2s_lab.sym} 1350 290 0 0 {name=n2s_n41 lab=VCM1}
C {n2s_lab.sym} 1350 330 0 0 {name=n2s_n42 lab=VCLK2}
C {n2s_lab.sym} 610 300 0 0 {name=n2s_n43 lab=VCLK2}
C {n2s_lab.sym} 910 300 0 0 {name=n2s_n44 lab=VCLK2}
C {n2s_lab.sym} 1200 140 0 0 {name=n2s_n45 lab=IB4}
C {n2s_lab.sym} 30 425 0 0 {name=n2s_n46 lab=VCLK1}
C {n2s_lab.sym} 130 425 0 0 {name=n2s_n47 lab=VCLK2}
C {n2s_lab.sym} 230 425 0 0 {name=n2s_n48 lab=VCM1}
C {n2s_lab.sym} 1000 425 0 0 {name=n2s_n49 lab=VB1}
C {n2s_lab.sym} 1120 425 0 0 {name=n2s_n50 lab=VB2}
C {n2s_lab.sym} 1240 425 0 0 {name=n2s_n51 lab=VB3}
