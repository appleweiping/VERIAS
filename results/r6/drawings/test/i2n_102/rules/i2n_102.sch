v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 110 400 110 {}
N 440 380 440 400 {}
N 440 380 530 380 {}
N 530 160 530 380 {}
N 440 160 530 160 {}
N 390 110 390 160 {}
N 390 160 440 160 {}
N 440 140 440 160 {}
N 320 110 390 110 {}
N 280 390 280 400 {}
N 280 390 310 390 {}
N 310 350 310 390 {}
N 310 310 310 350 {}
N 310 310 380 310 {}
N 210 350 310 350 {}
N 210 270 210 350 {}
N 150 270 210 270 {}
N 120 140 120 160 {}
N 120 160 160 160 {}
N 120 300 120 400 {}
N 80 300 120 300 {}
N 80 270 80 300 {}
N 120 160 120 230 {}
N 80 230 120 230 {}
N 80 230 80 270 {}
N 80 270 90 270 {}
N 160 110 240 110 {}
N 240 110 240 150 {}
N 240 150 280 150 {}
N 280 150 280 240 {}
N 280 140 280 150 {}
N 500 290 510 290 {}
N 510 290 510 360 {}
N 390 360 510 360 {}
N 390 360 390 430 {}
N 390 430 400 430 {}
N 340 250 370 250 {}
N 370 250 370 270 {}
N 370 270 380 270 {}
N 200 250 230 250 {}
N 230 250 230 270 {}
N 230 270 240 270 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 440 460 440 470 {}
N 280 460 280 470 {}
N 120 460 120 470 {}
N 280 300 280 310 {}
C {n2s_iopin.sym} 340 250 0 0 {name=n2s_p10 lab=VREF sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 160 160 0 1 {name=n2s_p9 lab=VOUT sim_pinnumber=3}
C {n2s_iopin.sym} 200 250 0 0 {name=n2s_p8 lab=VBIAS sim_pinnumber=4}
C {n2s_pmos3.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 260 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 240 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 380 240 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_isrc.sym} 100 400 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 400 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 280 310 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 120 470 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 280 470 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 440 470 0 0 {name=n2s_r7 lab=0}
C {n2s_note.sym} 82 522 0 0 {name=n2s_t11 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 390 110 0 0 {name=n2s_n12 lab=net2}
C {n2s_lab.sym} 310 350 0 0 {name=n2s_n13 lab=net1}
C {n2s_lab.sym} 280 150 0 0 {name=n2s_n14 lab=net4}
C {n2s_note_net.sym} 439 347 0 0 {name=n2s_t15 txt=net3}
