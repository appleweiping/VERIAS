v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 450 540 450 {}
N 520 250 520 450 {}
N 500 250 520 250 {}
N 260 450 280 450 {}
N 280 250 280 450 {}
N 280 250 300 250 {}
N 680 290 740 290 {}
N 680 290 680 340 {}
N 680 240 680 290 {}
N 680 160 680 240 {}
N 660 240 680 240 {}
N 600 240 600 250 {}
N 600 370 640 370 {}
N 600 310 600 370 {}
N 460 310 600 310 {}
N 460 310 460 340 {}
N 460 280 460 310 {}
N 400 370 420 370 {}
N 380 370 400 370 {}
N 400 310 400 370 {}
N 340 310 400 310 {}
N 340 310 340 340 {}
N 340 280 340 310 {}
N 440 200 440 250 {}
N 440 250 460 250 {}
N 360 200 360 250 {}
N 340 250 360 250 {}
N 460 200 460 220 {}
N 440 200 460 200 {}
N 400 200 440 200 {}
N 360 200 400 200 {}
N 340 200 360 200 {}
N 340 200 340 220 {}
N 400 160 400 200 {}
N 620 130 640 130 {}
N 620 50 620 130 {}
N 300 50 620 50 {}
N 300 50 300 130 {}
N 300 130 360 130 {}
N 240 130 300 130 {}
N 220 130 240 130 {}
N 240 130 240 190 {}
N 180 190 240 190 {}
N 180 190 180 340 {}
N 180 160 180 190 {}
N 120 370 140 370 {}
N 100 370 120 370 {}
N 120 310 120 370 {}
N 60 310 120 310 {}
N 60 310 60 340 {}
N 60 160 60 310 {}
N 60 80 60 100 {}
N 10 80 60 80 {}
C {n2s_iopin.sym} 740 290 0 1 {name=n2s_p12 lab=VOUT sim_pinnumber=1}
C {n2s_iopin.sym} 540 450 0 1 {name=n2s_p11 lab=VINP sim_pinnumber=2}
C {n2s_iopin.sym} 260 450 0 0 {name=n2s_p10 lab=VINN sim_pinnumber=3}
C {n2s_vdd_pin.sym} 180 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_isrc.sym} 40 100 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 340 0 1 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 340 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 220 100 0 1 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 100 0 0 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 300 220 0 0 {name=M7 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 500 220 0 1 {name=M6 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 340 0 1 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 340 0 0 {name=M2 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 100 0 0 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 340 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 590 250 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 600 230 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 680 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 60 400 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 180 400 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 340 400 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 460 400 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 680 400 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 10 80 0 0 {name=n2s_n9 lab=VDD}
