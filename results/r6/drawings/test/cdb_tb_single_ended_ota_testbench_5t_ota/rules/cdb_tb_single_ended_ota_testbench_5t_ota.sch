v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 430 350 430 {}
N 280 430 280 440 {}
N 350 430 440 430 {}
N 440 320 440 430 {}
N 120 380 210 380 {}
N 120 320 120 380 {}
N 210 380 350 380 {}
N 350 380 350 430 {}
N 350 290 440 290 {}
N 350 290 350 380 {}
N 210 290 210 380 {}
N 120 290 210 290 {}
N 170 110 400 110 {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 140 120 160 {}
N 120 160 120 260 {}
N 440 140 440 160 {}
N 440 160 440 260 {}
N 400 160 440 160 {}
N 120 420 120 440 {}
N 120 420 170 420 {}
N 170 420 170 430 {}
N 170 430 200 430 {}
N 170 470 240 470 {}
N 170 430 170 470 {}
N 160 470 170 470 {}
N 40 290 80 290 {}
N 480 290 520 290 {}
N 120 500 120 530 {}
N 280 500 280 530 {}
N 120 70 120 80 {}
N 440 70 440 80 {}
C {n2s_iopin.sym} 40 290 0 0 {name=p8 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 520 290 0 1 {name=p6 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 400 160 0 0 {name=p7 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 280 530 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 200 430 0 1 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 400 80 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_pmos3.sym} 160 80 0 1 {name=m1 body=vdd model=pch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos4.sym} 480 260 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos4.sym} 80 260 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m0_w*1' n2s_t3=l=m0_l}
C {n2s_nmos3.sym} 240 440 0 0 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_nmos3.sym} 160 440 0 1 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_vdd.sym} 120 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 120 530 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 210 380 0 0 {name=n9 lab=net2}
C {n2s_lab.sym} 120 160 0 0 {name=n10 lab=net3}
