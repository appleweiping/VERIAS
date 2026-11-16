v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 10 460 80 460 {}
N 30 100 80 100 {}
N 560 330 590 330 {}
N 210 330 240 330 {}
N 760 430 790 430 {}
N 10 430 40 430 {}
N 320 430 360 430 {}
N 400 90 400 130 {}
N 400 130 420 130 {}
N 380 130 400 130 {}
N 400 380 400 400 {}
N 520 360 520 380 {}
N 400 380 520 380 {}
N 280 380 400 380 {}
N 280 360 280 380 {}
N 520 260 520 300 {}
N 280 260 280 300 {}
N 560 130 590 130 {}
N 590 130 590 190 {}
N 590 190 720 190 {}
N 720 190 720 400 {}
N 720 160 720 190 {}
N 210 130 240 130 {}
N 210 130 210 190 {}
N 80 190 210 190 {}
N 80 190 80 400 {}
N 80 160 80 190 {}
N 630 130 680 130 {}
N 630 130 630 170 {}
N 320 230 380 230 {}
N 380 190 380 230 {}
N 380 190 460 190 {}
N 460 170 460 190 {}
N 460 160 460 170 {}
N 460 170 520 170 {}
N 520 170 630 170 {}
N 630 170 650 170 {}
N 520 170 520 200 {}
N 520 160 520 170 {}
N 120 130 170 130 {}
N 170 130 170 170 {}
N 420 230 480 230 {}
N 420 170 420 230 {}
N 340 170 420 170 {}
N 340 160 340 170 {}
N 280 170 340 170 {}
N 170 170 280 170 {}
N 150 170 170 170 {}
N 280 170 280 200 {}
N 280 160 280 170 {}
C {n2s_vdd_pin.sym} 80 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 460 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 210 330 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 590 330 0 1 {name=n2s_p15 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 650 170 0 1 {name=n2s_p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 150 170 0 0 {name=n2s_p12 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 320 430 0 0 {name=n2s_p16 lab=VCLK1 sim_pinnumber=7}
C {n2s_iopin.sym} 10 430 0 0 {name=n2s_p17 lab=VCLK2 sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 120 100 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 100 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 380 100 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 100 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 100 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 680 100 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 320 200 0 1 {name=M9 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 480 200 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 240 300 0 0 {name=M11 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 560 300 0 1 {name=M10 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 360 400 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 40 400 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 760 400 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 280 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 340 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 520 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 720 100 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 400 460 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 720 460 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 30 100 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 10 460 0 0 {name=n2s_n11 lab=VSS}
C {n2s_lab.sym} 400 90 0 0 {name=n2s_n18 lab=VCLK1}
C {n2s_lab.sym} 790 430 0 0 {name=n2s_n19 lab=VCLK2}
