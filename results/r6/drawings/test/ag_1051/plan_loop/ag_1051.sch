v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2360 620 2370 620 {}
N 2370 620 2370 730 {}
N 1460 730 2370 730 {}
N 1460 620 1460 730 {}
N 960 450 970 450 {}
N 970 450 970 620 {}
N 970 620 1460 620 {}
N 960 620 970 620 {}
N 960 620 960 710 {}
N 70 710 960 710 {}
N 70 450 70 710 {}
N 70 450 80 450 {}
N 1460 620 1480 620 {}
N 40 450 70 450 {}
N 720 410 720 420 {}
N 720 330 860 330 {}
N 860 10 860 330 {}
N 860 10 2170 10 {}
N 2170 10 2170 450 {}
N 2160 450 2170 450 {}
N 720 370 720 410 {}
N 360 450 620 450 {}
N 620 370 620 450 {}
N 620 370 720 370 {}
N 720 330 720 370 {}
N 720 310 720 330 {}
N 720 410 920 410 {}
N 920 410 920 420 {}
N 320 410 320 420 {}
N 670 400 670 450 {}
N 670 450 680 450 {}
N 670 390 670 400 {}
N 670 390 990 390 {}
N 990 390 990 450 {}
N 990 450 1680 450 {}
N 120 410 320 410 {}
N 120 410 120 420 {}
N 320 400 670 400 {}
N 320 400 320 410 {}
N 320 310 320 400 {}
N 1680 580 1680 710 {}
N 1680 710 2060 710 {}
N 2390 620 2400 620 {}
N 2390 620 2390 710 {}
N 2060 710 2390 710 {}
N 1520 580 1680 580 {}
N 1520 580 1520 590 {}
N 2060 620 2060 710 {}
N 2060 620 2080 620 {}
N 2060 280 2060 620 {}
N 2060 280 2080 280 {}
N 1720 480 1720 580 {}
N 1680 580 1720 580 {}
N 1720 580 1720 590 {}
N 2120 580 2320 580 {}
N 2320 570 2320 580 {}
N 2320 570 2380 570 {}
N 2380 570 2380 590 {}
N 2380 590 2400 590 {}
N 2120 570 2120 580 {}
N 2120 480 2120 570 {}
N 2320 580 2320 590 {}
N 2120 580 2120 590 {}
N 2050 570 2120 570 {}
N 2050 570 2050 620 {}
N 1780 620 2050 620 {}
N 1760 620 1780 620 {}
N 1760 280 1780 280 {}
N 1780 280 1780 620 {}
N 720 150 720 250 {}
N 520 150 720 150 {}
N 320 150 520 150 {}
N 320 150 320 250 {}
N 520 140 520 150 {}
N 720 480 720 550 {}
N 520 550 720 550 {}
N 320 480 320 550 {}
N 320 550 520 550 {}
N 520 550 520 590 {}
N 2120 150 2120 250 {}
N 1920 150 2120 150 {}
N 1720 150 1720 250 {}
N 1720 150 1920 150 {}
N 1920 140 1920 150 {}
N 40 280 280 280 {}
N 1720 310 1720 420 {}
N 2120 310 2120 420 {}
N 760 280 800 280 {}
N 1840 110 1880 110 {}
N 440 110 480 110 {}
N 460 610 460 620 {}
N 460 620 480 620 {}
N 2320 650 2320 660 {}
N 2120 650 2120 660 {}
N 1720 650 1720 660 {}
N 1520 650 1520 660 {}
N 520 650 520 660 {}
N 920 480 920 490 {}
N 120 480 120 490 {}
N 1920 70 1920 80 {}
N 520 70 520 80 {}
C {n2s_vdd_pin.sym} 520 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 490 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 280 0 0 {name=p11 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 800 280 0 1 {name=p12 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 2400 590 0 1 {name=p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 2400 620 0 1 {name=p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 440 110 0 0 {name=p15 lab=VCLK1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 450 0 0 {name=p16 lab=VCLK2 sim_pinnumber=8}
C {n2s_ipin.sym} 1840 110 0 0 {name=p17 lab=VCLK3 sim_pinnumber=9}
C {n2s_pmos3.sym} 480 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1880 80 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 280 250 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 250 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1760 250 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 2080 250 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 420 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 420 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 420 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 420 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1680 420 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 2160 420 0 1 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 590 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1480 590 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1760 590 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2080 590 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2360 590 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1920 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 920 490 0 0 {name=r4 lab=VSS}
C {n2s_vdd.sym} 460 610 0 0 {name=r5 lab=VDD}
C {n2s_gnd_named.sym} 520 660 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 1520 660 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 1720 660 0 0 {name=r8 lab=VSS}
C {n2s_gnd_named.sym} 2120 660 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 2320 660 0 0 {name=r10 lab=VSS}
C {n2s_lab.sym} 320 400 0 0 {name=n18 lab=net38}
C {n2s_lab.sym} 720 330 0 0 {name=n19 lab=net41}
C {n2s_lab.sym} 1920 150 0 0 {name=n20 lab=net18}
C {n2s_lab.sym} 520 550 0 0 {name=n21 lab=net23}
C {n2s_lab.sym} 520 150 0 0 {name=n22 lab=net24}
C {n2s_note_net.sym} 2125 361 0 0 {name=t23 txt=net48}
C {n2s_note_net.sym} 1725 361 0 0 {name=t24 txt=net49}
