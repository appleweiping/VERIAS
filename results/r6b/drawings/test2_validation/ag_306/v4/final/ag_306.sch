v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 510 210 650 210 {}
N 510 210 510 260 {}
N 510 310 540 310 {}
N 510 260 510 310 {}
N 430 260 510 260 {}
N 430 260 430 280 {}
N 430 240 430 260 {}
N 50 210 190 210 {}
N 190 210 190 260 {}
N 160 310 190 310 {}
N 190 260 190 310 {}
N 190 260 270 260 {}
N 270 260 270 280 {}
N 270 240 270 260 {}
N 580 420 580 440 {}
N 580 350 650 350 {}
N 580 350 580 360 {}
N 580 340 580 350 {}
N 50 440 120 440 {}
N 120 420 120 440 {}
N 50 350 120 350 {}
N 120 350 120 360 {}
N 120 340 120 350 {}
N 350 370 360 370 {}
N 360 370 360 410 {}
N 310 410 360 410 {}
N 360 410 390 410 {}
N 310 110 360 110 {}
N 350 70 360 70 {}
N 360 70 360 110 {}
N 360 110 390 110 {}
N 310 210 360 210 {}
N 360 210 390 210 {}
N 360 170 360 210 {}
N 350 170 360 170 {}
N 310 310 360 310 {}
N 360 310 390 310 {}
N 360 270 360 310 {}
N 350 270 360 270 {}
N 430 340 430 380 {}
N 270 340 270 380 {}
N 430 140 430 180 {}
N 270 140 270 180 {}
N 430 440 430 450 {}
N 270 440 270 450 {}
N 580 270 580 280 {}
N 120 270 120 280 {}
N 430 70 430 80 {}
N 270 70 270 80 {}
C {n2s_vdd_pin.sym} 270 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 270 450 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 50 210 0 0 {name=n2s_p13 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 650 210 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 350 270 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 350 170 0 0 {name=n2s_p10 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 350 70 0 0 {name=n2s_p11 lab=VB3 sim_pinnumber=7}
C {n2s_ipin.sym} 350 370 0 0 {name=n2s_p12 lab=VB4 sim_pinnumber=8}
C {n2s_iopin.sym} 50 350 0 0 {name=n2s_p7 lab=IB1 sim_pinnumber=9}
C {n2s_iopin.sym} 650 350 0 1 {name=n2s_p8 lab=IB2 sim_pinnumber=10}
C {n2s_opin.sym} 50 440 0 0 {name=n2s_p15 lab=VCM1 sim_pinnumber=11}
C {n2s_pmos3__t1.sym} 310 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 390 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 310 180 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 390 180 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 280 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 310 280 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 390 280 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 540 280 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v_fv__t1.sym} 110 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 310 380 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 390 380 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 570 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 430 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 120 270 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 580 270 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 430 450 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 580 440 0 0 {name=n2s_n16 lab=VCM1}
C {n2s_note_net.sym} 231 156 0 0 {name=n2s_t17 txt=net027}
C {n2s_note_net.sym} 435 156 0 0 {name=n2s_t18 txt=net028}
C {n2s_note_net.sym} 231 356 0 0 {name=n2s_t19 txt=net029}
C {n2s_note_net.sym} 435 356 0 0 {name=n2s_t20 txt=net030}
