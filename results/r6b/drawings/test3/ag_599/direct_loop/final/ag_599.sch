v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 560 500 570 {}
N 200 560 200 570 {}
N 500 490 600 490 {}
N 110 490 200 490 {}
N 500 490 500 500 {}
N 500 480 500 490 {}
N 200 490 200 500 {}
N 200 480 200 490 {}
N 540 450 600 450 {}
N 110 450 160 450 {}
N 370 320 370 330 {}
N 370 230 370 240 {}
N 370 140 370 150 {}
N 370 50 370 60 {}
N 320 310 350 310 {}
N 350 310 350 330 {}
N 320 220 350 220 {}
N 350 220 350 240 {}
N 320 130 350 130 {}
N 350 130 350 150 {}
N 320 40 350 40 {}
N 350 40 350 60 {}
N 460 350 500 350 {}
N 380 350 400 350 {}
N 300 350 320 350 {}
N 200 350 240 350 {}
N 460 260 500 260 {}
N 380 260 400 260 {}
N 300 260 320 260 {}
N 200 260 240 260 {}
N 460 170 500 170 {}
N 380 170 400 170 {}
N 300 170 320 170 {}
N 200 170 240 170 {}
N 460 80 500 80 {}
N 380 80 400 80 {}
N 300 80 320 80 {}
N 200 80 240 80 {}
N 500 350 500 420 {}
N 500 260 500 350 {}
N 500 170 500 260 {}
N 500 80 500 170 {}
N 500 80 600 80 {}
N 200 350 200 420 {}
N 200 260 200 350 {}
N 200 170 200 260 {}
N 200 80 200 170 {}
N 110 80 200 80 {}
C {n2s_vdd_pin.sym} 370 50 0 0 {name=n2s_p3 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 200 570 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 110 450 0 0 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 600 450 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 110 490 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 600 490 0 1 {name=n2s_p16 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 110 80 0 0 {name=n2s_p11 lab=IB1 sim_pinnumber=7}
C {n2s_iopin.sym} 600 80 0 1 {name=n2s_p12 lab=IB2 sim_pinnumber=8}
C {n2s_iopin.sym} 320 40 0 0 {name=n2s_p7 lab=VCONT1 sim_pinnumber=9}
C {n2s_iopin.sym} 320 130 0 0 {name=n2s_p8 lab=VCONT2 sim_pinnumber=10}
C {n2s_iopin.sym} 320 220 0 0 {name=n2s_p9 lab=VCONT3 sim_pinnumber=11}
C {n2s_iopin.sym} 320 310 0 0 {name=n2s_p10 lab=VCONT4 sim_pinnumber=12}
C {n2s_res_h__t1.sym} 240 70 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_sw_p4_h_fv__t1.sym} 320 60 0 0 {name=M5 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 400 70 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 240 160 0 0 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_sw_p4_h_fv__t1.sym} 320 150 0 0 {name=M4 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 400 160 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 240 250 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_sw_p4_h_fv__t1.sym} 320 240 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 400 250 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 240 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_sw_p4_h_fv__t1.sym} 320 330 0 0 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 400 340 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_pmos_bs3__t1.sym} 160 420 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 540 420 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_res_v__t1.sym} 190 500 0 0 {name=R9 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 490 500 0 0 {name=R8 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 500 570 0 0 {name=n2s_r2 lab=VSS}
C {n2s_vdd.sym} 370 140 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 370 230 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 370 320 0 0 {name=n2s_r6 lab=VDD}
