v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 810 210 860 210 {}
N 810 210 810 320 {}
N 720 320 810 320 {}
N 720 320 720 440 {}
N 560 440 720 440 {}
N 560 440 560 450 {}
N 410 440 560 440 {}
N 410 360 410 440 {}
N 410 360 520 360 {}
N 900 440 900 450 {}
N 770 440 900 440 {}
N 770 360 770 440 {}
N 770 360 860 360 {}
N 770 210 770 360 {}
N 600 210 770 210 {}
N 560 240 560 250 {}
N 560 250 750 250 {}
N 900 240 900 250 {}
N 750 250 900 250 {}
N 750 240 750 250 {}
N 850 340 860 340 {}
N 850 270 850 340 {}
N 850 270 1090 270 {}
N 1090 270 1130 270 {}
N 1090 270 1090 310 {}
N 1090 240 1090 270 {}
N 290 340 290 410 {}
N 180 410 290 410 {}
N 180 340 180 410 {}
N 170 340 180 340 {}
N 120 300 170 300 {}
N 170 300 170 340 {}
N 290 340 330 340 {}
N 160 340 170 340 {}
N 120 300 120 310 {}
N 40 300 120 300 {}
N 280 340 290 340 {}
N 290 210 290 280 {}
N 180 280 290 280 {}
N 180 210 180 280 {}
N 170 210 180 210 {}
N 290 210 330 210 {}
N 160 210 170 210 {}
N 280 210 290 210 {}
N 50 170 120 170 {}
N 170 170 170 210 {}
N 120 170 170 170 {}
N 120 170 120 180 {}
N 40 240 80 240 {}
N 80 150 80 240 {}
N 80 150 200 150 {}
N 200 150 200 250 {}
N 200 250 240 250 {}
N 240 240 240 250 {}
N 240 250 240 310 {}
N 480 340 490 340 {}
N 490 340 520 340 {}
N 370 300 490 300 {}
N 490 300 490 340 {}
N 370 240 370 300 {}
N 370 300 370 310 {}
N 950 110 1050 110 {}
N 950 110 950 160 {}
N 900 160 950 160 {}
N 900 160 900 180 {}
N 900 140 900 160 {}
N 940 110 950 110 {}
N 410 110 510 110 {}
N 560 140 560 160 {}
N 560 160 560 180 {}
N 510 110 510 160 {}
N 510 160 560 160 {}
N 510 110 520 110 {}
N 370 390 370 450 {}
N 370 370 370 390 {}
N 240 370 240 390 {}
N 240 390 370 390 {}
N 1090 370 1090 390 {}
N 1090 390 1220 390 {}
N 1220 370 1220 390 {}
N 1090 390 1090 450 {}
N 240 160 240 180 {}
N 240 160 370 160 {}
N 370 140 370 160 {}
N 370 160 370 180 {}
N 1090 140 1090 160 {}
N 1090 160 1090 180 {}
N 1090 160 1220 160 {}
N 1220 160 1220 180 {}
N 1220 240 1220 310 {}
N 1220 240 1300 240 {}
N 1130 340 1150 340 {}
N 1150 300 1150 340 {}
N 1150 340 1180 340 {}
N 1130 210 1170 210 {}
N 1170 210 1180 210 {}
N 1170 200 1170 210 {}
N 1010 480 1050 480 {}
N 900 410 900 420 {}
N 560 410 560 420 {}
N 1090 510 1090 520 {}
N 900 510 900 520 {}
N 560 510 560 520 {}
N 370 510 370 520 {}
N 120 370 120 380 {}
N 120 240 120 250 {}
N 900 300 900 310 {}
N 560 300 560 310 {}
N 1090 70 1090 80 {}
N 900 70 900 80 {}
N 560 70 560 80 {}
N 370 70 370 80 {}
N 410 480 420 480 {}
C {n2s_vdd_pin.sym} 370 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 250 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 240 0 0 {name=n2s_p11 lab=IIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1300 240 0 1 {name=n2s_p12 lab=IIN2 sim_pinnumber=4}
C {n2s_opin.sym} 480 340 0 0 {name=n2s_p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 1130 270 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 50 170 0 0 {name=n2s_p15 lab=IB1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 300 0 0 {name=n2s_p16 lab=IB2 sim_pinnumber=8}
C {n2s_ipin.sym} 1010 480 0 0 {name=n2s_p17 lab=IB3 sim_pinnumber=9}
C {n2s_ipin.sym} 860 380 0 0 {name=n2s_p18 lab=VCLK1 sim_pinnumber=10}
C {n2s_ipin.sym} 520 380 0 0 {name=n2s_p19 lab=VCLK2 sim_pinnumber=11}
C {n2s_pmos3__t1.sym} 410 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 520 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 940 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1050 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 180 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 180 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 330 180 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 180 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 860 180 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1130 180 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1180 180 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 160 310 0 1 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 310 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 330 310 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {TRANSMISSION_GATE.sym} 520 310 0 0 {name=XI3}
C {TRANSMISSION_GATE.sym} 860 310 0 0 {name=XI2}
C {n2s_nmos3__t1.sym} 1130 310 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1180 310 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 410 450 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 550 450 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 910 450 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 1050 450 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 560 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 900 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1090 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 120 380 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 370 520 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 560 520 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 900 520 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 1090 520 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 560 300 0 0 {name=n2s_n20 lab=VDD}
C {n2s_lab_below.sym} 560 420 0 0 {name=n2s_n21 lab=VSS}
C {n2s_lab.sym} 900 300 0 0 {name=n2s_n22 lab=VDD}
C {n2s_lab_below.sym} 900 420 0 0 {name=n2s_n23 lab=VSS}
C {n2s_lab.sym} 420 480 0 0 {name=n2s_n24 lab=IB3}
C {n2s_lab.sym} 1170 200 0 1 {name=n2s_n25 lab=IB1}
C {n2s_lab.sym} 1150 300 0 0 {name=n2s_n26 lab=IB2}
C {n2s_lab.sym} 750 240 0 0 {name=n2s_n27 lab=IB3}
C {n2s_lab.sym} 510 110 0 1 {name=n2s_n28 lab=net45}
C {n2s_lab.sym} 900 160 0 0 {name=n2s_n29 lab=net49}
C {n2s_lab.sym} 1090 390 0 0 {name=n2s_n30 lab=net23}
C {n2s_lab.sym} 1090 160 0 0 {name=n2s_n31 lab=net24}
C {n2s_lab.sym} 770 360 0 0 {name=n2s_n32 lab=net29}
C {n2s_lab.sym} 560 440 0 1 {name=n2s_n33 lab=net38}
C {n2s_lab.sym} 370 390 0 0 {name=n2s_n34 lab=net40}
C {n2s_lab.sym} 370 160 0 0 {name=n2s_n35 lab=net41}
