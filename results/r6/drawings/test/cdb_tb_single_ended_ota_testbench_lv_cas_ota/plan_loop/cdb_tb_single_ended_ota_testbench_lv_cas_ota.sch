v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 350 110 560 110 {}
N 350 110 350 340 {}
N 280 340 350 340 {}
N 280 340 280 440 {}
N 280 320 280 340 {}
N 320 110 350 110 {}
N 280 470 370 470 {}
N 440 600 440 610 {}
N 440 600 600 600 {}
N 600 500 600 600 {}
N 370 610 440 610 {}
N 370 470 370 610 {}
N 280 500 280 610 {}
N 280 610 370 610 {}
N 370 470 600 470 {}
N 440 610 440 620 {}
N 0 620 110 620 {}
N 110 610 110 620 {}
N 110 610 120 610 {}
N 170 650 400 650 {}
N 120 600 120 610 {}
N 120 600 170 600 {}
N 170 600 170 650 {}
N 120 610 120 620 {}
N 160 650 170 650 {}
N 520 270 530 270 {}
N 530 270 530 290 {}
N 320 290 530 290 {}
N 530 290 560 290 {}
N 600 420 600 440 {}
N 600 320 600 420 {}
N 600 420 660 420 {}
N 660 420 660 440 {}
N 660 440 720 440 {}
N 0 470 240 470 {}
N 600 140 600 260 {}
N 280 140 280 260 {}
N 640 470 720 470 {}
N 440 680 440 710 {}
N 120 680 120 710 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_ipin.sym} 720 470 0 1 {name=p9 lab=vp sim_pinnumber=1}
C {n2s_ipin.sym} 0 470 0 0 {name=p7 lab=vn sim_pinnumber=2}
C {n2s_opin.sym} 720 440 0 1 {name=p8 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 710 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_ipin.sym} 0 620 0 0 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_ipin.sym} 520 270 0 0 {name=p6 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 320 80 0 1 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos3.sym} 560 80 0 0 {name=m6 body=vdd model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_pmos3.sym} 320 260 0 1 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_pmos3.sym} 560 260 0 0 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos4.sym} 240 440 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos4.sym} 640 440 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos3.sym} 160 620 0 1 {name=m8 body=vss model=nch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_nmos3.sym} 400 620 0 0 {name=m7 body=vss model=nch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 440 710 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 370 470 0 0 {name=n10 lab=net5}
C {n2s_lab.sym} 280 340 0 0 {name=n11 lab=net2}
C {n2s_note_net.sym} 285 196 0 0 {name=t12 txt=net12}
C {n2s_note_net.sym} 605 196 0 0 {name=t13 txt=net4}
