v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 630 600 640 {lab=VSS}
N 760 630 760 640 {lab=VSS}
N 240 630 240 640 {lab=VSS}
N 1140 630 1140 640 {lab=VSS}
N 880 510 880 520 {lab=VSS}
N 190 600 200 600 {lab=Vrias}
N 1090 600 1090 650 {lab=Vbias}
N 1090 600 1100 600 {lab=Vbias}
N 640 600 660 600 {lab=Vhias}
N 660 600 660 650 {lab=Vhias}
N 1140 280 1140 330 {lab=net46}
N 240 170 240 330 {lab=net2}
N 240 170 290 170 {lab=net2}
N 290 130 290 170 {lab=net2}
N 240 160 240 170 {lab=net2}
N 290 130 360 130 {lab=net2}
N 280 130 290 130 {lab=net2}
N 600 560 600 570 {lab=net28}
N 600 390 600 560 {lab=net28}
N 600 560 670 560 {lab=net28}
N 670 560 670 600 {lab=net28}
N 670 600 720 600 {lab=net28}
N 400 390 400 400 {lab=net29}
N 240 400 400 400 {lab=net29}
N 240 390 240 400 {lab=net29}
N 240 400 240 570 {lab=net29}
N 1000 320 1000 330 {lab=net13}
N 880 320 1000 320 {lab=net13}
N 880 320 880 330 {lab=net13}
N 880 210 880 320 {lab=net13}
N 1140 210 1140 220 {lab=net13}
N 880 210 1140 210 {lab=net13}
N 880 160 880 210 {lab=net13}
N 710 130 720 130 {lab=net25}
N 710 130 710 180 {lab=net25}
N 290 180 710 180 {lab=net25}
N 290 180 290 360 {lab=net25}
N 280 360 290 360 {lab=net25}
N 1000 390 1000 410 {lab=net24}
N 880 410 1000 410 {lab=net24}
N 880 390 880 400 {lab=net24}
N 350 360 360 360 {lab=net24}
N 350 310 350 360 {lab=net24}
N 350 310 860 310 {lab=net24}
N 860 310 860 400 {lab=net24}
N 860 400 880 400 {lab=net24}
N 880 410 880 450 {lab=net24}
N 880 400 880 410 {lab=net24}
N 760 160 760 170 {lab=net4}
N 600 320 600 330 {lab=net4}
N 760 320 760 570 {lab=net4}
N 600 320 760 320 {lab=net4}
N 600 190 760 190 {lab=net4}
N 760 170 760 190 {lab=net4}
N 600 130 600 190 {lab=net4}
N 530 130 600 130 {lab=net4}
N 600 190 600 320 {lab=net4}
N 810 130 840 130 {lab=net4}
N 810 130 810 170 {lab=net4}
N 760 170 810 170 {lab=net4}
N 480 160 480 170 {lab=net4}
N 480 170 530 170 {lab=net4}
N 530 130 530 170 {lab=net4}
N 520 130 530 130 {lab=net4}
N 1140 400 1140 420 {lab=Vou}
N 1140 400 1170 400 {lab=Vou}
N 1170 190 1170 400 {lab=Vou}
N 1140 190 1170 190 {lab=Vou}
N 1140 160 1140 190 {lab=Vou}
N 1140 390 1140 400 {lab=Vou}
N 1140 420 1140 570 {lab=Vou}
N 740 420 1140 420 {lab=Vou}
N 740 360 740 420 {lab=Vou}
N 640 360 740 360 {lab=Vou}
N 760 90 760 100 {lab=net1}
N 400 90 480 90 {lab=net1}
N 480 90 480 100 {lab=net1}
N 480 80 480 90 {lab=net1}
N 480 80 760 80 {lab=net1}
N 760 80 760 90 {lab=net1}
N 1140 60 1140 80 {lab=net1}
N 240 80 240 100 {lab=net1}
N 240 80 400 80 {lab=net1}
N 400 80 400 90 {lab=net1}
N 1140 80 1140 100 {lab=net1}
N 880 90 880 100 {lab=net1}
N 880 80 880 90 {lab=net1}
N 880 80 1140 80 {lab=net1}
N 760 90 880 90 {lab=net1}
N 400 90 400 100 {lab=net1}
N 400 200 400 330 {lab=net10}
N 400 160 400 200 {lab=net10}
N 400 200 770 200 {lab=net10}
N 770 180 770 200 {lab=net10}
N 770 180 950 180 {lab=net10}
N 950 130 950 180 {lab=net10}
N 950 130 1100 130 {lab=net10}
C {n2s_iopin.sym} 1090 650 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 660 650 0 0 {name=n2s_p2 lab=Vhias}
C {n2s_iopin.sym} 190 600 0 0 {name=n2s_p3 lab=Vrias}
C {n2s_iopin.sym} 1140 60 0 0 {name=n2s_p4 lab=net1}
C {n2s_iopin.sym} 160 60 0 0 {name=n2s_p5 lab=VSS}
C {n2s_pmos3.sym} 720 100 0 0 {name=Ma1_1 disp=Ma1_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 360 330 0 0 {name=Ma2 disp=Ma2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 280 330 0 1 {name=Ma1_2 disp=Ma1_2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 360 100 0 0 {name=Ma4 disp=Ma4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1100 100 0 0 {name=Ms disp=Ms model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 640 570 0 1 {name=Mp4 disp=Mp4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 840 100 0 0 {name=Mp disp=Mp model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 720 570 0 0 {name=Mys disp=Mys model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 280 100 0 1 {name=Ma3 disp=Ma3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 100 0 1 {name=Mp2 disp=Mp2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 200 570 0 0 {name=Mas disp=Mas model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 990 330 0 0 {name=C disp=C value=""}
C {n2s_nmos3.sym} 1100 570 0 0 {name=Ma7 disp=Ma7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1130 280 2 1 {name=Rc disp=Rc value=""}
C {n2s_res_v.sym} 870 450 0 0 {name=Rp2 disp=Rp2 value=""}
C {n2s_res_v.sym} 870 330 0 0 {name=Rp1 disp=Rp1 value=""}
C {n2s_pmos3.sym} 640 330 0 1 {name=Mna disp=Mna model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 1130 390 2 1 {name=Cc disp=Cc value=""}
C {n2s_gnd.sym} 600 640 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 760 640 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 240 640 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 1140 640 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 880 520 0 0 {name=n2s_g10 lab=VSS}
