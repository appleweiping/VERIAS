v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1080 480 1080 490 {lab=VSS}
N 560 480 560 490 {lab=VSS}
N 800 480 800 490 {lab=VSS}
N 940 350 940 360 {lab=VSS}
N 1360 480 1360 490 {lab=VSS}
N 1440 240 1450 240 {lab=P2}
N 510 240 520 240 {lab=VPB2}
N 600 240 640 240 {lab=Vin}
N 600 180 600 240 {lab=Vin}
N 520 180 600 180 {lab=Vin}
N 520 180 520 200 {lab=Vin}
N 510 200 520 200 {lab=Vin}
N 510 410 560 410 {lab=Vout}
N 560 270 560 410 {lab=Vout}
N 560 410 560 420 {lab=Vout}
N 940 240 1000 240 {lab=net11}
N 940 240 940 290 {lab=net11}
N 880 240 940 240 {lab=net11}
N 1440 200 1450 200 {lab=in}
N 1440 180 1440 200 {lab=in}
N 1360 180 1440 180 {lab=in}
N 1360 180 1360 240 {lab=in}
N 1280 240 1360 240 {lab=in}
N 1400 270 1400 290 {lab=P1}
N 1360 290 1400 290 {lab=P1}
N 1360 290 1360 420 {lab=P1}
N 1400 290 1450 290 {lab=P1}
N 680 270 680 280 {lab=net16}
N 680 280 680 410 {lab=net16}
N 680 410 800 410 {lab=net16}
N 800 410 800 420 {lab=net16}
N 680 280 840 280 {lab=net16}
N 840 270 840 280 {lab=net16}
N 1040 270 1040 280 {lab=net18}
N 1040 280 1240 280 {lab=net18}
N 1240 270 1240 280 {lab=net18}
N 1040 280 1040 410 {lab=net18}
N 1040 410 1080 410 {lab=net18}
N 1080 410 1080 420 {lab=net18}
N 680 180 680 200 {lab=net6}
N 680 150 680 180 {lab=net6}
N 680 180 1040 180 {lab=net6}
N 1040 180 1040 210 {lab=net6}
N 680 200 680 210 {lab=net6}
N 560 200 560 210 {lab=net6}
N 560 200 680 200 {lab=net6}
N 1150 70 1150 120 {lab=V}
N 720 120 1150 120 {lab=V}
N 1150 120 1160 120 {lab=V}
N 1200 60 1200 80 {lab=P3}
N 1200 80 1200 90 {lab=P3}
N 680 80 1200 80 {lab=P3}
N 680 80 680 90 {lab=P3}
N 1240 160 1240 200 {lab=net5}
N 1200 160 1240 160 {lab=net5}
N 1240 200 1240 210 {lab=net5}
N 1240 200 1400 200 {lab=net5}
N 1400 200 1400 210 {lab=net5}
N 1200 150 1200 160 {lab=net5}
N 840 170 840 210 {lab=net5}
N 840 170 1200 170 {lab=net5}
N 1200 160 1200 170 {lab=net5}
N 1140 450 1320 450 {lab=VNB1}
N 1130 450 1140 450 {lab=VNB1}
N 1140 450 1140 500 {lab=VNB1}
N 600 450 750 450 {lab=VNB1}
N 750 400 750 450 {lab=VNB1}
N 750 400 1130 400 {lab=VNB1}
N 1130 400 1130 450 {lab=VNB1}
N 750 450 760 450 {lab=VNB1}
N 1120 450 1130 450 {lab=VNB1}
C {n2s_iopin.sym} 1450 290 0 1 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 1450 240 0 1 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 1200 60 0 0 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 1150 70 0 0 {name=n2s_p4 lab=V}
C {n2s_iopin.sym} 1140 500 0 0 {name=n2s_p5 lab=VNB1}
C {n2s_iopin.sym} 510 240 0 0 {name=n2s_p6 lab=VPB2}
C {n2s_iopin.sym} 510 200 0 0 {name=n2s_p7 lab=Vin}
C {n2s_iopin.sym} 510 410 0 0 {name=n2s_p8 lab=Vout}
C {n2s_iopin.sym} 1450 200 0 1 {name=n2s_p9 lab=in}
C {n2s_iopin.sym} 480 60 0 0 {name=n2s_p10 lab=VSS}
C {n2s_nmos3.sym} 1120 420 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 600 420 0 1 {name=M11 disp=M11 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 760 420 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_vsrc.sym} 920 290 0 0 {name=VBias disp=VBias value=""}
C {n2s_pmos3.sym} 1160 90 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1280 210 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1320 420 0 0 {name=M12 disp=M12 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 720 90 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 640 210 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 210 0 0 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1000 210 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 880 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1440 210 0 1 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 1080 490 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 560 490 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 800 490 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 940 360 0 0 {name=n2s_g14 lab=VSS}
C {n2s_gnd.sym} 1360 490 0 0 {name=n2s_g15 lab=VSS}
