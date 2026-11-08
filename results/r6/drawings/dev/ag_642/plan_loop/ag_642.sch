v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1220 250 1360 250 {}
N 1220 250 1220 520 {}
N 1210 520 1220 520 {}
N 1210 520 1210 640 {}
N 390 640 1210 640 {}
N 390 390 390 640 {}
N 120 280 120 350 {}
N 120 350 120 500 {}
N 120 350 320 350 {}
N 320 350 320 390 {}
N 320 390 390 390 {}
N 390 390 400 390 {}
N 310 390 320 390 {}
N 1400 250 1410 250 {}
N 1560 210 1560 220 {}
N 1540 210 1560 210 {}
N 1540 210 1540 250 {}
N 1540 250 1560 250 {}
N 1410 250 1540 250 {}
N 1410 210 1410 250 {}
N 1400 210 1410 210 {}
N 1400 210 1400 220 {}
N 600 490 600 500 {}
N 600 490 880 490 {}
N 880 490 880 620 {}
N 880 620 1200 620 {}
N 1200 200 1200 620 {}
N 1200 200 1400 200 {}
N 1400 200 1400 210 {}
N 1080 390 1090 390 {}
N 1090 350 1090 390 {}
N 600 140 600 200 {}
N 640 390 840 390 {}
N 760 210 760 220 {}
N 760 210 770 210 {}
N 760 250 770 250 {}
N 770 210 770 250 {}
N 920 210 920 220 {}
N 920 210 930 210 {}
N 600 200 600 210 {}
N 600 210 690 210 {}
N 440 210 440 220 {}
N 430 210 440 210 {}
N 430 200 600 200 {}
N 430 200 430 210 {}
N 430 250 440 250 {}
N 430 210 430 250 {}
N 840 390 920 390 {}
N 930 210 930 250 {}
N 1090 250 1090 350 {}
N 930 250 1090 250 {}
N 920 250 930 250 {}
N 690 210 690 250 {}
N 600 250 690 250 {}
N 600 210 600 220 {}
N 690 200 690 210 {}
N 690 200 770 200 {}
N 770 200 770 210 {}
N 930 200 930 210 {}
N 840 200 930 200 {}
N 770 200 840 200 {}
N 840 200 840 390 {}
N 1080 350 1090 350 {}
N 1080 350 1080 360 {}
N 70 110 560 110 {}
N 710 250 710 300 {}
N 710 250 720 250 {}
N 600 300 710 300 {}
N 600 280 600 300 {}
N 600 300 600 360 {}
N 800 250 880 250 {}
N 800 250 800 300 {}
N 760 300 800 300 {}
N 710 300 760 300 {}
N 760 280 760 300 {}
N 1440 530 1510 530 {}
N 1510 480 1510 530 {}
N 1510 480 1560 480 {}
N 1560 280 1560 480 {}
N 1560 480 1560 500 {}
N 1510 530 1520 530 {}
N 1400 490 1400 500 {}
N 1400 280 1400 490 {}
N 1280 530 1360 530 {}
N 1360 490 1360 530 {}
N 1360 490 1400 490 {}
N 440 420 440 430 {}
N 440 430 570 430 {}
N 600 420 600 430 {}
N 570 430 600 430 {}
N 600 560 600 570 {}
N 570 570 600 570 {}
N 570 430 570 570 {}
N 1900 500 1960 500 {}
N 1900 490 1900 500 {}
N 1880 490 1900 490 {}
N 1880 490 1880 500 {}
N 1880 280 1880 490 {}
N 1020 440 1030 440 {}
N 1030 440 1030 530 {}
N 1030 530 1040 530 {}
N 920 440 1020 440 {}
N 920 440 920 500 {}
N 920 420 920 440 {}
N 1020 390 1020 440 {}
N 1020 390 1040 390 {}
N 440 280 440 300 {}
N 480 250 490 250 {}
N 440 300 490 300 {}
N 490 250 490 300 {}
N 490 250 560 250 {}
N 440 300 440 360 {}
N 240 390 250 390 {}
N 240 390 240 420 {}
N 240 420 280 420 {}
N 280 420 280 500 {}
N 920 280 920 360 {}
N 1630 250 1630 260 {}
N 1600 250 1630 250 {}
N 1830 530 1840 530 {}
N 1240 490 1240 500 {}
N 1080 490 1080 500 {}
N 960 530 970 530 {}
N 320 530 330 530 {}
N 1080 420 1080 430 {}
N 960 390 970 390 {}
N 1880 560 1880 570 {}
N 1560 560 1560 570 {}
N 1400 560 1400 570 {}
N 1240 560 1240 570 {}
N 1080 560 1080 570 {}
N 920 560 920 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
N 1880 210 1880 220 {}
N 120 210 120 220 {}
N 600 70 600 80 {}
C {n2s_vdd_pin.sym} 600 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1630 260 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 1960 500 0 1 {name=n2s_p14 lab=VOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 70 110 0 0 {name=n2s_p13 lab=VCONT1 sim_pinnumber=4}
C {n2s_pmos3.sym} 560 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 480 220 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 560 220 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 720 220 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 880 220 0 0 {name=M4 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1360 220 0 0 {name=M7 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1600 220 0 1 {name=M8 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_diode_v.sym} 1870 220 0 0 {name=D0 model=diode format="@name @@a @@k @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 310 380 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 360 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 960 360 0 1 {name=M5 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1040 360 0 0 {name=M6 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 500 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 590 500 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 500 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 500 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 500 0 1 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1440 500 0 1 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1520 500 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1840 500 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 1880 210 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 120 570 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 280 570 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 1080 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1240 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 1400 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 1560 570 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 1880 570 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 970 390 0 0 {name=n2s_n15 lab=net31}
C {n2s_lab.sym} 1080 430 0 0 {name=n2s_n16 lab=net31}
C {n2s_lab.sym} 330 530 0 0 {name=n2s_n17 lab=net31}
C {n2s_lab.sym} 970 530 0 0 {name=n2s_n18 lab=net31}
C {n2s_lab.sym} 1080 490 0 0 {name=n2s_n19 lab=net31}
C {n2s_lab.sym} 1240 490 0 0 {name=n2s_n20 lab=net31}
C {n2s_lab.sym} 1830 530 0 0 {name=n2s_n21 lab=net31}
C {n2s_lab.sym} 430 210 0 0 {name=n2s_n22 lab=net54}
C {n2s_lab.sym} 120 350 0 0 {name=n2s_n23 lab=net3}
C {n2s_lab.sym} 1400 210 0 0 {name=n2s_n24 lab=net42}
C {n2s_lab.sym} 600 300 0 0 {name=n2s_n25 lab=net55}
C {n2s_lab.sym} 920 440 0 0 {name=n2s_n26 lab=net45}
C {n2s_lab.sym} 1510 530 0 0 {name=n2s_n27 lab=net6}
C {n2s_lab.sym} 440 300 0 0 {name=n2s_n28 lab=net9}
C {n2s_lab.sym} 1400 490 0 0 {name=n2s_n29 lab=net13}
C {n2s_lab.sym} 570 430 0 0 {name=n2s_n30 lab=net8}
C {n2s_note_net.sym} 246 407 0 0 {name=n2s_t31 txt=net19}
C {n2s_note_net.sym} 925 316 0 0 {name=n2s_t32 txt=net50}
