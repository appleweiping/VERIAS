v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 310 190 310 {}
N 190 210 190 310 {}
N 190 210 280 210 {}
N 280 140 280 180 {}
N 280 180 280 210 {}
N 280 210 280 220 {}
N 190 310 190 360 {}
N 280 180 740 180 {}
N 740 180 740 220 {}
N 740 150 740 160 {}
N 740 160 830 160 {}
N 830 160 830 310 {}
N 830 310 980 310 {}
N 830 310 830 360 {}
N 550 210 550 220 {}
N 470 210 470 220 {}
N 470 210 550 210 {}
N 550 150 740 150 {}
N 550 150 550 210 {}
N 740 140 740 150 {}
N 240 390 340 390 {}
N 240 340 240 390 {}
N 120 340 240 340 {}
N 120 340 120 360 {}
N 120 140 120 340 {}
N 900 340 900 360 {}
N 780 340 900 340 {}
N 780 340 780 390 {}
N 680 390 780 390 {}
N 900 140 900 340 {}
N 380 430 380 440 {}
N 340 440 380 440 {}
N 380 430 640 430 {}
N 640 420 640 430 {}
N 380 420 380 430 {}
N 470 280 470 350 {}
N 380 350 470 350 {}
N 280 280 280 350 {}
N 280 350 380 350 {}
N 380 350 380 360 {}
N 740 280 740 350 {}
N 640 350 740 350 {}
N 550 280 550 350 {}
N 550 350 640 350 {}
N 640 350 640 360 {}
N 120 420 120 440 {}
N 80 440 120 440 {}
N 940 390 980 390 {}
N 40 390 80 390 {}
N 830 420 830 430 {}
N 190 420 190 430 {}
N 690 250 700 250 {}
N 420 250 430 250 {}
N 590 250 600 250 {}
N 320 250 330 250 {}
N 900 70 900 80 {}
N 740 70 740 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 900 420 900 430 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 190 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 980 390 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 310 0 0 {name=n2s_p8 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 980 310 0 1 {name=n2s_p9 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 340 440 0 0 {name=n2s_p7 lab=IB1 sim_pinnumber=7}
C {n2s_ipin.sym} 80 440 0 0 {name=n2s_p10 lab=IB2 sim_pinnumber=8}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 270 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 750 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 910 80 0 1 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 320 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 430 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 590 220 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 700 220 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 360 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v_fv__t1.sym} 180 360 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 340 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 680 360 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 840 360 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 940 360 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 740 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 900 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 830 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab_below.sym} 900 430 0 0 {name=n2s_n13 lab=IB2}
C {n2s_lab.sym} 330 250 0 0 {name=n2s_n14 lab=VIN1}
C {n2s_lab.sym} 600 250 0 0 {name=n2s_n15 lab=VIN1}
C {n2s_lab.sym} 420 250 0 1 {name=n2s_n16 lab=VIN2}
C {n2s_lab.sym} 690 250 0 1 {name=n2s_n17 lab=VIN2}
C {n2s_lab.sym} 900 340 0 1 {name=n2s_n18 lab=net42}
C {n2s_lab.sym} 640 350 0 0 {name=n2s_n19 lab=net44}
C {n2s_lab.sym} 380 350 0 0 {name=n2s_n20 lab=net46}
C {n2s_lab.sym} 120 340 0 0 {name=n2s_n21 lab=net48}
