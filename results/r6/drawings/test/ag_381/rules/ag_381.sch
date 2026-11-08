v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 350 780 350 {}
N 780 350 780 410 {}
N 500 410 780 410 {}
N 500 310 500 410 {}
N 420 310 500 310 {}
N 420 310 420 320 {}
N 780 350 920 350 {}
N 920 350 980 350 {}
N 1320 310 1320 320 {}
N 1320 310 1360 310 {}
N 1360 310 1360 420 {}
N 920 420 1360 420 {}
N 920 350 920 420 {}
N 420 140 420 150 {}
N 370 150 420 150 {}
N 160 110 370 110 {}
N 370 110 370 150 {}
N 370 150 370 280 {}
N 720 380 720 390 {}
N 510 390 720 390 {}
N 510 280 510 390 {}
N 370 280 510 280 {}
N 370 280 370 350 {}
N 370 350 380 350 {}
N 1020 380 1020 390 {}
N 940 110 940 400 {}
N 940 400 1020 400 {}
N 1020 390 1020 400 {}
N 1320 380 1320 390 {}
N 1020 390 1320 390 {}
N 940 110 980 110 {}
N 760 110 940 110 {}
N 200 590 380 590 {}
N 200 350 200 590 {}
N 190 350 200 350 {}
N 160 350 190 350 {}
N 190 70 190 350 {}
N 120 60 120 80 {}
N 120 60 190 60 {}
N 190 60 190 70 {}
N 420 70 420 80 {}
N 190 70 420 70 {}
N 420 620 420 650 {}
N 420 650 720 650 {}
N 720 620 720 650 {}
N 1020 550 1020 560 {}
N 720 550 1020 550 {}
N 720 550 720 560 {}
N 420 380 420 560 {}
N 120 140 120 320 {}
N 720 140 720 320 {}
N 1020 140 1020 320 {}
N 120 380 120 560 {}
N 420 590 480 590 {}
N 480 590 480 600 {}
N 480 350 480 360 {}
N 420 350 480 350 {}
N 80 350 120 350 {}
N 80 350 80 360 {}
N 80 110 80 120 {}
N 80 110 120 110 {}
N 960 590 960 600 {}
N 960 590 980 590 {}
N 60 590 60 600 {}
N 60 590 80 590 {}
N 1020 620 1020 630 {}
N 120 620 120 630 {}
N 1020 70 1020 80 {}
N 720 70 720 80 {}
N 1000 620 1000 630 {}
N 100 620 100 630 {}
C {n2s_vdd_pin.sym} 720 70 0 0 {name=p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 120 0 0 {name=p1 lab=VSS sim_pinnumber=2}
C {n2s_nmos4.sym} 160 80 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 410 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 80 0 1 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 980 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 320 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 320 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 320 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 980 320 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1310 320 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 80 560 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 560 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 710 560 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 980 560 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1020 70 0 0 {name=r3 lab=VDD}
C {n2s_gnd_named.sym} 80 360 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 480 360 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 120 630 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 60 600 0 0 {name=r7 lab=VSS}
C {n2s_lab_below.sym} 100 630 0 1 {name=n8 lab=0}
C {n2s_gnd_named.sym} 480 600 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 1020 630 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 960 600 0 0 {name=r11 lab=VSS}
C {n2s_lab_below.sym} 1000 630 0 1 {name=n12 lab=0}
