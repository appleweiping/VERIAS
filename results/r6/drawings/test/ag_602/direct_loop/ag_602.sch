v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1360 330 1440 330 {}
N 1260 130 1320 130 {}
N 1360 330 1360 500 {}
N 1360 160 1360 330 {}
N 1280 530 1320 530 {}
N 1280 400 1280 530 {}
N 1220 400 1280 400 {}
N 1120 530 1180 530 {}
N 1220 400 1220 500 {}
N 1220 160 1220 400 {}
N 1000 530 1050 530 {}
N 790 530 860 530 {}
N 790 330 860 330 {}
N 790 230 860 230 {}
N 790 130 860 130 {}
N 960 480 960 500 {}
N 900 480 960 480 {}
N 900 480 900 500 {}
N 900 460 900 480 {}
N 900 360 900 400 {}
N 1140 130 1180 130 {}
N 1140 130 1140 290 {}
N 900 290 1140 290 {}
N 900 290 900 300 {}
N 900 270 900 290 {}
N 900 260 900 270 {}
N 900 180 920 180 {}
N 920 180 920 230 {}
N 900 230 920 230 {}
N 900 180 900 200 {}
N 900 160 900 180 {}
N 740 270 900 270 {}
N 740 160 740 270 {}
N 600 430 860 430 {}
N 660 130 700 130 {}
N 660 130 660 200 {}
N 600 200 660 200 {}
N 490 130 560 130 {}
N 600 430 600 500 {}
N 600 200 600 430 {}
N 600 160 600 200 {}
N 530 530 560 530 {}
N 530 350 530 530 {}
N 460 350 530 350 {}
N 360 530 420 530 {}
N 460 350 460 500 {}
N 460 160 460 350 {}
N 390 130 420 130 {}
N 390 130 390 200 {}
N 320 200 390 200 {}
N 210 430 280 430 {}
N 320 460 320 500 {}
N 320 200 320 400 {}
N 320 160 320 200 {}
N 190 530 280 530 {}
N 190 280 190 530 {}
N 190 130 190 280 {}
N 190 130 280 130 {}
N 140 280 190 280 {}
N 140 280 140 300 {}
N 140 260 140 280 {}
N 80 330 100 330 {}
N 80 280 80 330 {}
N 80 230 80 280 {}
N 80 230 100 230 {}
N 30 280 80 280 {}
N -50 480 10 480 {}
N -50 430 10 430 {}
N -50 600 10 600 {}
N -50 80 10 80 {}
C {n2s_vdd_pin.sym} 140 200 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 140 360 0 0 {name=n2s_p10 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 1440 330 0 1 {name=n2s_p23 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} -50 480 0 0 {name=n2s_p22 lab=VCONT1 sim_pinnumber=4}
C {n2s_iopin.sym} -50 430 0 0 {name=n2s_p21 lab=VCLK1 sim_pinnumber=5}
C {n2s_pmos3.sym} 280 100 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 400 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 500 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 420 100 0 0 {name=M16 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 500 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 100 0 0 {name=M17 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 700 100 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 860 100 0 0 {name=M18 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 860 200 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 860 300 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 860 400 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 860 500 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1000 500 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1180 100 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1180 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1320 100 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1320 500 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 320 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 600 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 740 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 900 100 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 1220 100 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 1360 100 0 0 {name=n2s_r8 lab=VDD}
C {n2s_vdd.sym} 10 80 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 320 560 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 460 560 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 600 560 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 900 560 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 960 560 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 1220 560 0 0 {name=n2s_r16 lab=VSS}
C {n2s_gnd_named.sym} 1360 560 0 0 {name=n2s_r17 lab=VSS}
C {n2s_gnd_named.sym} 10 600 0 0 {name=n2s_r18 lab=VSS}
C {n2s_lab.sym} -50 80 0 0 {name=n2s_n19 lab=VDD}
C {n2s_lab.sym} -50 600 0 0 {name=n2s_n20 lab=VSS}
C {n2s_lab.sym} 30 280 0 0 {name=n2s_n24 lab=VOUT1}
C {n2s_lab.sym} 10 430 0 0 {name=n2s_n25 lab=VCLK1}
C {n2s_lab.sym} 10 480 0 0 {name=n2s_n26 lab=VCONT1}
C {n2s_lab.sym} 210 430 0 0 {name=n2s_n27 lab=VCLK1}
C {n2s_lab.sym} 360 530 0 0 {name=n2s_n28 lab=VCLK1}
C {n2s_lab.sym} 490 130 0 0 {name=n2s_n29 lab=VCLK1}
C {n2s_lab.sym} 790 130 0 0 {name=n2s_n30 lab=VCONT1}
C {n2s_lab.sym} 790 230 0 0 {name=n2s_n31 lab=VOUT1}
C {n2s_lab.sym} 790 330 0 0 {name=n2s_n32 lab=VCLK1}
C {n2s_lab.sym} 790 530 0 0 {name=n2s_n33 lab=VCONT1}
C {n2s_lab.sym} 1050 530 0 0 {name=n2s_n34 lab=VOUT1}
C {n2s_lab.sym} 1120 530 0 0 {name=n2s_n35 lab=VCLK1}
C {n2s_lab.sym} 1260 130 0 0 {name=n2s_n36 lab=VCLK1}
