v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 830 410 930 410 {}
N 830 240 830 410 {}
N 830 240 930 240 {}
N 930 240 930 250 {}
N 930 410 930 420 {}
N 930 400 930 410 {}
N 930 400 1010 400 {}
N 1010 400 1130 400 {}
N 1130 400 1130 420 {}
N 1010 400 1010 620 {}
N 560 450 660 450 {}
N 660 450 660 690 {}
N 660 690 1020 690 {}
N 1020 620 1020 690 {}
N 1010 620 1020 620 {}
N 970 620 1010 620 {}
N 620 360 680 360 {}
N 680 360 680 370 {}
N 570 360 620 360 {}
N 570 280 570 360 {}
N 560 280 570 280 {}
N 620 10 620 360 {}
N 620 10 1160 10 {}
N 1160 10 1160 320 {}
N 1130 320 1160 320 {}
N 1130 310 1130 320 {}
N 680 370 730 370 {}
N 730 310 730 370 {}
N 730 480 730 490 {}
N 680 490 730 490 {}
N 680 370 680 490 {}
N 680 490 680 620 {}
N 680 620 690 620 {}
N 730 400 760 400 {}
N 730 400 730 420 {}
N 760 400 760 510 {}
N 730 510 760 510 {}
N 730 510 730 590 {}
N 760 400 770 400 {}
N 770 240 770 400 {}
N 730 240 770 240 {}
N 730 220 730 240 {}
N 730 240 730 250 {}
N 690 140 720 140 {}
N 720 140 720 150 {}
N 720 150 730 150 {}
N 730 150 730 220 {}
N 730 220 1130 220 {}
N 1130 220 1130 250 {}
N 730 140 730 150 {}
N 960 320 960 380 {}
N 930 160 930 190 {}
N 930 190 970 190 {}
N 970 190 970 320 {}
N 960 320 970 320 {}
N 890 160 930 160 {}
N 960 380 1160 380 {}
N 1160 380 1160 490 {}
N 1130 490 1160 490 {}
N 1130 480 1130 490 {}
N 960 380 960 490 {}
N 930 490 960 490 {}
N 930 480 930 490 {}
N 930 490 930 590 {}
N 930 140 930 160 {}
N 930 320 960 320 {}
N 930 310 930 320 {}
N 370 130 470 130 {}
N 470 130 590 130 {}
N 590 130 590 310 {}
N 490 310 590 310 {}
N 490 310 490 450 {}
N 490 450 500 450 {}
N 470 10 470 130 {}
N 200 10 470 10 {}
N 200 10 200 130 {}
N 170 130 200 130 {}
N 370 300 440 300 {}
N 170 300 270 300 {}
N 270 300 270 410 {}
N 270 410 440 410 {}
N 440 300 440 410 {}
N 480 280 500 280 {}
N 480 280 480 300 {}
N 440 300 480 300 {}
N 930 670 970 670 {}
N 930 660 930 670 {}
N 730 650 730 660 {}
N 730 660 930 660 {}
N 930 650 930 660 {}
N 800 90 800 110 {}
N 800 90 810 90 {}
N 770 110 800 110 {}
N 800 110 890 110 {}
N 170 230 170 240 {}
N 130 240 170 240 {}
N 130 240 130 250 {}
N 370 230 370 240 {}
N 330 240 370 240 {}
N 330 240 330 250 {}
N 370 280 410 280 {}
N 370 110 410 110 {}
N 170 110 210 110 {}
N 370 150 410 150 {}
N 170 150 210 150 {}
N 130 350 130 360 {}
N 330 350 330 360 {}
N 130 180 130 190 {}
N 330 180 330 190 {}
N 130 70 130 80 {}
N 330 70 330 80 {}
N 730 70 730 80 {}
N 930 70 930 80 {}
N 170 280 180 280 {}
N 370 320 380 320 {}
N 680 280 690 280 {}
N 880 280 890 280 {}
N 1080 450 1090 450 {}
N 170 320 180 320 {}
N 1080 280 1090 280 {}
C {n2s_vdd_pin.sym} 930 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 330 190 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 410 110 0 1 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 410 280 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 890 160 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 690 140 0 0 {name=n2s_p16 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 810 90 0 1 {name=n2s_p12 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 210 110 0 1 {name=n2s_p25 lab=VCM1 sim_pinnumber=8}
C {n2s_iopin.sym} 970 670 0 1 {name=n2s_p11 lab=IB1 sim_pinnumber=9}
C {n2s_iopin.sym} 210 150 0 1 {name=n2s_p17 lab=VCLK1 sim_pinnumber=10}
C {n2s_iopin.sym} 410 150 0 1 {name=n2s_p21 lab=VCLK2 sim_pinnumber=11}
C {n2s_pmos3.sym} 890 80 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 770 80 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 370 80 0 1 {name=XI8}
C {TRANSMISSION_GATE.sym} 170 80 0 1 {name=XI10}
C {n2s_pmos3.sym} 1090 250 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 890 250 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 690 250 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 560 270 0 1 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 370 250 0 1 {name=XI9}
C {TRANSMISSION_GATE.sym} 170 250 0 1 {name=XI11}
C {n2s_pmos3.sym} 1090 420 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 940 420 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 720 420 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 560 440 0 1 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 970 590 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 690 590 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 730 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 330 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 130 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 130 190 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 370 230 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 330 360 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 170 230 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 130 360 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 1080 280 0 1 {name=n2s_n18 lab=VCLK1}
C {n2s_lab_below.sym} 180 320 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 1080 450 0 1 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 880 280 0 1 {name=n2s_n22 lab=VCLK2}
C {n2s_lab.sym} 680 280 0 1 {name=n2s_n23 lab=VCLK2}
C {n2s_lab_below.sym} 380 320 0 0 {name=n2s_n24 lab=VCLK2}
C {n2s_lab.sym} 180 280 0 0 {name=n2s_n26 lab=VCM1}
C {n2s_note.sym} 882 722 0 0 {name=n2s_t27 txt="TRANSMISSION_GATE (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
