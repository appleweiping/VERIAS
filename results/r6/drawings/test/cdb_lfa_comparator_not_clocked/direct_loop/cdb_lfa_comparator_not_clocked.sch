v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1320 310 1400 310 {}
N 1320 420 1320 440 {}
N 1320 310 1320 360 {}
N 1320 260 1320 310 {}
N 1320 180 1320 200 {}
N 1260 390 1280 390 {}
N 1260 310 1260 390 {}
N 1260 230 1260 310 {}
N 1260 230 1280 230 {}
N 1160 310 1260 310 {}
N 1100 540 1100 560 {}
N 990 510 1060 510 {}
N 1100 440 1100 480 {}
N 1100 440 1160 440 {}
N 1040 440 1100 440 {}
N 1160 400 1160 440 {}
N 1040 400 1040 440 {}
N 1160 310 1160 340 {}
N 1160 280 1160 310 {}
N 1200 370 1230 370 {}
N 1200 250 1230 250 {}
N 970 370 1000 370 {}
N 970 250 1000 250 {}
N 1040 310 1070 310 {}
N 1040 310 1040 340 {}
N 1040 280 1040 310 {}
N 990 130 1060 130 {}
N 1140 200 1140 250 {}
N 1140 250 1160 250 {}
N 1060 200 1060 250 {}
N 1040 250 1060 250 {}
N 1160 200 1160 220 {}
N 1040 200 1040 220 {}
N 1140 200 1160 200 {}
N 1100 200 1140 200 {}
N 1060 200 1100 200 {}
N 1040 200 1060 200 {}
N 1100 160 1100 200 {}
N 1100 80 1100 100 {}
N 500 620 500 640 {}
N 500 540 500 560 {}
N 500 540 800 540 {}
N 200 540 500 540 {}
N 800 320 800 540 {}
N 200 320 200 540 {}
N 500 460 500 480 {}
N 440 380 500 380 {}
N 440 380 440 430 {}
N 440 430 460 430 {}
N 500 380 500 400 {}
N 500 360 500 380 {}
N 600 360 660 360 {}
N 500 360 600 360 {}
N 400 360 500 360 {}
N 340 360 400 360 {}
N 660 320 660 360 {}
N 600 320 600 360 {}
N 400 320 400 360 {}
N 340 320 340 360 {}
N 600 220 600 260 {}
N 440 290 480 290 {}
N 480 220 480 290 {}
N 480 220 600 220 {}
N 600 220 660 220 {}
N 660 200 720 200 {}
N 720 200 720 290 {}
N 700 290 720 290 {}
N 660 180 690 180 {}
N 660 220 660 260 {}
N 660 200 660 220 {}
N 660 180 660 200 {}
N 660 160 660 180 {}
N 400 240 400 260 {}
N 520 290 560 290 {}
N 520 240 520 290 {}
N 400 240 520 240 {}
N 340 240 400 240 {}
N 280 220 340 220 {}
N 280 220 280 290 {}
N 280 290 300 290 {}
N 310 180 340 180 {}
N 340 240 340 260 {}
N 340 220 340 240 {}
N 340 180 340 220 {}
N 340 160 340 180 {}
N 740 130 740 190 {}
N 740 190 800 190 {}
N 800 190 800 260 {}
N 800 160 800 190 {}
N 740 130 760 130 {}
N 700 130 740 130 {}
N 260 130 260 190 {}
N 200 190 260 190 {}
N 200 190 200 260 {}
N 200 160 200 190 {}
N 260 130 300 130 {}
N 240 130 260 130 {}
N 800 80 800 100 {}
N 660 80 660 100 {}
N 340 80 340 100 {}
N 200 80 200 100 {}
N 100 590 460 590 {}
N 80 590 100 590 {}
N 40 620 40 640 {}
N 40 520 100 520 {}
N 100 520 100 590 {}
N 40 520 40 560 {}
N 40 460 40 520 {}
N 100 430 100 440 {}
N 80 430 100 430 {}
N 40 380 40 400 {}
N 880 290 880 710 {}
N 840 290 880 290 {}
N 10 290 160 290 {}
N 10 720 80 720 {}
N 10 80 80 80 {}
C {n2s_vdd_pin.sym} 40 380 0 0 {name=n2s_p1 lab=Vdd sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 440 0 0 {name=n2s_p9 lab=cgnd sim_pinnumber=2}
C {n2s_iopin.sym} 10 290 0 0 {name=n2s_p18 lab=Vp sim_pinnumber=3}
C {n2s_iopin.sym} 880 710 0 0 {name=n2s_p19 lab=Vn sim_pinnumber=4}
C {n2s_iopin.sym} 1400 310 0 1 {name=n2s_p20 lab=Vout sim_pinnumber=5}
C {n2s_pmos3.sym} 80 400 0 1 {name=M21 body=Vdd model=pmos l=1.32u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 560 0 1 {name=M9 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 100 0 1 {name=M2 body=Vdd model=pmos lr=240.0n wr=1.8u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 300 100 0 0 {name=M3 body=Vdd model=pmos lr=240.0n wr=1.8u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 700 100 0 1 {name=M4 body=Vdd model=pmos lr=240.0n wr=1.8u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 100 0 0 {name=M1 body=Vdd model=pmos lr=240.0n wr=1.8u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 260 0 0 {name=M0 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 260 0 1 {name=M5 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 300 260 0 0 {name=M6 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 440 260 0 1 {name=M10 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 260 0 0 {name=M8 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 700 260 0 1 {name=M7 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 460 400 0 0 {name=M20 body=cgnd model=nmos lr=120.0n wr=6u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 460 560 0 0 {name=M11 body=cgnd model=nmos lr=120.0n wr=1.2u nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1060 100 0 0 {name=M19 body=Vdd model=pmos lr=120.0n wr=900n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1000 220 0 0 {name=M13 model=pmos lr=120.0n wr=900n nr=1 format="@name @@d @@g @@s @@b @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1200 220 0 1 {name=M15 model=pmos lr=120.0n wr=900n nr=1 format="@name @@d @@g @@s @@b @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1000 340 0 0 {name=M12 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1200 340 0 1 {name=M14 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1060 480 0 0 {name=M18 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1280 200 0 0 {name=M17 body=Vdd model=pmos lr=120.0n wr=900n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 360 0 0 {name=M16 body=cgnd model=nmos lr=120.0n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 200 80 0 0 {name=n2s_r2 lab=Vdd}
C {n2s_vdd.sym} 340 80 0 0 {name=n2s_r3 lab=Vdd}
C {n2s_vdd.sym} 660 80 0 0 {name=n2s_r4 lab=Vdd}
C {n2s_vdd.sym} 800 80 0 0 {name=n2s_r5 lab=Vdd}
C {n2s_vdd.sym} 1100 80 0 0 {name=n2s_r6 lab=Vdd}
C {n2s_vdd.sym} 1320 180 0 0 {name=n2s_r7 lab=Vdd}
C {n2s_vdd.sym} 80 80 0 0 {name=n2s_r8 lab=Vdd}
C {n2s_gnd_named.sym} 40 640 0 0 {name=n2s_r10 lab=cgnd}
C {n2s_gnd_named.sym} 500 480 0 0 {name=n2s_r11 lab=cgnd}
C {n2s_gnd_named.sym} 500 640 0 0 {name=n2s_r12 lab=cgnd}
C {n2s_gnd_named.sym} 1100 560 0 0 {name=n2s_r13 lab=cgnd}
C {n2s_gnd_named.sym} 1320 440 0 0 {name=n2s_r14 lab=cgnd}
C {n2s_gnd_named.sym} 80 720 0 0 {name=n2s_r15 lab=cgnd}
C {n2s_lab.sym} 10 80 0 0 {name=n2s_n16 lab=Vdd}
C {n2s_lab.sym} 10 720 0 0 {name=n2s_n17 lab=cgnd}
C {n2s_lab.sym} 310 180 0 0 {name=n2s_n21 lab=Vop}
C {n2s_lab.sym} 690 180 0 0 {name=n2s_n22 lab=Von}
C {n2s_lab.sym} 970 250 0 0 {name=n2s_n23 lab=Von}
C {n2s_lab.sym} 970 370 0 0 {name=n2s_n24 lab=Von}
C {n2s_lab.sym} 1230 250 0 0 {name=n2s_n25 lab=Vop}
C {n2s_lab.sym} 1230 370 0 0 {name=n2s_n26 lab=Vop}
C {n2s_lab.sym} 1070 310 0 0 {name=n2s_n27 lab=net13}
C {n2s_lab.sym} 990 130 0 0 {name=n2s_n28 lab=net13}
C {n2s_lab.sym} 990 510 0 0 {name=n2s_n29 lab=net13}
