v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 380 350 380 {}
N 350 380 440 380 {}
N 440 320 440 380 {}
N 210 380 280 380 {}
N 120 290 210 290 {}
N 210 290 210 380 {}
N 120 320 120 380 {}
N 120 380 210 380 {}
N 350 290 350 380 {}
N 350 290 440 290 {}
N 280 380 280 620 {}
N 660 470 670 470 {}
N 640 470 660 470 {}
N 640 470 640 500 {}
N 600 500 640 500 {}
N 600 500 600 620 {}
N 630 470 640 470 {}
N 660 230 660 470 {}
N 600 230 660 230 {}
N 600 140 600 230 {}
N 160 110 170 110 {}
N 170 110 400 110 {}
N 120 140 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 260 {}
N 560 290 570 290 {}
N 560 170 560 290 {}
N 530 170 560 170 {}
N 530 110 560 110 {}
N 530 110 530 170 {}
N 440 170 440 260 {}
N 440 140 440 170 {}
N 440 170 530 170 {}
N 360 610 390 610 {}
N 390 610 390 650 {}
N 320 650 390 650 {}
N 390 650 400 650 {}
N 390 600 390 610 {}
N 390 600 440 600 {}
N 440 600 440 610 {}
N 440 610 440 620 {}
N 440 610 530 610 {}
N 530 610 530 650 {}
N 530 650 560 650 {}
N 630 290 640 290 {}
N 640 290 640 320 {}
N 560 320 640 320 {}
N 560 320 560 470 {}
N 560 470 570 470 {}
N 490 270 520 270 {}
N 490 270 490 290 {}
N 480 290 490 290 {}
N 40 290 80 290 {}
N 600 680 600 710 {}
N 440 680 440 710 {}
N 280 680 280 710 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_iopin.sym} 520 270 0 1 {name=p10 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 40 290 0 0 {name=p8 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 670 470 0 1 {name=p9 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 280 710 0 0 {name=p4 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 360 610 0 0 {name=p7 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 160 80 0 1 {name=m2 body=vdd model=pch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_pmos3.sym} 400 80 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_pmos3.sym} 560 80 0 0 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_nmos4.sym} 80 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos4.sym} 480 260 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_cap_h.sym} 570 280 0 0 {name=c0 value=\\\{c0\\\} format="@name @@p @@n @value" n2s_t1=\\\{c0\\\} n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 570 460 0 0 {name=r0 value=\\\{r0\\\} format="@name @@p @@n @value" n2s_t1=\\\{r0\\\} n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 620 0 1 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_nmos3.sym} 400 620 0 0 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos3.sym} 560 620 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 600 70 0 0 {name=r3 lab=vdd}
C {n2s_gnd_named.sym} 440 710 0 0 {name=r5 lab=vss}
C {n2s_gnd_named.sym} 600 710 0 0 {name=r6 lab=vss}
C {n2s_lab.sym} 210 380 0 0 {name=n11 lab=net4}
C {n2s_lab.sym} 120 160 0 0 {name=n12 lab=net1}
C {n2s_lab.sym} 440 170 0 0 {name=n13 lab=net3}
C {n2s_note_net.sym} 589 307 0 0 {name=t14 txt=net2}
