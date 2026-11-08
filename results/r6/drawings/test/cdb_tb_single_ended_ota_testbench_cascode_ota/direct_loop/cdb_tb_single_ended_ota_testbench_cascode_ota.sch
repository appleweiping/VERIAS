v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 500 100 500 {}
N 160 500 160 550 {}
N 100 500 160 500 {}
N 100 500 100 520 {}
N 160 550 280 550 {}
N 140 550 160 550 {}
N 320 490 320 520 {}
N 420 430 420 490 {}
N 420 430 440 430 {}
N 220 430 220 490 {}
N 200 430 220 430 {}
N 440 460 440 490 {}
N 420 490 440 490 {}
N 320 490 420 490 {}
N 220 490 320 490 {}
N 200 490 220 490 {}
N 200 460 200 490 {}
N 480 430 600 430 {}
N 40 430 160 430 {}
N 440 380 460 380 {}
N 460 330 460 380 {}
N 440 330 460 330 {}
N 440 380 440 400 {}
N 440 360 440 380 {}
N 180 380 200 380 {}
N 180 330 180 380 {}
N 180 330 200 330 {}
N 200 380 200 400 {}
N 200 360 200 380 {}
N 560 340 600 340 {}
N 240 330 400 330 {}
N 440 280 600 280 {}
N 440 280 440 300 {}
N 440 260 440 280 {}
N 260 230 260 280 {}
N 200 280 260 280 {}
N 200 280 200 300 {}
N 200 260 200 280 {}
N 260 230 400 230 {}
N 240 230 260 230 {}
N 440 190 460 190 {}
N 460 190 460 230 {}
N 440 230 460 230 {}
N 440 190 440 200 {}
N 440 160 440 190 {}
N 180 190 200 190 {}
N 180 190 180 230 {}
N 180 230 200 230 {}
N 260 130 260 180 {}
N 200 180 260 180 {}
N 200 190 200 200 {}
N 200 180 200 190 {}
N 200 160 200 180 {}
N 260 130 400 130 {}
N 240 130 260 130 {}
N 40 120 90 120 {}
C {n2s_iopin.sym} 600 430 0 1 {name=n2s_p11 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 40 430 0 0 {name=n2s_p9 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 600 280 0 1 {name=n2s_p12 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 320 580 0 0 {name=n2s_p4 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 40 500 0 0 {name=n2s_p10 lab=ibias sim_pinnumber=6}
C {n2s_iopin.sym} 600 340 0 1 {name=n2s_p13 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 240 100 0 1 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 100 0 0 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 240 200 0 1 {name=m5 model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 200 0 0 {name=m6 model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 300 0 1 {name=m3 model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 300 0 0 {name=m4 model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 400 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 400 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 520 0 0 {name=m9 body=vss model=nch_lvt l=m9_l w='m9_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 520 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 90 120 0 0 {name=n2s_r3 lab=vdd}
C {n2s_gnd_named.sym} 100 580 0 0 {name=n2s_r5 lab=vss}
C {n2s_gnd_named.sym} 40 620 0 0 {name=n2s_r6 lab=vss}
C {n2s_lab.sym} 40 120 0 0 {name=n2s_n7 lab=vdd}
C {n2s_lab.sym} 40 620 0 0 {name=n2s_n8 lab=vss}
C {n2s_lab.sym} 320 330 0 0 {name=n2s_n14 lab=vb2}
C {n2s_lab.sym} 560 340 0 0 {name=n2s_n15 lab=vb2}
