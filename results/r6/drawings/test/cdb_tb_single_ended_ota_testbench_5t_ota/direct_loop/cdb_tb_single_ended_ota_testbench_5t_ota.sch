v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 420 120 420 {}
N 150 100 200 100 {}
N 60 340 120 340 {}
N 180 340 180 390 {}
N 120 340 180 340 {}
N 120 340 120 360 {}
N 180 390 240 390 {}
N 160 390 180 390 {}
N 280 330 280 360 {}
N 340 270 340 330 {}
N 340 270 360 270 {}
N 220 270 220 330 {}
N 200 270 220 270 {}
N 360 300 360 330 {}
N 340 330 360 330 {}
N 280 330 340 330 {}
N 220 330 280 330 {}
N 200 330 220 330 {}
N 200 300 200 330 {}
N 400 270 460 270 {}
N 100 270 160 270 {}
N 360 200 460 200 {}
N 360 200 360 240 {}
N 360 160 360 200 {}
N 200 200 200 240 {}
N 200 160 200 200 {}
N 200 200 260 200 {}
N 260 130 260 200 {}
N 260 130 320 130 {}
N 240 130 260 130 {}
C {n2s_iopin.sym} 100 270 0 0 {name=n2s_p5 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 460 270 0 1 {name=n2s_p6 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 460 200 0 1 {name=n2s_p7 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 280 420 0 0 {name=n2s_p3 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 60 340 0 0 {name=n2s_p8 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 240 100 0 1 {name=m1 body=vdd model=pch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 100 0 0 {name=m3 body=vdd model=pch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 240 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 240 0 1 {name=m2 model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=m4 body=vss model=nch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=m5 body=vss model=nch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 360 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_gnd_named.sym} 120 420 0 0 {name=n2s_r4 lab=vss}
C {n2s_lab.sym} 150 100 0 0 {name=n2s_n9 lab=vdd}
C {n2s_lab.sym} 60 420 0 0 {name=n2s_n10 lab=vss}
C {n2s_lab.sym} 200 200 0 0 {name=n2s_n11 lab=net3}
C {n2s_lab.sym} 280 330 0 0 {name=n2s_n12 lab=net2}
