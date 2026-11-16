v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 10 430 360 430 {}
N 400 370 400 400 {}
N 700 340 700 370 {}
N 400 370 700 370 {}
N 100 370 400 370 {}
N 100 340 100 370 {}
N 740 310 790 310 {}
N 10 310 60 310 {}
N 530 130 560 130 {}
N 530 130 530 230 {}
N 240 130 270 130 {}
N 270 130 270 230 {}
N 530 230 580 230 {}
N 270 230 530 230 {}
N 220 230 270 230 {}
N 700 260 790 260 {}
N 640 230 700 230 {}
N 600 190 700 190 {}
N 600 160 600 190 {}
N 700 260 700 280 {}
N 700 230 700 260 {}
N 700 190 700 230 {}
N 700 160 700 190 {}
N 10 260 100 260 {}
N 100 230 160 230 {}
N 100 190 200 190 {}
N 200 160 200 190 {}
N 100 260 100 280 {}
N 100 230 100 260 {}
N 100 190 100 230 {}
N 100 160 100 190 {}
N 440 130 460 130 {}
N 740 130 780 130 {}
N 10 130 60 130 {}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 400 160 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 10 310 0 0 {name=n2s_p10 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 790 310 0 1 {name=n2s_p13 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 10 260 0 0 {name=n2s_p9 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 790 260 0 1 {name=n2s_p12 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 10 130 0 0 {name=n2s_p8 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 10 430 0 0 {name=n2s_p11 lab=VB2 sim_pinnumber=8}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p2 lab=IB1 sim_pinnumber=9}
C {n2s_iopin.sym} 460 130 0 1 {name=n2s_p14 lab=VCM1 sim_pinnumber=10}
C {n2s_pmos_bs3__t1.sym} 60 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 240 100 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 100 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 100 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 740 100 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_res_h__t1.sym} 160 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 580 220 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 60 280 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 740 280 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 360 400 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r3 lab=IB1}
C {n2s_vdd.sym} 600 100 0 0 {name=n2s_r4 lab=IB1}
C {n2s_vdd.sym} 700 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 400 460 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 780 130 0 0 {name=n2s_n15 lab=VB1}
