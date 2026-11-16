v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 680 270 740 270 {}
N 320 270 360 270 {}
N 240 210 250 210 {}
N 40 590 120 590 {}
N 40 330 120 330 {}
N 40 210 80 210 {}
N 160 360 160 560 {}
N 160 270 160 300 {}
N 200 240 200 270 {}
N 160 270 200 270 {}
N 120 270 160 270 {}
N 120 240 120 270 {}
N 620 550 680 550 {}
N 620 410 620 550 {}
N 440 410 620 410 {}
N 440 410 440 460 {}
N 440 460 460 460 {}
N 360 520 440 520 {}
N 440 500 440 520 {}
N 440 500 460 500 {}
N 400 470 420 470 {}
N 420 470 420 540 {}
N 420 540 600 540 {}
N 600 490 600 540 {}
N 580 490 600 490 {}
N 580 470 640 470 {}
N 580 230 600 230 {}
N 600 230 600 290 {}
N 410 290 600 290 {}
N 410 210 410 290 {}
N 400 210 410 210 {}
N 580 210 640 210 {}
N 450 200 460 200 {}
N 450 140 450 200 {}
N 430 240 460 240 {}
N 430 170 430 240 {}
N 360 170 430 170 {}
N 450 140 680 140 {}
N 200 140 450 140 {}
N 200 140 200 180 {}
N 120 110 360 110 {}
N 120 110 120 180 {}
N 520 590 520 610 {}
N 520 590 640 590 {}
N 400 590 520 590 {}
N 520 330 520 360 {}
N 520 330 640 330 {}
N 400 330 520 330 {}
N 520 40 520 70 {}
N 520 70 640 70 {}
N 400 70 520 70 {}
N 680 550 680 560 {}
N 680 500 680 550 {}
N 680 360 680 440 {}
N 680 270 680 300 {}
N 680 240 680 270 {}
N 680 140 680 180 {}
N 680 100 680 140 {}
N 360 520 360 560 {}
N 360 500 360 520 {}
N 360 360 360 440 {}
N 360 270 360 300 {}
N 360 240 360 270 {}
N 360 170 360 180 {}
N 360 110 360 170 {}
N 360 100 360 110 {}
C {n2s_iopin.sym} 320 270 0 0 {name=n2s_p10 lab=VOUT_p sim_pinnumber=1}
C {n2s_iopin.sym} 520 360 0 0 {name=n2s_p13 lab=V4 sim_pinnumber=2}
C {n2s_iopin.sym} 740 270 0 1 {name=n2s_p11 lab=VOUT_m sim_pinnumber=3}
C {n2s_iopin.sym} 520 610 0 0 {name=n2s_p14 lab=VCMFB sim_pinnumber=4}
C {n2s_iopin.sym} 40 590 0 0 {name=n2s_p8 lab=V1 sim_pinnumber=5}
C {n2s_iopin.sym} 40 330 0 0 {name=n2s_p7 lab=V2 sim_pinnumber=6}
C {n2s_iopin.sym} 250 210 0 1 {name=n2s_p9 lab=VIN_p sim_pinnumber=7}
C {n2s_iopin.sym} 40 210 0 0 {name=n2s_p6 lab=VIN_n sim_pinnumber=8}
C {n2s_iopin.sym} 520 40 0 0 {name=n2s_p12 lab=V3 sim_pinnumber=9}
C {n2s_vdd_pin.sym} 360 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 400 40 0 1 {name=M13 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 400 180 0 1 {name=M11 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 300 0 1 {name=M1 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 440 0 1 {name=M5 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 400 560 0 1 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 640 40 0 0 {name=M14 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 640 180 0 0 {name=M12 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 640 300 0 0 {name=M2 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 640 440 0 0 {name=M6 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 640 560 0 0 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_FD.sym} 460 170 0 0 {name=X2 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_bb_OPAMP_FD.sym} 460 430 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_nmos_bs3__t1.sym} 80 180 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 240 180 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 120 300 0 0 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 120 560 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 680 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 360 620 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 680 620 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 160 620 0 0 {name=n2s_r5 lab=0}
