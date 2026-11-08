v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 420 70 420 80 {}
N 370 110 380 110 {}
N 370 70 420 70 {}
N 370 70 370 110 {}
N 420 10 420 70 {}
N 420 10 1870 10 {}
N 1870 10 1870 350 {}
N 1870 350 1880 350 {}
N 360 110 370 110 {}
N 360 110 360 210 {}
N 120 210 360 210 {}
N 120 210 120 320 {}
N 770 110 770 190 {}
N 720 190 770 190 {}
N 720 190 720 310 {}
N 2260 350 2270 350 {}
N 2270 350 2270 440 {}
N 690 440 2270 440 {}
N 690 310 690 440 {}
N 690 310 720 310 {}
N 720 310 720 320 {}
N 770 60 770 110 {}
N 720 60 770 60 {}
N 720 60 720 80 {}
N 760 110 770 110 {}
N 1930 390 2220 390 {}
N 2220 380 2220 390 {}
N 1930 390 1930 420 {}
N 1850 420 1930 420 {}
N 1850 310 1850 420 {}
N 1620 310 1850 310 {}
N 1620 310 1620 320 {}
N 1920 390 1930 390 {}
N 1920 380 1920 390 {}
N 720 380 720 390 {}
N 720 390 1020 390 {}
N 1020 140 1020 390 {}
N 420 140 420 150 {}
N 420 150 720 150 {}
N 720 140 720 150 {}
N 420 150 420 320 {}
N 120 140 120 190 {}
N 90 190 120 190 {}
N 90 190 90 390 {}
N 90 390 120 390 {}
N 120 380 120 390 {}
N 1950 140 1960 140 {}
N 1950 140 1950 150 {}
N 1920 150 1950 150 {}
N 1920 150 1920 320 {}
N 1920 140 1920 150 {}
N 2250 140 2260 140 {}
N 2250 140 2250 150 {}
N 2220 150 2250 150 {}
N 2220 150 2220 320 {}
N 2220 140 2220 150 {}
N 40 110 80 110 {}
N 940 110 980 110 {}
N 1620 380 1620 390 {}
N 420 380 420 390 {}
N 2220 70 2220 80 {}
N 1920 70 1920 80 {}
N 1020 70 1020 80 {}
N 120 70 120 80 {}
N 2240 380 2240 390 {}
N 1900 380 1900 390 {}
N 1000 140 1000 150 {}
N 740 140 740 150 {}
N 400 140 400 150 {}
N 100 140 100 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 420 390 0 0 {name=p9 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 940 110 0 0 {name=p15 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 40 110 0 0 {name=p16 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 2260 140 0 1 {name=p13 lab=IOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 1960 140 0 1 {name=p14 lab=IOUT2 sim_pinnumber=6}
C {n2s_npn4.sym} 80 80 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 380 80 0 0 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 760 80 0 1 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 980 80 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1910 80 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 2230 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 320 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 410 320 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 320 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1610 320 0 0 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1880 320 0 0 {name=Q4 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2260 320 0 1 {name=Q5 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 100 150 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 400 150 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 740 150 0 0 {name=r8 lab=0}
C {n2s_vdd.sym} 1020 70 0 0 {name=r9 lab=VDD}
C {n2s_gnd.sym} 1000 150 0 0 {name=r10 lab=0}
C {n2s_vdd.sym} 1920 70 0 0 {name=r11 lab=VDD}
C {n2s_vdd.sym} 2220 70 0 0 {name=r12 lab=VDD}
C {n2s_gnd_named.sym} 1620 390 0 0 {name=r13 lab=VSS}
C {n2s_gnd.sym} 1900 390 0 0 {name=r14 lab=0}
C {n2s_gnd.sym} 2240 390 0 0 {name=r15 lab=0}
