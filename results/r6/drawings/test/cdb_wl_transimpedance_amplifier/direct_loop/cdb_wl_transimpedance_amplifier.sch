v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 110 580 170 580 {}
N 110 30 170 30 {}
N 340 270 340 530 {}
N 270 530 340 530 {}
N 340 270 360 270 {}
N 240 270 340 270 {}
N 110 270 180 270 {}
N 180 430 200 430 {}
N 180 330 200 330 {}
N 180 210 200 210 {}
N 180 530 210 530 {}
N 180 430 180 530 {}
N 180 330 180 430 {}
N 180 270 180 330 {}
N 180 210 180 270 {}
N 180 110 180 210 {}
N 180 110 200 110 {}
N 240 430 290 430 {}
N 240 330 290 330 {}
N 240 210 290 210 {}
N 240 110 290 110 {}
N 240 360 240 400 {}
N 240 270 240 300 {}
N 240 240 240 270 {}
N 240 140 240 180 {}
C {n2s_iopin.sym} 110 270 0 0 {name=n2s_p7 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 360 270 0 1 {name=n2s_p8 lab=vout sim_pinnumber=2}
C {n2s_vdd_pin.sym} 240 80 0 0 {name=n2s_p1 lab=vps sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 240 460 0 0 {name=n2s_p4 lab=vgnd sim_pinnumber=4}
C {n2s_pmos4.sym} 200 80 0 0 {name=MP1 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 200 180 0 0 {name=MP0 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 300 0 0 {name=MN0 model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 400 0 0 {name=MN1 model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 210 520 0 0 {name=R0 model=resistor r=100 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 290 110 0 0 {name=n2s_r2 lab=vps}
C {n2s_vdd.sym} 290 210 0 0 {name=n2s_r3 lab=vps}
C {n2s_gnd_named.sym} 290 330 0 0 {name=n2s_r5 lab=vgnd}
C {n2s_gnd_named.sym} 290 430 0 0 {name=n2s_r6 lab=vgnd}
C {n2s_lab.sym} 110 30 0 0 {name=n2s_n9 lab=vps}
C {n2s_lab.sym} 110 580 0 0 {name=n2s_n10 lab=vgnd}
C {n2s_lab.sym} 240 160 0 0 {name=n2s_n11 lab=n2}
C {n2s_lab.sym} 240 380 0 0 {name=n2s_n12 lab=n1}
C {n2s_lab.sym} 170 30 0 0 {name=n2s_n13 lab=vps}
C {n2s_lab.sym} 170 580 0 0 {name=n2s_n14 lab=vgnd}
