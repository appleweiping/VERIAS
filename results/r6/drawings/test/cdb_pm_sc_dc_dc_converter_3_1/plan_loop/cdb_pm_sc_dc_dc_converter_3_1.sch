v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 70 1080 70 {}
N 280 70 280 80 {}
N 1080 70 1080 80 {}
N 1080 40 1080 70 {}
N 1080 40 1720 40 {}
N 1720 40 1720 220 {}
N 1720 220 1720 240 {}
N 1780 240 1800 240 {}
N 1780 220 1780 240 {}
N 1720 220 1780 220 {}
N 920 230 920 240 {}
N 600 230 920 230 {}
N 600 230 600 270 {}
N 600 270 600 400 {}
N 470 270 600 270 {}
N 1270 270 1400 270 {}
N 1400 270 1400 320 {}
N 1400 320 1720 320 {}
N 1720 300 1720 320 {}
N 1400 320 1400 400 {}
N 1080 270 1210 270 {}
N 920 300 920 310 {}
N 920 310 1080 310 {}
N 1080 270 1080 310 {}
N 1080 140 1080 270 {}
N 120 150 120 240 {}
N 120 150 280 150 {}
N 280 140 280 150 {}
N 280 150 280 270 {}
N 280 270 410 270 {}
N 120 300 120 310 {}
N 70 310 120 310 {}
N 70 300 70 310 {}
N 40 300 70 300 {}
N 1460 430 1460 440 {}
N 1400 430 1460 430 {}
N 540 430 540 440 {}
N 540 430 600 430 {}
N 920 270 950 270 {}
N 950 260 950 270 {}
N 1080 110 1110 110 {}
N 1110 100 1110 110 {}
N 1320 430 1360 430 {}
N 1000 110 1040 110 {}
N 840 270 880 270 {}
N 1700 270 1720 270 {}
N 1700 260 1700 270 {}
N 100 260 100 270 {}
N 100 270 120 270 {}
N 260 110 280 110 {}
N 260 100 260 110 {}
N 640 430 650 430 {}
N 320 110 330 110 {}
N 1760 270 1770 270 {}
N 160 270 170 270 {}
N 1400 460 1400 470 {}
N 600 460 600 470 {}
C {n2s_ipin.sym} 840 270 0 0 {name=p12 lab=phi1 sim_pinnumber=1}
C {n2s_ipin.sym} 1000 110 0 0 {name=p15 lab=phi2 sim_pinnumber=2}
C {n2s_ipin.sym} 1320 430 0 0 {name=p17 lab=phi2_bar sim_pinnumber=3}
C {n2s_opin.sym} 1800 240 0 1 {name=p11 lab=vout sim_pinnumber=4}
C {n2s_ipin.sym} 40 300 0 0 {name=p10 lab=vin sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 540 440 0 0 {name=p7 lab=vss sim_pinnumber=6}
C {n2s_vdd_pin.sym} 260 100 0 0 {name=p1 lab=vdd sim_pinnumber=7}
C {n2s_pmos_sw4.sym} 320 80 0 1 {name=Mxp3 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos_sw4.sym} 1040 80 0 0 {name=Mxp5 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos_sw4.sym} 160 240 0 1 {name=Mxp0 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 410 260 0 0 {name=c0 value=200e-12 format="@name @@p @@n @value" n2s_t1=200p n2s_t2="" n2s_t3=""}
C {n2s_pmos_sw4.sym} 880 240 0 0 {name=Mxp1 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1210 260 0 0 {name=c1 value=200e-12 format="@name @@p @@n @value" n2s_t1=200p n2s_t2="" n2s_t3=""}
C {n2s_pmos_sw4.sym} 1760 240 0 1 {name=Mxp2 model=pmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw4.sym} 640 400 0 1 {name=Mxp4 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos_sw4.sym} 1360 400 0 0 {name=Mxn0 model=nmos m=1 l=14e-9 nfin=40 nf=10 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1110 100 0 0 {name=r2 lab=vdd}
C {n2s_vdd.sym} 100 260 0 0 {name=r3 lab=vdd}
C {n2s_vdd.sym} 950 260 0 0 {name=r4 lab=vdd}
C {n2s_vdd.sym} 1700 260 0 0 {name=r5 lab=vdd}
C {n2s_gnd.sym} 600 470 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 1400 470 0 0 {name=r8 lab=0}
C {n2s_gnd_named.sym} 1460 440 0 0 {name=r9 lab=vss}
C {n2s_lab.sym} 170 270 0 0 {name=n13 lab=phi1}
C {n2s_lab.sym} 1770 270 0 0 {name=n14 lab=phi1}
C {n2s_lab.sym} 330 110 0 0 {name=n16 lab=phi2}
C {n2s_lab.sym} 650 430 0 0 {name=n18 lab=phi2_bar}
C {n2s_note.sym} 2 522 0 0 {name=t19 txt="(nmos): l=14n nfin=40 nf=10
(pmos): l=14n nfin=40 nf=10
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 600 270 0 0 {name=n20 lab=net03}
C {n2s_lab.sym} 1400 320 0 0 {name=n21 lab=net1}
C {n2s_lab.sym} 1080 270 0 0 {name=n22 lab=net2}
C {n2s_lab.sym} 280 150 0 0 {name=n23 lab=net4}
