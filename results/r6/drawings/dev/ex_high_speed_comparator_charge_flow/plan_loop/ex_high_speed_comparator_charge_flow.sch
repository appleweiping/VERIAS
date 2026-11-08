v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1080 150 1080 160 {}
N 1080 160 1180 160 {}
N 1180 110 1180 160 {}
N 1180 110 1340 110 {}
N 1340 110 1360 110 {}
N 1080 140 1080 150 {}
N 970 150 1080 150 {}
N 920 150 970 150 {}
N 920 140 920 150 {}
N 920 150 920 240 {}
N 1340 110 1340 270 {}
N 1340 270 1360 270 {}
N 640 270 650 270 {}
N 650 110 650 270 {}
N 970 10 970 150 {}
N 660 10 970 10 {}
N 660 10 660 110 {}
N 650 110 660 110 {}
N 640 110 650 110 {}
N 160 110 180 110 {}
N 440 150 600 150 {}
N 180 110 300 110 {}
N 300 110 300 160 {}
N 300 160 440 160 {}
N 440 150 440 160 {}
N 600 150 600 170 {}
N 600 140 600 150 {}
N 180 110 180 270 {}
N 160 270 180 270 {}
N 440 140 440 150 {}
N 600 170 600 240 {}
N 850 270 880 270 {}
N 850 110 850 270 {}
N 850 110 880 110 {}
N 600 170 670 170 {}
N 670 110 670 170 {}
N 670 110 850 110 {}
N 40 430 560 430 {}
N 960 430 1470 430 {}
N 920 460 920 550 {}
N 760 550 920 550 {}
N 600 550 760 550 {}
N 600 460 600 550 {}
N 760 550 760 560 {}
N 1080 300 1080 310 {}
N 920 310 1080 310 {}
N 920 300 920 310 {}
N 920 310 920 400 {}
N 600 310 600 400 {}
N 600 300 600 310 {}
N 440 300 440 310 {}
N 440 310 600 310 {}
N 120 150 120 240 {}
N 40 140 80 140 {}
N 80 140 80 150 {}
N 80 150 120 150 {}
N 120 140 120 150 {}
N 1400 230 1400 240 {}
N 1400 140 1400 230 {}
N 1400 230 1420 230 {}
N 1420 230 1420 240 {}
N 1420 240 1470 240 {}
N 360 110 400 110 {}
N 760 620 760 630 {}
N 1400 300 1400 310 {}
N 120 300 120 310 {}
N 1080 230 1080 240 {}
N 440 230 440 240 {}
N 1400 70 1400 80 {}
N 1080 70 1080 80 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 710 590 720 590 {}
N 1120 270 1130 270 {}
N 390 270 400 270 {}
N 1120 110 1130 110 {}
C {n2s_ipin.sym} 360 110 0 0 {name=n2s_p16 lab=clk sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vcc sim_pinnumber=2}
C {n2s_ipin.sym} 40 430 0 0 {name=n2s_p12 lab=vin sim_pinnumber=3}
C {n2s_ipin.sym} 1470 430 0 1 {name=n2s_p13 lab=vip sim_pinnumber=4}
C {n2s_opin.sym} 40 140 0 0 {name=n2s_p14 lab=von sim_pinnumber=5}
C {n2s_opin.sym} 1470 240 0 1 {name=n2s_p15 lab=vop sim_pinnumber=6}
C {n2s_gnd_named_pin.sym} 120 310 0 0 {name=n2s_p7 lab=vss sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=mp12 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=mp9 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 80 0 1 {name=mp5 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=mp6 body=vcc model=p nfin=6 nf=2 l=14e-9 m=4 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="p m=4" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 80 0 1 {name=mp10 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1360 80 0 0 {name=mp11 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 240 0 1 {name=mn14 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 240 0 0 {name=mp7 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 240 0 1 {name=mn3 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 240 0 0 {name=mn4 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1120 240 0 1 {name=mp8 body=vcc model=p nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=p n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 240 0 0 {name=mn13 body=vss model=n nfin=6 nf=2 l=14e-9 m=1 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1=n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 0 {name=mn1 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 400 0 1 {name=mn2 body=vss model=n nfin=6 nf=2 l=14e-9 m=16 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 560 0 0 {name=mn0 body=vss model=n nfin=6 nf=2 l=14e-9 m=8 format="@name @@d @@g @@s @body @model nfin=@nfin nf=@nf l=@l m=@m" n2s_t1="n m=8" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=vcc}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=vcc}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r4 lab=vcc}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r5 lab=vcc}
C {n2s_vdd.sym} 1400 70 0 0 {name=n2s_r6 lab=vcc}
C {n2s_vdd.sym} 440 230 0 0 {name=n2s_r8 lab=vcc}
C {n2s_vdd.sym} 1080 230 0 0 {name=n2s_r9 lab=vcc}
C {n2s_gnd_named.sym} 1400 310 0 0 {name=n2s_r10 lab=vss}
C {n2s_gnd_named.sym} 760 630 0 0 {name=n2s_r11 lab=vss}
C {n2s_lab.sym} 1130 110 0 0 {name=n2s_n17 lab=clk}
C {n2s_lab.sym} 390 270 0 0 {name=n2s_n18 lab=clk}
C {n2s_lab.sym} 1130 270 0 0 {name=n2s_n19 lab=clk}
C {n2s_lab.sym} 710 590 0 0 {name=n2s_n20 lab=clk}
C {n2s_note.sym} 2 702 0 0 {name=n2s_t21 txt="n (nmos): l=14n nfin=6 nf=2
p (pmos): l=14n nfin=6 nf=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 180 110 0 0 {name=n2s_n22 lab=vin_o}
C {n2s_lab.sym} 920 150 0 0 {name=n2s_n23 lab=vip_o}
C {n2s_lab.sym} 760 550 0 0 {name=n2s_n24 lab=vcom}
C {n2s_lab.sym} 600 310 0 0 {name=n2s_n25 lab=vin_d}
C {n2s_lab.sym} 920 310 0 0 {name=n2s_n26 lab=vip_d}
