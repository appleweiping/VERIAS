v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 0 500 50 500 {}
N 0 60 50 60 {}
N 20 380 20 430 {}
N 20 430 40 430 {}
N 80 380 80 400 {}
N 20 380 80 380 {}
N 0 380 20 380 {}
N 280 430 320 430 {}
N 460 250 460 520 {}
N 440 250 460 250 {}
N 260 250 260 520 {}
N 260 250 280 250 {}
N 360 300 360 400 {}
N 380 250 380 300 {}
N 380 250 400 250 {}
N 340 250 340 300 {}
N 320 250 340 250 {}
N 400 280 400 300 {}
N 380 300 400 300 {}
N 360 300 380 300 {}
N 340 300 360 300 {}
N 320 300 340 300 {}
N 320 280 320 300 {}
N 560 280 620 280 {}
N 560 280 560 400 {}
N 560 160 560 280 {}
N 400 190 400 220 {}
N 400 160 400 190 {}
N 400 190 480 190 {}
N 480 130 480 190 {}
N 480 130 520 130 {}
N 440 130 480 130 {}
N 500 430 520 430 {}
N 500 430 500 500 {}
N 220 500 500 500 {}
N 220 430 220 500 {}
N 160 380 220 380 {}
N 220 380 220 430 {}
N 200 430 220 430 {}
N 160 380 160 400 {}
N 160 160 160 380 {}
N 320 190 320 220 {}
N 320 160 320 190 {}
N 240 190 320 190 {}
N 240 130 240 190 {}
N 240 130 280 130 {}
N 200 130 240 130 {}
C {n2s_iopin.sym} 460 520 0 0 {name=n2s_p13 lab=vp sim_pinnumber=1}
C {n2s_iopin.sym} 260 520 0 0 {name=n2s_p12 lab=vn sim_pinnumber=2}
C {n2s_iopin.sym} 620 280 0 1 {name=n2s_p14 lab=vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 160 100 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 80 460 0 0 {name=n2s_p6 lab=vss sim_pinnumber=5}
C {n2s_iopin.sym} 0 380 0 0 {name=n2s_p11 lab=ibias sim_pinnumber=6}
C {n2s_pmos3.sym} 200 100 0 1 {name=m5 body=vdd model=pch_lvt l=m5_l w='m5_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 280 100 0 0 {name=m4 body=vdd model=pch_lvt l=m4_l w='m4_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 440 100 0 1 {name=m8 body=vdd model=pch_lvt l=m8_l w='m8_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 520 100 0 0 {name=m7 body=vdd model=pch_lvt l=m7_l w='m7_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 280 220 0 0 {name=m0 model=nch_lvt l=m0_l w='m0_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 440 220 0 1 {name=m1 model=nch_lvt l=m1_l w='m1_w*1' m=1 nf=1 format="@name @@d @@g @@s @@b @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 40 400 0 0 {name=m3 body=vss model=nch_lvt l=m3_l w='m3_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 400 0 1 {name=m10 body=vss model=nch_lvt l=m10_l w='m10_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 0 {name=m2 body=vss model=nch_lvt l=m2_l w='m2_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 400 0 0 {name=m6 body=vss model=nch_lvt l=m6_l w='m6_w*1' m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 320 100 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r3 lab=vdd}
C {n2s_vdd.sym} 560 100 0 0 {name=n2s_r4 lab=vdd}
C {n2s_vdd.sym} 50 60 0 0 {name=n2s_r5 lab=vdd}
C {n2s_gnd_named.sym} 160 460 0 0 {name=n2s_r7 lab=vss}
C {n2s_gnd_named.sym} 360 460 0 0 {name=n2s_r8 lab=vss}
C {n2s_gnd_named.sym} 560 460 0 0 {name=n2s_r9 lab=vss}
C {n2s_gnd_named.sym} 50 500 0 0 {name=n2s_r10 lab=vss}
C {n2s_lab.sym} 0 60 0 0 {name=n2s_n15 lab=vdd}
C {n2s_lab.sym} 0 500 0 0 {name=n2s_n16 lab=vss}
C {n2s_lab.sym} 280 430 0 0 {name=n2s_n17 lab=ibias}
