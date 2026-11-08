v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 240 560 240 {}
N 560 240 560 650 {}
N 320 650 560 650 {}
N 390 110 400 110 {}
N 390 110 390 160 {}
N 390 160 440 160 {}
N 440 140 440 160 {}
N 440 160 440 240 {}
N 440 240 440 260 {}
N -30 240 120 240 {}
N -30 240 -30 650 {}
N -30 650 80 650 {}
N 120 140 120 160 {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 240 {}
N 120 240 120 260 {}
N 280 410 280 440 {}
N 120 320 120 410 {}
N 120 410 210 410 {}
N 210 410 280 410 {}
N 280 400 280 410 {}
N 280 400 440 400 {}
N 440 320 440 400 {}
N 210 290 440 290 {}
N 210 290 210 410 {}
N 120 290 210 290 {}
N 170 830 240 830 {}
N 160 830 170 830 {}
N 120 680 120 780 {}
N 120 780 120 800 {}
N 170 780 170 830 {}
N 120 780 170 780 {}
N 120 430 120 440 {}
N 70 430 120 430 {}
N 70 430 70 470 {}
N 70 470 80 470 {}
N 40 470 70 470 {}
N 120 430 210 430 {}
N 210 430 210 470 {}
N 210 470 240 470 {}
N 280 700 320 700 {}
N 280 700 280 800 {}
N 280 680 280 700 {}
N 480 290 520 290 {}
N 40 290 80 290 {}
N 280 860 280 890 {}
N 120 860 120 890 {}
N 280 500 280 530 {}
N 120 500 120 530 {}
N 280 610 280 620 {}
N 120 610 120 620 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_iopin.sym} 520 290 0 1 {name=p12 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 40 290 0 0 {name=p10 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 320 700 0 1 {name=p11 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 530 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 40 470 0 0 {name=p9 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 160 80 0 1 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_pmos3.sym} 400 80 0 0 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_nmos4.sym} 80 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos4.sym} 480 260 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos3.sym} 80 440 0 0 {name=m3 body=vss model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos3.sym} 240 440 0 0 {name=m2 body=vss model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_pmos3.sym} 80 620 0 0 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos3.sym} 320 620 0 1 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_nmos3.sym} 160 800 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m10_w*1' n2s_t3=l=m10_l}
C {n2s_nmos3.sym} 240 800 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 280 530 0 0 {name=r4 lab=vss}
C {n2s_vdd.sym} 120 610 0 0 {name=r5 lab=vdd}
C {n2s_vdd.sym} 280 610 0 0 {name=r6 lab=vdd}
C {n2s_gnd_named.sym} 120 890 0 0 {name=r7 lab=vss}
C {n2s_gnd_named.sym} 280 890 0 0 {name=r8 lab=vss}
C {n2s_lab.sym} 210 290 0 0 {name=n13 lab=net4}
C {n2s_lab.sym} 120 160 0 0 {name=n14 lab=net1}
C {n2s_lab.sym} 120 780 0 0 {name=n15 lab=net2}
C {n2s_lab.sym} 440 160 0 0 {name=n16 lab=net3}
