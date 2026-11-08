v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1280 700 1280 720 {}
N 1220 670 1220 690 {}
N 1220 670 1240 670 {}
N 1280 600 1280 640 {}
N 1280 300 1340 300 {}
N 1280 300 1280 540 {}
N 1280 260 1280 300 {}
N 1190 230 1240 230 {}
N 1280 200 1300 200 {}
N 1300 200 1300 230 {}
N 1280 230 1300 230 {}
N 1280 160 1280 200 {}
N 1190 130 1240 130 {}
N 1280 80 1280 100 {}
N 1140 700 1140 720 {}
N 1080 670 1080 690 {}
N 1080 670 1100 670 {}
N 1140 390 1140 640 {}
N 1140 380 1140 390 {}
N 1140 390 1180 390 {}
N 1180 350 1180 390 {}
N 1140 350 1180 350 {}
N 1080 300 1140 300 {}
N 1080 300 1080 350 {}
N 1080 350 1100 350 {}
N 1140 300 1140 320 {}
N 1140 260 1140 300 {}
N 1050 230 1100 230 {}
N 1140 200 1160 200 {}
N 1160 200 1160 230 {}
N 1140 230 1160 230 {}
N 1140 160 1140 200 {}
N 1050 130 1100 130 {}
N 1140 80 1140 100 {}
N 1000 700 1000 720 {}
N 940 670 940 690 {}
N 940 670 960 670 {}
N 1000 510 1000 640 {}
N 1000 500 1000 510 {}
N 1000 510 1040 510 {}
N 1040 470 1040 510 {}
N 1000 470 1040 470 {}
N 910 470 960 470 {}
N 1000 390 1000 440 {}
N 1000 380 1000 390 {}
N 1000 390 1040 390 {}
N 1040 350 1040 390 {}
N 1000 350 1040 350 {}
N 910 350 960 350 {}
N 1000 290 1040 290 {}
N 1000 290 1000 320 {}
N 1000 260 1000 290 {}
N 910 230 960 230 {}
N 1000 200 1020 200 {}
N 1020 200 1020 230 {}
N 1000 230 1020 230 {}
N 1000 160 1000 200 {}
N 910 130 960 130 {}
N 1000 80 1000 100 {}
N 860 700 860 720 {}
N 800 670 800 690 {}
N 800 670 820 670 {}
N 860 600 860 640 {}
N 860 510 860 540 {}
N 860 500 860 510 {}
N 860 510 900 510 {}
N 900 470 900 510 {}
N 860 470 900 470 {}
N 770 470 820 470 {}
N 860 390 860 440 {}
N 860 380 860 390 {}
N 860 390 900 390 {}
N 900 350 900 390 {}
N 860 350 900 350 {}
N 770 350 820 350 {}
N 860 290 860 320 {}
N 860 260 860 290 {}
N 770 230 820 230 {}
N 860 200 880 200 {}
N 880 200 880 230 {}
N 860 230 880 230 {}
N 860 160 860 200 {}
N 770 130 820 130 {}
N 860 80 860 100 {}
N 720 500 720 520 {}
N 720 290 860 290 {}
N 720 290 720 440 {}
N 580 500 580 520 {}
N 580 420 580 440 {}
N 580 260 580 420 {}
N 490 230 540 230 {}
N 580 200 600 200 {}
N 600 200 600 230 {}
N 580 230 600 230 {}
N 580 160 580 200 {}
N 490 130 540 130 {}
N 580 80 580 100 {}
N 500 420 580 420 {}
N 500 420 500 470 {}
N 500 470 540 470 {}
N 460 470 500 470 {}
N 420 500 420 520 {}
N 420 400 420 440 {}
N 420 180 420 400 {}
N 420 160 420 180 {}
N 330 130 360 130 {}
N 360 180 420 180 {}
N 360 130 360 180 {}
N 360 130 380 130 {}
N 420 80 420 100 {}
N 280 400 420 400 {}
N 280 400 280 440 {}
N 280 500 280 520 {}
N 140 500 140 520 {}
N 50 470 100 470 {}
N 660 470 680 470 {}
N 660 470 660 560 {}
N 200 560 660 560 {}
N 200 470 200 560 {}
N 200 470 240 470 {}
N 200 400 200 470 {}
N 140 400 200 400 {}
N 140 400 140 440 {}
N 140 260 140 400 {}
N 80 230 80 250 {}
N 80 230 100 230 {}
N 140 200 160 200 {}
N 160 200 160 230 {}
N 140 230 160 230 {}
N 140 160 140 200 {}
N 80 130 80 150 {}
N 80 130 100 130 {}
N 140 80 140 100 {}
N 60 80 60 100 {}
N 50 100 60 100 {}
C {n2s_iopin.sym} 50 100 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_iopin.sym} 1340 300 0 1 {name=n2s_p3 lab=Vref sim_pinnumber=2}
C {n2s_pmos3.sym} 100 100 0 0 {name=M13 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 100 200 0 0 {name=M12 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 440 0 0 {name=M21 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 440 0 0 {name=M22 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 380 100 0 0 {name=M9 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 460 440 0 1 {name=M19 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 540 100 0 0 {name=M7 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 540 200 0 0 {name=M8 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 540 440 0 0 {name=M18 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 440 0 0 {name=M23 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 820 100 0 0 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 820 200 0 0 {name=M3 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 820 320 0 0 {name=M15 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 820 440 0 0 {name=M14 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 850 540 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 820 640 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 100 0 0 {name=M5 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 960 200 0 0 {name=M6 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 960 320 0 0 {name=M17 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 960 440 0 0 {name=M16 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 960 640 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1100 100 0 0 {name=M11 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1100 200 0 0 {name=M10 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1100 320 0 0 {name=M20 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 1100 640 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1240 100 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1240 200 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1270 540 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 1240 640 0 0 {name=Q4 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 60 80 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 140 80 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 420 80 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_vdd.sym} 580 80 0 0 {name=n2s_r6 lab=vdd!}
C {n2s_vdd.sym} 860 80 0 0 {name=n2s_r7 lab=vdd!}
C {n2s_vdd.sym} 1000 80 0 0 {name=n2s_r8 lab=vdd!}
C {n2s_vdd.sym} 1140 80 0 0 {name=n2s_r9 lab=vdd!}
C {n2s_vdd.sym} 1280 80 0 0 {name=n2s_r10 lab=vdd!}
C {n2s_gnd.sym} 80 150 0 0 {name=n2s_r11 lab=0}
C {n2s_gnd.sym} 80 250 0 0 {name=n2s_r12 lab=0}
C {n2s_gnd.sym} 140 520 0 0 {name=n2s_r13 lab=0}
C {n2s_gnd.sym} 280 520 0 0 {name=n2s_r14 lab=0}
C {n2s_gnd.sym} 420 520 0 0 {name=n2s_r15 lab=0}
C {n2s_gnd.sym} 580 520 0 0 {name=n2s_r16 lab=0}
C {n2s_gnd.sym} 720 520 0 0 {name=n2s_r17 lab=0}
C {n2s_gnd.sym} 800 690 0 0 {name=n2s_r18 lab=0}
C {n2s_gnd.sym} 860 720 0 0 {name=n2s_r19 lab=0}
C {n2s_gnd.sym} 940 690 0 0 {name=n2s_r20 lab=0}
C {n2s_gnd.sym} 1000 720 0 0 {name=n2s_r21 lab=0}
C {n2s_gnd.sym} 1080 690 0 0 {name=n2s_r22 lab=0}
C {n2s_gnd.sym} 1140 720 0 0 {name=n2s_r23 lab=0}
C {n2s_gnd.sym} 1220 690 0 0 {name=n2s_r24 lab=0}
C {n2s_gnd.sym} 1280 720 0 0 {name=n2s_r25 lab=0}
C {n2s_lab.sym} 50 470 0 0 {name=n2s_n26 lab=net1}
C {n2s_lab.sym} 330 130 0 0 {name=n2s_n27 lab=net4}
C {n2s_lab.sym} 490 130 0 0 {name=n2s_n28 lab=net2}
C {n2s_lab.sym} 490 230 0 0 {name=n2s_n29 lab=net4}
C {n2s_lab.sym} 720 290 0 0 {name=n2s_n30 lab=net2}
C {n2s_lab.sym} 770 130 0 0 {name=n2s_n31 lab=net2}
C {n2s_lab.sym} 770 230 0 0 {name=n2s_n32 lab=net4}
C {n2s_lab.sym} 770 350 0 0 {name=n2s_n33 lab=net13}
C {n2s_lab.sym} 770 470 0 0 {name=n2s_n34 lab=net1}
C {n2s_lab.sym} 910 130 0 0 {name=n2s_n35 lab=net2}
C {n2s_lab.sym} 910 230 0 0 {name=n2s_n36 lab=net4}
C {n2s_lab.sym} 1040 290 0 0 {name=n2s_n37 lab=net1}
C {n2s_lab.sym} 910 350 0 0 {name=n2s_n38 lab=net13}
C {n2s_lab.sym} 910 470 0 0 {name=n2s_n39 lab=net1}
C {n2s_lab.sym} 1050 130 0 0 {name=n2s_n40 lab=net2}
C {n2s_lab.sym} 1050 230 0 0 {name=n2s_n41 lab=net4}
C {n2s_lab.sym} 1090 300 0 0 {name=n2s_n42 lab=net13}
C {n2s_lab.sym} 1190 130 0 0 {name=n2s_n43 lab=net2}
C {n2s_lab.sym} 1190 230 0 0 {name=n2s_n44 lab=net4}
