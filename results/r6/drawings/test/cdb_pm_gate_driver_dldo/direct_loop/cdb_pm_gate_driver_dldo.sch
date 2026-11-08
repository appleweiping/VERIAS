v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 740 80 740 {}
N 50 700 80 700 {}
N 50 660 80 660 {}
N 50 620 80 620 {}
N 50 580 80 580 {}
N 50 540 80 540 {}
N 50 500 80 500 {}
N 50 460 80 460 {}
N 810 570 920 570 {}
N 780 470 920 470 {}
N 570 570 680 570 {}
N 570 470 680 470 {}
N 330 570 440 570 {}
N 540 230 680 230 {}
N 570 130 680 130 {}
N 330 130 440 130 {}
N 960 500 960 540 {}
N 720 500 720 540 {}
N 720 410 720 440 {}
N 480 410 480 540 {}
N 960 410 960 440 {}
N 720 410 960 410 {}
N 480 410 720 410 {}
N 240 410 480 410 {}
N 240 380 240 410 {}
N 720 260 720 280 {}
N 720 160 720 200 {}
N 480 160 480 280 {}
N 720 280 1040 280 {}
N 480 280 720 280 {}
N 240 280 480 280 {}
N 240 280 240 320 {}
N 240 160 240 280 {}
N 100 240 160 240 {}
N 160 350 200 350 {}
N 160 240 160 350 {}
N 160 130 160 240 {}
N 160 130 200 130 {}
C {n2s_iopin.sym} 100 240 0 0 {name=n2s_p7 lab=Din sim_pinnumber=1}
C {n2s_iopin.sym} 1040 280 0 1 {name=n2s_p8 lab=Dout sim_pinnumber=2}
C {n2s_iopin.sym} 50 660 0 0 {name=n2s_p14 lab=Vb sim_pinnumber=3}
C {n2s_iopin.sym} 50 620 0 0 {name=n2s_p13 lab=ss sim_pinnumber=4}
C {n2s_iopin.sym} 50 700 0 0 {name=n2s_p15 lab=ss_bar_sres_nmos sim_pinnumber=5}
C {n2s_iopin.sym} 50 540 0 0 {name=n2s_p11 lab=ss_bar_sres_pmos sim_pinnumber=6}
C {n2s_iopin.sym} 50 740 0 0 {name=n2s_p16 lab=sres_nmos sim_pinnumber=7}
C {n2s_iopin.sym} 50 500 0 0 {name=n2s_p10 lab=sres_pmos sim_pinnumber=8}
C {n2s_iopin.sym} 50 580 0 0 {name=n2s_p12 lab=lres_nmos sim_pinnumber=9}
C {n2s_iopin.sym} 50 460 0 0 {name=n2s_p9 lab=lres_pmos sim_pinnumber=10}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=Vdd sim_pinnumber=11}
C {n2s_gnd_pin.sym} 480 600 0 0 {name=n2s_p4 lab=gnd sim_pinnumber=12}
C {n2s_pmos3.sym} 200 100 0 0 {name=M5 body=Vdd model=pch_hvt l=60n w=120.0n m=5 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 440 100 0 0 {name=M17 body=Vdd model=pmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 100 0 0 {name=M15 body=Vdd model=pmos l=120.0n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 200 0 0 {name=M6 body=Vdd model=pmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 320 0 0 {name=M14 body=gnd model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 440 540 0 0 {name=M13 body=gnd model=nmos l=4.8u w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 440 0 0 {name=M11 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 540 0 0 {name=M9 body=gnd model=nmos l=60n w=120.0n m=2 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 920 440 0 0 {name=M4 body=gnd model=nmos lr=60n wr=600n nr=1 format="@name @@d @@g @@s @body @model lr=@lr wr=@wr nr=@nr" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 920 540 0 0 {name=M12 body=gnd model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 480 100 0 0 {name=n2s_r2 lab=Vdd}
C {n2s_vdd.sym} 720 100 0 0 {name=n2s_r3 lab=Vdd}
C {n2s_gnd.sym} 720 600 0 0 {name=n2s_r5 lab=gnd}
C {n2s_gnd.sym} 960 600 0 0 {name=n2s_r6 lab=gnd}
C {n2s_lab.sym} 330 130 0 0 {name=n2s_n17 lab=lres_pmos}
C {n2s_lab.sym} 570 130 0 0 {name=n2s_n18 lab=sres_pmos}
C {n2s_lab.sym} 540 230 0 0 {name=n2s_n19 lab=ss_bar_sres_pmos}
C {n2s_lab.sym} 330 570 0 0 {name=n2s_n20 lab=lres_nmos}
C {n2s_lab.sym} 570 470 0 0 {name=n2s_n21 lab=ss}
C {n2s_lab.sym} 570 570 0 0 {name=n2s_n22 lab=Vb}
C {n2s_lab.sym} 780 470 0 0 {name=n2s_n23 lab=ss_bar_sres_nmos}
C {n2s_lab.sym} 810 570 0 0 {name=n2s_n24 lab=sres_nmos}
C {n2s_lab.sym} 80 460 0 0 {name=n2s_n25 lab=lres_pmos}
C {n2s_lab.sym} 80 500 0 0 {name=n2s_n26 lab=sres_pmos}
C {n2s_lab.sym} 80 540 0 0 {name=n2s_n27 lab=ss_bar_sres_pmos}
C {n2s_lab.sym} 80 580 0 0 {name=n2s_n28 lab=lres_nmos}
C {n2s_lab.sym} 80 620 0 0 {name=n2s_n29 lab=ss}
C {n2s_lab.sym} 80 660 0 0 {name=n2s_n30 lab=Vb}
C {n2s_lab.sym} 80 700 0 0 {name=n2s_n31 lab=ss_bar_sres_nmos}
C {n2s_lab.sym} 80 740 0 0 {name=n2s_n32 lab=sres_nmos}
