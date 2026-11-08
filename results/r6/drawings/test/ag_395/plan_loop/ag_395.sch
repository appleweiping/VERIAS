v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1080 60 1080 70 {}
N 1080 60 1180 60 {}
N 1180 60 1180 210 {}
N 1120 210 1180 210 {}
N 1080 70 1080 80 {}
N 1040 70 1080 70 {}
N 1040 70 1040 150 {}
N 920 150 1040 150 {}
N 920 140 920 150 {}
N 920 150 920 360 {}
N 1080 210 1120 210 {}
N 1080 210 1080 220 {}
N 1080 480 1080 500 {}
N 1490 500 1520 500 {}
N 1490 500 1490 660 {}
N 1180 660 1490 660 {}
N 1180 480 1180 660 {}
N 1080 480 1180 480 {}
N 1120 210 1120 310 {}
N 1080 310 1120 310 {}
N 1080 310 1080 480 {}
N 40 140 380 140 {}
N 380 140 380 180 {}
N 380 180 410 180 {}
N 410 180 410 190 {}
N 440 560 440 570 {}
N 440 570 470 570 {}
N 470 370 470 570 {}
N 440 370 470 370 {}
N 440 290 440 370 {}
N 410 190 410 290 {}
N 410 290 440 290 {}
N 600 140 600 160 {}
N 600 160 600 360 {}
N 440 280 440 290 {}
N 440 140 440 160 {}
N 410 190 440 190 {}
N 440 160 440 190 {}
N 440 160 600 160 {}
N 1080 280 1080 290 {}
N 1050 290 1080 290 {}
N 1080 140 1080 190 {}
N 1050 190 1080 190 {}
N 1050 190 1050 290 {}
N 1270 390 1280 390 {}
N 1280 390 1280 430 {}
N 1050 430 1280 430 {}
N 1080 560 1080 570 {}
N 1050 570 1080 570 {}
N 1050 430 1050 570 {}
N 1050 390 1050 430 {}
N 1040 390 1050 390 {}
N 960 390 1040 390 {}
N 1040 290 1050 290 {}
N 1040 290 1040 390 {}
N 470 70 470 210 {}
N 440 70 470 70 {}
N 440 70 440 80 {}
N 440 210 470 210 {}
N 440 210 440 220 {}
N 470 210 480 210 {}
N 480 210 480 390 {}
N 440 390 440 500 {}
N 440 390 480 390 {}
N 310 390 440 390 {}
N 480 390 560 390 {}
N 50 550 80 550 {}
N 50 390 50 550 {}
N 50 270 50 390 {}
N 50 270 80 270 {}
N 50 390 250 390 {}
N 1200 550 1360 550 {}
N 1200 390 1200 550 {}
N 1200 270 1360 270 {}
N 1200 270 1200 390 {}
N 1200 390 1210 390 {}
N 600 420 600 430 {}
N 560 440 600 440 {}
N 600 430 600 440 {}
N 600 430 920 430 {}
N 920 420 920 430 {}
N 640 110 850 110 {}
N 840 90 850 90 {}
N 850 90 850 110 {}
N 850 110 880 110 {}
N 1350 250 1360 250 {}
N 1350 150 1350 250 {}
N 1350 150 1480 150 {}
N 1480 150 1480 250 {}
N 1480 250 1520 250 {}
N 40 250 80 250 {}
N 40 530 80 530 {}
N 40 290 80 290 {}
N 40 570 80 570 {}
N 1400 600 1400 610 {}
N 120 600 120 610 {}
N 1400 320 1400 330 {}
N 120 320 120 330 {}
N 1400 490 1400 500 {}
N 120 490 120 500 {}
N 1400 210 1400 220 {}
N 120 210 120 220 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 1350 530 1360 530 {}
N 1120 530 1130 530 {}
N 390 530 400 530 {}
N 1350 290 1360 290 {}
N 1350 570 1360 570 {}
N 1120 110 1130 110 {}
N 390 110 400 110 {}
C {n2s_vdd_pin.sym} 600 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 330 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1520 250 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 140 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 1520 500 0 1 {name=n2s_p16 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 840 90 0 0 {name=n2s_p12 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 530 0 0 {name=n2s_p25 lab=VCM1 sim_pinnumber=8}
C {n2s_ipin.sym} 560 440 0 0 {name=n2s_p11 lab=IB1 sim_pinnumber=9}
C {n2s_ipin.sym} 40 570 0 0 {name=n2s_p17 lab=VCLK1 sim_pinnumber=10}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p21 lab=VCLK2 sim_pinnumber=11}
C {n2s_pmos_sw3.sym} 400 80 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos_sw3.sym} 1120 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 80 220 0 0 {name=XI8}
C {n2s_cap_v_fv.sym} 430 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1090 220 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 1360 220 0 0 {name=XI9}
C {n2s_cap_h.sym} 310 380 0 1 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1270 380 0 1 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 80 500 0 0 {name=XI10}
C {n2s_nmos_sw3.sym} 400 500 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw3.sym} 1120 500 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 1360 500 0 0 {name=XI11}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1400 210 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 1400 330 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 120 490 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 120 610 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 1400 490 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 1400 610 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 390 110 0 1 {name=n2s_n18 lab=VCLK1}
C {n2s_lab.sym} 1130 110 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab_below.sym} 1350 570 0 1 {name=n2s_n20 lab=VCLK1}
C {n2s_lab_below.sym} 1350 290 0 1 {name=n2s_n22 lab=VCLK2}
C {n2s_lab.sym} 390 530 0 1 {name=n2s_n23 lab=VCLK2}
C {n2s_lab.sym} 1130 530 0 0 {name=n2s_n24 lab=VCLK2}
C {n2s_lab.sym} 1350 530 0 1 {name=n2s_n26 lab=VCM1}
C {n2s_note.sym} -18 692 0 0 {name=n2s_t27 txt="TRANSMISSION_GATE (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
