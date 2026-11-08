v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 600 80 600 {}
N 40 510 80 510 {}
N 40 480 80 480 {}
N 40 450 80 450 {}
N 40 420 80 420 {}
N 660 230 720 230 {}
N 480 330 570 330 {}
N 510 130 570 130 {}
N 360 230 420 230 {}
N 180 330 270 330 {}
N 210 130 270 130 {}
N 70 170 130 170 {}
N 610 330 670 330 {}
N 310 330 370 330 {}
N 760 230 780 230 {}
N 610 130 630 130 {}
N 460 230 480 230 {}
N 310 130 330 130 {}
N 170 170 190 170 {}
N 610 260 760 260 {}
N 610 260 610 300 {}
N 610 160 610 200 {}
N 460 200 610 200 {}
N 310 260 460 260 {}
N 310 260 310 300 {}
N 760 60 760 200 {}
N 610 60 610 100 {}
N 760 60 860 60 {}
N 610 60 760 60 {}
N 310 60 610 60 {}
N 310 60 310 100 {}
N 310 160 310 200 {}
N 170 200 310 200 {}
N 40 100 170 100 {}
N 170 100 170 140 {}
C {n2s_iopin.sym} 40 420 0 0 {name=n2s_p12 lab=phi1 sim_pinnumber=1}
C {n2s_iopin.sym} 40 450 0 0 {name=n2s_p13 lab=phi2 sim_pinnumber=2}
C {n2s_iopin.sym} 40 480 0 0 {name=n2s_p14 lab=phi2_bar sim_pinnumber=3}
C {n2s_iopin.sym} 860 60 0 1 {name=n2s_p11 lab=vout sim_pinnumber=4}
C {n2s_iopin.sym} 40 100 0 0 {name=n2s_p10 lab=vin sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 370 330 0 0 {name=n2s_p7 lab=vss sim_pinnumber=6}
C {n2s_vdd_pin.sym} 190 170 0 0 {name=n2s_p1 lab=vdd sim_pinnumber=7}
C {n2s_pmos4_fv.sym} 130 140 0 0 {name=Mxp0 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 270 100 0 0 {name=Mxp3 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 300 200 0 0 {name=c0 value=200e-12 format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 270 300 0 0 {name=Mxp4 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4_fv.sym} 420 200 0 0 {name=Mxp1 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 570 100 0 0 {name=Mxp5 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 600 200 0 0 {name=c1 value=200e-12 format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 570 300 0 0 {name=Mxn0 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 720 200 0 0 {name=Mxp2 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 330 130 0 0 {name=n2s_r2 lab=vdd}
C {n2s_vdd.sym} 480 230 0 0 {name=n2s_r3 lab=vdd}
C {n2s_vdd.sym} 630 130 0 0 {name=n2s_r4 lab=vdd}
C {n2s_vdd.sym} 780 230 0 0 {name=n2s_r5 lab=vdd}
C {n2s_gnd.sym} 310 360 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 610 360 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd_named.sym} 670 330 0 0 {name=n2s_r9 lab=vss}
C {n2s_lab.sym} 40 510 0 0 {name=n2s_n15 lab=vss}
C {n2s_gnd_named.sym} 80 510 0 0 {name=n2s_r16 lab=vss}
C {n2s_lab.sym} 40 600 0 0 {name=n2s_n17 lab=vdd}
C {n2s_vdd.sym} 80 600 0 0 {name=n2s_r18 lab=vdd}
C {n2s_lab.sym} 70 170 0 0 {name=n2s_n19 lab=phi1}
C {n2s_lab.sym} 210 130 0 0 {name=n2s_n20 lab=phi2}
C {n2s_lab.sym} 180 330 0 0 {name=n2s_n21 lab=phi2_bar}
C {n2s_lab.sym} 360 230 0 0 {name=n2s_n22 lab=phi1}
C {n2s_lab.sym} 510 130 0 0 {name=n2s_n23 lab=phi2}
C {n2s_lab.sym} 480 330 0 0 {name=n2s_n24 lab=phi2_bar}
C {n2s_lab.sym} 660 230 0 0 {name=n2s_n25 lab=phi1}
C {n2s_lab.sym} 80 420 0 0 {name=n2s_n26 lab=phi1}
C {n2s_lab.sym} 80 450 0 0 {name=n2s_n27 lab=phi2}
C {n2s_lab.sym} 80 480 0 0 {name=n2s_n28 lab=phi2_bar}
