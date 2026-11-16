v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 920 320 960 320 {}
N 920 320 920 360 {}
N 920 300 920 320 {}
N 440 300 920 300 {}
N 440 200 470 200 {}
N 440 300 440 360 {}
N 440 200 440 300 {}
N 440 140 440 200 {}
N 1080 320 1120 320 {}
N 600 260 600 360 {}
N 600 200 600 260 {}
N 530 200 600 200 {}
N 600 260 1080 260 {}
N 1080 320 1080 360 {}
N 1080 260 1080 320 {}
N 1080 140 1080 260 {}
N 1120 670 1400 670 {}
N 1400 670 1400 780 {}
N 1400 430 1450 430 {}
N 1400 420 1400 430 {}
N 1400 430 1400 670 {}
N 120 670 400 670 {}
N 120 430 120 670 {}
N 120 420 120 430 {}
N 120 670 120 780 {}
N 70 430 120 430 {}
N 1080 600 1240 600 {}
N 1240 280 1240 600 {}
N 920 430 1080 430 {}
N 920 420 920 430 {}
N 1080 600 1080 640 {}
N 1080 430 1080 600 {}
N 1080 420 1080 430 {}
N 280 600 440 600 {}
N 280 280 280 600 {}
N 440 430 600 430 {}
N 600 420 600 430 {}
N 440 600 440 640 {}
N 440 430 440 600 {}
N 440 420 440 430 {}
N 760 390 760 400 {}
N 840 370 850 370 {}
N 850 370 850 390 {}
N 850 390 880 390 {}
N 760 390 850 390 {}
N 640 390 760 390 {}
N 120 140 120 250 {}
N 120 250 240 250 {}
N 120 250 120 360 {}
N 1280 250 1400 250 {}
N 1400 140 1400 250 {}
N 1400 250 1400 360 {}
N 760 470 760 480 {}
N 760 460 760 470 {}
N 720 470 760 470 {}
N 70 840 120 840 {}
N 70 80 120 80 {}
N 1120 390 1140 390 {}
N 1140 390 1140 540 {}
N 760 540 1140 540 {}
N 380 540 760 540 {}
N 380 390 380 540 {}
N 380 390 400 390 {}
N 360 390 380 390 {}
N 940 380 940 390 {}
N 920 390 940 390 {}
N 460 380 460 390 {}
N 440 390 460 390 {}
N 1060 390 1080 390 {}
N 1060 380 1060 390 {}
N 580 380 580 390 {}
N 580 390 600 390 {}
N 1080 700 1080 710 {}
N 440 700 440 710 {}
N 1240 210 1240 220 {}
N 280 210 280 220 {}
N 1080 70 1080 80 {}
N 440 70 440 80 {}
N 1400 840 1400 850 {}
N 1400 70 1400 80 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 710 0 0 {name=n2s_p9 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 960 320 0 1 {name=n2s_p13 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 1120 320 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 70 80 0 0 {name=n2s_p17 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 70 840 0 0 {name=n2s_p18 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 720 470 0 0 {name=n2s_p11 lab=VB3 sim_pinnumber=7}
C {n2s_ipin.sym} 70 430 0 0 {name=n2s_p15 lab=VRF1 sim_pinnumber=8}
C {n2s_ipin.sym} 1450 430 0 1 {name=n2s_p16 lab=VRF2 sim_pinnumber=9}
C {n2s_ipin.sym} 360 390 0 0 {name=n2s_p19 lab=VLO1 sim_pinnumber=10}
C {n2s_ipin.sym} 840 370 0 0 {name=n2s_p12 lab=VLO2 sim_pinnumber=11}
C {n2s_res_v_fv__t1.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 430 80 0 0 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1090 80 0 1 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1410 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 240 220 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 470 190 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 1280 220 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 110 360 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos4__t1.sym} 400 360 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 640 360 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 880 360 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 1120 360 0 1 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_cap_v__t1.sym} 1410 360 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 750 400 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 400 640 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v_fv__t1.sym} 750 480 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 1120 640 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 780 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 1410 780 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 280 210 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1240 210 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 460 380 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 580 380 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 940 380 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 1060 380 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 1080 710 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 1400 70 0 0 {name=n2s_n20 lab=VB1}
C {n2s_lab_below.sym} 1400 850 0 0 {name=n2s_n21 lab=VB2}
C {n2s_lab_below.sym} 440 430 0 0 {name=n2s_n22 lab=net4}
C {n2s_lab_below.sym} 1080 430 0 0 {name=n2s_n23 lab=net7}
C {n2s_lab.sym} 1400 250 0 0 {name=n2s_n24 lab=net10}
C {n2s_lab.sym} 120 250 0 0 {name=n2s_n25 lab=net2}
