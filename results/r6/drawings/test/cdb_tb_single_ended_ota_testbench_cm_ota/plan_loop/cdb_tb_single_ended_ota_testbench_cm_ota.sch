v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 260 {}
N -80 260 120 260 {}
N -80 260 -80 600 {}
N -80 600 120 600 {}
N 120 600 170 600 {}
N 170 600 170 650 {}
N 170 650 1040 650 {}
N 120 600 120 620 {}
N 160 650 170 650 {}
N 1080 140 1080 610 {}
N 1080 610 1080 620 {}
N 1080 610 1100 610 {}
N 1100 610 1100 620 {}
N 1100 620 1200 620 {}
N 270 430 280 430 {}
N 270 430 270 440 {}
N -10 440 270 440 {}
N 330 470 560 470 {}
N 280 430 330 430 {}
N 330 430 330 470 {}
N 320 470 330 470 {}
N 280 430 280 440 {}
N 530 290 760 290 {}
N 760 320 760 420 {}
N 600 420 760 420 {}
N 600 420 600 430 {}
N 600 430 600 440 {}
N 440 290 530 290 {}
N 530 290 530 430 {}
N 530 430 600 430 {}
N 440 320 440 430 {}
N 440 430 530 430 {}
N 760 160 760 260 {}
N 760 140 760 160 {}
N 760 160 810 160 {}
N 810 110 810 160 {}
N 810 110 1040 110 {}
N 800 110 810 110 {}
N 160 110 390 110 {}
N 390 110 400 110 {}
N 390 110 390 160 {}
N 390 160 440 160 {}
N 440 140 440 160 {}
N 440 160 440 260 {}
N -10 290 400 290 {}
N 800 290 1200 290 {}
N 1080 680 1080 710 {}
N 120 680 120 710 {}
N 600 500 600 530 {}
N 280 500 280 530 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_ipin.sym} 1200 290 0 1 {name=p12 lab=vp sim_pinnumber=1}
C {n2s_ipin.sym} -10 290 0 0 {name=p10 lab=vn sim_pinnumber=2}
C {n2s_opin.sym} 1200 620 0 1 {name=p11 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 280 530 0 0 {name=p5 lab=vss sim_pinnumber=5}
C {n2s_ipin.sym} -10 440 0 0 {name=p9 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 160 80 0 1 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos3.sym} 400 80 0 0 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_pmos3.sym} 800 80 0 1 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_pmos3.sym} 1040 80 0 0 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_nmos4.sym} 400 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos4.sym} 800 260 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos3.sym} 320 440 0 1 {name=m3 body=vss model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos3.sym} 560 440 0 0 {name=m2 body=vss model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos3.sym} 160 620 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m10_w*1' n2s_t3=l=m10_l}
C {n2s_nmos3.sym} 1040 620 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 760 70 0 0 {name=r3 lab=vdd}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=vdd}
C {n2s_gnd_named.sym} 600 530 0 0 {name=r6 lab=vss}
C {n2s_gnd_named.sym} 120 710 0 0 {name=r7 lab=vss}
C {n2s_gnd_named.sym} 1080 710 0 0 {name=r8 lab=vss}
C {n2s_lab.sym} 530 290 0 0 {name=n13 lab=net4}
C {n2s_lab.sym} 390 110 0 0 {name=n14 lab=net1}
C {n2s_lab.sym} 120 600 0 0 {name=n15 lab=net2}
C {n2s_lab.sym} 760 160 0 0 {name=n16 lab=net3}
