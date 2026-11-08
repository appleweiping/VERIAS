v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 970 130 980 130 {}
N 970 130 970 280 {}
N 970 280 1920 280 {}
N 1920 280 1920 310 {}
N 1920 310 1940 310 {}
N 1940 310 1940 320 {}
N 1940 320 1990 320 {}
N 1920 310 1920 320 {}
N 1620 70 1620 80 {}
N 1600 70 1620 70 {}
N 1600 70 1600 110 {}
N 1300 350 1320 350 {}
N 1300 330 1300 350 {}
N 1290 330 1300 330 {}
N 1290 310 1290 330 {}
N 1280 330 1290 330 {}
N 720 300 720 320 {}
N 720 300 740 300 {}
N 1290 300 1290 310 {}
N 740 300 1290 300 {}
N 720 350 740 350 {}
N 740 300 740 350 {}
N 1320 310 1320 320 {}
N 1320 110 1600 110 {}
N 1320 110 1320 310 {}
N 1290 310 1320 310 {}
N 1600 110 1620 110 {}
N 100 310 120 310 {}
N 100 310 100 320 {}
N 50 320 100 320 {}
N 120 310 120 320 {}
N 120 110 120 310 {}
N 120 110 980 110 {}
N 720 640 720 790 {}
N 720 790 1020 790 {}
N 1020 790 1020 800 {}
N 1020 780 1020 790 {}
N 1020 780 1320 780 {}
N 1320 640 1320 780 {}
N 1290 590 1320 590 {}
N 1290 590 1290 640 {}
N 1290 640 1320 640 {}
N 720 640 750 640 {}
N 750 590 750 640 {}
N 720 590 750 590 {}
N 720 620 720 640 {}
N 1320 620 1320 640 {}
N 1320 400 1320 560 {}
N 1320 400 1420 400 {}
N 1420 350 1420 400 {}
N 1420 350 1880 350 {}
N 1320 380 1320 400 {}
N 720 380 720 400 {}
N 720 400 720 560 {}
N 580 400 720 400 {}
N 580 350 580 400 {}
N 160 350 580 350 {}
N 1360 590 1990 590 {}
N 50 590 680 590 {}
N 1620 140 1620 150 {}
N 1070 150 1620 150 {}
N 1070 110 1070 150 {}
N 1060 110 1070 110 {}
N 1660 110 1700 110 {}
N 640 350 680 350 {}
N 1020 860 1020 870 {}
N 1920 380 1920 390 {}
N 120 380 120 390 {}
N 1020 160 1020 170 {}
N 1060 830 1070 830 {}
N 1360 350 1370 350 {}
C {n2s_ipin.sym} 640 350 0 0 {name=n2s_p10 lab=clk sim_pinnumber=1}
C {n2s_ipin.sym} 1700 110 0 1 {name=n2s_p13 lab=clkb sim_pinnumber=2}
C {n2s_ipin.sym} 50 590 0 0 {name=n2s_p5 lab=in1 sim_pinnumber=3}
C {n2s_ipin.sym} 1990 590 0 1 {name=n2s_p6 lab=in2 sim_pinnumber=4}
C {n2s_opin.sym} 50 320 0 0 {name=n2s_p7 lab=out1 sim_pinnumber=5}
C {n2s_opin.sym} 1990 320 0 1 {name=n2s_p8 lab=out2 sim_pinnumber=6}
C {n2s_iopin.sym} 1280 330 0 0 {name=n2s_p9 lab=vps sim_pinnumber=7}
C {n2s_gnd_named_pin.sym} 1020 170 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=8}
C {common_centroid_np.sym} 980 80 0 0 {name=xI2}
C {n2s_pmos4.sym} 1660 80 0 1 {name=MP1 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 320 0 1 {name=MN1 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 680 320 0 0 {name=MP2 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1360 320 0 1 {name=MP3 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1880 320 0 0 {name=MN2 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 560 0 0 {name=MN3 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1360 560 0 1 {name=MN4 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1060 800 0 1 {name=MN5 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 120 390 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 1920 390 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 1020 870 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_lab.sym} 1370 350 0 0 {name=n2s_n11 lab=clk}
C {n2s_lab.sym} 1070 830 0 0 {name=n2s_n12 lab=clk}
C {n2s_note.sym} 2 942 0 0 {name=n2s_t14 txt="(nmos): l=14n nfin=12
(pmos): l=14n nfin=12
common_centroid_np (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
