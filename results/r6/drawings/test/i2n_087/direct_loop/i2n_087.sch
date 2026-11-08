v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1140 520 1140 580 {}
N 1180 490 1200 490 {}
N 1130 520 1140 520 {}
N 1130 490 1130 520 {}
N 1130 490 1140 490 {}
N 1140 370 1240 370 {}
N 1140 370 1140 460 {}
N 1140 280 1140 370 {}
N 1180 250 1200 250 {}
N 1130 220 1140 220 {}
N 1130 220 1130 250 {}
N 1130 250 1140 250 {}
N 1140 160 1140 220 {}
N 1080 130 1100 130 {}
N 1060 130 1080 130 {}
N 1080 130 1080 370 {}
N 1020 370 1080 370 {}
N 1020 520 1020 580 {}
N 920 490 980 490 {}
N 1020 520 1030 520 {}
N 1030 490 1030 520 {}
N 1020 490 1030 490 {}
N 1020 370 1020 460 {}
N 1020 280 1020 370 {}
N 920 250 980 250 {}
N 1020 220 1030 220 {}
N 1030 220 1030 250 {}
N 1020 250 1030 250 {}
N 1020 160 1020 220 {}
N 760 520 760 580 {}
N 800 490 820 490 {}
N 750 520 760 520 {}
N 750 490 750 520 {}
N 750 490 760 490 {}
N 940 610 980 610 {}
N 940 610 940 680 {}
N 710 680 940 680 {}
N 710 610 710 680 {}
N 710 610 720 610 {}
N 710 420 710 610 {}
N 710 420 760 420 {}
N 760 420 760 460 {}
N 760 280 760 420 {}
N 800 250 820 250 {}
N 750 220 760 220 {}
N 750 220 750 250 {}
N 750 250 760 250 {}
N 720 370 730 370 {}
N 730 60 730 370 {}
N 670 400 680 400 {}
N 670 370 670 400 {}
N 670 370 680 370 {}
N 760 190 760 220 {}
N 680 190 760 190 {}
N 680 190 680 340 {}
N 680 160 680 190 {}
N 560 130 640 130 {}
N 500 610 560 610 {}
N 500 490 560 490 {}
N 600 520 600 580 {}
N 600 520 610 520 {}
N 610 490 610 520 {}
N 600 490 610 490 {}
N 600 430 600 460 {}
N 680 400 680 430 {}
N 600 430 680 430 {}
N 520 430 600 430 {}
N 520 400 520 430 {}
N 520 400 530 400 {}
N 530 370 530 400 {}
N 520 370 530 370 {}
N 470 370 480 370 {}
N 470 60 470 370 {}
N 440 520 440 580 {}
N 340 490 400 490 {}
N 440 520 450 520 {}
N 450 490 450 520 {}
N 440 490 450 490 {}
N 1080 610 1100 610 {}
N 1080 610 1080 700 {}
N 490 700 1080 700 {}
N 490 610 490 700 {}
N 480 610 490 610 {}
N 490 420 490 610 {}
N 440 420 490 420 {}
N 440 420 440 460 {}
N 440 280 440 420 {}
N 340 250 400 250 {}
N 440 220 450 220 {}
N 450 220 450 250 {}
N 440 250 450 250 {}
N 440 190 440 220 {}
N 440 190 520 190 {}
N 520 190 520 340 {}
N 520 160 520 190 {}
N 120 610 180 610 {}
N 120 490 180 490 {}
N 220 520 220 580 {}
N 220 520 230 520 {}
N 230 490 230 520 {}
N 220 490 230 490 {}
N 220 420 270 420 {}
N 270 250 270 420 {}
N 260 250 270 250 {}
N 220 420 220 460 {}
N 220 380 220 420 {}
N 160 300 220 300 {}
N 160 130 160 300 {}
N 160 130 180 130 {}
N 220 300 220 320 {}
N 220 280 220 300 {}
N 210 220 220 220 {}
N 210 220 210 250 {}
N 210 250 220 250 {}
N 220 160 220 220 {}
N -20 610 40 610 {}
N -20 490 40 490 {}
N 80 520 80 580 {}
N 80 520 90 520 {}
N 90 490 90 520 {}
N 80 490 90 490 {}
N 20 400 80 400 {}
N 80 400 80 460 {}
N 80 260 80 400 {}
N 20 180 80 180 {}
N 80 180 80 200 {}
N 80 160 80 180 {}
N 10 130 40 130 {}
N 10 60 30 60 {}
C {n2s_iopin.sym} 470 60 0 0 {name=n2s_p3 lab=Vin_p sim_pinnumber=1}
C {n2s_iopin.sym} 1240 370 0 1 {name=n2s_p5 lab=OUT sim_pinnumber=2}
C {n2s_iopin.sym} 730 60 0 1 {name=n2s_p4 lab=Vin_n sim_pinnumber=3}
C {n2s_iopin.sym} 10 60 0 0 {name=n2s_p2 lab=VDD sim_pinnumber=4}
C {n2s_iopin.sym} 10 130 0 0 {name=n2s_p1 lab=VB sim_pinnumber=5}
C {n2s_pmos3.sym} 40 100 0 0 {name=M27 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 70 200 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 40 460 0 0 {name=M14 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 40 580 0 0 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 180 100 0 0 {name=M26 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 260 220 0 1 {name=M22 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 210 320 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 180 460 0 0 {name=M16 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 180 580 0 0 {name=M15 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 220 0 0 {name=M21 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 460 0 0 {name=M7 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 580 0 1 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 100 0 1 {name=M25 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 340 0 0 {name=M1 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 460 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 580 0 0 {name=M11 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 100 0 0 {name=M24 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 340 0 1 {name=M10 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 800 220 0 1 {name=M23 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 800 460 0 1 {name=M12 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 580 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1060 100 0 1 {name=M20 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 980 220 0 0 {name=M18 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 980 460 0 0 {name=M4 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 980 580 0 0 {name=M13 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1100 100 0 0 {name=M19 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1180 220 0 1 {name=M17 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1180 460 0 1 {name=M3 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1100 580 0 0 {name=M2 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 30 60 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 80 100 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 220 100 0 0 {name=n2s_r8 lab=VDD}
C {n2s_vdd.sym} 520 100 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 680 100 0 0 {name=n2s_r10 lab=VDD}
C {n2s_vdd.sym} 1020 100 0 0 {name=n2s_r11 lab=VDD}
C {n2s_vdd.sym} 1140 100 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd.sym} 80 640 0 0 {name=n2s_r13 lab=0}
C {n2s_gnd.sym} 220 640 0 0 {name=n2s_r14 lab=0}
C {n2s_gnd.sym} 440 640 0 0 {name=n2s_r15 lab=0}
C {n2s_gnd.sym} 600 640 0 0 {name=n2s_r16 lab=0}
C {n2s_gnd.sym} 760 640 0 0 {name=n2s_r17 lab=0}
C {n2s_gnd.sym} 1020 640 0 0 {name=n2s_r18 lab=0}
C {n2s_gnd.sym} 1140 640 0 0 {name=n2s_r19 lab=0}
C {n2s_lab.sym} 20 180 0 0 {name=n2s_n20 lab=net23}
C {n2s_lab.sym} 20 400 0 0 {name=n2s_n21 lab=net10}
C {n2s_lab.sym} -20 490 0 0 {name=n2s_n22 lab=net23}
C {n2s_lab.sym} -20 610 0 0 {name=n2s_n23 lab=net10}
C {n2s_lab.sym} 120 490 0 0 {name=n2s_n24 lab=net23}
C {n2s_lab.sym} 120 610 0 0 {name=n2s_n25 lab=net10}
C {n2s_lab.sym} 340 250 0 0 {name=n2s_n26 lab=net39}
C {n2s_lab.sym} 340 490 0 0 {name=n2s_n27 lab=net23}
C {n2s_lab.sym} 500 490 0 0 {name=n2s_n28 lab=net23}
C {n2s_lab.sym} 500 610 0 0 {name=n2s_n29 lab=net10}
C {n2s_lab.sym} 820 250 0 0 {name=n2s_n30 lab=net39}
C {n2s_lab.sym} 820 490 0 0 {name=n2s_n31 lab=net23}
C {n2s_lab.sym} 920 250 0 0 {name=n2s_n32 lab=net39}
C {n2s_lab.sym} 920 490 0 0 {name=n2s_n33 lab=net23}
C {n2s_lab.sym} 1200 250 0 0 {name=n2s_n34 lab=net39}
C {n2s_lab.sym} 1200 490 0 0 {name=n2s_n35 lab=net23}
