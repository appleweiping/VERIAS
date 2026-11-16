v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 680 530 700 530 {}
N 500 530 520 530 {}
N 1040 530 1080 530 {}
N 120 530 160 530 {}
N 600 130 600 170 {}
N 600 130 700 130 {}
N 500 130 600 130 {}
N 900 290 940 290 {}
N 260 290 300 290 {}
N 860 410 910 410 {}
N 840 250 840 290 {}
N 840 290 860 290 {}
N 270 450 290 450 {}
N 290 410 290 450 {}
N 290 410 340 410 {}
N 360 250 360 290 {}
N 340 290 360 290 {}
N 560 470 560 500 {}
N 860 440 860 470 {}
N 560 470 860 470 {}
N 340 470 560 470 {}
N 340 440 340 470 {}
N 640 350 640 500 {}
N 740 320 740 350 {}
N 640 350 740 350 {}
N 460 350 640 350 {}
N 460 320 460 350 {}
N 860 320 860 380 {}
N 340 320 340 380 {}
N 970 200 1000 200 {}
N 970 130 970 200 {}
N 900 130 970 130 {}
N 1000 200 1000 500 {}
N 1000 160 1000 200 {}
N 200 200 230 200 {}
N 230 130 230 200 {}
N 230 130 300 130 {}
N 200 200 200 500 {}
N 200 160 200 200 {}
N 520 290 520 410 {}
N 380 410 520 410 {}
N 610 240 740 240 {}
N 610 240 610 290 {}
N 520 290 610 290 {}
N 500 290 520 290 {}
N 1060 240 1120 240 {}
N 1040 130 1060 130 {}
N 1060 130 1060 240 {}
N 860 240 1060 240 {}
N 740 190 860 190 {}
N 860 240 860 260 {}
N 860 190 860 240 {}
N 860 160 860 190 {}
N 740 240 740 260 {}
N 740 190 740 240 {}
N 740 160 740 190 {}
N 680 290 680 410 {}
N 680 410 820 410 {}
N 460 220 650 220 {}
N 650 220 650 290 {}
N 650 290 680 290 {}
N 680 290 700 290 {}
N 80 240 140 240 {}
N 140 130 160 130 {}
N 140 130 140 240 {}
N 140 240 340 240 {}
N 340 190 460 190 {}
N 460 220 460 260 {}
N 460 190 460 220 {}
N 460 160 460 190 {}
N 340 240 340 260 {}
N 340 190 340 240 {}
N 340 160 340 190 {}
N 50 580 70 580 {}
N 50 60 70 60 {}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 200 560 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 260 290 0 0 {name=n2s_p17 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 940 290 0 1 {name=n2s_p18 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 270 450 0 0 {name=n2s_p19 lab=VIN3 sim_pinnumber=5}
C {n2s_iopin.sym} 1120 240 0 1 {name=n2s_p16 lab=VOUT1 sim_pinnumber=6}
C {n2s_iopin.sym} 80 240 0 0 {name=n2s_p15 lab=VOUT2 sim_pinnumber=7}
C {n2s_iopin.sym} 600 170 0 0 {name=n2s_p20 lab=VCLK1 sim_pinnumber=8}
C {n2s_iopin.sym} 120 530 0 0 {name=n2s_p21 lab=VCLK2 sim_pinnumber=9}
C {n2s_iopin.sym} 700 530 0 1 {name=n2s_p23 lab=VCLK3 sim_pinnumber=10}
C {n2s_iopin.sym} 500 530 0 0 {name=n2s_p22 lab=VCLK4 sim_pinnumber=11}
C {n2s_pmos3__t1.sym} 160 100 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 300 100 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 100 0 1 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 700 100 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 900 100 0 1 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1040 100 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos4__t1.sym} 300 260 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos_bs3__t1.sym} 500 260 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 700 260 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos4__t1.sym} 900 260 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 380 380 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 820 380 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 160 500 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 520 500 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 680 500 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1040 500 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 340 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 740 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 860 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 1000 100 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 70 60 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 560 560 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 640 560 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 1000 560 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 70 580 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 50 60 0 0 {name=n2s_n13 lab=VDD}
C {n2s_lab.sym} 50 580 0 0 {name=n2s_n14 lab=VSS}
C {n2s_lab.sym} 360 250 0 0 {name=n2s_n24 lab=VIN3}
C {n2s_lab.sym} 840 250 0 0 {name=n2s_n25 lab=VIN3}
C {n2s_lab.sym} 910 410 0 0 {name=n2s_n26 lab=VIN3}
C {n2s_lab.sym} 1080 530 0 0 {name=n2s_n27 lab=VCLK2}
C {n2s_lab.sym} 200 420 0 0 {name=n2s_n28 lab=net21}
C {n2s_lab.sym} 1000 420 0 0 {name=n2s_n29 lab=net35}
C {n2s_lab.sym} 340 350 0 0 {name=n2s_n30 lab=net41}
C {n2s_lab.sym} 860 350 0 0 {name=n2s_n31 lab=net42}
C {n2s_lab.sym} 600 350 0 0 {name=n2s_n32 lab=net23}
C {n2s_lab.sym} 750 470 0 0 {name=n2s_n33 lab=net11}
