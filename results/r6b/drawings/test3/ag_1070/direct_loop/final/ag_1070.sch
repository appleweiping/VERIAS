v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 440 660 440 {}
N 250 440 280 440 {}
N 550 350 600 350 {}
N 320 350 340 350 {}
N 410 470 420 470 {}
N 400 310 400 350 {}
N 400 350 420 350 {}
N 840 250 860 250 {}
N 740 130 760 130 {}
N 30 250 80 250 {}
N 130 130 180 130 {}
N 740 350 860 350 {}
N 60 400 80 400 {}
N 120 430 120 450 {}
N 120 350 120 370 {}
N 120 350 180 350 {}
N 60 350 120 350 {}
N 460 400 460 440 {}
N 460 380 460 400 {}
N 640 380 640 400 {}
N 280 380 280 400 {}
N 700 380 700 400 {}
N 640 400 700 400 {}
N 460 400 640 400 {}
N 280 400 460 400 {}
N 220 400 280 400 {}
N 220 380 220 400 {}
N 700 300 700 320 {}
N 640 300 640 320 {}
N 640 280 640 300 {}
N 640 300 700 300 {}
N 700 300 800 300 {}
N 800 280 800 300 {}
N 220 300 220 320 {}
N 280 300 280 320 {}
N 280 280 280 300 {}
N 220 300 280 300 {}
N 120 300 220 300 {}
N 120 280 120 300 {}
N 320 250 360 250 {}
N 360 170 360 250 {}
N 360 130 360 170 {}
N 320 130 360 130 {}
N 640 170 640 220 {}
N 640 160 640 170 {}
N 700 160 700 170 {}
N 360 170 640 170 {}
N 640 170 700 170 {}
N 700 170 860 170 {}
N 560 250 600 250 {}
N 560 200 560 250 {}
N 560 130 560 200 {}
N 560 130 600 130 {}
N 280 200 560 200 {}
N 280 200 280 220 {}
N 280 170 280 200 {}
N 280 160 280 170 {}
N 220 160 220 170 {}
N 220 170 280 170 {}
N 60 170 220 170 {}
C {n2s_vdd_pin.sym} 120 220 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 460 500 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 350 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 860 350 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 860 170 0 1 {name=n2s_p14 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 60 170 0 0 {name=n2s_p13 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 410 470 0 0 {name=n2s_p16 lab=VCLK1 sim_pinnumber=7}
C {n2s_iopin.sym} 250 440 0 0 {name=n2s_p17 lab=VCLK2 sim_pinnumber=8}
C {n2s_iopin.sym} 660 440 0 1 {name=n2s_p18 lab=VCLK3 sim_pinnumber=9}
C {n2s_iopin.sym} 60 400 0 0 {name=n2s_p15 lab=VCLK4 sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 80 220 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 180 100 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 100 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 600 100 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 740 100 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 840 220 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 220 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 320 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 320 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 320 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 740 320 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 320 0 0 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 440 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 80 370 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 270 440 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 630 440 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 220 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 280 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 640 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 700 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 800 220 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 460 320 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 280 500 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 640 500 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 130 130 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 30 250 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 760 130 0 0 {name=n2s_n21 lab=VCLK1}
C {n2s_lab.sym} 860 250 0 0 {name=n2s_n22 lab=VCLK1}
C {n2s_lab.sym} 400 310 0 0 {name=n2s_n23 lab=VCLK1}
C {n2s_lab.sym} 340 350 0 0 {name=n2s_n24 lab=VCLK2}
C {n2s_lab.sym} 550 350 0 0 {name=n2s_n25 lab=VCLK3}
C {n2s_lab.sym} 120 450 0 0 {name=n2s_n26 lab=VIN2}
