v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 430 120 440 {}
N 120 420 120 430 {}
N 120 420 180 420 {}
N 180 420 180 470 {}
N 110 430 120 430 {}
N 110 430 110 440 {}
N 0 440 110 440 {}
N 530 470 1200 470 {}
N 530 470 530 580 {}
N 380 580 530 580 {}
N 380 470 380 580 {}
N 380 470 400 470 {}
N 180 470 380 470 {}
N 160 470 180 470 {}
N 880 240 890 240 {}
N 890 110 890 240 {}
N 890 110 1200 110 {}
N 880 240 880 290 {}
N 880 290 890 290 {}
N 600 140 600 240 {}
N 600 240 880 240 {}
N 600 240 600 260 {}
N 1240 140 1240 290 {}
N 1110 290 1240 290 {}
N 1240 290 1240 430 {}
N 1240 430 1240 440 {}
N 1260 440 1360 440 {}
N 1260 430 1260 440 {}
N 1240 430 1260 430 {}
N 370 430 440 430 {}
N 440 420 440 430 {}
N 440 420 600 420 {}
N 600 320 600 420 {}
N 440 430 440 440 {}
N 280 430 370 430 {}
N 280 320 280 430 {}
N 280 290 370 290 {}
N 370 290 600 290 {}
N 370 290 370 430 {}
N 330 110 560 110 {}
N 330 110 330 160 {}
N 280 160 330 160 {}
N 280 140 280 160 {}
N 280 160 280 260 {}
N 320 110 330 110 {}
N 0 290 240 290 {}
N 950 290 1050 290 {}
N 640 290 680 290 {}
N 1240 500 1240 530 {}
N 440 500 440 530 {}
N 120 500 120 530 {}
N 1240 70 1240 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_ipin.sym} 680 290 0 1 {name=p10 lab=vp sim_pinnumber=1}
C {n2s_ipin.sym} 0 290 0 0 {name=p8 lab=vn sim_pinnumber=2}
C {n2s_opin.sym} 1360 440 0 1 {name=p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 530 0 0 {name=p4 lab=vss sim_pinnumber=5}
C {n2s_ipin.sym} 0 440 0 0 {name=p7 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 320 80 0 1 {name=m2 body=vdd model=pch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_pmos3.sym} 560 80 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_pmos3.sym} 1200 80 0 0 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_nmos4.sym} 240 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos4.sym} 640 260 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_cap_h.sym} 890 280 0 0 {name=c0 value=\\\{c0\\\} format="@name @@p @@n @value" n2s_t1=\\\{c0\\\} n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1050 280 0 0 {name=r0 value=\\\{r0\\\} format="@name @@p @@n @value" n2s_t1=\\\{r0\\\} n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 440 0 1 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos3.sym} 400 440 0 0 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_nmos3.sym} 1200 440 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 1240 70 0 0 {name=r3 lab=vdd}
C {n2s_gnd_named.sym} 440 530 0 0 {name=r5 lab=vss}
C {n2s_gnd_named.sym} 1240 530 0 0 {name=r6 lab=vss}
C {n2s_lab.sym} 370 290 0 0 {name=n11 lab=net4}
C {n2s_lab.sym} 280 160 0 0 {name=n12 lab=net1}
C {n2s_lab.sym} 600 240 0 0 {name=n13 lab=net3}
C {n2s_note_net.sym} 989 277 0 0 {name=t14 txt=net2}
