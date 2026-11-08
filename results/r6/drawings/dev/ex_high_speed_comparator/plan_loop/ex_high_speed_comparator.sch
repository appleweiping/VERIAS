v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1620 110 1620 160 {}
N 1620 110 1680 110 {}
N 1320 140 1320 150 {}
N 1620 160 1630 160 {}
N 1630 160 1630 280 {}
N 1630 280 1680 280 {}
N 1520 160 1620 160 {}
N 1520 150 1520 160 {}
N 560 110 570 110 {}
N 570 110 570 280 {}
N 560 280 570 280 {}
N 1370 150 1520 150 {}
N 570 110 580 110 {}
N 580 10 580 110 {}
N 580 10 1370 10 {}
N 1370 10 1370 150 {}
N 1320 150 1370 150 {}
N 1320 150 1320 250 {}
N 1520 140 1520 150 {}
N 1250 110 1280 110 {}
N 1250 280 1280 280 {}
N 1250 110 1250 280 {}
N 160 110 180 110 {}
N 180 110 180 160 {}
N 160 280 180 280 {}
N 180 160 180 280 {}
N 180 160 320 160 {}
N 320 150 320 160 {}
N 320 150 520 150 {}
N 320 140 320 150 {}
N 520 170 520 250 {}
N 590 110 1250 110 {}
N 590 110 590 170 {}
N 520 170 590 170 {}
N 520 150 520 170 {}
N 520 140 520 150 {}
N 520 480 520 580 {}
N 520 580 920 580 {}
N 1320 480 1320 580 {}
N 920 580 1320 580 {}
N 920 580 920 590 {}
N 40 450 480 450 {}
N 1360 450 1790 450 {}
N 1520 310 1520 320 {}
N 1320 320 1520 320 {}
N 1320 310 1320 320 {}
N 1320 320 1320 420 {}
N 520 310 520 320 {}
N 520 320 520 420 {}
N 320 320 520 320 {}
N 320 310 320 320 {}
N 120 150 120 250 {}
N 40 140 80 140 {}
N 80 140 80 150 {}
N 80 150 120 150 {}
N 120 140 120 150 {}
N 1720 240 1720 250 {}
N 1720 240 1740 240 {}
N 1740 240 1740 250 {}
N 1740 250 1790 250 {}
N 1720 140 1720 240 {}
N 240 110 280 110 {}
N 920 650 920 660 {}
N 1720 310 1720 320 {}
N 120 310 120 320 {}
N 1520 240 1520 250 {}
N 320 240 320 250 {}
N 1720 70 1720 80 {}
N 1520 70 1520 80 {}
N 1320 70 1320 80 {}
N 520 70 520 80 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
N 870 620 880 620 {}
N 1560 280 1570 280 {}
N 270 280 280 280 {}
N 1560 110 1570 110 {}
C {n2s_ipin.sym} 240 110 0 0 {name=n2s_p16 lab=clk sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vcc sim_pinnumber=2}
C {n2s_ipin.sym} 40 450 0 0 {name=n2s_p12 lab=vin sim_pinnumber=3}
C {n2s_ipin.sym} 1790 450 0 1 {name=n2s_p13 lab=vip sim_pinnumber=4}
C {n2s_opin.sym} 40 140 0 0 {name=n2s_p14 lab=von sim_pinnumber=5}
C {n2s_opin.sym} 1790 250 0 1 {name=n2s_p15 lab=vop sim_pinnumber=6}
C {n2s_gnd_named_pin.sym} 120 320 0 0 {name=n2s_p7 lab=vss sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=mp12 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 280 80 0 0 {name=mp9 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 1 {name=mp5 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1280 80 0 0 {name=mp6 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1560 80 0 1 {name=mp10 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1680 80 0 0 {name=mp11 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 250 0 1 {name=mn14 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 280 250 0 0 {name=mp7 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 250 0 1 {name=mn3 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 250 0 0 {name=mn4 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1560 250 0 1 {name=mp8 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1680 250 0 0 {name=mn13 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 420 0 0 {name=mn1 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 420 0 1 {name=mn2 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 590 0 0 {name=mn0 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=vcc}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r3 lab=vcc}
C {n2s_vdd.sym} 1320 70 0 0 {name=n2s_r4 lab=vcc}
C {n2s_vdd.sym} 1520 70 0 0 {name=n2s_r5 lab=vcc}
C {n2s_vdd.sym} 1720 70 0 0 {name=n2s_r6 lab=vcc}
C {n2s_vdd.sym} 320 240 0 0 {name=n2s_r8 lab=vcc}
C {n2s_vdd.sym} 1520 240 0 0 {name=n2s_r9 lab=vcc}
C {n2s_gnd_named.sym} 1720 320 0 0 {name=n2s_r10 lab=vss}
C {n2s_gnd_named.sym} 920 660 0 0 {name=n2s_r11 lab=vss}
C {n2s_lab.sym} 1570 110 0 0 {name=n2s_n17 lab=clk}
C {n2s_lab.sym} 270 280 0 0 {name=n2s_n18 lab=clk}
C {n2s_lab.sym} 1570 280 0 0 {name=n2s_n19 lab=clk}
C {n2s_lab.sym} 870 620 0 0 {name=n2s_n20 lab=clk}
C {n2s_note.sym} 2 732 0 0 {name=n2s_t21 txt="n (nmos): l=14n nfin=6 nf=2
p (pmos): l=14n nfin=6 nf=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 180 160 0 0 {name=n2s_n22 lab=vin_o}
C {n2s_lab.sym} 1320 150 0 0 {name=n2s_n23 lab=vip_o}
C {n2s_lab.sym} 920 580 0 0 {name=n2s_n24 lab=vcom}
C {n2s_lab.sym} 520 320 0 0 {name=n2s_n25 lab=vin_d}
C {n2s_lab.sym} 1320 320 0 0 {name=n2s_n26 lab=vip_d}
