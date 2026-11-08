v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 230 120 250 {}
N 520 480 520 490 {}
N 440 490 520 490 {}
N 440 230 440 490 {}
N 120 230 440 230 {}
N 120 140 120 230 {}
N 390 620 490 620 {}
N 390 510 390 620 {}
N 390 490 390 510 {}
N 320 490 390 490 {}
N 320 480 320 490 {}
N 390 510 570 510 {}
N 570 210 570 510 {}
N 320 210 570 210 {}
N 320 140 320 210 {}
N 120 410 130 410 {}
N 120 340 120 410 {}
N 20 340 120 340 {}
N 20 50 20 340 {}
N 20 50 120 50 {}
N 120 50 120 60 {}
N 120 60 120 80 {}
N 120 60 320 60 {}
N 320 60 320 80 {}
N 120 410 120 420 {}
N 120 480 120 580 {}
N 550 620 560 620 {}
N 560 620 560 700 {}
N 30 700 560 700 {}
N 30 580 30 700 {}
N 30 580 120 580 {}
N 120 580 120 590 {}
N 320 400 320 420 {}
N 320 560 320 590 {}
N 260 560 320 560 {}
N 260 380 260 560 {}
N 260 380 320 380 {}
N 320 380 320 400 {}
N 520 400 520 420 {}
N 320 400 520 400 {}
N 250 110 280 110 {}
N 160 110 250 110 {}
N 250 90 250 110 {}
N 240 90 250 90 {}
N 240 580 270 580 {}
N 270 580 270 620 {}
N 270 620 280 620 {}
N 320 620 380 620 {}
N 380 620 380 630 {}
N 60 620 120 620 {}
N 60 620 60 630 {}
N 120 310 120 320 {}
N 320 110 350 110 {}
N 350 100 350 110 {}
N 160 280 200 280 {}
N 300 440 300 450 {}
N 300 450 320 450 {}
N 100 450 120 450 {}
N 100 440 100 450 {}
N 100 280 120 280 {}
N 100 270 100 280 {}
N 100 110 120 110 {}
N 100 100 100 110 {}
N 160 620 170 620 {}
N 360 450 370 450 {}
N 160 450 170 450 {}
N 320 650 320 660 {}
N 120 650 120 660 {}
C {n2s_iopin.sym} 200 280 0 1 {name=p12 lab=phi1 sim_pinnumber=1}
C {n2s_iopin.sym} 240 90 0 0 {name=p15 lab=phi2 sim_pinnumber=2}
C {n2s_iopin.sym} 240 580 0 0 {name=p16 lab=phi2_bar sim_pinnumber=3}
C {n2s_iopin.sym} 80 100 0 0 {name=p11 lab=vout sim_pinnumber=4}
C {n2s_iopin.sym} 80 310 0 0 {name=p10 lab=vin sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 60 630 0 0 {name=p7 lab=vss sim_pinnumber=6}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=p1 lab=vdd sim_pinnumber=7}
C {n2s_pmos4.sym} 160 80 0 1 {name=Mxp3 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 280 80 0 0 {name=Mxp5 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 250 0 1 {name=Mxp0 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 420 0 1 {name=Mxp2 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 420 0 1 {name=Mxp1 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 510 420 0 0 {name=c0 value=200e-12 format="@name @@p @@n @value" n2s_t1=200p n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 590 0 1 {name=Mxn0 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 280 590 0 0 {name=Mxp4 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 490 610 0 0 {name=c1 value=200e-12 format="@name @@p @@n @value" n2s_t1=200p n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 350 100 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 100 270 0 0 {name=r3 lab=vdd}
C {n2s_vdd.sym} 100 440 0 0 {name=r4 lab=vdd}
C {n2s_vdd.sym} 300 440 0 0 {name=r5 lab=vdd}
C {n2s_gnd.sym} 120 660 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 320 660 0 0 {name=r8 lab=0}
C {n2s_gnd_named.sym} 380 630 0 0 {name=r9 lab=vss}
C {n2s_lab.sym} 170 450 0 0 {name=n13 lab=phi1}
C {n2s_lab.sym} 370 450 0 0 {name=n14 lab=phi1}
C {n2s_lab.sym} 170 620 0 0 {name=n17 lab=phi2_bar}
C {n2s_lab.sym} 120 320 0 0 {name=n18 lab=vin}
C {n2s_lab.sym} 130 410 0 0 {name=n19 lab=vout}
C {n2s_note.sym} 22 732 0 0 {name=t20 txt="(nmos): l=14n nfin=40 nf=10
(pmos): l=14n nfin=40 nf=10
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 320 400 0 0 {name=n21 lab=net03}
C {n2s_lab.sym} 120 580 0 0 {name=n22 lab=net1}
C {n2s_lab.sym} 390 510 0 0 {name=n23 lab=net2}
C {n2s_lab.sym} 120 230 0 0 {name=n24 lab=net4}
