v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 650 640 760 640 {}
N 760 640 760 750 {}
N 340 750 760 750 {}
N 40 450 130 450 {}
N 130 450 130 750 {}
N 130 750 340 750 {}
N 350 280 380 280 {}
N 350 280 350 450 {}
N 350 450 370 450 {}
N 340 450 340 750 {}
N 340 450 350 450 {}
N 210 310 210 320 {}
N 210 320 410 320 {}
N 410 320 410 390 {}
N 610 310 610 390 {}
N 410 390 610 390 {}
N 410 390 410 420 {}
N 250 470 280 470 {}
N 280 470 310 470 {}
N 310 470 310 640 {}
N 250 640 310 640 {}
N 280 350 280 470 {}
N -30 350 280 350 {}
N -30 350 -30 450 {}
N -30 450 -20 450 {}
N 210 240 210 250 {}
N 250 450 260 450 {}
N 260 370 260 450 {}
N 250 370 260 370 {}
N 250 240 250 370 {}
N 210 240 250 240 {}
N 210 140 210 240 {}
N 560 110 570 110 {}
N 560 10 560 110 {}
N 280 10 560 10 {}
N 280 10 280 110 {}
N 280 110 290 110 {}
N 250 110 280 110 {}
N 610 140 610 160 {}
N 450 110 470 110 {}
N 470 90 470 110 {}
N 470 90 540 90 {}
N 540 90 540 120 {}
N 540 120 560 120 {}
N 560 120 560 160 {}
N 560 160 610 160 {}
N 610 160 610 250 {}
N 670 450 680 450 {}
N 650 450 670 450 {}
N 680 450 680 620 {}
N 650 620 680 620 {}
N 670 400 670 450 {}
N 610 400 670 400 {}
N 610 400 610 420 {}
N 680 450 690 450 {}
N 410 490 450 490 {}
N 410 480 410 490 {}
N 450 450 450 490 {}
N 410 450 450 450 {}
N 610 480 610 490 {}
N 580 490 610 490 {}
N 450 490 580 490 {}
N 580 450 610 450 {}
N 580 450 580 490 {}
N 250 570 250 580 {}
N 210 580 250 580 {}
N 210 580 210 590 {}
N 130 280 170 280 {}
N 650 280 690 280 {}
N 450 620 490 620 {}
N 450 150 490 150 {}
N 650 660 690 660 {}
N 450 130 480 130 {}
N 450 640 460 640 {}
N 440 280 450 280 {}
N 210 690 210 700 {}
N 410 690 410 700 {}
N 610 690 610 700 {}
N 210 520 210 530 {}
N 410 180 410 190 {}
N 410 580 410 590 {}
N 610 580 610 590 {}
N 210 410 210 420 {}
N 210 70 210 80 {}
N 410 70 410 80 {}
N 610 70 610 80 {}
N 250 620 260 620 {}
N 250 490 260 490 {}
N 250 660 260 660 {}
N 450 660 460 660 {}
C {n2s_vdd_pin.sym} 610 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 410 190 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 690 280 0 1 {name=n2s_p15 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 130 280 0 0 {name=n2s_p16 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 290 110 0 1 {name=n2s_p14 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 690 660 0 1 {name=n2s_p17 lab=VCLK1 sim_pinnumber=6}
C {n2s_iopin.sym} 490 150 0 1 {name=n2s_p20 lab=VCLK2 sim_pinnumber=7}
C {n2s_iopin.sym} 490 620 0 1 {name=n2s_p22 lab=VCM1 sim_pinnumber=8}
C {n2s_iopin.sym} 690 450 0 1 {name=n2s_p13 lab=IREF1 sim_pinnumber=9}
C {n2s_pmos3.sym} 570 80 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 450 80 0 1 {name=XI6}
C {n2s_pmos3.sym} 250 80 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 650 250 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 440 270 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 170 250 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 650 420 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 370 420 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 250 420 0 1 {name=XI8}
C {n2s_cap_h.sym} 40 440 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {TRANSMISSION_GATE.sym} 650 590 0 1 {name=XI9}
C {TRANSMISSION_GATE.sym} 450 590 0 1 {name=XI7}
C {TRANSMISSION_GATE.sym} 250 590 0 1 {name=XI5}
C {n2s_vdd.sym} 410 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 210 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 210 410 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 210 530 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 610 580 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 610 700 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 410 580 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 410 700 0 0 {name=n2s_r10 lab=VSS}
C {n2s_vdd.sym} 250 570 0 0 {name=n2s_r11 lab=VDD}
C {n2s_gnd_named.sym} 210 700 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab_below.sym} 460 660 0 0 {name=n2s_n18 lab=VCLK1}
C {n2s_lab_below.sym} 260 660 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab_below.sym} 260 490 0 0 {name=n2s_n21 lab=VCLK2}
C {n2s_lab.sym} 260 620 0 0 {name=n2s_n23 lab=VCM1}
C {n2s_lab.sym} 480 130 0 0 {name=n2s_n24 lab=net011}
C {n2s_lab.sym} 450 280 0 0 {name=n2s_n25 lab=net011}
C {n2s_lab_below.sym} 460 640 0 0 {name=n2s_n26 lab=net011}
C {n2s_note.sym} 482 782 0 0 {name=n2s_t27 txt="TRANSMISSION_GATE (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
