v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 250 {}
N 90 250 120 250 {}
N 90 250 90 310 {}
N 90 310 120 310 {}
N 120 310 120 320 {}
N 120 320 310 320 {}
N 310 310 310 320 {}
N 500 140 500 160 {}
N 310 320 310 330 {}
N 310 330 500 330 {}
N 500 160 500 330 {}
N 120 320 120 420 {}
N 500 160 540 160 {}
N 310 580 310 760 {}
N 120 580 310 580 {}
N 120 480 120 580 {}
N 120 580 120 590 {}
N 310 580 500 580 {}
N 500 580 500 590 {}
N 500 650 500 760 {}
N 310 140 310 250 {}
N 120 650 120 760 {}
N 350 790 360 790 {}
N 360 750 360 790 {}
N 360 750 390 750 {}
N 230 90 260 90 {}
N 260 90 260 110 {}
N 260 110 270 110 {}
N 450 110 460 110 {}
N 450 90 450 110 {}
N 420 90 450 90 {}
N 230 280 270 280 {}
N 40 620 80 620 {}
N 540 620 580 620 {}
N 40 790 80 790 {}
N 420 790 460 790 {}
N 40 110 80 110 {}
N 500 70 500 80 {}
N 310 70 310 80 {}
N 120 70 120 80 {}
N 160 450 170 450 {}
N 500 820 500 830 {}
N 310 820 310 830 {}
N 120 820 120 830 {}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p16 lab=Din sim_pinnumber=1}
C {n2s_iopin.sym} 540 160 0 1 {name=n2s_p7 lab=Dout sim_pinnumber=2}
C {n2s_iopin.sym} 420 790 0 0 {name=n2s_p8 lab=Vb sim_pinnumber=3}
C {n2s_iopin.sym} 580 620 0 1 {name=n2s_p13 lab=ss sim_pinnumber=4}
C {n2s_iopin.sym} 40 620 0 0 {name=n2s_p14 lab=ss_bar_sres_nmos sim_pinnumber=5}
C {n2s_iopin.sym} 230 280 0 0 {name=n2s_p15 lab=ss_bar_sres_pmos sim_pinnumber=6}
C {n2s_iopin.sym} 40 790 0 0 {name=n2s_p11 lab=sres_nmos sim_pinnumber=7}
C {n2s_iopin.sym} 230 90 0 0 {name=n2s_p12 lab=sres_pmos sim_pinnumber=8}
C {n2s_iopin.sym} 390 750 0 1 {name=n2s_p9 lab=lres_nmos sim_pinnumber=9}
C {n2s_iopin.sym} 420 90 0 0 {name=n2s_p10 lab=lres_pmos sim_pinnumber=10}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=Vdd sim_pinnumber=11}
C {n2s_gnd_pin.sym} 120 830 0 0 {name=n2s_p4 lab=gnd sim_pinnumber=12}
C {n2s_pmos3.sym} 80 80 0 0 {name=M5 body=Vdd model=pch_hvt l=60n w=120.0n m=5 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="pch_hvt w=120n" n2s_t2="l=60n m=5" n2s_t3=""}
C {n2s_pmos3.sym} 270 80 0 0 {name=M15 body=Vdd model=pmos l=120.0n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=120n" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 460 80 0 0 {name=M17 body=Vdd model=pmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=4.8u" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 270 250 0 0 {name=M6 body=Vdd model=pmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="lr=60n nr=1" n2s_t2=wr=600n n2s_t3=""}
C {n2s_nmos3.sym} 160 420 0 1 {name=M14 body=gnd model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 590 0 0 {name=M4 body=gnd model=nmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="lr=60n nr=1" n2s_t2=wr=600n n2s_t3=""}
C {n2s_nmos3.sym} 540 590 0 1 {name=M11 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n m=2" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 760 0 0 {name=M12 body=gnd model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=240n l=60n" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 350 760 0 1 {name=M13 body=gnd model=nmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=4.8u" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 460 760 0 0 {name=M9 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="w=120n l=60n m=2" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 310 70 0 0 {name=n2s_r2 lab=Vdd}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r3 lab=Vdd}
C {n2s_gnd.sym} 310 830 0 0 {name=n2s_r5 lab=gnd}
C {n2s_gnd.sym} 500 830 0 0 {name=n2s_r6 lab=gnd}
C {n2s_lab.sym} 170 450 0 0 {name=n2s_n17 lab=Din}
C {n2s_lab.sym} 120 580 0 0 {name=n2s_n18 lab=net32}
C {n2s_note_net.sym} 125 701 0 0 {name=n2s_t19 txt=net017}
C {n2s_note_net.sym} 315 191 0 0 {name=n2s_t20 txt=net31}
C {n2s_note_net.sym} 505 701 0 0 {name=n2s_t21 txt=net33}
