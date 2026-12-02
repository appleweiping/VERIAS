v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 70 220 80 {lab=P4}
N 500 70 500 80 {lab=P4}
N 120 70 120 80 {lab=P4}
N 600 70 600 80 {lab=P4}
N 380 610 380 620 {lab=VSS}
N 380 470 380 480 {lab=VSS}
N 70 110 80 110 {lab=Vlatch3}
N 640 110 650 110 {lab=Vlatch4}
N 640 340 650 340 {lab=Vref+}
N 70 340 80 340 {lab=Vref-}
N 220 300 220 310 {lab=net156}
N 120 300 120 310 {lab=net156}
N 120 300 220 300 {lab=net156}
N 220 260 220 300 {lab=net156}
N 600 300 600 310 {lab=net160}
N 500 300 600 300 {lab=net160}
N 500 300 500 310 {lab=net160}
N 500 260 500 300 {lab=net160}
N 110 70 120 70 {lab=P4}
N 120 70 220 70 {lab=P4}
N 220 70 360 70 {lab=P4}
N 360 70 500 70 {lab=P4}
N 500 70 600 70 {lab=P4}
N 600 70 610 70 {lab=P4}
N 260 110 270 110 {lab=Vout+}
N 260 230 270 230 {lab=Vout+}
N 270 110 270 160 {lab=Vout+}
N 270 160 270 230 {lab=Vout+}
N 270 160 500 160 {lab=Vout+}
N 500 140 500 150 {lab=Vout+}
N 500 150 500 160 {lab=Vout+}
N 500 150 600 150 {lab=Vout+}
N 500 160 500 200 {lab=Vout+}
N 600 140 600 150 {lab=Vout+}
N 600 150 600 160 {lab=Vout+}
N 600 160 650 160 {lab=Vout+}
N 70 160 120 160 {lab=Vout-}
N 120 140 120 150 {lab=Vout-}
N 120 150 120 160 {lab=Vout-}
N 120 150 220 150 {lab=Vout-}
N 220 140 220 150 {lab=Vout-}
N 220 150 220 180 {lab=Vout-}
N 220 180 220 200 {lab=Vout-}
N 220 180 450 180 {lab=Vout-}
N 450 110 450 180 {lab=Vout-}
N 450 110 460 110 {lab=Vout-}
N 450 180 460 180 {lab=Vout-}
N 460 180 460 230 {lab=Vout-}
N 220 370 220 390 {lab=net158}
N 220 390 380 390 {lab=net158}
N 380 390 380 410 {lab=net158}
N 380 390 500 390 {lab=net158}
N 500 370 500 390 {lab=net158}
N 120 370 120 540 {lab=net162}
N 120 540 380 540 {lab=net162}
N 380 540 380 550 {lab=net162}
N 380 540 600 540 {lab=net162}
N 600 370 600 540 {lab=net162}
N 160 340 180 340 {lab=Vin+}
N 540 340 560 340 {lab=Vin-}
N 320 580 340 580 {lab=Vlatch1}
N 320 440 340 440 {lab=Vlatch2}
C {n2s_iopin.sym} 160 340 0 0 {name=n2s_p1 lab=Vin+}
C {n2s_iopin.sym} 560 340 0 1 {name=n2s_p2 lab=Vin-}
C {n2s_iopin.sym} 320 580 0 0 {name=n2s_p3 lab=Vlatch1}
C {n2s_iopin.sym} 320 440 0 0 {name=n2s_p4 lab=Vlatch2}
C {n2s_iopin.sym} 70 110 0 0 {name=n2s_p5 lab=Vlatch3}
C {n2s_iopin.sym} 650 110 0 1 {name=n2s_p6 lab=Vlatch4}
C {n2s_iopin.sym} 650 160 0 1 {name=n2s_p7 lab=Vout+}
C {n2s_iopin.sym} 70 160 0 0 {name=n2s_p8 lab=Vout-}
C {n2s_iopin.sym} 650 340 0 1 {name=n2s_p9 lab=Vref+}
C {n2s_iopin.sym} 70 340 0 0 {name=n2s_p10 lab=Vref-}
C {n2s_iopin.sym} -10 70 0 0 {name=n2s_p11 lab=VSS}
C {n2s_iopin.sym} -10 100 0 0 {name=n2s_p12 lab=P4}
C {n2s_nmos3.sym} 260 200 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 310 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 200 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 640 310 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 340 550 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 340 410 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 80 310 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 80 0 1 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 460 80 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 540 310 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 80 80 0 0 {name=M12 disp=M12 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 640 80 0 1 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 380 620 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 380 480 0 0 {name=n2s_g14 lab=VSS}
C {n2s_vdd.sym} 360 70 0 0 {name=n2s_v15 lab=P4}
