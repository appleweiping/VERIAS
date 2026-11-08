v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 530 410 600 410 {}
N 440 270 440 500 {}
N 400 270 440 270 {}
N 640 270 700 270 {}
N 640 270 640 380 {}
N 640 200 640 270 {}
N 640 160 640 200 {}
N 380 130 600 130 {}
N 380 130 380 200 {}
N 540 200 640 200 {}
N 460 200 480 200 {}
N 380 200 400 200 {}
N 360 200 380 200 {}
N 160 410 240 410 {}
N 140 410 160 410 {}
N 160 360 160 410 {}
N 100 360 160 360 {}
N 20 360 100 360 {}
N 100 360 100 380 {}
N 20 270 160 270 {}
N 280 340 280 380 {}
N 360 300 360 340 {}
N 280 340 360 340 {}
N 200 340 280 340 {}
N 200 300 200 340 {}
N 340 300 360 300 {}
N 340 270 340 300 {}
N 340 270 360 270 {}
N 200 300 220 300 {}
N 220 270 220 300 {}
N 200 270 220 270 {}
N 360 200 360 240 {}
N 360 160 360 200 {}
N 200 190 200 240 {}
N 200 160 200 190 {}
N 200 190 260 190 {}
N 260 130 260 190 {}
N 260 130 320 130 {}
N 240 130 260 130 {}
N 20 480 80 480 {}
N 20 60 80 60 {}
C {n2s_iopin.sym} 440 500 0 0 {name=n2s_p13 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 20 270 0 0 {name=n2s_p11 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 700 270 0 1 {name=n2s_p14 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 100 440 0 0 {name=n2s_p5 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 20 360 0 0 {name=n2s_p12 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 240 100 0 1 {name=m2 body=vdd model=pch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 100 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 240 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 240 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 380 0 0 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 380 0 1 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 600 100 0 0 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 380 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 400 190 0 0 {name=c0 value=\\\{c0\\\} format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 480 190 0 0 {name=r0 value=\\\{r0\\\} format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 360 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 640 100 0 0 {name=n2s_r3 lab=vdd}
C {n2s_vdd.sym} 80 60 0 0 {name=n2s_r4 lab=vdd}
C {n2s_gnd_named.sym} 280 440 0 0 {name=n2s_r6 lab=vss}
C {n2s_gnd_named.sym} 640 440 0 0 {name=n2s_r7 lab=vss}
C {n2s_gnd_named.sym} 80 480 0 0 {name=n2s_r8 lab=vss}
C {n2s_lab.sym} 20 60 0 0 {name=n2s_n9 lab=vdd}
C {n2s_lab.sym} 20 480 0 0 {name=n2s_n10 lab=vss}
C {n2s_lab.sym} 530 410 0 0 {name=n2s_n15 lab=ibias}
