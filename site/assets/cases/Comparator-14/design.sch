v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 350 440 350 450 {lab=VSS}
N 170 440 170 450 {lab=VSS}
N 120 310 130 310 {lab=Vin+}
N 580 310 590 310 {lab=Vin-}
N 120 410 130 410 {lab=Vlatch2}
N 120 130 130 130 {lab=Vlatch3}
N 580 130 590 130 {lab=Vlatch4}
N 300 410 300 460 {lab=Vlatch1}
N 300 410 310 410 {lab=Vlatch1}
N 430 310 430 460 {lab=Vref+}
N 430 310 440 310 {lab=Vref+}
N 230 270 230 280 {lab=net156}
N 170 270 170 280 {lab=net156}
N 170 270 230 270 {lab=net156}
N 230 260 230 270 {lab=net156}
N 540 270 540 280 {lab=net160}
N 480 270 540 270 {lab=net160}
N 480 270 480 280 {lab=net160}
N 480 260 480 270 {lab=net160}
N 260 480 260 500 {lab=Vref-}
N 240 480 260 480 {lab=Vref-}
N 240 360 240 480 {lab=Vref-}
N 240 360 280 360 {lab=Vref-}
N 280 310 280 360 {lab=Vref-}
N 270 310 280 310 {lab=Vref-}
N 230 340 230 350 {lab=net162}
N 230 350 350 350 {lab=net162}
N 350 350 350 360 {lab=net162}
N 350 360 480 360 {lab=net162}
N 480 340 480 360 {lab=net162}
N 350 360 350 380 {lab=net162}
N 270 130 280 130 {lab=Vout+}
N 540 160 540 170 {lab=Vout+}
N 480 170 480 180 {lab=Vout+}
N 480 180 480 200 {lab=Vout+}
N 420 180 480 180 {lab=Vout+}
N 420 130 420 180 {lab=Vout+}
N 280 130 420 130 {lab=Vout+}
N 280 130 280 230 {lab=Vout+}
N 270 230 280 230 {lab=Vout+}
N 540 170 540 180 {lab=Vout+}
N 540 180 590 180 {lab=Vout+}
N 480 170 540 170 {lab=Vout+}
N 480 160 480 170 {lab=Vout+}
N 230 190 430 190 {lab=Vout-}
N 230 170 230 190 {lab=Vout-}
N 230 190 230 200 {lab=Vout-}
N 430 230 440 230 {lab=Vout-}
N 430 190 430 230 {lab=Vout-}
N 120 180 170 180 {lab=Vout-}
N 170 170 170 180 {lab=Vout-}
N 230 160 230 170 {lab=Vout-}
N 170 170 230 170 {lab=Vout-}
N 430 130 440 130 {lab=Vout-}
N 430 130 430 190 {lab=Vout-}
N 170 160 170 170 {lab=Vout-}
N 540 90 540 100 {lab=P4}
N 480 90 480 100 {lab=P4}
N 230 90 480 90 {lab=P4}
N 170 90 230 90 {lab=P4}
N 170 90 170 100 {lab=P4}
N 230 90 230 100 {lab=P4}
N 540 70 540 90 {lab=P4}
N 480 90 540 90 {lab=P4}
N 170 340 170 370 {lab=net158}
N 540 340 540 370 {lab=net158}
N 170 370 540 370 {lab=net158}
N 170 370 170 380 {lab=net158}
C {n2s_iopin.sym} 540 70 0 0 {name=n2s_p1 lab=P4}
C {n2s_iopin.sym} 120 310 0 0 {name=n2s_p2 lab=Vin+}
C {n2s_iopin.sym} 590 310 0 1 {name=n2s_p3 lab=Vin-}
C {n2s_iopin.sym} 300 460 0 0 {name=n2s_p4 lab=Vlatch1}
C {n2s_iopin.sym} 120 410 0 0 {name=n2s_p5 lab=Vlatch2}
C {n2s_iopin.sym} 120 130 0 0 {name=n2s_p6 lab=Vlatch3}
C {n2s_iopin.sym} 590 130 0 1 {name=n2s_p7 lab=Vlatch4}
C {n2s_iopin.sym} 590 180 0 1 {name=n2s_p8 lab=Vout+}
C {n2s_iopin.sym} 120 180 0 0 {name=n2s_p9 lab=Vout-}
C {n2s_iopin.sym} 430 460 0 0 {name=n2s_p10 lab=Vref+}
C {n2s_iopin.sym} 260 500 0 0 {name=n2s_p11 lab=Vref-}
C {n2s_iopin.sym} 90 70 0 0 {name=n2s_p12 lab=VSS}
C {n2s_nmos3.sym} 270 200 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 130 280 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 440 200 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 440 280 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 310 380 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 130 380 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 270 280 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 100 0 1 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 440 100 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 580 280 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 130 100 0 0 {name=M12 disp=M12 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 580 100 0 1 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 350 450 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 170 450 0 0 {name=n2s_g14 lab=VSS}
