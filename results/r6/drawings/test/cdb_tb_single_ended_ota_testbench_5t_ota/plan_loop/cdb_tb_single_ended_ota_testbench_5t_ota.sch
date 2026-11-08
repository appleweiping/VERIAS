v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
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
N 120 430 120 440 {}
N 110 430 120 430 {}
N 110 430 110 440 {}
N 0 440 110 440 {}
N 120 420 120 430 {}
N 120 420 170 420 {}
N 170 420 170 470 {}
N 170 470 400 470 {}
N 160 470 170 470 {}
N 0 290 240 290 {}
N 600 140 600 240 {}
N 600 240 600 260 {}
N 660 260 720 260 {}
N 660 240 660 260 {}
N 600 240 660 240 {}
N 640 290 720 290 {}
N 440 500 440 530 {}
N 120 500 120 530 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_ipin.sym} 0 290 0 0 {name=p8 lab=vp sim_pinnumber=1}
C {n2s_ipin.sym} 720 290 0 1 {name=p6 lab=vn sim_pinnumber=2}
C {n2s_opin.sym} 720 260 0 1 {name=p7 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 530 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_ipin.sym} 0 440 0 0 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 320 80 0 1 {name=m1 body=vdd model=pch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_pmos3.sym} 560 80 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos4.sym} 240 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos4.sym} 640 260 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos3.sym} 160 440 0 1 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_nmos3.sym} 400 440 0 0 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 440 530 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 370 290 0 0 {name=n9 lab=net2}
C {n2s_lab.sym} 280 160 0 0 {name=n10 lab=net3}
