v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 310 {}
N 120 310 120 320 {}
N 120 310 170 310 {}
N 170 310 170 680 {}
N 170 680 460 680 {}
N 460 590 460 680 {}
N 460 590 1280 590 {}
N 80 110 110 110 {}
N 110 110 120 110 {}
N 720 60 720 70 {}
N 720 110 730 110 {}
N 730 70 730 110 {}
N 720 70 730 70 {}
N 720 70 720 80 {}
N 720 60 1630 60 {}
N 1630 60 1630 70 {}
N 1620 70 1620 80 {}
N 1620 70 1630 70 {}
N 1620 110 1630 110 {}
N 1630 70 1630 110 {}
N 120 70 120 80 {}
N 110 70 120 70 {}
N 110 60 720 60 {}
N 110 60 110 70 {}
N 110 70 110 110 {}
N 720 140 720 300 {}
N 720 300 720 320 {}
N 720 300 1710 300 {}
N 1710 300 1710 590 {}
N 1660 590 1710 590 {}
N 340 590 360 590 {}
N 360 590 380 590 {}
N 360 110 680 110 {}
N 160 110 360 110 {}
N 360 110 360 590 {}
N 120 380 120 400 {}
N 120 400 150 400 {}
N 150 350 150 400 {}
N 120 350 150 350 {}
N 720 380 720 400 {}
N 720 400 720 530 {}
N 420 530 720 530 {}
N 420 530 420 540 {}
N 420 540 420 560 {}
N 120 400 120 540 {}
N 120 540 420 540 {}
N 690 400 720 400 {}
N 690 350 690 400 {}
N 690 350 720 350 {}
N 1320 360 1320 560 {}
N 1320 360 1550 360 {}
N 1550 350 1550 360 {}
N 1540 350 1550 350 {}
N 1550 350 1580 350 {}
N 1570 540 1620 540 {}
N 1570 370 1570 540 {}
N 1570 370 1580 370 {}
N 1620 540 1660 540 {}
N 1620 540 1620 560 {}
N 1620 140 1620 150 {}
N 1620 150 1690 150 {}
N 1690 150 1690 350 {}
N 1660 350 1690 350 {}
N 760 350 800 350 {}
N 40 350 80 350 {}
N 1540 110 1580 110 {}
N 1620 620 1620 630 {}
N 1320 620 1320 630 {}
N 420 620 420 630 {}
N 1620 400 1620 410 {}
C {n2s_iopin.sym} 340 590 0 0 {name=n2s_p5 lab=clk sim_pinnumber=1}
C {n2s_iopin.sym} 1540 110 0 0 {name=n2s_p6 lab=clkb sim_pinnumber=2}
C {n2s_iopin.sym} 40 350 0 0 {name=n2s_p7 lab=in1 sim_pinnumber=3}
C {n2s_iopin.sym} 800 350 0 1 {name=n2s_p8 lab=in2 sim_pinnumber=4}
C {n2s_iopin.sym} 1540 350 0 0 {name=n2s_p9 lab=out1 sim_pinnumber=5}
C {n2s_iopin.sym} 1660 540 0 1 {name=n2s_p10 lab=out2 sim_pinnumber=6}
C {n2s_iopin.sym} 80 110 0 0 {name=n2s_p11 lab=vps sim_pinnumber=7}
C {n2s_gnd_named_pin.sym} 1620 410 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=8}
C {n2s_pmos4.sym} 160 80 0 1 {name=MP2 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 680 80 0 0 {name=MP3 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1580 80 0 0 {name=MP1 model=pmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 320 0 0 {name=MN3 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 760 320 0 1 {name=MN4 model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {common_centroid_np.sym} 1580 320 0 0 {name=xI2}
C {n2s_nmos3.sym} 380 560 0 0 {name=MN5 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 560 0 0 {name=MN1 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1660 560 0 1 {name=MN2 body=vgnd model=nmos l=14e-9 nfin=12 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 420 630 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 1320 630 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_gnd_named.sym} 1620 630 0 0 {name=n2s_r4 lab=vgnd}
C {n2s_note.sym} 2 712 0 0 {name=n2s_t12 txt="(nmos): l=14n nfin=12
(pmos): l=14n nfin=12
common_centroid_np (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
