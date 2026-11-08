v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -30 670 570 670 {}
N -30 830 80 830 {}
N -30 670 -30 830 {}
N -30 550 -30 670 {}
N -30 550 80 550 {}
N 440 200 440 220 {}
N 440 140 440 200 {}
N -30 200 440 200 {}
N -30 200 -30 530 {}
N -30 530 80 530 {}
N 1300 830 1360 830 {}
N 1300 640 1300 830 {}
N 1300 550 1360 550 {}
N 1300 550 1300 640 {}
N 880 670 890 670 {}
N 880 640 880 670 {}
N 880 640 1300 640 {}
N 440 350 760 350 {}
N 440 280 440 350 {}
N 760 350 760 360 {}
N 760 340 760 350 {}
N 760 340 1080 340 {}
N 1080 280 1080 340 {}
N 760 420 760 430 {}
N 760 390 790 390 {}
N 790 390 790 430 {}
N 760 430 790 430 {}
N 120 390 150 390 {}
N 150 390 150 430 {}
N 150 430 760 430 {}
N 120 430 150 430 {}
N 120 420 120 430 {}
N 1080 140 1080 210 {}
N 1080 210 1080 220 {}
N 1050 210 1080 210 {}
N 1050 210 1050 530 {}
N 1050 530 1360 530 {}
N 650 670 660 670 {}
N 660 670 660 700 {}
N 660 700 960 700 {}
N 960 670 960 700 {}
N 950 670 960 670 {}
N 630 670 650 670 {}
N 660 390 720 390 {}
N 660 390 660 550 {}
N 660 550 720 550 {}
N 650 550 650 670 {}
N 650 550 660 550 {}
N 1010 110 1040 110 {}
N 1010 90 1010 110 {}
N 1000 90 1010 90 {}
N 480 110 1010 110 {}
N 1120 250 1510 250 {}
N 40 250 400 250 {}
N 40 810 80 810 {}
N 40 570 80 570 {}
N 40 850 80 850 {}
N 40 390 80 390 {}
N 1400 880 1400 890 {}
N 120 880 120 890 {}
N 1400 600 1400 610 {}
N 760 600 760 610 {}
N 120 600 120 610 {}
N 1400 770 1400 780 {}
N 120 770 120 780 {}
N 1400 490 1400 500 {}
N 760 490 760 500 {}
N 120 490 120 500 {}
N 1080 70 1080 80 {}
N 440 70 440 80 {}
N 1350 810 1360 810 {}
N 1350 570 1360 570 {}
N 1350 850 1360 850 {}
N 710 570 720 570 {}
N 710 530 720 530 {}
N 120 350 120 360 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 610 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1510 250 0 1 {name=n2s_p15 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 1000 90 0 0 {name=n2s_p13 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 850 0 0 {name=n2s_p19 lab=VCLK1 sim_pinnumber=6}
C {n2s_ipin.sym} 40 570 0 0 {name=n2s_p22 lab=VCLK2 sim_pinnumber=7}
C {n2s_ipin.sym} 40 810 0 0 {name=n2s_p24 lab=VCM1 sim_pinnumber=8}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p16 lab=IREF1 sim_pinnumber=9}
C {n2s_pmos3.sym} 480 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1120 220 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 360 0 0 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 360 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 80 500 0 0 {name=XI6}
C {TRANSMISSION_GATE.sym} 720 500 0 0 {name=XI9}
C {TRANSMISSION_GATE.sym} 1360 500 0 0 {name=XI8}
C {n2s_cap_h.sym} 570 660 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 950 660 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 80 780 0 0 {name=XI7}
C {TRANSMISSION_GATE.sym} 1360 780 0 0 {name=XI5}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 120 490 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 760 490 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 760 610 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 1400 490 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 1400 610 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 120 770 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 120 890 0 0 {name=n2s_r10 lab=VSS}
C {n2s_vdd.sym} 1400 770 0 0 {name=n2s_r11 lab=VDD}
C {n2s_gnd_named.sym} 1400 890 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 120 350 0 0 {name=n2s_n17 lab=IREF1}
C {n2s_lab.sym} 710 530 0 1 {name=n2s_n18 lab=IREF1}
C {n2s_lab_below.sym} 710 570 0 1 {name=n2s_n20 lab=VCLK1}
C {n2s_lab_below.sym} 1350 850 0 1 {name=n2s_n21 lab=VCLK1}
C {n2s_lab_below.sym} 1350 570 0 1 {name=n2s_n23 lab=VCLK2}
C {n2s_lab.sym} 1350 810 0 1 {name=n2s_n25 lab=VCM1}
C {n2s_note.sym} -28 962 0 0 {name=n2s_t26 txt="TRANSMISSION_GATE (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
