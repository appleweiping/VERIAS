v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 510 560 510 {}
N 520 390 560 390 {}
N 600 450 640 450 {}
N 600 450 600 480 {}
N 600 420 600 450 {}
N 320 510 360 510 {}
N 320 390 360 390 {}
N 400 450 440 450 {}
N 400 450 400 480 {}
N 400 420 400 450 {}
N 60 510 160 510 {}
N 80 360 80 390 {}
N 80 390 160 390 {}
N 30 390 80 390 {}
N 200 450 240 450 {}
N 200 450 200 480 {}
N 200 420 200 450 {}
N 480 210 480 240 {}
N 480 210 500 210 {}
N 420 210 480 210 {}
N 460 90 500 90 {}
N 540 150 580 150 {}
N 540 150 540 180 {}
N 540 120 540 150 {}
N 260 210 300 210 {}
N 280 150 340 150 {}
N 280 90 280 150 {}
N 280 90 300 90 {}
N 340 150 380 150 {}
N 340 150 340 180 {}
N 340 120 340 150 {}
N 60 90 100 90 {}
N 80 150 140 150 {}
N 80 150 80 210 {}
N 80 210 100 210 {}
N 140 150 180 150 {}
N 140 150 140 180 {}
N 140 120 140 150 {}
C {n2s_vdd_pin.sym} 140 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 140 240 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 90 0 0 {name=n2s_p15 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 260 210 0 0 {name=n2s_p17 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 460 90 0 0 {name=n2s_p19 lab=VIN3 sim_pinnumber=5}
C {n2s_iopin.sym} 60 510 0 0 {name=n2s_p21 lab=VIN4 sim_pinnumber=6}
C {n2s_iopin.sym} 320 390 0 0 {name=n2s_p23 lab=VIN5 sim_pinnumber=7}
C {n2s_iopin.sym} 520 510 0 0 {name=n2s_p27 lab=VIN6 sim_pinnumber=8}
C {n2s_iopin.sym} 180 150 0 1 {name=n2s_p16 lab=VOUT1 sim_pinnumber=9}
C {n2s_iopin.sym} 380 150 0 1 {name=n2s_p18 lab=VOUT2 sim_pinnumber=10}
C {n2s_iopin.sym} 580 150 0 1 {name=n2s_p20 lab=VOUT3 sim_pinnumber=11}
C {n2s_iopin.sym} 240 450 0 1 {name=n2s_p22 lab=VOUT4 sim_pinnumber=12}
C {n2s_iopin.sym} 440 450 0 1 {name=n2s_p25 lab=VOUT5 sim_pinnumber=13}
C {n2s_iopin.sym} 640 450 0 1 {name=n2s_p28 lab=VOUT6 sim_pinnumber=14}
C {n2s_iopin.sym} 320 510 0 0 {name=n2s_p24 lab=VB1 sim_pinnumber=15}
C {n2s_iopin.sym} 520 390 0 0 {name=n2s_p26 lab=VB2 sim_pinnumber=16}
C {n2s_nmos3__t1.sym} 100 60 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 100 180 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 300 60 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 300 180 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 60 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 180 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 360 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 160 480 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 360 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 480 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 360 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 480 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 340 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 540 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 200 360 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 80 360 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 400 360 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 600 360 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 340 240 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 540 240 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 480 240 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 200 540 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 400 540 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 600 540 0 0 {name=n2s_r14 lab=VSS}
C {n2s_lab.sym} 30 390 0 0 {name=n2s_n29 lab=VDD}
C {n2s_lab.sym} 420 210 0 0 {name=n2s_n30 lab=VSS}
