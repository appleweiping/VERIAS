v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 80 440 140 440 {}
N 200 440 200 490 {}
N 140 440 200 440 {}
N 140 440 140 460 {}
N 200 490 360 490 {}
N 180 490 200 490 {}
N 400 410 400 460 {}
N 480 350 480 410 {}
N 480 350 500 350 {}
N 320 350 320 410 {}
N 300 350 320 350 {}
N 500 380 500 410 {}
N 480 410 500 410 {}
N 400 410 480 410 {}
N 320 410 400 410 {}
N 300 410 320 410 {}
N 300 380 300 410 {}
N 80 230 260 230 {}
N 80 350 260 350 {}
N 540 350 600 350 {}
N 540 230 570 230 {}
N 500 290 600 290 {}
N 500 290 500 320 {}
N 500 260 500 290 {}
N 300 290 400 290 {}
N 400 130 400 290 {}
N 400 130 460 130 {}
N 340 130 400 130 {}
N 300 290 300 320 {}
N 300 260 300 290 {}
N 500 160 500 200 {}
N 300 160 300 200 {}
C {n2s_iopin.sym} 600 350 0 1 {name=n2s_p9 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 80 350 0 0 {name=n2s_p5 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 600 290 0 1 {name=n2s_p8 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 300 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 400 520 0 0 {name=n2s_p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 80 440 0 0 {name=n2s_p7 lab=ibias sim_pinnumber=6}
C {n2s_iopin.sym} 80 230 0 0 {name=n2s_p6 lab=vb2 sim_pinnumber=7}
C {n2s_pmos3.sym} 340 100 0 1 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 460 100 0 0 {name=m6 body=vdd model=pch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 260 200 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 540 200 0 1 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 260 320 0 0 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 540 320 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 460 0 0 {name=m7 body=vss model=nch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 180 460 0 1 {name=m8 body=vss model=nch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 500 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_gnd_named.sym} 140 520 0 0 {name=n2s_r4 lab=vss}
C {n2s_lab.sym} 570 230 0 0 {name=n2s_n10 lab=vb2}
