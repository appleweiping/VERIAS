v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 790 440 790 {}
N 440 780 440 790 {}
N 440 780 600 780 {}
N 600 680 600 780 {}
N 440 790 440 800 {}
N 280 790 370 790 {}
N 280 680 280 790 {}
N 370 650 600 650 {}
N 370 650 370 790 {}
N 280 650 370 650 {}
N 330 110 560 110 {}
N 270 250 280 250 {}
N 270 250 270 290 {}
N 270 290 280 290 {}
N 330 110 330 160 {}
N 280 160 330 160 {}
N 280 140 280 160 {}
N 280 160 280 250 {}
N 280 250 280 260 {}
N 320 110 330 110 {}
N 110 790 120 790 {}
N 110 790 110 800 {}
N -10 800 110 800 {}
N 120 780 120 790 {}
N 120 780 170 780 {}
N 170 780 170 830 {}
N 170 830 400 830 {}
N 120 790 120 800 {}
N 160 830 170 830 {}
N 320 290 330 290 {}
N 330 290 560 290 {}
N 280 320 280 330 {}
N 280 330 280 440 {}
N 330 290 330 330 {}
N 280 330 330 330 {}
N 320 470 530 470 {}
N 530 470 560 470 {}
N 530 450 530 470 {}
N 520 450 530 450 {}
N -10 650 240 650 {}
N 600 320 600 430 {}
N 600 430 600 440 {}
N 600 430 610 430 {}
N 610 430 610 440 {}
N 610 440 720 440 {}
N 600 250 610 250 {}
N 610 250 610 290 {}
N 600 290 610 290 {}
N 600 250 600 260 {}
N 600 140 600 250 {}
N 280 500 280 560 {}
N 190 560 280 560 {}
N 190 470 190 560 {}
N 190 470 280 470 {}
N 280 560 280 620 {}
N 600 560 600 620 {}
N 600 500 600 560 {}
N 600 560 690 560 {}
N 690 470 690 560 {}
N 600 470 690 470 {}
N 640 650 720 650 {}
N 440 860 440 890 {}
N 120 860 120 890 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_ipin.sym} 720 650 0 1 {name=p9 lab=vp sim_pinnumber=1}
C {n2s_ipin.sym} -10 650 0 0 {name=p7 lab=vn sim_pinnumber=2}
C {n2s_opin.sym} 720 440 0 1 {name=p8 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 890 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_ipin.sym} -10 800 0 0 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_ipin.sym} 520 450 0 0 {name=p6 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 320 80 0 1 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_pmos3.sym} 560 80 0 0 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_pmos4.sym} 320 260 0 1 {name=m5 model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos4.sym} 560 260 0 0 {name=m6 model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_nmos4.sym} 320 440 0 1 {name=m3 model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos4.sym} 560 440 0 0 {name=m4 model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos4.sym} 240 620 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos4.sym} 640 620 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos3.sym} 160 800 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m10_w*1' n2s_t3=l=m10_l}
C {n2s_nmos3.sym} 400 800 0 0 {name=m9 body=vss model=nch_lvt l=m9_l w='m9_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m9_w*1' n2s_t3=l=m9_l}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 440 890 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 370 650 0 0 {name=n10 lab=net10}
C {n2s_lab.sym} 280 160 0 0 {name=n11 lab=net2}
C {n2s_lab.sym} 280 330 0 0 {name=n12 lab=net6}
C {n2s_lab.sym} 600 560 0 0 {name=n13 lab=net1}
C {n2s_lab.sym} 280 560 0 0 {name=n14 lab=net13}
C {n2s_lab.sym} 600 250 0 0 {name=n15 lab=net4}
