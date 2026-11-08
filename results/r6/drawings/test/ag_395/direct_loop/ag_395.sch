v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 20 580 60 580 {}
N 20 550 60 550 {}
N 1360 410 1380 410 {}
N 1360 170 1500 170 {}
N 1360 170 1360 230 {}
N 1360 230 1380 230 {}
N 1300 430 1380 430 {}
N 1300 250 1300 430 {}
N 1300 250 1380 250 {}
N 1260 250 1300 250 {}
N 1100 220 1120 220 {}
N 980 220 1000 220 {}
N 1120 250 1200 250 {}
N 1000 250 1120 250 {}
N 940 250 1000 250 {}
N 900 250 940 250 {}
N 1120 60 1500 60 {}
N 1120 60 1120 190 {}
N 1000 190 1120 190 {}
N 940 190 1000 190 {}
N 860 190 940 190 {}
N 820 250 860 250 {}
N 860 190 860 220 {}
N 860 160 860 190 {}
N 860 130 880 130 {}
N 760 320 760 520 {}
N 860 280 860 320 {}
N 760 320 860 320 {}
N 660 320 760 320 {}
N 660 280 660 320 {}
N 760 40 760 130 {}
N 760 130 820 130 {}
N 700 130 760 130 {}
N 640 130 660 130 {}
N 660 250 700 250 {}
N 450 220 480 220 {}
N 320 220 360 220 {}
N 520 220 540 220 {}
N 400 220 420 220 {}
N 660 190 660 220 {}
N 660 160 660 190 {}
N 20 60 400 60 {}
N 400 60 400 190 {}
N 580 190 660 190 {}
N 520 190 580 190 {}
N 400 190 520 190 {}
N 580 250 620 250 {}
N 520 250 580 250 {}
N 400 250 520 250 {}
N 320 250 400 250 {}
N 140 430 220 430 {}
N 220 250 220 430 {}
N 220 250 260 250 {}
N 140 250 220 250 {}
N 20 340 160 340 {}
N 160 340 160 410 {}
N 140 410 160 410 {}
N 20 170 160 170 {}
N 160 170 160 230 {}
N 140 230 160 230 {}
C {n2s_vdd_pin.sym} 100 200 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 300 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 170 0 0 {name=n2s_p19 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 1500 170 0 1 {name=n2s_p22 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 20 60 0 0 {name=n2s_p21 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 1500 60 0 1 {name=n2s_p23 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 760 40 0 0 {name=n2s_p24 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 20 340 0 0 {name=n2s_p20 lab=VCM1 sim_pinnumber=8}
C {n2s_iopin.sym} 760 520 0 0 {name=n2s_p25 lab=IB1 sim_pinnumber=9}
C {n2s_iopin.sym} 20 580 0 0 {name=n2s_p27 lab=VCLK1 sim_pinnumber=10}
C {n2s_iopin.sym} 20 550 0 0 {name=n2s_p26 lab=VCLK2 sim_pinnumber=11}
C {n2s_cap_h.sym} 320 240 0 1 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1200 240 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4_fv.sym} 360 190 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4_fv.sym} 480 190 0 0 {name=M7 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 570 190 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 620 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 700 100 0 1 {name=M8 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 820 100 0 0 {name=M9 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 900 220 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 930 190 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1040 190 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1160 190 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 100 380 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 100 480 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 1420 200 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 1420 300 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 1420 380 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 1420 480 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 420 220 0 0 {name=n2s_r9 lab=VSS}
C {n2s_vdd.sym} 540 220 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd_named.sym} 700 250 0 0 {name=n2s_r11 lab=VSS}
C {n2s_vdd.sym} 640 130 0 0 {name=n2s_r12 lab=VDD}
C {n2s_vdd.sym} 660 100 0 0 {name=n2s_r13 lab=VDD}
C {n2s_vdd.sym} 860 100 0 0 {name=n2s_r14 lab=VDD}
C {n2s_vdd.sym} 880 130 0 0 {name=n2s_r15 lab=VDD}
C {n2s_gnd_named.sym} 820 250 0 0 {name=n2s_r16 lab=VSS}
C {n2s_vdd.sym} 980 220 0 0 {name=n2s_r17 lab=VDD}
C {n2s_gnd_named.sym} 1100 220 0 0 {name=n2s_r18 lab=VSS}
C {n2s_lab.sym} 140 270 0 0 {name=n2s_n28 lab=VCLK2}
C {n2s_lab.sym} 140 450 0 0 {name=n2s_n29 lab=VCLK1}
C {n2s_lab.sym} 320 220 0 0 {name=n2s_n30 lab=VCLK2}
C {n2s_lab.sym} 450 220 0 0 {name=n2s_n31 lab=VCLK1}
C {n2s_lab.sym} 1380 270 0 0 {name=n2s_n32 lab=VCLK2}
C {n2s_lab.sym} 1380 450 0 0 {name=n2s_n33 lab=VCLK1}
C {n2s_lab.sym} 1160 220 0 0 {name=n2s_n34 lab=VCLK2}
C {n2s_lab.sym} 1040 220 0 0 {name=n2s_n35 lab=VCLK1}
C {n2s_lab.sym} 1360 410 0 0 {name=n2s_n36 lab=VCM1}
C {n2s_lab.sym} 60 550 0 0 {name=n2s_n37 lab=VCLK2}
C {n2s_lab.sym} 60 580 0 0 {name=n2s_n38 lab=VCLK1}
