v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 50 100 50 {}
N 70 20 100 20 {}
N 830 160 830 180 {}
N 830 80 830 100 {}
N 1040 150 1040 400 {}
N 760 310 840 310 {}
N 760 310 760 320 {}
N 760 280 760 310 {}
N 840 250 860 250 {}
N 800 250 840 250 {}
N 920 250 930 250 {}
N 980 20 980 120 {}
N 880 120 880 200 {}
N 860 200 880 200 {}
N 980 120 1000 120 {}
N 940 120 980 120 {}
N 880 120 940 120 {}
N 860 120 880 120 {}
N 760 200 800 200 {}
N 760 120 800 120 {}
N 760 200 760 220 {}
N 760 120 760 200 {}
N 760 100 760 120 {}
N 370 160 370 180 {}
N 370 80 370 100 {}
N 540 430 560 430 {}
N 760 380 760 400 {}
N 600 400 760 400 {}
N 440 400 600 400 {}
N 440 380 440 400 {}
N 160 150 160 400 {}
N 360 310 440 310 {}
N 440 310 440 320 {}
N 440 280 440 310 {}
N 360 250 400 250 {}
N 340 250 360 250 {}
N 270 250 280 250 {}
N 230 20 230 120 {}
N 320 120 320 200 {}
N 320 200 340 200 {}
N 200 120 230 120 {}
N 230 120 260 120 {}
N 260 120 320 120 {}
N 320 120 340 120 {}
N 400 200 440 200 {}
N 400 120 440 120 {}
N 440 200 440 220 {}
N 440 120 440 200 {}
N 440 100 440 120 {}
C {n2s_vdd_pin.sym} 440 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 460 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 270 250 0 0 {name=n2s_p2 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 930 250 0 1 {name=n2s_p10 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 230 20 0 0 {name=n2s_p6 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 980 20 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 540 430 0 0 {name=n2s_p8 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 70 50 0 0 {name=n2s_p16 lab=VCLK1 sim_pinnumber=8}
C {n2s_iopin.sym} 70 20 0 0 {name=n2s_p15 lab=VCLK2 sim_pinnumber=9}
C {n2s_ind_v__t1.sym} 430 40 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_sw_p3_h_fv__t1.sym} 400 100 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h_fv__t1.sym} 400 180 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 400 220 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_v__t1.sym} 350 250 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 280 240 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 430 320 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_cap_v__t1.sym} 250 60 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 160 90 0 0 {name=n2s_r4 lab=VDD}
C {n2s_nmos3__t1.sym} 200 90 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 150 400 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 560 400 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 600 460 0 0 {name=n2s_r7 lab=VSS}
C {n2s_vdd.sym} 760 40 0 0 {name=n2s_r9 lab=VDD}
C {n2s_ind_v__t1.sym} 750 40 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_sw_p3_h_fv__t1.sym} 800 100 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h_fv__t1.sym} 800 180 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 800 220 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_v__t1.sym} 830 250 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 920 240 0 1 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 750 320 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 940 60 0 0 {name=n2s_r11 lab=VDD}
C {n2s_cap_v__t1.sym} 930 60 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 1040 90 0 0 {name=n2s_r12 lab=VDD}
C {n2s_nmos3__t1.sym} 1000 90 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 1030 400 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 1040 460 0 0 {name=n2s_r13 lab=VSS}
C {n2s_lab.sym} 370 80 0 0 {name=n2s_n17 lab=VCLK2}
C {n2s_lab.sym} 370 160 0 0 {name=n2s_n18 lab=VCLK1}
C {n2s_lab.sym} 830 80 0 0 {name=n2s_n19 lab=VCLK2}
C {n2s_lab.sym} 830 160 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 100 20 0 0 {name=n2s_n21 lab=VCLK2}
C {n2s_lab.sym} 100 50 0 0 {name=n2s_n22 lab=VCLK1}
