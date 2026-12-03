v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 360 240 360 {lab=Vhias}
N 510 360 760 360 {lab=net25}
N 510 130 510 360 {lab=net25}
N 510 130 520 130 {lab=net25}
N 1040 160 1040 180 {lab=net10}
N 1040 180 1040 330 {lab=net10}
N 1040 180 1240 180 {lab=net10}
N 1240 130 1240 180 {lab=net10}
N 800 170 800 330 {lab=net2}
N 800 170 920 170 {lab=net2}
N 920 160 920 170 {lab=net2}
N 920 170 960 170 {lab=net2}
N 960 130 960 170 {lab=net2}
N 960 170 1080 170 {lab=net2}
N 1080 130 1080 170 {lab=net2}
N 280 280 280 320 {lab=net28}
N 280 320 280 330 {lab=net28}
N 280 320 400 320 {lab=net28}
N 400 320 400 360 {lab=net28}
N 800 390 800 410 {lab=net29}
N 800 410 920 410 {lab=net29}
N 920 410 920 450 {lab=net29}
N 920 410 1040 410 {lab=net29}
N 1040 390 1040 410 {lab=net29}
N 1150 360 1160 360 {lab=Vbias}
N 860 480 880 480 {lab=Vrias}
N 440 90 440 100 {lab=net1}
N 560 90 560 100 {lab=net1}
N 680 90 680 100 {lab=net1}
N 920 90 920 100 {lab=net1}
N 1040 90 1040 100 {lab=net1}
N 1200 90 1200 100 {lab=net1}
N 320 50 320 250 {lab=Vou}
N 320 50 1190 50 {lab=Vou}
N 1190 50 1190 160 {lab=Vou}
N 1190 50 1250 50 {lab=Vou}
N 1190 160 1200 160 {lab=Vou}
N 1200 330 1250 330 {lab=Vou}
N 1250 50 1250 330 {lab=Vou}
N 1250 50 1340 50 {lab=Vou}
N 1340 50 1340 100 {lab=Vou}
N 1340 160 1340 220 {lab=net46}
N 680 160 690 160 {lab=net13}
N 690 40 690 160 {lab=net13}
N 690 40 1360 40 {lab=net13}
N 1340 280 1360 280 {lab=net13}
N 1360 40 1360 280 {lab=net13}
N 1360 280 1460 280 {lab=net13}
N 1460 280 1460 330 {lab=net13}
N 1460 330 1580 330 {lab=net13}
N 1080 360 1080 450 {lab=net24}
N 1080 450 1460 450 {lab=net24}
N 1460 390 1460 450 {lab=net24}
N 1460 390 1580 390 {lab=net24}
N 1460 450 1470 450 {lab=net24}
N 280 390 280 520 {lab=VSS}
N 440 390 440 520 {lab=VSS}
N 920 510 920 520 {lab=VSS}
N 920 510 1470 510 {lab=VSS}
N 1200 390 1200 400 {lab=VSS}
N 280 180 280 220 {lab=net4}
N 280 180 400 180 {lab=net4}
N 400 130 400 180 {lab=net4}
N 400 180 440 180 {lab=net4}
N 440 160 440 180 {lab=net4}
N 440 180 440 330 {lab=net4}
N 440 180 560 180 {lab=net4}
N 560 160 560 180 {lab=net4}
N 560 180 640 180 {lab=net4}
N 640 130 640 180 {lab=net4}
N 440 90 560 90 {lab=net1}
N 560 90 680 90 {lab=net1}
N 680 90 820 90 {lab=net1}
N 820 90 920 90 {lab=net1}
N 920 90 1040 90 {lab=net1}
N 1040 90 1200 90 {lab=net1}
N 280 520 440 520 {lab=VSS}
N 440 520 600 520 {lab=VSS}
N 600 520 920 520 {lab=VSS}
C {n2s_iopin.sym} 1150 360 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 230 360 0 0 {name=n2s_p2 lab=Vhias}
C {n2s_iopin.sym} 860 480 0 0 {name=n2s_p3 lab=Vrias}
C {n2s_iopin.sym} 200 90 0 0 {name=n2s_p4 lab=VSS}
C {n2s_iopin.sym} 200 120 0 0 {name=n2s_p5 lab=net1}
C {n2s_pmos3.sym} 520 100 0 0 {name=Ma1_1 disp=Ma1_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1080 330 0 1 {name=Ma2 disp=Ma2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 760 330 0 0 {name=Ma1_2 disp=Ma1_2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1080 100 0 1 {name=Ma4 disp=Ma4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1240 100 0 1 {name=Ms disp=Ms model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 330 0 0 {name=Mp4 disp=Mp4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 640 100 0 0 {name=Mp disp=Mp model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 330 0 0 {name=Mys disp=Mys model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 960 100 0 1 {name=Ma3 disp=Ma3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 400 100 0 0 {name=Mp2 disp=Mp2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 880 450 0 0 {name=Mas disp=Mas model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 1570 330 0 0 {name=C disp=C value=""}
C {n2s_nmos3.sym} 1160 330 0 0 {name=Ma7 disp=Ma7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1350 220 0 1 {name=Rc disp=Rc value=""}
C {n2s_res_v.sym} 1460 450 0 0 {name=Rp2 disp=Rp2 value=""}
C {n2s_res_v.sym} 1450 330 0 0 {name=Rp1 disp=Rp1 value=""}
C {n2s_pmos3.sym} 320 220 0 1 {name=Mna disp=Mna model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 1350 100 0 1 {name=Cc disp=Cc value=""}
C {n2s_gnd.sym} 1200 400 0 0 {name=n2s_g6 lab=VSS}
C {n2s_vdd.sym} 820 90 0 0 {name=n2s_v7 lab=net1}
C {n2s_gnd.sym} 600 520 0 0 {name=n2s_g8 lab=VSS}
