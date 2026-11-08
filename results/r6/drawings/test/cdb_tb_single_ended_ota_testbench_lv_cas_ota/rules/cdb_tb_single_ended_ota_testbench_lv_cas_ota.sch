v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 110 290 110 {}
N 290 110 480 110 {}
N 200 320 200 350 {}
N 200 350 200 440 {}
N 290 110 290 350 {}
N 200 350 290 350 {}
N 200 470 430 470 {}
N 430 470 520 470 {}
N 200 500 200 600 {}
N 200 600 360 600 {}
N 360 600 360 610 {}
N 360 610 430 610 {}
N 520 500 520 610 {}
N 430 610 520 610 {}
N 430 470 430 610 {}
N 360 610 360 620 {}
N 110 630 120 630 {}
N 100 630 110 630 {}
N 100 600 100 630 {}
N 40 600 100 600 {}
N 40 600 40 620 {}
N 110 650 320 650 {}
N 110 630 110 650 {}
N 80 650 110 650 {}
N 520 340 520 440 {}
N 480 340 520 340 {}
N 520 320 520 340 {}
N 520 140 520 260 {}
N 200 140 200 260 {}
N 560 470 600 470 {}
N 120 470 160 470 {}
N 440 290 480 290 {}
N 40 680 40 710 {}
N 360 680 360 710 {}
N 200 70 200 80 {}
N 520 70 520 80 {}
N 150 290 160 290 {}
C {n2s_iopin.sym} 600 470 0 1 {name=p8 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 120 470 0 0 {name=p6 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 480 340 0 0 {name=p7 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 520 70 0 0 {name=p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 360 710 0 0 {name=p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 120 630 0 1 {name=p5 lab=ibias sim_pinnumber=6}
C {n2s_iopin.sym} 440 290 0 0 {name=p9 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 480 80 0 0 {name=m6 body=vdd model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m6_w*1' n2s_t3=l=m6_l}
C {n2s_pmos3.sym} 240 80 0 1 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m5_w*1' n2s_t3=l=m5_l}
C {n2s_pmos3.sym} 480 260 0 0 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m4_w*1' n2s_t3=l=m4_l}
C {n2s_pmos3.sym} 160 260 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=pch_lvt n2s_t2=w='m3_w*1' n2s_t3=l=m3_l}
C {n2s_nmos4.sym} 560 440 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m2_w*1' n2s_t3=l=m2_l}
C {n2s_nmos4.sym} 160 440 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m1_w*1' n2s_t3=l=m1_l}
C {n2s_nmos3.sym} 320 620 0 0 {name=m7 body=vss model=nch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m7_w*1' n2s_t3=l=m7_l}
C {n2s_nmos3.sym} 80 620 0 1 {name=m8 body=vss model=nch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=nch_lvt n2s_t2=w='m8_w*1' n2s_t3=l=m8_l}
C {n2s_vdd.sym} 200 70 0 0 {name=r2 lab=vdd}
C {n2s_gnd_named.sym} 40 710 0 0 {name=r4 lab=vss}
C {n2s_lab.sym} 150 290 0 0 {name=n10 lab=vb2}
C {n2s_lab.sym} 360 610 0 0 {name=n11 lab=net5}
C {n2s_lab.sym} 200 350 0 0 {name=n12 lab=net2}
C {n2s_note_net.sym} 205 196 0 0 {name=t13 txt=net12}
C {n2s_note_net.sym} 525 196 0 0 {name=t14 txt=net4}
