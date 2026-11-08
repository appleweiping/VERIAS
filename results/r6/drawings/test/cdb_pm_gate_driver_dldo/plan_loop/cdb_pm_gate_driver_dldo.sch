v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 160 {}
N 120 160 500 160 {}
N 500 140 500 160 {}
N 120 160 120 420 {}
N 980 310 1390 310 {}
N 980 310 980 330 {}
N 880 330 980 330 {}
N 500 160 500 330 {}
N 500 330 880 330 {}
N 880 310 880 330 {}
N 500 570 500 760 {}
N 120 570 500 570 {}
N 120 480 120 570 {}
N 1260 580 1260 590 {}
N 880 580 1260 580 {}
N 500 570 880 570 {}
N 880 570 880 580 {}
N 880 580 880 590 {}
N 60 450 80 450 {}
N 60 110 60 450 {}
N 40 110 60 110 {}
N 60 110 80 110 {}
N 880 650 880 760 {}
N 880 140 880 250 {}
N 1260 650 1260 760 {}
N 800 280 840 280 {}
N 1180 620 1220 620 {}
N 800 620 840 620 {}
N 800 110 840 110 {}
N 1180 790 1220 790 {}
N 420 110 460 110 {}
N 420 790 460 790 {}
N 800 790 840 790 {}
N 880 70 880 80 {}
N 500 70 500 80 {}
N 120 70 120 80 {}
N 1260 820 1260 830 {}
N 880 820 880 830 {}
N 500 820 500 830 {}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p7 lab=Din sim_pinnumber=1}
C {n2s_opin.sym} 1390 310 0 1 {name=n2s_p8 lab=Dout sim_pinnumber=2}
C {n2s_ipin.sym} 800 790 0 0 {name=n2s_p9 lab=Vb sim_pinnumber=3}
C {n2s_ipin.sym} 800 620 0 0 {name=n2s_p14 lab=ss sim_pinnumber=4}
C {n2s_ipin.sym} 1180 620 0 0 {name=n2s_p15 lab=ss_bar_sres_nmos sim_pinnumber=5}
C {n2s_ipin.sym} 800 280 0 0 {name=n2s_p16 lab=ss_bar_sres_pmos sim_pinnumber=6}
C {n2s_ipin.sym} 1180 790 0 0 {name=n2s_p12 lab=sres_nmos sim_pinnumber=7}
C {n2s_ipin.sym} 800 110 0 0 {name=n2s_p13 lab=sres_pmos sim_pinnumber=8}
C {n2s_ipin.sym} 420 790 0 0 {name=n2s_p10 lab=lres_nmos sim_pinnumber=9}
C {n2s_ipin.sym} 420 110 0 0 {name=n2s_p11 lab=lres_pmos sim_pinnumber=10}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=Vdd sim_pinnumber=11}
C {n2s_gnd_pin.sym} 500 830 0 0 {name=n2s_p4 lab=gnd sim_pinnumber=12}
C {n2s_pmos3.sym} 80 80 0 0 {name=M5 body=Vdd model=pch_hvt l=60n w=120.0n m=5 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_hvt w=120n" n2s_t2="l=60n m=5" n2s_t3=""}
C {n2s_pmos3.sym} 460 80 0 0 {name=M17 body=Vdd model=pmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=4.8u" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 840 80 0 0 {name=M15 body=Vdd model=pmos l=120.0n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=120n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 840 250 0 0 {name=M6 body=Vdd model=pmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="lr=60n nr=1" n2s_t2=wr=600n n2s_t3=""}
C {n2s_nmos3.sym} 80 420 0 0 {name=M14 body=gnd model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 590 0 0 {name=M11 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n m=2" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1220 590 0 0 {name=M4 body=gnd model=nmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="lr=60n nr=1" n2s_t2=wr=600n n2s_t3=""}
C {n2s_nmos3.sym} 460 760 0 0 {name=M13 body=gnd model=nmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=4.8u" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 760 0 0 {name=M9 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n m=2" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1220 760 0 0 {name=M12 body=gnd model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=240n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r2 lab=Vdd}
C {n2s_vdd.sym} 880 70 0 0 {name=n2s_r3 lab=Vdd}
C {n2s_gnd.sym} 880 830 0 0 {name=n2s_r5 lab=gnd}
C {n2s_gnd.sym} 1260 830 0 0 {name=n2s_r6 lab=gnd}
C {n2s_lab.sym} 500 570 0 0 {name=n2s_n17 lab=net32}
C {n2s_note_net.sym} 1265 701 0 0 {name=n2s_t18 txt=net017}
C {n2s_note_net.sym} 885 191 0 0 {name=n2s_t19 txt=net31}
C {n2s_note_net.sym} 885 701 0 0 {name=n2s_t20 txt=net33}
