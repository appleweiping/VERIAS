v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 820 110 820 150 {}
N 820 110 890 110 {}
N 820 150 830 150 {}
N 830 150 830 590 {}
N 830 590 890 590 {}
N 770 150 820 150 {}
N 770 140 770 150 {}
N 610 220 610 240 {}
N 490 110 510 110 {}
N 510 110 510 220 {}
N 510 220 610 220 {}
N 770 150 770 160 {}
N 610 160 770 160 {}
N 610 140 610 160 {}
N 610 160 610 220 {}
N 510 220 510 270 {}
N 490 270 510 270 {}
N 170 590 180 590 {}
N 180 450 180 590 {}
N 170 450 180 450 {}
N 170 320 170 450 {}
N 170 320 240 320 {}
N 240 150 240 320 {}
N 240 150 250 150 {}
N 540 110 570 110 {}
N 540 110 540 210 {}
N 530 210 540 210 {}
N 250 150 290 150 {}
N 250 110 250 150 {}
N 170 110 250 110 {}
N 450 140 450 160 {}
N 290 150 290 160 {}
N 290 160 450 160 {}
N 290 140 290 150 {}
N 450 210 450 240 {}
N 450 210 530 210 {}
N 450 160 450 210 {}
N 530 210 530 270 {}
N 530 270 570 270 {}
N 930 140 930 160 {}
N 930 160 930 560 {}
N 890 160 930 160 {}
N 130 390 130 560 {}
N 90 390 130 390 {}
N 90 150 90 390 {}
N 90 150 100 150 {}
N 130 140 130 150 {}
N 100 150 130 150 {}
N 100 140 100 150 {}
N 90 140 100 140 {}
N 130 300 130 380 {}
N 130 380 290 380 {}
N 290 380 290 390 {}
N 290 390 450 390 {}
N 450 300 450 390 {}
N 290 390 290 400 {}
N 290 550 450 550 {}
N 290 460 290 550 {}
N 450 550 450 560 {}
N 450 550 610 550 {}
N 610 460 610 550 {}
N 610 320 610 400 {}
N 610 300 610 320 {}
N 770 300 770 320 {}
N 610 320 770 320 {}
N 650 430 690 430 {}
N 210 430 250 430 {}
N 490 590 530 590 {}
N 130 620 130 630 {}
N 450 620 450 630 {}
N 930 620 930 630 {}
N 130 230 130 240 {}
N 770 230 770 240 {}
N 130 70 130 80 {}
N 290 70 290 80 {}
N 450 70 450 80 {}
N 610 70 610 80 {}
N 770 70 770 80 {}
N 930 70 930 80 {}
N 170 270 180 270 {}
N 720 270 730 270 {}
N 330 110 340 110 {}
N 720 110 730 110 {}
C {n2s_iopin.sym} 530 590 0 1 {name=n2s_p16 lab=clk sim_pinnumber=1}
C {n2s_vdd_pin.sym} 930 70 0 0 {name=n2s_p1 lab=vcc sim_pinnumber=2}
C {n2s_iopin.sym} 210 430 0 0 {name=n2s_p12 lab=vin sim_pinnumber=3}
C {n2s_iopin.sym} 690 430 0 1 {name=n2s_p13 lab=vip sim_pinnumber=4}
C {n2s_iopin.sym} 90 140 0 0 {name=n2s_p14 lab=von sim_pinnumber=5}
C {n2s_iopin.sym} 890 160 0 0 {name=n2s_p15 lab=vop sim_pinnumber=6}
C {n2s_gnd_named_pin.sym} 930 630 0 0 {name=n2s_p9 lab=vss sim_pinnumber=7}
C {n2s_pmos3.sym} 890 80 0 0 {name=mp11 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 730 80 0 0 {name=mp10 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 570 80 0 0 {name=mp6 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 490 80 0 1 {name=mp5 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 330 80 0 1 {name=mp9 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 170 80 0 1 {name=mp12 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 730 240 0 0 {name=mp8 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 570 240 0 0 {name=mn4 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 490 240 0 1 {name=mn3 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 170 240 0 1 {name=mp7 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 650 400 0 1 {name=mn2 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 250 400 0 0 {name=mn1 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 890 560 0 0 {name=mn13 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 490 560 0 1 {name=mn0 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 170 560 0 1 {name=mn14 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 770 70 0 0 {name=n2s_r2 lab=vcc}
C {n2s_vdd.sym} 610 70 0 0 {name=n2s_r3 lab=vcc}
C {n2s_vdd.sym} 450 70 0 0 {name=n2s_r4 lab=vcc}
C {n2s_vdd.sym} 290 70 0 0 {name=n2s_r5 lab=vcc}
C {n2s_vdd.sym} 130 70 0 0 {name=n2s_r6 lab=vcc}
C {n2s_vdd.sym} 770 230 0 0 {name=n2s_r7 lab=vcc}
C {n2s_vdd.sym} 130 230 0 0 {name=n2s_r8 lab=vcc}
C {n2s_gnd_named.sym} 450 630 0 0 {name=n2s_r10 lab=vss}
C {n2s_gnd_named.sym} 130 630 0 0 {name=n2s_r11 lab=vss}
C {n2s_lab.sym} 720 110 0 0 {name=n2s_n17 lab=clk}
C {n2s_lab.sym} 340 110 0 0 {name=n2s_n18 lab=clk}
C {n2s_lab.sym} 720 270 0 0 {name=n2s_n19 lab=clk}
C {n2s_lab.sym} 180 270 0 0 {name=n2s_n20 lab=clk}
C {n2s_note.sym} 692 702 0 0 {name=n2s_t21 txt="n (nmos): l=14n nfin=6 nf=2
p (pmos): l=14n nfin=6 nf=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 250 150 0 0 {name=n2s_n22 lab=vin_o}
C {n2s_lab.sym} 510 220 0 0 {name=n2s_n23 lab=vip_o}
C {n2s_lab.sym} 450 550 0 0 {name=n2s_n24 lab=vcom}
C {n2s_lab.sym} 290 390 0 0 {name=n2s_n25 lab=vin_d}
C {n2s_lab.sym} 610 320 0 0 {name=n2s_n26 lab=vip_d}
