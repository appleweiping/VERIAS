v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 400 500 430 {}
N 500 400 660 400 {}
N 660 290 660 400 {}
N 660 290 720 290 {}
N 500 270 500 400 {}
N 120 460 120 490 {}
N 70 430 120 430 {}
N 70 430 70 490 {}
N 70 490 120 490 {}
N 280 270 500 270 {}
N 440 460 440 490 {}
N 120 490 440 490 {}
N 500 430 520 430 {}
N 520 430 520 490 {}
N 440 490 520 490 {}
N 440 430 500 430 {}
N 500 270 600 270 {}
N 600 300 600 380 {}
N 440 380 600 380 {}
N 440 380 440 390 {}
N 440 390 440 400 {}
N 280 300 280 390 {}
N 280 390 440 390 {}
N 330 110 560 110 {}
N 330 110 330 160 {}
N 280 160 330 160 {}
N 280 140 280 160 {}
N 280 160 280 240 {}
N 320 110 330 110 {}
N 160 430 170 430 {}
N 120 390 120 400 {}
N 170 380 170 430 {}
N 120 380 170 380 {}
N 120 380 120 390 {}
N 170 430 400 430 {}
N 110 390 120 390 {}
N 110 390 110 400 {}
N 30 400 110 400 {}
N 600 220 660 220 {}
N 660 220 660 240 {}
N 660 240 720 240 {}
N 600 140 600 220 {}
N 600 220 600 240 {}
N 30 270 240 270 {}
N 640 270 720 270 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_ipin.sym} 720 270 0 1 {name=p4 lab=vinn_ota sim_pinnumber=1}
C {n2s_ipin.sym} 30 270 0 0 {name=p5 lab=vinp_ota sim_pinnumber=2}
C {n2s_opin.sym} 720 240 0 1 {name=p6 lab=vout_ota sim_pinnumber=3}
C {n2s_ipin.sym} 30 400 0 0 {name=p3 lab=id_ota sim_pinnumber=4}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=vdd_ota sim_pinnumber=5}
C {n2s_iopin.sym} 720 290 0 1 {name=p7 lab=vss_ota sim_pinnumber=6}
C {n2s_pmos3.sym} 320 80 0 1 {name=Mxp0 body=vdd_ota model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="nfin=4 m=5" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=Mxp1 body=vdd_ota model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="nfin=4 m=5" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 240 0 0 {name=Mxn0 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="nfin=18 m=5" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 640 240 0 1 {name=Mxn1 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="nfin=18 m=5" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 400 0 1 {name=Mxn3 model=nmos m=1 l=14e-9 nfin=8 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1=nfin=8 n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 400 0 0 {name=Mxn2 model=nmos m=5 l=14e-9 nfin=8 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="nfin=8 m=5" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=vdd_ota}
C {n2s_note.sym} -48 522 0 0 {name=t8 txt="(nmos): l=14n
(pmos): l=14n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 160 0 0 {name=n9 lab=net19}
C {n2s_lab.sym} 440 390 0 0 {name=n10 lab=net017}
