v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 740 280 800 {}
N 280 740 350 740 {}
N 210 740 280 740 {}
N 210 650 210 740 {}
N 120 650 210 650 {}
N 350 650 350 740 {}
N 350 650 440 650 {}
N 120 740 210 740 {}
N 120 680 120 740 {}
N 350 740 440 740 {}
N 440 680 440 740 {}
N 160 110 170 110 {}
N 170 110 400 110 {}
N 110 250 120 250 {}
N 110 250 110 290 {}
N 110 290 120 290 {}
N 120 140 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 250 {}
N 120 250 120 260 {}
N 440 380 440 440 {}
N 440 320 440 380 {}
N 440 380 530 380 {}
N 530 270 530 380 {}
N 470 270 530 270 {}
N 470 270 470 300 {}
N 470 300 480 300 {}
N 210 760 210 790 {}
N 120 760 210 760 {}
N 120 760 120 800 {}
N 210 830 240 830 {}
N 160 830 210 830 {}
N 210 790 210 830 {}
N 200 790 210 790 {}
N 440 140 440 250 {}
N 440 250 450 250 {}
N 450 250 450 290 {}
N 440 290 450 290 {}
N 440 250 440 260 {}
N 120 500 120 560 {}
N 30 560 120 560 {}
N 30 470 30 560 {}
N 30 470 120 470 {}
N 120 560 120 620 {}
N 440 500 440 560 {}
N 350 560 440 560 {}
N 350 470 350 560 {}
N 350 470 440 470 {}
N 440 560 440 620 {}
N 480 650 520 650 {}
N 40 650 80 650 {}
N 160 470 200 470 {}
N 280 860 280 890 {}
N 120 860 120 890 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 480 470 490 470 {}
N 120 430 120 440 {}
N 390 290 400 290 {}
N 160 290 170 290 {}
N 120 320 120 330 {}
C {n2s_iopin.sym} 520 650 0 1 {name=p8 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 40 650 0 0 {name=p6 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 480 300 0 1 {name=p7 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 890 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 200 790 0 0 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_iopin.sym} 200 470 0 1 {name=p13 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_pmos3.sym} 400 80 0 0 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_pmos4.sym} 160 260 0 1 {name=m5 model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos4.sym} 400 260 0 0 {name=m6 model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_nmos4.sym} 160 440 0 1 {name=m3 model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos4.sym} 480 440 0 1 {name=m4 model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos4.sym} 80 620 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos4.sym} 480 620 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos3.sym} 160 800 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m10_w*1' n2s_t3=l=m10_l}
C {n2s_nmos3.sym} 240 800 0 0 {name=m9 body=vss model=nch_lvt l=m9_l w='m9_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m9_w*1' n2s_t3=l=m9_l}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 280 890 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 120 330 0 0 {name=n9 lab=net6}
C {n2s_lab.sym} 170 290 0 0 {name=n10 lab=net6}
C {n2s_lab.sym} 390 290 0 0 {name=n11 lab=net6}
C {n2s_lab.sym} 120 430 0 0 {name=n12 lab=net6}
C {n2s_lab.sym} 490 470 0 0 {name=n14 lab=vb2}
C {n2s_lab.sym} 210 740 0 0 {name=n15 lab=net10}
C {n2s_lab.sym} 120 160 0 0 {name=n16 lab=net2}
C {n2s_lab.sym} 440 560 0 0 {name=n17 lab=net1}
C {n2s_lab.sym} 120 560 0 0 {name=n18 lab=net13}
C {n2s_lab.sym} 440 250 0 0 {name=n19 lab=net4}
